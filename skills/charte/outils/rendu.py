"""Audit de la page rendue : mesure les contrastes réels dans un navigateur sans fenêtre (Playwright).

Appelé par `audit.py --rendu CIBLE`. Le script JavaScript embarqué ne renvoie que des couleurs RGBA calculées par le
navigateur ; les ratios de contraste et les écarts ΔE00 se calculent ici, avec `couleurs.py`.

Mesuré, pour chaque thème (`sombre`, `clair`) : le texte contre le fond composé des ancêtres (fonds semi-transparents,
opacité des groupes, dégradés échantillonnés ; image de fond : `revoir`), au repos, au survol, au focus clavier
(avec la visibilité de l'anneau de focus, 3:1) et désactivé (information seulement, jamais un échec). Contrôle « jeton
par intention » : une action destructive porte la couleur `erreur` du thème.

Playwright n'est importé que dans `_ouvrir` : `import rendu` et `import audit` n'en ont pas besoin.
Bibliothèque standard seulement, hors cet import.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `-I` ne met pas le dossier du script dans sys.path

from couleurs import contraste, de00  # noqa: E402
from jetons import THEMES, charger  # noqa: E402

SEUIL_TEXTE = 4.5
SEUIL_GRAND = 3.0
SEUIL_FOCUS = 3.0
SEUIL_INTENTION = 3.0  # ΔE00 sous lequel deux couleurs sont « la même »
HOTES_LOCAUX = {"localhost", "127.0.0.1", "::1"}
MAX_CANDIDATS = 32
PAS_DEGRADE = 8  # échantillons entre deux arrêts : le contraste n'est pas monotone le long d'un dégradé
DESTRUCTIF = re.compile(r"supprim|effac|retirer|d[ée]truire|delete|remove|danger|destructi", re.IGNORECASE)

MSG_PLAYWRIGHT = ("Le mode --rendu demande Playwright : lance l'audit avec "
                  "`uv run --group navigateur python -I skills/charte/outils/audit.py --rendu <page>`.")
MSG_NAVIGATEUR = ("Aucun navigateur lançable (Edge, Chrome ni Chromium de Playwright). "
                  "Installe Chromium (~150 Mo) : `uv run --group navigateur playwright install chromium`.")


class RenduIndisponible(Exception):
    """Playwright ou navigateur absent : l'audit de rendu ne peut pas tourner (code de sortie 2)."""


# --- Cible ------------------------------------------------------------------

def url_locale(url: str) -> bool:
    """URL sans accès au réseau : `file:` sans hôte, `http(s)` vers localhost, `data:`, `about:`, `blob:`.

    Refuse `\\` (Chromium le lit comme `/` : `http://evil.com\\@localhost/` va chez evil.com), les identifiants
    (`user@`), les blancs et caractères de contrôle, et `file://hote/…` (partage réseau UNC).
    """
    schema = url.split(":", 1)[0].lower()
    if schema in ("data", "about", "blob"):
        return True
    if "\\" in url or re.search(r"[\x00-\x20\x7f]", url):
        return False
    u = urlparse(url)
    if u.scheme.lower() == "file":
        return u.netloc.lower() in ("", "localhost") and not u.path.startswith("//")  # `file:////hote/…` : UNC aussi
    if u.scheme.lower() in ("http", "https"):
        return "@" not in u.netloc and (u.hostname or "").lower() in HOTES_LOCAUX
    return False


def resoudre_cible(cible: str) -> str:
    """Fichier local → URL `file:`, URL locale gardée ; toute URL distante est refusée (ValueError)."""
    m = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]+)://", cible)
    if m and len(m.group(1)) > 1:
        if m.group(1).lower() not in ("http", "https", "file"):
            raise ValueError(f"cible non prise en charge : {cible}")
        if not url_locale(cible):
            raise ValueError(f"URL distante refusée : {cible} (seuls un fichier local, localhost, 127.0.0.1 et [::1] sont admis)")
        return cible
    chemin = Path(cible)
    if not chemin.is_file():
        raise ValueError(f"fichier introuvable : {cible}")
    return chemin.resolve().as_uri()


# --- Couleurs : composition et fonds ----------------------------------------

def _hex(c) -> str:
    return "#" + "".join(f"{max(0, min(255, round(x))):02X}" for x in c[:3])


def _rvb(h: str) -> list[int]:
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def composer(avant, arriere: str, opacite: float = 1.0) -> str:
    """Couleur `avant` (r, g, b, a) posée sur le fond opaque `arriere` (`#RRGGBB`) → `#RRGGBB`."""
    a = max(0.0, min(1.0, (avant[3] if len(avant) > 3 else 1.0) * opacite))
    return _hex([a * x + (1 - a) * y for x, y in zip(avant[:3], _rvb(arriere), strict=True)])


# Couleurs prémultipliées (r·a, g·a, b·a, a) : la composition « par-dessus » et l'opacité d'un groupe y sont linéaires.
_VIDE = (0.0, 0.0, 0.0, 0.0)


def _pre(c) -> tuple:
    a = max(0.0, min(1.0, c[3] if len(c) > 3 else 1.0))
    return (c[0] * a, c[1] * a, c[2] * a, a)


def _sur(avant: tuple, arriere: tuple) -> tuple:
    return tuple(x + y * (1 - avant[3]) for x, y in zip(avant, arriere, strict=True))


def _degrade(arrets: list) -> list[tuple]:
    """Arrêts d'un dégradé → couleurs à tester : les arrêts et `PAS_DEGRADE - 1` mélanges entre deux arrêts voisins."""
    pre = [_pre(a) for a in arrets]
    sortie = []
    for a, b in zip(pre, pre[1:], strict=False):
        sortie += [tuple(x + (y - x) * k / PAS_DEGRADE for x, y in zip(a, b, strict=True)) for k in range(PAS_DEGRADE)]
    return sortie + pre[-1:]


def _couches(couche: dict) -> list[tuple]:
    """Fonds possibles peints par un élément (couleur de fond, puis dégradé par-dessus), en prémultiplié."""
    fond = _pre(couche.get("couleur") or _VIDE)
    return [_sur(d, fond) for d in _degrade(couche["degrade"])] if couche.get("degrade") else [fond]


def _reduire(paires: list[tuple], base: tuple) -> list[tuple]:
    uniques = list(dict.fromkeys(tuple(round(x, 3) for x in p) for p in paires))
    uniques = [(p[:4], p[4:]) for p in uniques]
    if len(uniques) <= MAX_CANDIDATS:
        return uniques
    return sorted(uniques, key=lambda p: contraste(_hex(_sur(p[0], base)), _hex(_sur(p[1], base))))[:MAX_CANDIDATS]


def paires(couleur, chaine: list[dict], base: str) -> tuple[list[tuple[str, str]], bool]:
    """Couples (couleur peinte, fond peint) possibles pour `couleur` posée sur l'élément, et présence d'une image de fond.

    `chaine` va de l'élément vers `html` : couleur de fond, arrêts du dégradé, image, `opacite` propre de l'élément.
    L'opacité d'un élément s'applique à tout son groupe (fond et contenu, texte compris), comme dans le navigateur.
    """
    fond_page = _pre(_rvb(base))
    etats, image = [(_pre(couleur), _VIDE)], False
    for couche in chaine:
        o = max(0.0, min(1.0, couche.get("opacite", 1.0)))
        etats = [(_sur(x, f), _sur(y, f)) for x, y in etats for f in _couches(couche)]
        if o < 1:
            etats = [(tuple(v * o for v in x), tuple(v * o for v in y)) for x, y in etats]
        etats = _reduire([x + y for x, y in etats], fond_page)
        image = image or bool(couche.get("image"))
    sortie = list(dict.fromkeys((_hex(_sur(x, fond_page)), _hex(_sur(y, fond_page))) for x, y in etats))
    return sortie, image


def fonds_possibles(chaine: list[dict], base: str) -> tuple[list[str], bool]:
    """Fonds opaques possibles derrière un élément : (`#RRGGBB` à tester, présence d'une image de fond)."""
    couples, image = paires(_VIDE, chaine, base)
    return list(dict.fromkeys(f for _, f in couples)), image


def pire_contraste(couleur, chaine: list[dict], base: str) -> tuple[float, str, str]:
    """(ratio, couleur peinte, fond peint) du pire cas pour `couleur` posée sur l'élément décrit par `chaine`."""
    return min(((contraste(e, f), e, f) for e, f in paires(couleur, chaine, base)[0]), key=lambda t: t[0])


def seuil_texte(taille: float, graisse: float) -> float:
    """Grand texte WCAG : ≥ 24 px, ou ≥ 18,66 px en gras."""
    return SEUIL_GRAND if taille >= 24 or (taille >= 18.66 and graisse >= 700) else SEUIL_TEXTE


def est_destructif(*libelles: str | None) -> bool:
    return any(x and DESTRUCTIF.search(x) for x in libelles)


# --- Analyse (pure : prend des mesures, rend des constats) ------------------

def _nombre(r: float) -> str:
    return f"{math.floor(r * 10) / 10:.1f}".replace(".", ",")  # tronqué : un échec ne s'affiche jamais « 4,5 < 4,5 »


def _court(texte: str | None) -> str:
    t = re.sub(r"\s+", " ", texte or "").strip()
    return t if len(t) <= 30 else t[:29] + "…"


def selecteur(m: dict) -> str:
    return m["tag"] + (f"#{m['id']}" if m.get("id") else "") + "".join(f".{c}" for c in m.get("classes", []) if c)


def _constat(theme: str, classe: str, type_: str, m: dict, message: str, **extra) -> dict:
    return {"theme": theme, "classe": classe, "type": type_, "selecteur": selecteur(m), "texte": _court(m.get("texte")),
            "etat": m.get("etat", "repos"), "message": message, **extra}


def _nom_jeton(jetons: dict, theme: str, h: str) -> str:
    nom, ecart = min(((r, de00(h, v)) for r, v in jetons[theme].items() if isinstance(v, str) and re.fullmatch(r"#[0-9A-F]{6}", v)),
                     key=lambda t: t[1])
    return nom if ecart < SEUIL_INTENTION else "hors charte"


def _contraste_texte(m: dict, theme: str, jetons: dict, vus: set) -> list[dict]:
    _, image = paires(m["couleur"], m["chaine"], jetons[theme]["fond"])
    sortie = []
    if image and (selecteur(m), m.get("texte")) not in vus:
        sortie.append(_constat(theme, "revoir", "image", m, "image de fond : contraste non mesurable"))
    vus.add((selecteur(m), m.get("texte")))
    ratio, avant, fond = pire_contraste(m["couleur"], m["chaine"], jetons[theme]["fond"])
    seuil = seuil_texte(m["taille"], m["graisse"])
    detail = f"{m['etat']}  {_nombre(ratio)}:1" + (f" < {_nombre(seuil)}" if ratio < seuil else "")
    if m.get("desactive"):
        if m["etat"] == "repos":
            sortie.append(_constat(theme, "info", "désactivé", m, f"{_nombre(ratio)}:1", ratio=round(ratio, 2)))
    elif ratio < seuil:
        sortie.append(_constat(theme, "échec", "contraste", m, f"{detail}  ({avant} sur {fond})", ratio=round(ratio, 2), seuil=seuil,
                               avant=avant, fond=fond))
    return sortie


def _focus(m: dict, theme: str, jetons: dict) -> list[dict]:
    a = m.get("anneau")
    if a is None or m.get("desactive"):
        return []
    if a.get("outline_style") == "auto" and a.get("outline_largeur", 0) > 0:
        return []  # anneau par défaut du navigateur : Chromium le trace en deux tons (sombre et clair), visible sur tout fond
    exterieur = True
    if a.get("outline_style") not in (None, "none") and a.get("outline_largeur", 0) > 0:
        anneau, exterieur = a["outline_couleur"], a.get("decalage", 0) >= 0
    elif a.get("ombre") and m.get("ombre_changee", True):  # une ombre déjà là au repos n'indique pas le focus
        anneau = a["ombre"]
    elif m.get("bordure_changee") and m.get("bordure"):
        anneau, exterieur = m["bordure"], False
    else:
        return [_constat(theme, "échec", "focus", m, "focus  aucun anneau de focus visible")]
    if exterieur:  # tracé hors de la boîte : sur le fond du parent, dans le groupe d'opacité de l'élément
        propre = m["chaine"][0].get("opacite", 1.0) if m["chaine"] else 1.0
        chaine = [{"couleur": [0, 0, 0, 0], "degrade": None, "image": False, "opacite": propre}, *m.get("chaine_parent", [])]
    else:
        chaine = m["chaine"]
    ratio, avant, fond = pire_contraste(anneau, chaine, jetons[theme]["fond"])
    if ratio < SEUIL_FOCUS:
        return [_constat(theme, "échec", "focus", m, f"focus  anneau {_nombre(ratio)}:1 < {_nombre(SEUIL_FOCUS)}  ({avant} sur {fond})",
                         ratio=round(ratio, 2), seuil=SEUIL_FOCUS, avant=avant, fond=fond)]
    return []


def _intention(m: dict, theme: str, jetons: dict) -> list[dict]:
    est_bouton = m["tag"] in ("button", "a") or m.get("role") == "button" or m.get("type") in ("submit", "button")
    if not est_bouton or not est_destructif(m.get("texte"), m.get("aria"), " ".join(m.get("classes", []))):
        return []
    erreur = jetons[theme]["erreur"]
    fonds, _ = fonds_possibles(m["chaine"], jetons[theme]["fond"])
    portes = {}
    for nom, c in (("fond", m.get("fond_propre")), ("texte", m.get("couleur")), ("bordure", m.get("bordure"))):
        if c and c[3] > 0.05:
            portes[nom] = composer(c, fonds[0])
    if any(de00(h, erreur) < SEUIL_INTENTION for h in portes.values()):
        return []
    vu = " ; ".join(f"{n} {h} = {_nom_jeton(jetons, theme, h)}" for n, h in portes.items()) or "aucune couleur propre"
    return [_constat(theme, "échec", "intention", m, f"{vu}, attendu erreur {erreur}", attendu=erreur)]


def analyser(mesures: list[dict], theme: str, jetons: dict | None = None) -> dict:
    """Mesures du navigateur → {"mesures": n, "constats": [...]} pour un thème (sans doublons)."""
    jetons = jetons or charger()
    constats: list[dict] = []
    vus: set = set()
    repos = set()
    for m in mesures:
        if m.get("etat", "repos") == "repos":
            repos.add((selecteur(m), m.get("texte"), m.get("tag")))
        if m.get("est_texte") and m.get("couleur"):
            constats += _contraste_texte(m, theme, jetons, vus if m["etat"] == "repos" else set())
        if m["etat"] == "focus" and m.get("interactif"):  # l'anneau se juge sur l'élément focalisable, pas ses descendants
            constats += _focus(m, theme, jetons)
        if m["etat"] == "repos" and m.get("interactif"):
            constats += _intention(m, theme, jetons)
    uniques, cles = [], set()
    for c in constats:
        cle = (c["classe"], c["type"], c["selecteur"], c["texte"], c["etat"], c["message"])
        if cle not in cles:
            cles.add(cle)
            uniques.append(c)
    ordre = {"échec": 0, "revoir": 1, "info": 2}
    uniques.sort(key=lambda c: ordre[c["classe"]])
    return {"mesures": len(repos), "constats": uniques}


# --- Navigateur --------------------------------------------------------------

INTERACTIF = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, [tabindex]:not([tabindex="-1"]), [role="button"]'

JS = r"""
(() => {
const INTERACTIF = %INTERACTIF%;
const STOP = /(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\([^)]*\)|#[0-9a-f]{3,8}\b/gi;
const cv = document.createElement('canvas'); cv.width = cv.height = 1;
const cx = cv.getContext('2d', {willReadFrequently: true});
function rgba(css) {
  if (!css || css === 'none') return null;
  const s = css.trim();
  if (/^rgba?\(/.test(s) || /^color\(srgb /.test(s)) {
    const n = (s.match(/[-+]?\d*\.?\d+(?:e[-+]?\d+)?%?/g) || []).map(x => x.endsWith('%') ? parseFloat(x) / 100 : parseFloat(x));
    if (n.length >= 3) { const k = s.startsWith('color') ? 255 : 1; return [n[0] * k, n[1] * k, n[2] * k, n.length > 3 ? n[3] : 1]; }
  }
  cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = s; cx.fillRect(0, 0, 1, 1);
  const d = cx.getImageData(0, 0, 1, 1).data;
  return [d[0], d[1], d[2], Math.round(d[3] / 255 * 1000) / 1000];
}
function visible(el) {
  const r = el.getBoundingClientRect();
  if (r.width < 1 || r.height < 1) return false;
  if (getComputedStyle(el).visibility === 'hidden') return false;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.display === 'none' || parseFloat(s.opacity) === 0) return false;
  }
  return !el.closest('head, script, style, noscript, template');
}
function opaciteCumulee(el) {
  let o = 1;
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity);
  return o;
}
function chaine(el) {
  const out = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const s = getComputedStyle(e);
    const c = rgba(s.backgroundColor) || [0, 0, 0, 0];
    const bi = s.backgroundImage;
    let degrade = null, image = false;
    if (bi && bi !== 'none') {
      if (/gradient\(/.test(bi)) {
        degrade = (bi.match(STOP) || []).map(rgba).filter(Boolean);
        if (!degrade.length) { degrade = null; image = true; }  // arrêts illisibles : non mesurable, à revoir
      }
      if (/url\(/.test(bi)) image = true;
    }
    out.push({couleur: c, degrade: degrade, image: image, opacite: parseFloat(s.opacity)});
    if (opaciteCumulee(e) < 0.999) continue;  // groupe fondu : on voit à travers, on remonte encore
    if (degrade && !image && degrade.every(x => x[3] >= 0.999)) break;
    if (!degrade && !image && c[3] >= 0.999) break;
  }
  return out;
}
function porteTexte(el) {
  if (el instanceof SVGElement) return ['text', 'tspan'].includes(el.localName) && !!el.textContent.trim();
  if (['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName)) return !['checkbox', 'radio', 'range', 'color', 'file', 'image'].includes(el.type);
  return [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
}
function libelle(el) {
  let t = (el.value && el.tagName === 'INPUT' && ['submit', 'button', 'reset'].includes(el.type)) ? el.value : (el.innerText || el.textContent || '');
  if (!t.trim()) t = el.getAttribute('placeholder') || el.getAttribute('name') || '';
  return t.replace(/\s+/g, ' ').trim();
}
function mesurer(el, etat, interactif) {
  const s = getComputedStyle(el);
  const svg = el instanceof SVGElement;
  const bordure = (parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none') ? rgba(s.borderTopColor) : null;
  const m = {
    etat: etat, tag: el.localName, id: el.id || '', classes: [...(el.getAttribute('class') || '').split(/\s+/)].filter(Boolean),
    texte: libelle(el), aria: el.getAttribute('aria-label') || '', role: el.getAttribute('role') || '', type: el.getAttribute('type') || '',
    est_texte: porteTexte(el), interactif: !!interactif,
    desactive: !!(el.matches(':disabled') || el.getAttribute('aria-disabled') === 'true'),
    couleur: rgba(svg ? s.fill : s.color), opacite: opaciteCumulee(el),
    taille: parseFloat(s.fontSize), graisse: parseInt(s.fontWeight) || 400,
    chaine: chaine(el), chaine_parent: el.parentElement ? chaine(el.parentElement) : [],
    fond_propre: rgba(s.backgroundColor), bordure: bordure,
  };
  const ombre = s.boxShadow && s.boxShadow !== 'none' ? (s.boxShadow.match(STOP) || [])[0] : null;
  m.anneau = {outline_style: s.outlineStyle, outline_largeur: parseFloat(s.outlineWidth) || 0, outline_couleur: rgba(s.outlineColor),
              ombre: ombre && !/\binset\b/.test(s.boxShadow) ? rgba(ombre) : null, decalage: parseFloat(s.outlineOffset) || 0};
  return m;
}
let compteur = 0;
window.__a = {
  tout() {
    const interactifs = [], statiques = [];
    for (const el of document.body.querySelectorAll('*')) {
      if (!visible(el)) continue;
      if (el.matches(INTERACTIF)) {
        if (!el.dataset || !el.hasAttribute('data-audit-id')) el.setAttribute('data-audit-id', String(++compteur));
        interactifs.push(el.getAttribute('data-audit-id'));
      } else if (porteTexte(el) && !el.closest(INTERACTIF)) {
        statiques.push(mesurer(el, 'repos', false));
      }
    }
    return {statiques: statiques, interactifs: interactifs};
  },
  sous_arbre(id, etat) {
    const el = document.querySelector('[data-audit-id="' + id + '"]');
    if (!el) return [];
    const sortie = [mesurer(el, etat, true)];
    for (const d of el.querySelectorAll('*')) if (visible(d) && porteTexte(d)) sortie.push(mesurer(d, etat, false));
    return sortie;
  },
  neutraliser() {
    const st = document.createElement('style');
    st.textContent = '*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important}';
    document.head.appendChild(st);
    if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  },
};
})()
""".replace("%INTERACTIF%", repr(INTERACTIF))


def _ouvrir():
    """Importe Playwright (seul endroit) et rend `sync_playwright`."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RenduIndisponible(MSG_PLAYWRIGHT) from e
    return sync_playwright


def _lancer(p):
    for options in ({"channel": "msedge"}, {"channel": "chrome"}, {}):
        try:
            return p.chromium.launch(headless=True, **options)
        except Exception:  # noqa: BLE001, S112 - navigateur absent : on essaie le suivant
            continue
    raise RenduIndisponible(MSG_NAVIGATEUR)


def _garder_local(route) -> None:
    """Pas de navigation hors de la machine, redirections comprises (le navigateur les suit sans repasser ici)."""
    req = route.request
    if not req.is_navigation_request():
        route.continue_()
        return
    if not url_locale(req.url):
        route.abort("blockedbyclient")
        return
    if not req.url.lower().startswith("http"):
        route.continue_()
        return
    try:
        reponse = route.fetch(max_redirects=0, timeout=10_000)
    except Exception:  # noqa: BLE001 - serveur fermé ou muet : la navigation échoue, `goto` le signale
        route.abort("failed")
        return
    suite = reponse.headers.get("location")
    if 300 <= reponse.status < 400 and suite and not url_locale(urljoin(req.url, suite)):
        route.abort("blockedbyclient")
        return
    route.fulfill(response=reponse)


def _mesurer_theme(navigateur, url: str, theme: str) -> list[dict]:
    contexte = navigateur.new_context(color_scheme="dark" if theme == "sombre" else "light", viewport={"width": 1200, "height": 900},
                                      reduced_motion="reduce")
    try:
        page = contexte.new_page()
        page.route("**/*", _garder_local)
        try:
            page.goto(url, wait_until="load")
        except Exception as e:  # noqa: BLE001 - serveur fermé, page introuvable, redirection refusée : code 2
            raise ValueError(f"page inaccessible : {url} ({str(e).splitlines()[0]})") from e
        if not url_locale(page.url):
            raise ValueError(f"redirection vers une URL distante refusée : {page.url}")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate(f"document.documentElement.dataset.theme = {theme!r}")
        page.evaluate(JS)
        page.evaluate("window.__a.neutraliser()")
        page.mouse.move(-5, -5)  # hors de la page : un élément en coin ne reste pas survolé
        page.keyboard.press("Tab")  # passe en modalité clavier : :focus-visible s'applique au focus programmatique
        page.evaluate("document.activeElement && document.activeElement.blur()")
        base = page.evaluate("window.__a.tout()")
        mesures = list(base["statiques"])
        for ia in base["interactifs"]:
            loc = page.locator(f'[data-audit-id="{ia}"]')
            repos = page.evaluate("([i, e]) => window.__a.sous_arbre(i, e)", [ia, "repos"])
            mesures += repos
            if not repos or repos[0]["desactive"]:
                continue
            try:
                loc.scroll_into_view_if_needed(timeout=2000)
                loc.hover(timeout=2000, force=True)
                mesures += page.evaluate("([i, e]) => window.__a.sous_arbre(i, e)", [ia, "survol"])
            except Exception:  # noqa: BLE001 - élément masqué ou recouvert : pas de mesure au survol
                pass
            page.mouse.move(-5, -5)  # hors de la page : un élément en coin ne reste pas survolé
            try:
                loc.focus(timeout=2000)
                for m in page.evaluate("([i, e]) => window.__a.sous_arbre(i, e)", [ia, "focus"]):
                    if m["interactif"]:
                        m["bordure_changee"] = m["bordure"] != repos[0]["bordure"]
                        m["ombre_changee"] = m["anneau"]["ombre"] != repos[0]["anneau"]["ombre"]
                    mesures.append(m)
            except Exception:  # noqa: BLE001
                pass
            page.evaluate("document.activeElement && document.activeElement.blur()")
        return mesures
    finally:
        contexte.close()


def auditer_rendu(cible: str, themes: tuple[str, ...] = THEMES) -> dict:
    """Ouvre `cible` dans un navigateur sans fenêtre et rend {"cible", "themes": {thème: {"mesures", "constats"}}}.

    Lève `ValueError` (cible refusée) ou `RenduIndisponible` (Playwright ou navigateur absent).
    """
    url = resoudre_cible(cible)
    sync_playwright = _ouvrir()
    jetons = charger()
    res: dict = {"cible": cible, "themes": {}}
    with sync_playwright() as p:
        navigateur = _lancer(p)
        try:
            for t in themes:
                res["themes"][t] = analyser(_mesurer_theme(navigateur, url, t), t, jetons)
        finally:
            navigateur.close()
    return res


# --- Rapport -------------------------------------------------------------------

ECHECS = ("contraste", "focus", "intention")


def nb_echecs(res: dict) -> int:
    return sum(1 for t in res["themes"].values() for c in t["constats"] if c["classe"] == "échec" and c["type"] in ECHECS)


def _ligne(c: dict) -> str:
    texte = f" « {c['texte']} »" if c["texte"] else ""
    return f"{c['classe']:<10} {c['type']:<10} {c['selecteur']}{texte} {c['message']}"


def texte_rendu(res: dict, markdown: bool = False) -> str:
    nom = Path(res["cible"]).name if "://" not in res["cible"] else res["cible"]
    sortie = []
    for theme, d in res["themes"].items():
        cs = d["constats"]
        echecs, info, revoir = (sum(1 for c in cs if c["classe"] == k) for k in ("échec", "info", "revoir"))
        entete = f"Rendu : {nom}, thème {theme}"
        bilan = f"Rendu : {d['mesures']} éléments mesurés, {echecs} échecs, {info} info" + (f", {revoir} à revoir." if revoir else ".")
        if markdown:
            sortie += [f"**{entete}**", "", "| Classe | Type | Élément | Détail |", "|---|---|---|---|"]
            sortie += [f"| {c['classe']} | {c['type']} | `{c['selecteur']}`" + (f" « {c['texte']} »" if c["texte"] else "")
                       + f" | {c['message'].replace('|', '/')} |" for c in cs]
            sortie += ["", f"**{bilan}**", ""]
        else:
            sortie += [entete, *[_ligne(c) for c in cs], bilan, ""]
    return "\n".join(sortie).rstrip()
