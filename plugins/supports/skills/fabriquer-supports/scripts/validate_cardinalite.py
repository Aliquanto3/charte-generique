#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import collections
import posixpath
import sys
import zipfile
import xml.etree.ElementTree as ET

NS_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"

UNIQUES = ("/tags", "/chart", "/chartStyle", "/chartColorStyle", "/package",
  "/diagramData", "/diagramLayout", "/diagramColors",
  "/diagramQuickStyle", "/diagramDrawing", "/notesSlide", "/oleObject")


def relations(archive, noms, part):
 dossier, base = posixpath.dirname(part), posixpath.basename(part)
 chemin = posixpath.join(dossier, "_rels", base + ".rels")
 if chemin not in noms:
  return []
 return [(r.get("Type"), r.get("Target"), r.get("TargetMode"))
   for r in ET.fromstring(archive.read(chemin))]


def controler(fichier):
 archive = zipfile.ZipFile(fichier)
 noms = set(archive.namelist())
 proprietaires = collections.defaultdict(list)

 for nom in sorted(noms):
  if "/_rels/" in nom or nom.startswith("_rels/"):
   continue
  for reltype, cible, mode in relations(archive, noms, nom):
   if mode == "External" or not any(reltype.endswith(u) for u in UNIQUES):
    continue
   resolue = posixpath.normpath(
    posixpath.join(posixpath.dirname(nom), cible))
   proprietaires[resolue].append((nom, reltype.rsplit("/", 1)[-1]))

 partages = {c: s for c, s in proprietaires.items() if len(s) > 1}
 print(f"== Cardinalite des parts : {posixpath.basename(fichier)} ==")
 if not partages:
  print(f"PASS — {len(proprietaires)} parts a proprietaire unique, aucune partagee.")
  return 0
 for cible, sources in sorted(partages.items()):
  genre = sources[0][1]
  print(f"FAIL — {genre} {cible} reference par {len(sources)} parts :")
  for nom, _ in sources:
   print(f"         {nom}")
 print("Dupliquer la part (et ses propres supports 1:1) pour chaque proprietaire.")
 return 1


if __name__ == "__main__":
 sys.exit(controler(sys.argv[1]))
