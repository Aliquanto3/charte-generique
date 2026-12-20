"""Garde-fou du plugin `supports` : aucune trace de l'ancienne marque dans `plugins/supports/`.

En CI : toute couleur écrite en dur appartient aux jetons de la charte (ou vaut blanc ou noir), aucun chemin
de skill utilisateur codé en dur, aucun modèle PowerPoint ni image embarqués.
En local : aucun terme de `~/.claude/charte/termes-interdits.json` ni aucune couleur de `~/.claude/charte/eviter.json`
(fichiers jamais versionnés ; test sauté s'ils manquent). Les termes ne sont jamais écrits dans le dépôt.
"""
import json
import re
import unicodedata
from pathlib import Path

import pytest
from jetons import charger

RACINE = Path(__file__).resolve().parent.parent
PLUGIN = RACINE / "plugins" / "supports"
LOCAL = Path.home() / ".claude" / "charte"
BINAIRES = {".ttf", ".otf", ".woff", ".woff2", ".zip", ".pyc"}
DICTIONNAIRE = "dictionnaire-fr.json"  # liste de mots : des mots de six lettres a-f y ressembleraient à des couleurs

# Couleurs normalisées qui ne sont pas des choix de charte : noms de couleurs CSS que le convertisseur SVG
# traduit, et teintes crème que le lint repère pour les refuser.
EXCEPTIONS = {
    "svg2pptx.py": {"FF0000", "008000", "0000FF", "808080"},
    "lint_slides.py": {"F5F5DC", "FAF0E6", "FAEBD7", "FFF8E1", "FFF8E7", "FDF6E3", "FFF5E6", "FAF3E0", "F5EFE6", "FBF7F0",
                       "F7F3E9", "EFE9DD"},
}

DIESE = re.compile(r"#([0-9A-Fa-f]{6})(?![0-9A-Za-z])")
CITEE = re.compile(r"""["']([0-9A-Fa-f]{6})["']""")  # "1D5BC2", val="1d5bc2" ; les nombres seuls ("100000") sont exclus
OCTETS = re.compile(r"RGBColor\(\s*0x([0-9A-Fa-f]{2}),\s*0x([0-9A-Fa-f]{2}),\s*0x([0-9A-Fa-f]{2})\s*\)")
DECIMAL = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")


def fichiers_texte():
    for chemin in sorted(PLUGIN.rglob("*")):
        if chemin.is_file() and chemin.suffix.lower() not in BINAIRES and "__pycache__" not in chemin.parts:
            # Un binaire non listé ne fait pas planter le garde-fou : il est lu quand même, octets illisibles remplacés.
            yield chemin, chemin.read_bytes().decode("utf-8", errors="replace")


def couleurs_en_dur(texte):
    """Couleurs écrites en dur, en `RRGGBB` majuscules, quelle que soit leur forme."""
    trouvees = {m.upper() for m in DIESE.findall(texte)}
    # Entre guillemets : majuscules, ou casse quelconque avec au moins un chiffre (exclut des mots comme "facade").
    trouvees |= {m.upper() for m in CITEE.findall(texte) if not m.isdigit() and (m.isupper() or any(c.isdigit() for c in m))}
    trouvees |= {"".join(g).upper() for g in OCTETS.findall(texte)}
    trouvees |= {"".join(f"{int(v):02X}" for v in g) for g in DECIMAL.findall(texte) if all(int(v) < 256 for v in g)}
    return trouvees


def couleurs_des_jetons():
    j = charger()
    return {v[1:] for theme in ("sombre", "clair") for v in j[theme].values() if isinstance(v, str) and re.fullmatch(r"#[0-9A-F]{6}", v)}


def normaliser(texte):
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn").lower()


def mots(texte):
    """Mots découpés sur tout ce qui n'est pas lettre ou chiffre (`_`, `-`, `.`), et sur la casse mixte."""
    sortie = set()
    for bloc in re.findall(r"[^\W_]+", texte):
        sortie.add(normaliser(bloc))
        sortie |= {normaliser(p) for p in re.findall(r"[A-Z]?[a-z\u00e0-\u00ff]+|[A-Z]+(?![a-z])|\d+", bloc)}
    return sortie


def suite_de_mots(texte):
    """Mots dans l'ordre, normalisés et séparés par une espace, bornés : `" a b c "`. Sert aux termes de plusieurs mots."""
    return " " + " ".join(normaliser(b) for b in re.findall(r"[^\W_]+", texte)) + " "


def fautes_de_termes(texte, termes):
    simples = {t for t in termes if " " not in t}
    composes = {t for t in termes if " " in t}
    return bool(mots(texte) & simples) or any(f" {t} " in suite_de_mots(texte) for t in composes)


def chaines(donnee):
    if isinstance(donnee, str):
        yield donnee
    elif isinstance(donnee, dict):
        for v in donnee.values():
            yield from chaines(v)
    elif isinstance(donnee, list):
        for v in donnee:
            yield from chaines(v)


# --- Outils du garde-fou ---------------------------------------------------------------------------------------------

def test_couleurs_en_dur_toutes_les_formes():
    texte = 'a = "#1d5bc2"; b = "E0B54A"; c = RGBColor(0x12, 0x18, 0x21); d = "rgba(255,255,255,.2)"; e = "100000"; f = "#fff"'
    assert couleurs_en_dur(texte) == {"1D5BC2", "E0B54A", "121821", "FFFFFF"}


def test_mots_decoupe_casse_tirets_et_accents():
    assert {"ecran", "nom", "court", "supports", "image", "logo", "x"} <= mots("Écran nom-court_supports.imageLogo X")
    assert "abc" in mots("ABCImages")


def test_termes_composes_reconnus():
    assert fautes_de_termes("Le Grand-Nord_supports", {"grand nord"})
    assert not fautes_de_termes("grandnord", {"grand nord"})
    assert fautes_de_termes("val = \"1d5bc2\"", set()) is False
    assert couleurs_en_dur('v = "1d5bc2"; w = "facade"') == {"1D5BC2"}


# --- Contrôles versionnés (CI) ---------------------------------------------------------------------------------------

def test_le_plugin_existe():
    assert (PLUGIN / ".claude-plugin" / "plugin.json").is_file()
    assert (PLUGIN / "skills" / "fabriquer-supports" / "SKILL.md").is_file()


def test_couleurs_en_dur_dans_les_jetons():
    permises = couleurs_des_jetons() | {"FFFFFF", "000000"}
    ecarts = []
    for chemin, texte in fichiers_texte():
        if chemin.name == DICTIONNAIRE:
            continue
        hors = couleurs_en_dur(texte) - permises - EXCEPTIONS.get(chemin.name, set())
        ecarts += [f"{chemin.relative_to(PLUGIN).as_posix()} : {c}" for c in sorted(hors)]
    assert not ecarts, "couleurs hors jetons :\n" + "\n".join(ecarts)


def test_pas_de_chemin_de_skill_utilisateur_en_dur():
    fautifs = [chemin.relative_to(PLUGIN).as_posix() for chemin, texte in fichiers_texte() if "/mnt/skills/user/" in texte]
    assert not fautifs


def test_pas_de_modele_ni_d_image_embarques():
    interdits = {".pptx", ".potx", ".ppt", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".emf", ".wmf", ".bin"}
    trouves = [p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file() and p.suffix.lower() in interdits]
    assert not trouves
    assert not list(PLUGIN.rglob("*_Template.pptx"))


def test_assets_sans_table_de_couleurs_de_reference():
    """Les gabarits tirent leurs couleurs des rôles du contrat : plus de palette de référence à ramener."""
    assert not (PLUGIN / "skills" / "fabriquer-supports" / "assets" / "teintes.json").exists()


# --- Contrôles locaux (listes jamais versionnées) --------------------------------------------------------------------

def _liste_locale(nom):
    chemin = LOCAL / nom
    if not chemin.is_file():
        pytest.skip(f"{chemin} absent : contrôle local seulement")
    return json.loads(chemin.read_text(encoding="utf-8-sig"))


def test_aucun_terme_interdit():
    termes = {" ".join(re.findall(r"[^\W_]+", normaliser(t))) for t in chaines(_liste_locale("termes-interdits.json")) if t.strip()}
    termes.discard("")
    assert termes
    fautes = []
    for chemin in sorted(PLUGIN.rglob("*")):
        relatif = chemin.relative_to(PLUGIN).as_posix()
        if fautes_de_termes(relatif, termes):
            fautes.append(f"nom : {relatif}")
        if chemin.is_file() and chemin.suffix.lower() not in BINAIRES:
            for numero, ligne in enumerate(chemin.read_bytes().decode("utf-8", errors="replace").splitlines(), 1):
                if fautes_de_termes(ligne, termes):
                    fautes.append(f"{relatif}:{numero}")
    # Seuls les emplacements sont cités, jamais le terme.
    assert not fautes, "termes interdits :\n" + "\n".join(fautes)


def test_aucune_couleur_a_eviter():
    couleurs = {s.lstrip("#").upper() for s in chaines(_liste_locale("eviter.json")) if re.fullmatch(r"#?[0-9A-Fa-f]{6}", s.strip())}
    assert couleurs
    fautes = []
    for chemin, texte in fichiers_texte():
        relatif = chemin.relative_to(PLUGIN).as_posix()
        compact = re.sub(r"\s", "", texte.upper())
        presentes = {c for c in couleurs if c in texte.upper() or c in couleurs_en_dur(texte)
                     or f"0X{c[:2]},0X{c[2:4]},0X{c[4:]}" in compact}
        if presentes:
            fautes.append(f"{relatif} : {len(presentes)} couleur(s)")
    assert not fautes, "couleurs à éviter :\n" + "\n".join(fautes)
