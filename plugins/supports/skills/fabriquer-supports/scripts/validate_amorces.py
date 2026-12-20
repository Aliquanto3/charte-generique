#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import posixpath
import re
import sys
import os
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from positions import positions
import xml.etree.ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
CORPS = (P + "txBody", A + "txBody")

AMORCES = (
 "click here to edit text",
 "click here to add a title",
 "click to add text",
 "insert your own text here",
 "insert a top title here",
 "insert title",
 "insert text",
 "keep your message short",
 "no more than",
 "lorem ipsum",
 "otherwise delete",
 "your value-added illustration",
 "first name",
 "last name",
 "project title",
 "project name",
 "chapter 1",
 "sub-chapter",
 "text placeholder",
)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charte
AMORCES = AMORCES + tuple(a.lower() for a in charte.AMORCES)

COURTS = {"first name", "last name", "project title", "project name", "insert text",
  "insert title", "chapter 1", "sub-chapter", "no more than",
  "language 1", "language 2", "language 3", "level", "grade",
  "competency", "competency 1", "competency 2", "years of experience"}
A_COMPLETER = ("[a completer]", "[à compléter]", "contacts a completer", "contacts à compléter")
A_COMPLETER_LIBRE = ("a completer", "à compléter", "a complèter")
LIBELLES_DE_LAYOUT = {"identity": {"project title", "client", "practice", "team", "date",
        "geographical scope", "keywords", "start date"}}

MOTIFS = (
 re.compile(r"^\s*0{2,}\s*$"),
 re.compile(r"^\s*page\s+x\s*$", re.I),
 re.compile(r"^\s*xx+\s*€?\s*$", re.I),
)


def textes_de_slide(archive, nom):
 racine = ET.fromstring(archive.read(nom))
 valeurs = []
 for balise in CORPS:
  for corps in racine.iter(balise):
   contenu = "".join(noeud.text or "" for noeud in corps.iter(A + "t"))
   if contenu.strip():
    valeurs.append(contenu)
 return valeurs



def _titres_du_layout(archive, nom_slide):
 rels = f"ppt/slides/_rels/{posixpath.basename(nom_slide)}.rels"
 try:
  contenu = archive.read(rels).decode("utf-8", "ignore")
 except KeyError:
  return None
 cible = re.search(r'Target="([^"]*slideLayout\d+\.xml)"', contenu)
 if not cible:
  return None
 return posixpath.normpath(posixpath.join("ppt/slides", cible.group(1)))


def _a_un_titre(xml):
 return re.search(r'<p:ph[^>]*type="(ctr)?[Tt]itle"', xml) is not None


def _sans_titre(archive, noms):
 SEUIL = 80
 fautives = []
 for nom in noms:
  xml = archive.read(nom).decode("utf-8", "ignore")
  if _a_un_titre(xml):
   continue
  layout = _titres_du_layout(archive, nom)
  if not layout:
   continue
  try:
   if not _a_un_titre(archive.read(layout).decode("utf-8", "ignore")):
    continue
  except KeyError:
   continue
  texte = "".join(textes_de_slide(archive, nom))
  if len(texte.strip()) < SEUIL:
   continue
  fautives.append(f"{posixpath.basename(nom)} : slide de contenu sans titre "
      f"({len(texte.strip())} caracteres de texte) - le layout "
      "en prevoit un : renseigner la cle `titre` du plan")
 return fautives


def controler(fichier):
 anomalies_alt = []
 archive = zipfile.ZipFile(fichier)
 noms = sorted(n for n in archive.namelist()
    if re.match(r"ppt/slides/slide\d+\.xml$", n))
 anomalies = []
 avertissements = []
 zones = 0

 table = positions(archive)
 for nom in noms:
  layout = table.get(posixpath.basename(nom), (0, ""))[1].lower()
  exemptes = set()
  for cle, libelles in LIBELLES_DE_LAYOUT.items():
   if cle in layout:
    exemptes |= libelles
  for contenu in textes_de_slide(archive, nom):
   zones += 1
   bas = contenu.lower().strip()
   if any(bas == x or bas.strip(" :") == x for x in exemptes):
    continue
   trouve = next((a for a in AMORCES
      if a in bas and (a not in COURTS or len(bas) <= len(a) + 12)), None)
   if trouve is None and any(m in bas for m in A_COMPLETER):
    trouve = "a completer"
   elif trouve is None and any(m in bas for m in A_COMPLETER_LIBRE):
    avertissements.append(f"{posixpath.basename(nom)} : formule de manque visible "
         f"{contenu.strip()[:60]!r} - l'assumer via la slide « à vérifier » ou reformuler")
   if trouve is None and any(m.match(contenu) for m in MOTIFS):
    trouve = contenu.strip()
   if trouve:
    extrait = contenu.strip()[:70]
    anomalies.append(f"{posixpath.basename(nom)} : {extrait!r}")

 for nom in noms:
  xml = archive.read(nom).decode("utf-8", "ignore")
  for descr in re.findall(r'<p:cNvPr[^>]*descr="([^"]*)"', xml):
   if re.fullmatch(r"\s*(image|media|picture)?\d*\.(bin|png|jpe?g|svg|emf)\s*", descr, re.I):
    anomalies_alt.append(f"{posixpath.basename(nom)} : texte alternatif « {descr} » - "
         "decrire l'image (manifeste) ou le poser a la main")

 anomalies += _sans_titre(archive, noms)

 print(f"== Textes d'amorce : {posixpath.basename(fichier)} ==")
 for ligne in avertissements + anomalies_alt:
  print(f"WARN - {ligne}")
 if not anomalies:
  print(f"PASS — {zones} zones de texte, aucune amorce du template.")
  return 0
 for ligne in anomalies:
  print(f"FAIL — {ligne}")
 print("Renseigner la zone dans le plan, ou la retirer de la slide.")
 return 1


if __name__ == "__main__":
 sys.exit(controler(sys.argv[1]))
