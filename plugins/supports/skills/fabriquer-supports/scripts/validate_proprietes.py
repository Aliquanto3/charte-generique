#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import html
import os
import re
import sys
import zipfile

from pptx import Presentation

TITRES_GENERIQUES = {"", "powerpoint presentation", "presentation", "présentation",
     "template", "sans titre", "untitled"}


def _cle(texte):
 return re.sub(r"\W+", "", re.sub(r"_x[0-9A-Fa-f]{4}_", " ", str(texte or ""))).lower()


def _proprietes_etendues(chemin, reel, titres_reels=()):
 anomalies = []
 try:
  with zipfile.ZipFile(chemin) as archive:
   texte = archive.read("docProps/app.xml").decode("utf-8", "ignore")
 except (KeyError, zipfile.BadZipFile):
  return anomalies
 annonce = re.search(r"<Slides>(\d+)</Slides>", texte)
 if annonce and int(annonce.group(1)) != reel:
  anomalies.append(
   f"docProps/app.xml annonce {annonce.group(1)} slides pour {reel} reelles - "
   "proprietes etendues heritees du template (regenerer avec build_deck)")
 parts = re.search(r"<TitlesOfParts>(.*?)</TitlesOfParts>", texte, re.S)
 titres = [html.unescape(t) for t in re.findall(r"<vt:lpstr>([^<]*)</vt:lpstr>", parts.group(1))] if parts else []
 if titres:
  paires = re.search(r"<HeadingPairs>(.*?)</HeadingPairs>", texte, re.S)
  effectifs = [int(n) for n in re.findall(r"<vt:i4>(\d+)</vt:i4>", paires.group(1))] if paires else []
  de_slides = titres[-effectifs[-1]:] if effectifs and 0 < effectifs[-1] <= len(titres) else titres
  connus = {_cle(t) for t in titres_reels} | {_cle(t) for t in TITRES_GENERIQUES} | {"powerpointpresentation", "présentationpowerpoint", "presentationpowerpoint"}
  etrangers = [t for t in de_slides if _cle(t) not in connus]
  if etrangers:
   anomalies.append(
    f"docProps/app.xml porte {len(etrangers)} titre(s) de slides qui ne sont plus dans le fichier "
    f"(« {etrangers[0][:60]} ») - ils viennent du document d'origine : regenerer, ou passer le fichier "
    "par `importer_slides amincir`")
 return anomalies


def controler(chemin):
 presentation = Presentation(chemin)
 cp = presentation.core_properties
 titres_reels = []
 for slide in presentation.slides:
  titre = slide.shapes.title
  titres_reels.append(titre.text_frame.text if titre is not None and titre.has_text_frame else "")
 anomalies = _proprietes_etendues(chemin, len(presentation.slides._sldIdLst), titres_reels)
 if (cp.title or "").strip().lower() in TITRES_GENERIQUES:
  anomalies.append(f"titre du document {cp.title!r} : generique ou absent - renseigner `titre` dans le plan")
 if not (cp.author or "").strip():
  anomalies.append("auteur du document absent - renseigner `contacts` ou `auteur` dans le plan")
 if (cp.last_modified_by or "").strip() and (cp.last_modified_by or "").strip() != (cp.author or "").strip():
  anomalies.append(f"dernier auteur {cp.last_modified_by!r} different de l'auteur {cp.author!r} - "
      "reste du template ?")
 if (cp.comments or "").strip():
  anomalies.append(f"commentaires du document non vides : {cp.comments[:60]!r}")
 print(f"== Proprietes du document : {os.path.basename(chemin)} ==")
 if not anomalies:
  print(f"PASS - titre {cp.title!r}, auteur {cp.author!r}.")
  return 0
 for a in anomalies:
  print(f"FAIL - {a}")
 print("Regenerer avec build_deck.py (poser_proprietes) ou corriger les proprietes dans PowerPoint.")
 return 1


if __name__ == "__main__":
 if len(sys.argv) < 2:
  print("usage : validate_proprietes.py <fichier.pptx>")
  sys.exit(2)
 sys.exit(controler(sys.argv[1]))
