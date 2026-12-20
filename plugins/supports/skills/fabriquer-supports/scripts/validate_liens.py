#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from positions import positions

REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
SIGNES = re.compile(r"(?:[?&](?:Expires|X-Amz-[A-Za-z-]+|Signature|sig|token|se|sv|sp)=)", re.I)
CDN = re.compile(r"(?:cdn-uploads|media\.licdn\.com/dms|blob\.core\.windows\.net|amazonaws\.com/.+\?)", re.I)


def controler(chemin):
 archive = zipfile.ZipFile(chemin)
 table = positions(archive)
 avertissements, total = [], 0
 for nom in sorted(archive.namelist()):
  if not re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", nom):
   continue
  slide = posixpath.basename(nom).replace(".rels", "")
  position = table.get(slide, (0, ""))[0]
  racine = ET.fromstring(archive.read(nom))
  for rel in racine.iter(REL + "Relationship"):
   if rel.get("TargetMode") != "External":
    continue
   url = rel.get("Target", "")
   if not url.lower().startswith(("http://", "https://", "mailto:")):
    continue
   total += 1
   ou = f"slide {position or slide}"
   if SIGNES.search(url):
    avertissements.append(f"{ou} : lien signe ou temporaire (expirera) - {url[:80]}")
   elif url.lower().startswith("http://"):
    avertissements.append(f"{ou} : lien en clair http:// - {url[:80]}")
   elif CDN.search(url):
    avertissements.append(f"{ou} : lien vers un CDN de televersement (peu durable) - {url[:80]}")
 print(f"== Hyperliens : {os.path.basename(chemin)} ==")
 for a in avertissements:
  print(f"WARN - {a}")
 print(f"PASS - {total} lien(s) externe(s), {len(avertissements)} a verifier.")
 return 0


if __name__ == "__main__":
 if len(sys.argv) < 2:
  print("usage : validate_liens.py <fichier.pptx>")
  sys.exit(2)
 sys.exit(controler(sys.argv[1]))
