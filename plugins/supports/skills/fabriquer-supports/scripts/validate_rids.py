#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import posixpath
import sys
import zipfile
import xml.etree.ElementTree as ET

NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
DGM = "{http://schemas.openxmlformats.org/drawingml/2006/diagram}"

ATTENDUS = {
 C + "externalData": [("id", "/package")],
 C + "userShapes":   [("id", "/chartUserShapes")],
 C + "chart":        [("id", "/chart")],
 A + "blip":         [("embed", "/image")],
 P + "tags":         [("id", "/tags")],
 DGM + "relIds":     [("dm", "/diagramData"), ("lo", "/diagramLayout"),
      ("qs", "/diagramQuickStyle"), ("cs", "/diagramColors")],
}


def rels_de(archive, noms, part):
 dossier, base = posixpath.dirname(part), posixpath.basename(part)
 chemin = posixpath.join(dossier, "_rels", base + ".rels")
 if chemin not in noms:
  return {}
 return {r.get("Id"): r.get("Type") for r in ET.fromstring(archive.read(chemin))}


def controler(fichier):
 archive = zipfile.ZipFile(fichier)
 noms = set(archive.namelist())
 anomalies = []
 verifiees = 0

 for nom in sorted(noms):
  if "/_rels/" in nom or not nom.endswith(".xml") or not nom.startswith("ppt/"):
   continue
  try:
   racine = ET.fromstring(archive.read(nom))
  except ET.ParseError:
   continue
  rels = rels_de(archive, noms, nom)
  for element in racine.iter():
   for attribut, attendu in ATTENDUS.get(element.tag, ()):
    rid = element.get(NS_R + attribut)
    if rid is None:
     continue
    verifiees += 1
    reltype = rels.get(rid)
    balise = element.tag.split("}")[-1]
    if reltype is None:
     anomalies.append(f"{nom} : <{balise}> cite {rid}, absent des rels")
    elif not reltype.endswith(attendu):
     anomalies.append(
      f"{nom} : <{balise}> attend {attendu.lstrip('/')} pour {rid}, "
      f"trouve {reltype.rsplit('/', 1)[-1]}")

 print(f"== Semantique des rId : {posixpath.basename(fichier)} ==")
 if not anomalies:
  print(f"PASS — {verifiees} references verifiees, toutes du type attendu.")
  return 0
 for ligne in anomalies:
  print(f"FAIL — {ligne}")
 print("Recopier la part en imposant les rId de la source.")
 return 1


if __name__ == "__main__":
 sys.exit(controler(sys.argv[1]))
