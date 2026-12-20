#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def _rels(archive, part):
 dossier, nom = posixpath.split(part)
 chemin = posixpath.join(dossier, "_rels", nom + ".rels")
 if chemin not in archive.namelist():
  return {}
 racine = ET.fromstring(archive.read(chemin))
 out = {}
 for rel in racine.iter(REL + "Relationship"):
  cible = rel.get("Target", "")
  if rel.get("TargetMode") == "External":
   continue
  out[rel.get("Id")] = (rel.get("Type", "").rsplit("/", 1)[-1],
       posixpath.normpath(posixpath.join(dossier, cible)))
 return out


def positions(archive):
 if isinstance(archive, str):
  archive = zipfile.ZipFile(archive)
 if "ppt/presentation.xml" not in archive.namelist():
  return {}
 pres = ET.fromstring(archive.read("ppt/presentation.xml"))
 rels = _rels(archive, "ppt/presentation.xml")
 out = {}
 rang = 0
 for sld in pres.iter(P + "sldId"):
  rid = sld.get(R + "id")
  if rid not in rels:
   continue
  rang += 1
  part = rels[rid][1]
  layout = ""
  for genre, cible in _rels(archive, part).values():
   if genre == "slideLayout" and cible in archive.namelist():
    cs = ET.fromstring(archive.read(cible)).find(P + "cSld")
    layout = (cs.get("name") if cs is not None else "") or ""
  out[posixpath.basename(part)] = (rang, layout)
 return out


def annoter(texte, archive):
 table = positions(archive)

 def _r(m):
  nom = m.group(0)
  if nom in table:
   return f"slide {table[nom][0]} ({nom})"
  return nom
 return re.sub(r"slide\d+\.xml", _r, texte)


if __name__ == "__main__":
 import sys
 for nom, (pos, layout) in sorted(positions(sys.argv[1]).items(), key=lambda kv: kv[1][0]):
  print(f"{pos:3d}  {nom:14s}  {layout}")
