import base64
import html
import importlib


def _cairosvg_present():
 try:
  importlib.import_module("cairosvg")
  return True
 except Exception:
  return False

import re, os


def e(texte):
 return html.escape(str(texte), quote=True)

_ICI = os.path.dirname(os.path.abspath(__file__))
_SKILL = os.path.abspath(os.path.join(_ICI, "..", ".."))
# Dossier de logos : fourni par l'utilisateur (LOGOS_CHARTE), sinon assets/logos du skill. Aucune banque embarquée.
L = os.environ.get("LOGOS_CHARTE") or os.path.join(_SKILL, "assets", "logos")


def _banque_planche(nom):
 return None

import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import charte as _charte
import teintes
MARQUE      = _charte.couleur("marque")
ENCRE       = _charte.couleur("encre")
GRIS_TEXTE  = _charte.couleur("gris_texte")
ACCENT      = _charte.couleur("accent")

ZONE_CLIENT = {"fond": _charte.couleur("marque_clair"), "trait": MARQUE, "titre": MARQUE}
ZONE_US     = {"fond": teintes.teinte("oppose+90"), "trait": teintes.teinte("oppose"), "titre": teintes.teinte("oppose-22")}
ZONE_CSP    = {"fond": teintes.teinte("accent_sombre+91"), "trait": teintes.teinte("accent_sombre"), "titre": teintes.teinte("accent_sombre-29")}
ZONE_NEUTRE = {"fond": teintes.teinte("fond_doux"), "trait": teintes.teinte("encre+34"), "titre": teintes.teinte("encre")}
STYLES_ZONE = {"neutre": ZONE_NEUTRE, "gris": ZONE_NEUTRE, "violet": ZONE_CLIENT, "ambre": ZONE_US, "vert": ZONE_CSP}
STYLES_TRAIT = {"plein": "", "tirets": ' stroke-dasharray="7 5"', "points": ' stroke-dasharray="2 4"'}


def _trait(style):
 cle = {"tiret": "tirets", "pointilles": "points", "pointillés": "points", "pointille": "points", "pointillé": "points",
  "point": "points", "continu": "plein"}.get(str(style).lower(), str(style).lower())
 if cle not in STYLES_TRAIT:
  raise ValueError(f"style de trait inconnu : {style!r}. Ecrire \"plein\", \"tirets\" ou \"points\"")
 return STYLES_TRAIT[cle]
BLANC       = "#FFFFFF"

POLICE = _charte.POLICE_SVG

# Attributs posés dans des f-strings (pas de barre oblique inverse dans une expression avant Python 3.12).
_PARA = ' data-para="1"'

MARGE_HAUTE = 80

PX_PAR_POUCE = 1200 / _charte.ZONE_CONTENU[2]
PLANCHERS_PT = {"projection": 12, "lecture": 9}
PLANCHER_PX = 17
DESTINATION = "lecture"


def regler_destination(destination):
 global DESTINATION, PLANCHER_PX
 if destination not in PLANCHERS_PT:
  raise ValueError(f"destination {destination!r} inconnue : {', '.join(PLANCHERS_PT)}")
 DESTINATION = destination
 PLANCHER_PX = int(-(-plancher_px(destination) // 1))
 return PLANCHER_PX


def plancher_px(destination="projection"):
 return round(PLANCHERS_PT[destination] / 72 * PX_PAR_POUCE, 1)


def points(px):
 return round(px / PX_PAR_POUCE * 72, 1)


def px_min(taille):
 return max(float(taille), PLANCHER_PX)


CANEVAS_AVEC_MESSAGE = (1280, 500)

_POLICES_TTF = {k: v or "/usr/share/fonts/truetype/crosextra/Carlito-%s.ttf"
    % ("Bold" if k else "Regular") for k, v in _charte.POLICES_MESURE.items()}
MARGE_REPLI = _charte.MARGE_MESURE
_CACHE_POLICES = {}


def _police(gras):
 from PIL import ImageFont
 cle = bool(gras)
 if cle not in _CACHE_POLICES:
  try:
   _CACHE_POLICES[cle] = ImageFont.truetype(_POLICES_TTF[cle], 100)
  except OSError:
   _CACHE_POLICES[cle] = None
 return _CACHE_POLICES[cle]


def largeur_texte(texte, taille, gras=False):
 police = _police(gras)
 texte = str(texte)
 if police is None:
  return len(texte) * taille * (0.60 if gras else 0.54) * MARGE_REPLI
 return police.getlength(texte) / 100 * taille * MARGE_REPLI


def replier(texte, largeur, taille, gras=False):
 lignes, courante = [], ""
 for mot in str(texte).split():
  essai = (courante + " " + mot).strip()
  if courante and largeur_texte(essai, taille, gras) > largeur:
   lignes.append(courante)
   courante = mot
  else:
   courante = essai
 lignes.append(courante)
 return lignes

def logo(nom, x, y, h, l_max=None):
 from PIL import Image
 chemin = os.path.join(L, nom)
 if not os.path.exists(chemin) and not nom.lower().endswith(".png"):
  chemin = os.path.join(L, nom + ".png")
 if not os.path.exists(chemin):
  chemin = _banque_planche(nom) or chemin
 if not os.path.exists(chemin):
  raise FileNotFoundError(f"logo {nom!r} absent de {L} : "
        "demander le fichier du logo a l'utilisateur, ou definir LOGOS_CHARTE")
 im = Image.open(chemin)
 if l_max is None:
  l_max = 3 * h
 w = h * im.width / im.height
 if l_max and w > l_max:
  h = h * l_max / w
  w = l_max
 b64 = base64.b64encode(open(chemin, "rb").read()).decode()
 alt = os.path.splitext(os.path.basename(chemin))[0]
 return (f'<image x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
   f'preserveAspectRatio="xMidYMid meet" data-alt="logo {e(alt)}" '
   f'xlink:href="data:image/png;base64,{b64}"/>'), w

def picto_est_clair(nom):
 try:
  import cairosvg
 except (ImportError, OSError):  # OSError : cairosvg installé sans la bibliothèque native Cairo
  return False
 import io
 from PIL import Image
 nom = nom if str(nom).startswith("image") else f"image{nom}"
 rel = (_charte.CONTRAT.get("assets") or {}).get("pictogrammes")
 source = os.path.join(_charte.chemin(rel), f"{nom}.svg") if rel else ""
 if not os.path.exists(source):
  return False
 im = Image.open(io.BytesIO(cairosvg.svg2png(url=source, output_width=64, output_height=64))).convert("RGBA")
 opaques = [p for p in im.getdata() if p[3] > 128]
 if not opaques:
  return False
 return sum(1 for p in opaques if (p[0] + p[1] + p[2]) / 3 < 230) / len(opaques) < 0.05


def picto(nom, x, y, h, cache=None):
 rel = (_charte.CONTRAT.get("assets") or {}).get("pictogrammes")
 source_dir = _charte.chemin(rel) if rel else None
 if not source_dir or not os.path.isdir(source_dir):
  return ""
 dossier = cache or os.path.join(os.path.expanduser("~"), ".cache", _charte.NOM, "pictogrammes-png")
 os.makedirs(dossier, exist_ok=True)
 nom = nom if str(nom).startswith("image") else f"image{nom}"
 png = os.path.join(dossier, f"{nom}.png")
 source = os.path.join(source_dir, f"{nom}.svg")
 livre_en_png = os.path.join(source_dir, f"{nom}.png")
 rasterisable = _cairosvg_present()
 if os.path.exists(livre_en_png) and (not os.path.exists(source) or not rasterisable):
  png = livre_en_png
 elif not os.path.exists(png):
  try:
   import cairosvg
  except (ImportError, OSError):
   raise RuntimeError(
    f"pictogramme {nom} : cairosvg ou la bibliotheque native Cairo absents, et aucun {nom}.png livre a cote du SVG. "
    "Dans un paquet Copilot, livrer les pictogrammes deja rasterises.")
  from PIL import Image
  import io
  octets = cairosvg.svg2png(url=source, output_width=512, output_height=512)
  im = Image.open(io.BytesIO(octets)).convert("RGBA")
  boite = im.getchannel("A").getbbox()
  if boite is None:
   raise ValueError(f"pictogramme {nom} sans encre : choisir dans reference/pictogrammes.md")
  im = im.crop(boite)
  cote = max(im.size)
  carre = Image.new("RGBA", (cote, cote), (0, 0, 0, 0))
  carre.paste(im, ((cote - im.width) // 2, (cote - im.height) // 2))
  carre.resize((192, 192), Image.LANCZOS).save(png, "PNG")
 b64 = base64.b64encode(open(png, "rb").read()).decode()
 return (f'<image x="{x:.1f}" y="{y:.1f}" width="{h:.1f}" height="{h:.1f}" '
   f'preserveAspectRatio="xMidYMid meet" data-alt="pictogramme {nom}" '
   f'xlink:href="data:image/png;base64,{b64}"/>')


def zone(x, y, w, h, titre, style="neutre", logo_nom=None, logo_h=26, logo_l=None):
 if isinstance(style, str):
  if style.lower() not in STYLES_ZONE:
   raise ValueError(f"style de zone inconnu : {style!r}. Ecrire \"neutre\", \"violet\", \"ambre\" ou \"vert\"")
  style = STYLES_ZONE[style.lower()]
 s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
  f'fill="{style["fond"]}" stroke="{style["trait"]}" stroke-width="1.6"/>']
 tx = x + 18
 if logo_nom:
  img, lw = logo(logo_nom, x + 18, y + 14, logo_h, logo_l)
  s.append(img); tx = x + 18 + lw + 10
 s.append(f'<text x="{tx}" y="{y+14+logo_h*0.72}" font-family="{POLICE}" font-size="{px_min(17):g}" '
   f'font-weight="700" fill="{style["titre"]}">{e(titre)}</text>')
 manque = tx + largeur_texte(titre, px_min(17), True) + 14 - (x + w)
 if manque > 0:
  s.append(f"<!-- avertissement : zone {str(titre)[:30]!r} : titre plus large que la zone, "
    f"l'elargir de {manque:.0f} px ou raccourcir le titre -->")
 return "\n".join(s)

def boite(x, y, w, h, titre, lignes=(), accent=MARQUE, fond=BLANC, taille=None,
  ancrage="centre"):
 taille = px_min(taille or PLANCHER_PX)
 t_titre = max(taille + 2, px_min(taille))
 lignes = [str(l) for l in lignes if str(l).strip()]
 marge = 14
 titre_l = replier(titre, w - 2 * marge, t_titre, True)
 corps_l = []
 for l in lignes:
  corps_l += replier(l, w - 2 * marge, taille)
 inter = taille * 1.3
 h_titre = len(titre_l) * t_titre * 1.2
 h_corps = len(corps_l) * inter + (8 if corps_l else 0)
 besoin = h_titre + h_corps + 2 * marge
 s = [f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="7" fill="{fond}" '
  f'stroke="{accent}" stroke-width="1.4"/>']
 if besoin > h + 1:
  s.append(f"<!-- avertissement : boite {titre[:30]!r} : {besoin:.0f} px de texte pour "
    f"{h:.0f} px de boite, le texte deborde : raccourcir ou agrandir la boite -->")
 y0 = y + (marge if ancrage == "haut" else max(marge, (h - besoin) / 2 + marge))
 spans = "".join(f'<tspan x="{x + w / 2:.0f}" dy="{0 if i == 0 else t_titre * 1.2:.0f}">{e(l)}</tspan>'
     for i, l in enumerate(titre_l))
 s.append(f'<text x="{x + w / 2:.0f}" y="{y0 + t_titre:.0f}" text-anchor="middle" font-family="{POLICE}" '
   f'font-size="{t_titre:g}" font-weight="700" fill="{ENCRE}" data-largeur="{w - 2 * marge:.0f}" '
   f'data-interligne="{t_titre * 1.2:.0f}" data-flux="1">{spans}</text>')
 if corps_l:
  yc = y0 + h_titre + 8 + taille
  spans, premier = [], True
  for l in lignes:
   for i, part in enumerate(replier(l, w - 2 * marge, taille)):
    dy = 0 if premier else inter
    spans.append(f'<tspan x="{x + w / 2:.0f}" dy="{dy:.0f}"{_PARA if i == 0 else ""}>{e(part)}</tspan>')
    premier = False
  s.append(f'<text x="{x + w / 2:.0f}" y="{yc:.0f}" text-anchor="middle" font-family="{POLICE}" '
    f'font-size="{taille:g}" fill="{GRIS_TEXTE}" data-largeur="{w - 2 * marge:.0f}" '
    f'data-interligne="{inter:.0f}">{"".join(spans)}</text>')
 return "\n".join(s)

ECART_LIBELLE_FLECHE = 12


def fleche(x1, y1, x2, y2, style="plein", couleur=MARQUE, label=None, dx=0, dy=-8):
 tirets = _trait(style)
 s = [f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{couleur}" '
  f'stroke-width="2"{tirets} marker-end="url(#fl-{couleur.lstrip("#")})"/>']
 if label:
  taille = px_min(12.5)
  if abs(x2 - x1) <= 0.25 * abs(y2 - y1):
   a_gauche = dx < 0
   tx = (x1 + x2) / 2 + (-ECART_LIBELLE_FLECHE if a_gauche else ECART_LIBELLE_FLECHE)
   ty = (y1 + y2) / 2 + taille * 0.35 + (dy if dy != -8 else 0)
   ancre = "end" if a_gauche else "start"
  else:
   tx, ty, ancre = (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, "middle"
  s.append(f'<text x="{tx:g}" y="{ty:g}" text-anchor="{ancre}" '
    f'font-family="{POLICE}" font-size="{taille:g}" font-weight="700" fill="{couleur}">{e(label)}</text>')
 return "\n".join(s)

def polyligne(points, style="plein", couleur=MARQUE, label=None, dx=0, dy=-8,
   pointe=True, ancre_libelle=None):
 tirets = _trait(style)
 trace = " ".join(f"{'M' if i == 0 else 'L'} {x} {y}"
     for i, (x, y) in enumerate(points))
 marqueur = f' marker-end="url(#fl-{couleur.lstrip("#")})"' if pointe else ""
 s = [f'<path d="{trace}" fill="none" stroke="{couleur}" stroke-width="2"'
  f'{tirets}{marqueur}/>']
 if label:
  taille = px_min(12.5)
  if ancre_libelle:
   tx, ty, ancre = ancre_libelle[0], ancre_libelle[1], "middle"
  else:
   (xa, ya), (xb, yb) = max(zip(points, points[1:]), key=lambda s_: abs(s_[1][0] - s_[0][0]) + abs(s_[1][1] - s_[0][1]))
   if abs(xb - xa) >= abs(yb - ya):
    tx, ty, ancre = (xa + xb) / 2 + dx, (ya + yb) / 2 + dy, "middle"
   else:
    a_gauche = dx < 0
    tx = (xa + xb) / 2 + (-ECART_LIBELLE_FLECHE if a_gauche else ECART_LIBELLE_FLECHE)
    ty = (ya + yb) / 2 + taille * 0.35 + (dy if dy != -8 else 0)
    ancre = "end" if a_gauche else "start"
  s.append(f'<text x="{tx:g}" y="{ty:g}" text-anchor="{ancre}" font-family="{POLICE}" font-size="{taille:g}" '
    f'font-weight="700" fill="{couleur}">{e(label)}</text>')
 return "\n".join(s)


def courbe(p0, c1, c2, p1, style="plein", couleur=MARQUE, pointe=True):
 import math
 tirets = _trait(style)
 s = [f'<path d="M {p0[0]:.1f} {p0[1]:.1f} C {c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} '
  f'{p1[0]:.1f} {p1[1]:.1f}" fill="none" stroke="{couleur}" stroke-width="2"{tirets}/>']
 if pointe:
  ang = math.atan2(p1[1] - c2[1], p1[0] - c2[0])
  L, l = 11, 5.5
  bx, by = p1[0] - L * math.cos(ang), p1[1] - L * math.sin(ang)
  nx, ny = -math.sin(ang) * l, math.cos(ang) * l
  s.append(f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {bx + nx:.1f},{by + ny:.1f} '
    f'{bx - nx:.1f},{by - ny:.1f}" fill="{couleur}"/>')
 return "\n".join(s)


def marqueurs(*couleurs):
 return "\n".join(
  f'<marker id="fl-{c.lstrip("#")}" viewBox="0 0 10 10" refX="9" refY="5" '
  f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
  f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{c}"/></marker>' for c in couleurs)

def legende(x, y, entrees, taille=None):
 taille = px_min(taille or 12.5)
 s, cx = [], x
 for style, couleur, libelle in entrees:
  if style == "pastille":
   s.append(f'<rect x="{cx}" y="{y-9}" width="13" height="13" rx="3" fill="{couleur["fond"]}" '
     f'stroke="{couleur["trait"]}" stroke-width="1.4"/>')
   cx += 19
  else:
   tirets = _trait(style)
   s.append(f'<path d="M {cx} {y-3} L {cx+26} {y-3}" stroke="{couleur}" '
     f'stroke-width="2"{tirets}/>')
   cx += 32
  s.append(f'<text x="{cx}" y="{y+1}" font-family="{POLICE}" font-size="{taille:g}" '
    f'fill="{GRIS_TEXTE}">{e(libelle)}</text>')
  cx += largeur_texte(libelle, taille) + 26
 return "\n".join(s)

def svg(largeur, hauteur, corps, titre=None, sous_titre=None):
 entete = ""
 if titre:
  entete += (f'<text x="34" y="42" font-family="{POLICE}" font-size="23" '
    f'font-weight="700" fill="{MARQUE}">{e(titre)}</text>')
 if sous_titre:
  entete += (f'<text x="34" y="66" font-family="{POLICE}" font-size="14.5" '
    f'fill="{GRIS_TEXTE}">{e(sous_titre)}</text>')
 couleurs = sorted(set(re.findall(r'marker-end="url\(#fl-([0-9A-Fa-f]{6})\)"', corps)))
 defs = marqueurs(*[f"#{c}" for c in couleurs]) if couleurs else ""
 return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
   f'width="{largeur}" height="{hauteur}" viewBox="0 0 {largeur} {hauteur}">'
   f'<defs>{defs}</defs>'
   f'<rect width="{largeur}" height="{hauteur}" fill="{BLANC}"/>{entete}{corps}</svg>')

def ecrire(nom, contenu, echelle=2.2):
 open(f"{nom}.svg", "w", encoding="utf-8").write(contenu)
 try:
  import cairosvg
 except (ImportError, OSError):  # OSError : cairosvg installé sans la bibliothèque native Cairo
  print(nom, "ok (SVG seul : cairosvg ou Cairo absent, pas d'apercu PNG)")
  return
 cairosvg.svg2png(url=f"{nom}.svg", write_to=f"{nom}.png", scale=echelle)
 print(nom, "ok")

def source(x, y, texte):
 return (f'<text x="{x}" y="{y}" text-anchor="end" font-family="{POLICE}" font-size="11" '
   f'fill="{teintes.teinte("encre+36")}" data-source="1">{e(texte)}</text>')
