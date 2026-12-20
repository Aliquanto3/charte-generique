#!/usr/bin/env python3
"""Point d'entree du skill de charte : lance un script du moteur avec ce contrat.

Usage :
  python scripts/generer.py build_deck plan.json -o sortie.pptx
  python scripts/generer.py verifier --rendu --planche sortie.pptx
  python scripts/generer.py test_recettes
  python scripts/generer.py exemples/recettes_demo
  python scripts/generer.py --moteur          # chemin du moteur (references communes)

Le moteur est cherche, dans l'ordre : ./moteur (version autonome livree au
client), $PPTX_ENGINE, le skill voisin `pptx-template-engine`, puis
/mnt/skills/user et /mnt/skills/plugins.
"""
import os
import runpy
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
NOM_MOTEUR = "pptx-template-engine"


def trouver_moteur():
 if os.path.exists(os.path.join(ICI, "charte.py")):
  return ICI
 candidats = [os.path.join(RACINE, "moteur"), os.environ.get("PPTX_ENGINE"),
    os.path.join(os.path.dirname(RACINE), NOM_MOTEUR),
    os.path.join("/mnt/skills/user", NOM_MOTEUR), os.path.join("/mnt/skills/plugins", NOM_MOTEUR)]
 for c in candidats:
  if c and os.path.exists(os.path.join(c, "scripts", "charte.py")):
   return os.path.join(c, "scripts")
 sys.exit(f"moteur `{NOM_MOTEUR}` introuvable : installer le skill ou definir PPTX_ENGINE")


def assurer_dependances():
 import importlib
 absents = []
 for module in ("cairosvg", "pdfplumber"):
  try:
   importlib.import_module(module)
  except Exception:  # cairosvg lève OSError quand la bibliothèque native Cairo manque
   absents.append(module)
 if absents:
  print(f"AVIS - paquets absents ({', '.join(absents)}) : mode degrade - pas d'apercu PNG des schemas. "
   "La generation et la porte de livraison fonctionnent.")


def main():
 if len(sys.argv) < 2:
  sys.exit(__doc__)
 if sys.argv[1] == "--moteur":
  print(os.path.dirname(trouver_moteur()))
  return
 assurer_dependances()
 scripts = trouver_moteur()
 os.environ.setdefault("CONTRAT_CHARTE", os.path.join(RACINE, "contrat.json"))
 os.environ["PYTHONPATH"] = scripts + os.pathsep + os.environ.get("PYTHONPATH", "")
 cible = os.path.join(scripts, sys.argv[1].removesuffix(".py") + ".py")
 if not os.path.exists(cible):
  sys.exit(f"script inconnu du moteur : {sys.argv[1]}")
 sys.path.insert(0, scripts)
 sys.argv = [cible] + sys.argv[2:]
 runpy.run_path(cible, run_name="__main__")


if __name__ == "__main__":
 main()
