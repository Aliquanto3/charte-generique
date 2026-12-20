"""Fumée du plugin `supports` : les commandes se lancent, les teintes viennent des rôles, le moteur s'importe.

Les tests qui demandent le groupe `supports` (python-pptx, lxml, Pillow) sont sautés sans lui : la CI n'installe
que le groupe `dev`. Un essai complet (témoin de 15 slides) relève de la story 8.2.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SKILL = RACINE / "plugins" / "supports" / "skills" / "fabriquer-supports"
SCRIPTS = SKILL / "scripts"
POTX = RACINE / "skills" / "charte" / "modeles" / "charte.potx"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")


def _teintes():
    spec = importlib.util.spec_from_file_location("teintes_supports", SCRIPTS / "teintes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def lancer(*arguments, cwd=None, env=None):
    return subprocess.run([sys.executable, *map(str, arguments)], capture_output=True, text=True, encoding="utf-8",
                          cwd=cwd, env=env or ENV, timeout=300)


# --- Bibliothèque standard : tournent en CI --------------------------------------------------------------------------

def test_assembler_aide():
    r = lancer(SCRIPTS / "assembler.py", "--help")
    assert r.returncode == 0, r.stderr
    assert "--hote {claude,copilot}" in r.stdout


def test_teinte_role_pur_et_melanges():
    t = _teintes()
    palette = {"marque": "1D5BC2", "oppose": "9A4A00"}
    assert t.teinte("marque", palette=palette) == "#1D5BC2"
    assert t.teinte("marque+30", palette=palette) == "#618CD4"  # 30 % vers le blanc
    assert t.teinte("marque", False, palette) == "1D5BC2"
    assert t.teinte("oppose-19", palette=palette) == "#7D3C00"  # 19 % vers le noir
    assert t.teinte("profond", palette=palette) == "#10326B"  # rôle déduit : marque mêlée de 45 % de noir


@pytest.mark.parametrize("spec", ["", "marque+", "Marque", "marque*3", "marque+-3"])
def test_teinte_specification_illisible(spec):
    with pytest.raises(ValueError, match="spécification illisible"):
        _teintes().teinte(spec, palette={"marque": "1D5BC2"})


def test_teinte_role_inconnu():
    with pytest.raises(KeyError):
        _teintes().teinte("inexistant", palette={"marque": "1D5BC2"})


@pytest.mark.parametrize("marque, accent", [("1D5BC2", "E0B54A"), ("808080", "808080"), ("C00000", "FFC000"), ("FFFF00", "FFFF00")])
def test_completer_roles_derives_lisibles(marque, accent):
    """Les rôles absents du contrat sont tirés de la marque, et lisibles sur le fond où les gabarits les posent."""
    t = _teintes()
    p = t.completer({"marque": marque, "accent": accent})
    c = lambda a, b: t.contraste(t.rgb(a) if isinstance(a, str) else a, t.rgb(b) if isinstance(b, str) else b)
    assert c(p["gris_sec"], p["panneau"]) >= 4.5
    for role in ("oppose", "alerte", "accent_sombre"):
        assert c(p[role], "FFFFFF") >= 4.5, role
        assert c(p[role], t.melange(p[role], "blanc", 90)) >= 4.5, role
    assert t.luminance(t.rgb(p["panneau"])) > 0.85


def test_completer_garde_les_roles_du_contrat():
    p = _teintes().completer({"marque": "1D5BC2", "gris_sec": "4f5a68", "oppose": "9A4A00"})
    assert (p["gris_sec"], p["oppose"], p["accent"]) == ("4F5A68", "9A4A00", "1D5BC2")
    assert _teintes().completer({"marque": "1D5BC2"})["panneau"] != _teintes().completer({"marque": "C00000"})["panneau"]


def test_remplir_css():
    t = _teintes()
    css = ".a{color:@{marque};border-color:@{marque+30}}.b{box-shadow:0 0 4px @{profond,.12}}.c{color:#fff}"
    assert t.remplir_css(css, {"marque": "1D5BC2"}) == (
        ".a{color:#1D5BC2;border-color:#618CD4}.b{box-shadow:0 0 4px rgba(16,50,107,.12)}.c{color:#fff}")


def test_feuille_des_gabarits_entierement_resolue():
    """Chaque `@{…}` de la feuille des gabarits désigne un rôle connu, et il n'en reste aucun après remplissage."""
    css = (SKILL / "assets" / "gabarits-css.txt").read_text(encoding="utf-8")
    assert css.count("@{") > 50
    rempli = _teintes().remplir_css(css, {"marque": "1D5BC2", "accent": "E0B54A"})
    assert "@{" not in rempli
    assert "#1D5BC2" in rempli and "#E0B54A" in rempli


# --- Groupe `supports` : sautés sans lui -----------------------------------------------------------------------------

def _modele_cinq_slides(dossier):
    """Modèle à cinq slides (couverture, sommaire, chapitre, contenu, fin) tiré de charte.potx."""
    pptx = pytest.importorskip("pptx")
    source = dossier / "charte.pptx"
    with zipfile.ZipFile(POTX) as entree, zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as sortie:
        for info in entree.infolist():
            donnees = entree.read(info.filename)
            if info.filename == "[Content_Types].xml":
                donnees = donnees.replace(b"presentationml.template.main+xml", b"presentationml.presentation.main+xml")
            sortie.writestr(info, donnees)
    prs = pptx.Presentation(source)
    dispositions = {d.name: d for d in prs.slide_layouts}
    for nom, titre in (("Titre", "Titre"), ("Titre et contenu", "Sommaire"), ("Section", "Chapitre"),
                       ("Titre seul", "Contenu"), ("Fin", "Merci")):
        slide = prs.slides.add_slide(dispositions[nom])
        slide.shapes.title.text = titre
    modele = dossier / "modele.pptx"
    prs.save(modele)
    return modele


def test_analyser_aide():
    pytest.importorskip("pptx")
    r = lancer(SCRIPTS / "analyser.py", "--help")
    assert r.returncode == 0, r.stderr
    assert "--reponses" in r.stdout


def test_analyser_puis_importer_le_moteur(tmp_path):
    for module in ("pptx", "lxml", "PIL"):
        pytest.importorskip(module)
    modele = _modele_cinq_slides(tmp_path)
    r = lancer(SCRIPTS / "analyser.py", modele, "-o", tmp_path / "charte")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Couleurs : principale #1D5BC2" in r.stdout
    contrat = json.loads((tmp_path / "charte" / "contrat.json").read_text(encoding="utf-8"))
    assert contrat["palette_moteur"]["marque"] == "1D5BC2"
    # polices hors table mais incorporées au modèle : descente hhea lue (Sora, Atkinson 0,29 em), soit 0,04 em
    # au-delà de Carlito, plus 0,02 de marge ; aucune estimation prudente
    assert contrat["rendu"]["marge_descente"] == 0.06
    assert "descente estimée" not in r.stdout

    env = dict(ENV, CONTRAT_CHARTE=str(tmp_path / "charte" / "contrat.json"))
    modules = ["charte", "teintes", "gabarits", "natifs", "patterns", "patterns_denses", "build_deck", "composer",
               "dom2pptx", "atelier", "composition.commun", "composition.recettes", "composition.svg2pptx",
               "recettes.acteurs", "recettes_plan", "verifier"]
    code = ("import sys, teintes, gabarits\n"
            f"for m in {modules!r}: __import__(m)\n"
            "import recettes_plan, atelier\n"
            "assert 'planning' not in recettes_plan._catalogue() and 'barres' in recettes_plan._catalogue()\n"
            "refus = atelier.controler_plan({'titre': 'x', 'genre': 'propale', 'chapitres': []})\n"
            "assert refus and 'hors périmètre' in refus[0], refus\n"
            "print(gabarits.MARQUE, teintes.teinte('marque+30'))\n")
    r = lancer("-c", code, cwd=SCRIPTS, env=env)
    assert r.returncode == 0, r.stderr[-1500:]
    assert r.stdout.split() == ["#1D5BC2", "#618CD4"]
    assert not re.search(r"@\{", r.stdout)


def _module(nom, fichier):
    spec = importlib.util.spec_from_file_location(nom, fichier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_descente_lue_dans_la_police_incorporee():
    pytest.importorskip("pptx")
    analyser = _module("analyser_supports", SCRIPTS / "analyser.py")
    incorporer = _module("incorporer_office", RACINE / "specimens" / "office" / "incorporer.py")
    polices = RACINE / "skills" / "charte" / "polices"
    ttf = (polices / "atkinson-hyperlegible-latin-700-normal.ttf").read_bytes()
    enveloppe = incorporer.eot(ttf)  # format écrit par l'incorporation PPTX du dépôt
    assert analyser._police_brute(enveloppe) == ttf
    assert analyser._police_brute(b"\x00" * 40) is None
    assert analyser.descente_hhea(ttf) == pytest.approx(0.29)
    jetbrains = (polices / "jetbrains-mono-latin-400-normal.ttf").read_bytes()
    incorporees = {"atkinson hyperlegible": [enveloppe], "jetbrains mono": [jetbrains]}
    assert analyser.descente("Atkinson Hyperlegible", incorporees) == (0.04, "police incorporée")
    assert analyser.descente("JetBrains Mono", incorporees) == (0.05, "police incorporée")
    assert analyser.descente("Calibri", incorporees) == (0.0, "table")
    assert analyser.descente("Police Inconnue", incorporees) == (analyser.DESCENTE_PRUDENTE, None)
    assert analyser.descente("Police Tronquée", {"police tronquée": [ttf[:40]]}) == (analyser.DESCENTE_PRUDENTE, None)


def test_typographie_signale_la_descente_estimee():
    pytest.importorskip("pptx")
    analyser = _module("analyser_supports", SCRIPTS / "analyser.py")
    avis, questions = [], []
    _, mesures = analyser.typographie("Police Inconnue", "Calibri", None, questions, {}, avis)
    assert mesures["descente"] == analyser.DESCENTE_PRUDENTE  # une seule marge pour tous les textes : la plus profonde
    assert avis == [f"descente estimée pour la police « Police Inconnue » (ni dans la table ni incorporée au modèle) : "
                    f"marge prudente de {analyser.DESCENTE_PRUDENTE} em"]
    avis.clear()
    _, mesures = analyser.typographie("Calibri", "Calibri", None, questions, {}, avis)
    assert mesures["descente"] == 0.0 and not avis


def test_outils_de_rendu(tmp_path):
    for module in ("pptx", "lxml", "PIL"):
        pytest.importorskip(module)
    modele = _modele_cinq_slides(tmp_path)
    r = lancer(SCRIPTS / "analyser.py", modele, "-o", tmp_path / "charte")
    assert r.returncode == 0, r.stdout + r.stderr
    faux = tmp_path / "pf" / "LibreOffice" / "program" / "soffice.exe"
    faux.parent.mkdir(parents=True)
    faux.write_bytes(b"")
    code = ("import os, shutil, sys, validate_rendu as v\n"
            "shutil.which = lambda nom: None\n"
            f"os.environ['ProgramFiles'] = {str(tmp_path / 'pf')!r}\n"
            "os.environ.pop('ProgramFiles(x86)', None)\n"
            f"assert v.trouver_soffice() == {str(faux)!r}, v.trouver_soffice()\n"
            "os.environ['ProgramFiles'] = os.path.join(os.environ['ProgramFiles'], 'vide')\n"
            "assert v.trouver_soffice() in (None, '/Applications/LibreOffice.app/Contents/MacOS/soffice')\n"
            "try:\n import pypdfium2\nexcept ImportError:\n pypdfium2 = None\n"
            f"illisible = {str(tmp_path / 'illisible.pdf')!r}\n"
            "open(illisible, 'wb').write(b'pas un pdf')\n"
            "print(v.pdf_en_png(illisible, illisible[:-4]), pypdfium2 is not None)\n"
            "if pypdfium2:\n"
            "  doc = pypdfium2.PdfDocument.new(); doc.new_page(960, 540); doc.new_page(960, 540)\n"
            f"  doc.save({str(tmp_path / 'deux.pdf')!r}); doc.close()\n"
            f"  assert v.pdf_en_png({str(tmp_path / 'deux.pdf')!r}, {str(tmp_path / 'page')!r})\n"
            "  from PIL import Image\n"
            f"  tailles = [Image.open(os.path.join({str(tmp_path)!r}, f'page-{{i}}.png')).size for i in (1, 2)]\n"
            "  assert tailles == [(v.LARGEUR_PNG, 720)] * 2, tailles\n")
    env = dict(ENV, CONTRAT_CHARTE=str(tmp_path / "charte" / "contrat.json"))
    r = lancer("-c", code, cwd=SCRIPTS, env=env)
    assert r.returncode == 0, r.stderr[-1500:]
    assert r.stdout.split()[0] == "False"  # PDF illisible : rendu non exécuté, sans exception
