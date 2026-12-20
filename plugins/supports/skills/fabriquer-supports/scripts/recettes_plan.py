#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re

LIBRE = (1280, 600)


def _catalogue():
 from composition import recettes as C
 from recettes import propale as P
 return {
  "planning": (P.planning, P.CANEVAS), "planning_cascade": (P.planning_cascade, P.CANEVAS),
  "dispositif": (P.dispositif, P.CANEVAS),
  "barres": (C.barres, LIBRE), "proportions": (C.proportions, LIBRE), "chiffres": (C.chiffres, LIBRE),
  "chaine_etapes": (C.chaine_etapes, LIBRE), "etapes_cartes": (C.etapes_cartes, LIBRE),
  "chevrons": (C.chevrons, LIBRE), "losanges": (C.losanges, LIBRE),
  "grille_cartes": (C.grille_cartes, LIBRE), "duo_cartes": (C.duo_cartes, LIBRE),
  "opposition": (C.opposition, LIBRE), "liste_numerotee": (C.liste_numerotee, LIBRE),
  "grille_blocs": (C.grille_blocs, LIBRE), "matrice_cases": (C.matrice_cases, LIBRE),
  "matrice_en_tetes_degrade": (C.matrice_en_tetes_degrade, LIBRE), "citation": (C.citation, LIBRE),
 }


def _slides(plan):
 for chapitre in plan.get("chapitres", []):
  for groupe in [chapitre] + list(chapitre.get("sous_chapitres", [])):
   for slide in groupe.get("slides", []):
    yield slide


def resoudre(plan, dossier):
 demandes = [s for s in _slides(plan) if isinstance(s, dict) and s.get("recette")]
 if not demandes:
  return plan
 from composition.commun import ecrire, svg
 catalogue = _catalogue()
 os.makedirs(dossier, exist_ok=True)
 depart = os.getcwd()
 os.chdir(dossier)
 try:
  for rang, slide in enumerate(demandes, 1):
   demande = slide.pop("recette")
   demande = {"nom": demande} if isinstance(demande, str) else dict(demande)
   nom, ou = demande.get("nom"), f"slide « {str(slide.get('titre', ''))[:50]} »"
   if nom not in catalogue:
    raise ValueError(f"{ou} : recette `{nom}` inconnue ({', '.join(catalogue)})")
   fonction, canevas = catalogue[nom]
   arguments = dict(demande.get("arguments") or {})
   import inspect
   if demande.get("hauteur") and "hauteur" in inspect.signature(fonction).parameters and "hauteur" not in arguments:
    from recettes import propale as P
    if canevas == P.CANEVAS:
     arguments["hauteur"] = P.ZONE["hauteur"] + demande["hauteur"] - P.CANEVAS[1]
   try:
    corps = fonction(**arguments)
   except (TypeError, KeyError) as err:
    raise ValueError(f"{ou} : recette `{nom}` : {err}") from err
   fichier = f"recette-{rang:02d}-{re.sub(r'[^a-z_]', '', str(nom))}"
   ecrire(fichier, svg(canevas[0], demande.get("hauteur") or canevas[1], corps))
   slide["schema"] = os.path.join(dossier, fichier + ".svg")
   slide.setdefault("ancrage", "centre")
 finally:
  os.chdir(depart)
 return plan
