#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import os
import sys

from composition import recettes as C
from composition.commun import ecrire, svg
from recettes import acteurs as A
from recettes import propale as P

LIBRE = (1280, 600)
RECETTES = {
 "planning": (P.planning, P.CANEVAS),
 "planning_cascade": (P.planning_cascade, P.CANEVAS),
 "dispositif": (P.dispositif, P.CANEVAS),
 "acteurs_flux": (A.acteurs_flux, (1280, A.HAUTEUR)),
 "barres": (C.barres, LIBRE),
 "proportions": (C.proportions, LIBRE),
 "chiffres": (C.chiffres, LIBRE),
 "chaine_etapes": (C.chaine_etapes, LIBRE),
 "etapes_cartes": (C.etapes_cartes, LIBRE),
 "chevrons": (C.chevrons, LIBRE),
 "losanges": (C.losanges, LIBRE),
 "grille_cartes": (C.grille_cartes, LIBRE),
 "duo_cartes": (C.duo_cartes, LIBRE),
 "opposition": (C.opposition, LIBRE),
 "liste_numerotee": (C.liste_numerotee, LIBRE),
 "grille_blocs": (C.grille_blocs, LIBRE),
 "matrice_cases": (C.matrice_cases, LIBRE),
 "matrice_en_tetes_degrade": (C.matrice_en_tetes_degrade, LIBRE),
 "citation": (C.citation, LIBRE),
}

with open(sys.argv[1], encoding="utf-8") as flux:
 demandes = json.load(flux)
sortie = sys.argv[2]
os.makedirs(sortie, exist_ok=True)
os.chdir(sortie)
erreurs = []
for d in demandes:
 if d["nom"] not in RECETTES:
  erreurs.append(f"slide « {d.get('titre', '')[:50]} » : recette `{d['nom']}` inconnue ({', '.join(RECETTES)})")
  continue
 fonction, canevas = RECETTES[d["nom"]]
 try:
  corps = fonction(**d.get("arguments", {}))
 except (TypeError, ValueError, KeyError) as err:
  erreurs.append(f"slide « {d.get('titre', '')[:50]} » : recette `{d['nom']}` : {err}")
  continue
 ecrire(d["fichier"], svg(canevas[0], d.get("hauteur") or canevas[1], corps))
if erreurs:
 sys.exit("RECETTE REFUSÉE\n  - " + "\n  - ".join(erreurs))
