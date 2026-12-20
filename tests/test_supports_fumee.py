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


def test_completer_defauts_tires_des_jetons():
    p = _teintes().completer({"marque": "1D5BC2"})
    assert (p["gris_sec"], p["panneau"], p["oppose"]) == ("4F5A68", "F6F8FB", "9A4A00")
    assert p["accent"] == "1D5BC2"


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

    env = dict(ENV, CONTRAT_CHARTE=str(tmp_path / "charte" / "contrat.json"))
    modules = ["charte", "teintes", "gabarits", "natifs", "patterns", "patterns_denses", "build_deck", "composer",
               "dom2pptx", "atelier", "composition.commun", "composition.recettes", "composition.svg2pptx",
               "recettes.acteurs", "recettes_plan", "verifier"]
    code = ("import sys, teintes, gabarits\n"
            f"for m in {modules!r}: __import__(m)\n"
            "print(gabarits.VIOLET, teintes.teinte('marque+30'))\n")
    r = lancer("-c", code, cwd=SCRIPTS, env=env)
    assert r.returncode == 0, r.stderr[-1500:]
    assert r.stdout.split() == ["#1D5BC2", "#618CD4"]
    assert not re.search(r"@\{", r.stdout)
