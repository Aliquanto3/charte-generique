# -*- coding: utf-8 -*-
import glob
import os

NOM_MOTEUR = "pptx-template-engine"
BASES_HOTE = ("/mnt/skills/user", "/mnt/skills/plugins")


def resoudre_skill(nom, ancre):
 for base in [os.environ.get("SKILLS_ROOT"), ancre, os.path.dirname(ancre), *BASES_HOTE] + sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(ancre)), "*"))):
  if base and os.path.isdir(os.path.join(base, nom)):
   return os.path.join(base, nom)
 raise FileNotFoundError(f"skill `{nom}` introuvable (SKILLS_ROOT, {os.path.dirname(ancre)}, " + ", ".join(BASES_HOTE) + ")")


def scripts_moteur(ancre):
 ici = os.path.dirname(os.path.abspath(__file__))
 if os.path.exists(os.path.join(ici, "build_deck.py")):
  os.environ.setdefault("CONTRAT_CHARTE", os.path.join(os.path.dirname(ici), "contrat.json"))
  return ici
 for c in (os.environ.get("PPTX_ENGINE"), os.path.join(os.path.dirname(ancre), NOM_MOTEUR),
   *(os.path.join(b, NOM_MOTEUR) for b in BASES_HOTE)):
  if c and os.path.exists(os.path.join(c, "scripts", "charte.py")):
   return os.path.join(c, "scripts")
 raise FileNotFoundError(f"moteur `{NOM_MOTEUR}` introuvable : l'installer ou definir PPTX_ENGINE")
