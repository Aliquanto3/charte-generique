#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _moteur

if len(sys.argv) < 2:
 sys.exit("usage : python scripts/ou_est.py <nom du skill>")
nom = sys.argv[1]
racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
 print(_moteur.resoudre_skill(nom, racine))
except FileNotFoundError:
 sys.exit(f"INTROUVABLE : le skill `{nom}` n'est pas monté. Active-le dans la "
   "conversation, puis relance cette commande. S'il n'est pas installé, continue sans lui.")
