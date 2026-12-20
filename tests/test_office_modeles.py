"""Modèles Office livrés (`skills/charte/modeles/`) : types, thème, polices, dispositions et styles lus en zip et en XML.

Bibliothèque standard seulement : ces tests tournent en CI, sans python-pptx ni python-docx. La reconstruction
reproductible (`specimens/office/modeles.py`) est contrôlée dans `tests/test_specimen_office.py`.
"""
import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest
from jetons import charger

RACINE = Path(__file__).resolve().parent.parent
POTX, DOTX = (RACINE / "skills" / "charte" / "modeles" / n for n in ("charte.potx", "charte.dotx"))
THEME = RACINE / "skills" / "charte" / "dist" / "theme-office.xml"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TYPE_POTX = "application/vnd.openxmlformats-officedocument.presentationml.template.main+xml"
TYPE_DOTX = "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"
COULEUR = r'(?:srgbClr val|w:color(?: w:val)?|w:fill)="([0-9A-Fa-f]{6})"'
DISPOSITIONS = ["Titre", "Titre et contenu", "Deux contenus", "Section", "Titre seul", "Vide", "Fin"]
STYLES = {"Normal": "Normal", "Titre": "Title", "Titre 1": "Heading1", "Titre 2": "Heading2", "Titre 3": "Heading3",
          "Citation": "Quote", "Légende": "Caption", "Code": "Code", "Tableau de la charte": "TableauCharte"}
INCORPOREES = ["Sora SemiBold", "Atkinson Hyperlegible", "JetBrains Mono"]


def _lire(paquet, partie):
    with zipfile.ZipFile(paquet) as z:
        return z.read(partie)


def _xml(paquet, partie):
    return ET.fromstring(_lire(paquet, partie))


def _noms(paquet):
    with zipfile.ZipFile(paquet) as z:
        return z.namelist()


@pytest.mark.parametrize("paquet,principal,type_attendu", [(POTX, "/ppt/presentation.xml", TYPE_POTX), (DOTX, "/word/document.xml", TYPE_DOTX)])
def test_type_de_contenu_de_modele(paquet, principal, type_attendu):
    racine = _xml(paquet, "[Content_Types].xml")
    types = {e.get("PartName"): e.get("ContentType") for e in racine if e.get("PartName")}
    assert types[principal] == type_attendu


@pytest.mark.parametrize("paquet,partie", [(POTX, "ppt/theme/theme1.xml"), (DOTX, "word/theme/theme1.xml")])
def test_theme_egal_a_dist(paquet, partie):
    assert _lire(paquet, partie) == THEME.read_bytes(), "modèle périmé : relancer `uv run --group specimens python specimens/office/modeles.py`"


@pytest.mark.parametrize("paquet,partie,format_police", [(POTX, "ppt/fonts/", "fntdata"), (DOTX, "word/fonts/", "odttf")])
def test_polices_incorporees(paquet, partie, format_police):
    parties = [n for n in _noms(paquet) if n.startswith(partie)]
    assert len(parties) == 4 and all(n.endswith("." + format_police) for n in parties)
    table = _lire(paquet, "ppt/presentation.xml" if paquet == POTX else "word/fontTable.xml").decode("utf-8")
    for nom in INCORPOREES:
        assert f'typeface="{nom}"' in table or f'w:name="{nom}"' in table


def test_potx_sans_diapositive_et_en_16_9():
    assert not [n for n in _noms(POTX) if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    pres = _xml(POTX, "ppt/presentation.xml")
    assert len(pres.find(f"{P}sldIdLst")) == 0
    taille = pres.find(f"{P}sldSz")
    assert (int(taille.get("cx")), int(taille.get("cy"))) == (12192000, 6858000)
    assert taille.get("type") is None


def test_potx_dispositions_attendues():
    noms = [_xml(POTX, n).find(f"{P}cSld").get("name") for n in sorted(_noms(POTX)) if re.fullmatch(r"ppt/slideLayouts/slideLayout\d+\.xml", n)]
    assert sorted(noms) == sorted(DISPOSITIONS)
    master = _xml(POTX, "ppt/slideMasters/slideMaster1.xml")
    assert len(master.find(f"{P}sldLayoutIdLst")) == len(DISPOSITIONS)


def test_potx_titres_en_police_de_titre_a_28_pt_au_moins():
    master = _xml(POTX, "ppt/slideMasters/slideMaster1.xml")
    style = master.find(f"{P}txStyles/{P}titleStyle/{A}lvl1pPr/{A}defRPr")
    assert style.find(f"{A}latin").get("typeface") == "+mj-lt"
    assert int(style.get("sz")) >= 2800  # règle A12
    assert master.find(f"{P}txStyles/{P}bodyStyle/{A}lvl1pPr/{A}defRPr/{A}latin").get("typeface") == "+mn-lt"
    for n in _noms(POTX):
        if re.fullmatch(r"ppt/slideLayouts/slideLayout\d+\.xml", n):
            for rpr in _xml(POTX, n).iter(f"{A}defRPr"):
                assert rpr.find(f"{A}latin") is None or rpr.find(f"{A}latin").get("typeface").startswith("+m")


def test_potx_couverture_et_fin_sur_encre_avec_pictogramme():
    j = charger()
    for n in sorted(_noms(POTX)):
        if not re.fullmatch(r"ppt/slideLayouts/slideLayout\d+\.xml", n):
            continue
        racine = _xml(POTX, n)
        nom = racine.find(f"{P}cSld").get("name")
        fond = racine.find(f"{P}cSld/{P}bg/{P}bgPr/{A}solidFill/{A}srgbClr")
        if nom in ("Titre", "Fin"):
            assert fond is not None and "#" + fond.get("val") == j["clair"]["encre-pleine"]
            assert racine.get("showMasterSp") == "0"
            assert len(racine.findall(f"{P}cSld/{P}spTree/{P}sp/{P}spPr/{A}prstGeom[@prst='roundRect']")) == 4  # tuile + trois barres
            texte = "".join(t.text or "" for t in racine.iter(f"{A}t"))
            assert "Charte générique" in texte
        else:
            assert fond is None, nom


def test_potx_filet_or_dans_le_masque_et_couleurs_de_theme():
    master = _lire(POTX, "ppt/slideMasters/slideMaster1.xml").decode("utf-8")
    assert 'name="Filet or"' in master and '<a:schemeClr val="accent2"/>' in master
    assert "tint" not in master  # pas d'éclaircissement du texte hors jetons


def test_dotx_definit_les_styles_de_la_charte():
    styles = _xml(DOTX, "word/styles.xml")
    par_id = {s.get(f"{W}styleId"): s for s in styles.findall(f"{W}style")}
    noms = {s.find(f"{W}name").get(f"{W}val").lower() for s in par_id.values()}
    for nom, id_ in STYLES.items():
        assert id_ in par_id, nom
    assert {"title", "heading 1", "heading 2", "heading 3", "quote", "caption", "code", "tableau de la charte"} <= noms
    code = par_id["Code"].find(f"{W}rPr/{W}rFonts")
    assert code.get(f"{W}ascii") == "JetBrains Mono"
    tableau = par_id["TableauCharte"]
    assert {e.get(f"{W}type") for e in tableau.findall(f"{W}tblStylePr")} == {"firstRow", "band1Horz", "band2Horz"}
    j = charger()["clair"]
    assert tableau.find(f"{W}tblStylePr[@{W}type='firstRow']/{W}tcPr/{W}shd").get(f"{W}fill") == j["encre-pleine"].lstrip("#")
    titre = par_id["Title"].find(f"{W}rPr/{W}rFonts")
    assert titre.get(f"{W}ascii") == "Sora SemiBold"
    for s in par_id.values():  # aucun renvoi vers un style supprimé
        for lien in ("link", "next", "basedOn"):
            ref = s.find(f"{W}{lien}")
            assert ref is None or ref.get(f"{W}val") in par_id, (s.get(f"{W}styleId"), lien)


def test_dotx_a4_et_un_paragraphe_vide():
    corps = _xml(DOTX, "word/document.xml").find(f"{W}body")
    paragraphes = corps.findall(f"{W}p")
    assert len(paragraphes) == 1 and not "".join(t.text or "" for t in paragraphes[0].iter(f"{W}t"))
    page = corps.find(f"{W}sectPr/{W}pgSz")
    assert (page.get(f"{W}w"), page.get(f"{W}h")) == ("11906", "16838")  # A4


@pytest.mark.parametrize("paquet", [POTX, DOTX])
def test_couleurs_rvb_dans_les_jetons(paquet):
    j = charger()
    autorisees = {v.lstrip("#").upper() for t in ("clair", "sombre") for v in j[t].values() if isinstance(v, str) and v.startswith("#")}
    for partie in _noms(paquet):
        if partie.endswith(".xml") and "/theme/" not in partie:
            for c in re.findall(COULEUR, _lire(paquet, partie).decode("utf-8")):
                assert c.upper() in autorisees, f"{partie} : {c}"


@pytest.mark.parametrize("paquet", [POTX, DOTX])
def test_pas_de_partie_parasite(paquet):
    assert not [n for n in _noms(paquet) if "thumbnail" in n or "printerSettings" in n or "stylesWithEffects" in n]
    assert b"Steve Canny" not in _lire(paquet, "docProps/core.xml") and b"python-docx" not in _lire(paquet, "docProps/core.xml")


def test_empreinte_a_jour():
    """Une source de construction, les jetons ou le thème changés sans relancer `modeles.py` : empreinte périmée."""
    lignes = (RACINE / "skills" / "charte" / "modeles" / "empreinte.txt").read_text(encoding="utf-8").splitlines()
    sommes = dict(reversed(ligne.split("  ", 1)) for ligne in lignes)
    assert {"specimens/office/modeles.py", "specimens/office/construire.py", "skills/charte/dist/theme-office.xml",
            "skills/charte/modeles/charte.potx", "skills/charte/modeles/charte.dotx"} <= set(sommes)
    for chemin, somme in sommes.items():
        donnees = (RACINE / chemin).read_bytes()
        if not chemin.endswith((".potx", ".dotx")):
            donnees = donnees.replace(b"\r\n", b"\n")  # copie de travail en CRLF : même somme
        assert hashlib.sha256(donnees).hexdigest() == somme, \
            f"{chemin} a changé : relancer `uv run --group specimens python specimens/office/modeles.py`"
