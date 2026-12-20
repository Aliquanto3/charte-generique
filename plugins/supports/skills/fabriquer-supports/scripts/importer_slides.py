#!/usr/bin/env python3
"""Explore une bibliotheque de .pptx pour y reprendre des slides (EXPERIMENTAL).

Ce script ne greffe rien : la greffe est faite par `build_deck` avec la cle
`externe` du plan, qui recopie images, graphiques et liens, ecarte notes et
tags, et peut normaliser la charte. Ce script repond a la question d'avant :
**quelle slide reprendre, dans quel fichier**.

Cas d'usage : une propale laisse ses « atouts » a la charge du consultant. Les
slides existent dans la bibliotheque commerciale ; encore faut-il les retrouver.

  # ce que contient un fichier : numero, layout, titre, images, slides masquees
  python importer_slides.py inventaire bibliotheque.pptx

  # chercher dans un dossier de .pptx, et obtenir les blocs `externe` a coller
  python importer_slides.py chercher ./bibliotheque --mots "atouts,conviction" --max 5
  python importer_slides.py chercher auto --mots "atouts"   # emplacements connus

  # ecrire sur le disque un fichier descendu en base64 (connecteur SharePoint,
  # MCP, piece jointe) et en donner l'inventaire dans la foulee
  python importer_slides.py recevoir atouts.pptx --base64-fichier /tmp/b64.txt
  cat b64.txt | python importer_slides.py recevoir atouts.pptx

La sortie de `chercher` se colle telle quelle dans le tableau `slides` du plan.
Relancer la porte de livraison apres generation : une slide reprise n'a ete
controlee ni en contraste, ni en accents, ni en debordement, et elle apporte le
texte alternatif de sa source — bon ou mauvais.
"""
import argparse
import json
import os
import sys
import unicodedata

from pptx import Presentation

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)


def _titre(slide):
 for forme in slide.shapes:
  if forme.has_text_frame and forme.text_frame.text.strip():
   if forme.is_placeholder and "TITLE" in str(forme.placeholder_format.type):
    return forme.text_frame.text.strip().replace("\n", " ")
 for forme in slide.shapes:
  if forme.has_text_frame and forme.text_frame.text.strip():
   return forme.text_frame.text.strip().split("\n")[0]
 return "(sans titre)"


def _texte(slide):
 morceaux = []
 for forme in slide.shapes:
  if forme.has_text_frame:
   morceaux.append(forme.text_frame.text)
  if getattr(forme, "has_table", False) and forme.has_table:
   for ligne in forme.table.rows:
    morceaux.extend(c.text for c in ligne.cells)
 return "\n".join(morceaux)


def _masquee(slide):
 return slide._element.get("show") == "0"


def _nombre_images(slide):
 return sum(1 for f in slide.shapes if f.shape_type == 13)


def _aplatir(texte):
 sans = unicodedata.normalize("NFD", texte.lower())
 return "".join(c for c in sans if unicodedata.category(c) != "Mn")


def inventaire(chemin):
 prs = Presentation(chemin)
 print(f"== {os.path.basename(chemin)} : {len(prs.slides)} slides ==")
 for rang, slide in enumerate(prs.slides, 1):
  images = _nombre_images(slide)
  print(f"{rang:3d}  {slide.slide_layout.name[:28]:30s} "
   f"{'[masquee] ' if _masquee(slide) else ''}{_titre(slide)[:70]}"
   + (f"  ({images} image(s))" if images else ""))
 return 0


EMPLACEMENTS_AUTO = ("/app/workspace", "/app/created", "/mnt/user-data/uploads",
     os.path.expanduser("~/bibliotheque"), ".")


def _du_skill(chemin):
 reel = os.path.realpath(chemin)
 for racine in (os.path.dirname(ICI), os.environ.get("SKILLS_ROOT") or ""):
  if racine and reel.startswith(os.path.realpath(racine) + os.sep):
   return True
 return False


def _fichiers(racine):
 if racine == "auto":
  trouves, vus = [], set()
  for base in EMPLACEMENTS_AUTO:
   if not os.path.isdir(base):
    continue
   for chemin in _fichiers(base):
    reel = os.path.realpath(chemin)
    if reel not in vus and not _du_skill(chemin):
     vus.add(reel)
     trouves.append(chemin)
  return trouves
 if os.path.isfile(racine):
  return [racine]
 trouves = []
 for dossier, _, noms in os.walk(racine):
  for nom in sorted(noms):
   if nom.lower().endswith(".pptx") and not nom.startswith("~$"):
    trouves.append(os.path.join(dossier, nom))
 return trouves


def chercher(racine, mots, maximum=10, avec_masquees=False):
 cles = [_aplatir(m.strip()) for m in mots if m.strip()]
 if not cles:
  raise SystemExit("aucun mot-cle : passer --mots \"atouts,conviction\"")
 fichiers = _fichiers(racine)
 if not fichiers:
  if racine == "auto":
   raise SystemExit(
    "aucun .pptx dans les emplacements connus ("
    + ", ".join(EMPLACEMENTS_AUTO) + ").\n"
    "Un fichier declare en connaissance SharePoint n'arrive pas tout seul "
    "sur le disque : demander a l'utilisateur de joindre le .pptx a la "
    "conversation, ou donner le dossier en argument.")
  raise SystemExit(f"aucun .pptx sous {racine}")
 resultats = []
 illisibles = []
 for chemin in fichiers:
  try:
   prs = Presentation(chemin)
  except Exception as erreur:
   illisibles.append(f"{os.path.basename(chemin)} ({type(erreur).__name__})")
   continue
  for rang, slide in enumerate(prs.slides, 1):
   if _masquee(slide) and not avec_masquees:
    continue
   titre = _titre(slide)
   corps, t = _aplatir(_texte(slide)), _aplatir(titre)
   score = sum(corps.count(c) + 3 * t.count(c) for c in cles)
   if score:
    resultats.append({"score": score, "fichier": chemin, "slide": rang,
        "titre": titre, "layout": slide.slide_layout.name,
        "images": _nombre_images(slide)})
 resultats.sort(key=lambda r: (-r["score"], r["fichier"], r["slide"]))
 retenus = resultats[:maximum]

 print(f"{len(fichiers)} fichier(s) parcouru(s), {len(resultats)} slide(s) "
  f"correspondante(s), {len(retenus)} affichee(s).")
 for erreur in illisibles:
  print(f"  illisible : {erreur}")
 for r in retenus:
  print(f"\n[{r['score']:3d}] {os.path.basename(r['fichier'])} slide {r['slide']} "
   f"({r['layout']}{', ' + str(r['images']) + ' image(s)' if r['images'] else ''})")
  print(f"      {r['titre'][:90]}")
  print("      " + json.dumps(
   {"externe": {"fichier": r["fichier"], "slide": r["slide"],
      "sur_titre": "Nos atouts"}},
   ensure_ascii=False))
 if retenus:
  print("\nColler le bloc retenu dans le tableau `slides` du plan, ajuster "
   "`sur_titre`, puis relancer la porte de livraison : une slide reprise "
   "n'est controlee ni en contraste, ni en accents, ni en debordement.")
 return 0


def _organisation():
 import charte
 return charte.ORGANISATION


def _nettoyer_proprietes(racine, titre_garde, auteur=None):
 import re as _re
 app = os.path.join(racine, "docProps", "app.xml")
 if os.path.exists(app):
  texte = open(app, encoding="utf-8").read()
  texte = _re.sub(r"<Slides>\d+</Slides>", "<Slides>1</Slides>", texte)
  texte = _re.sub(r"<Paragraphs>\d+</Paragraphs>", "<Paragraphs>0</Paragraphs>", texte)
  texte = _re.sub(r"<Words>\d+</Words>", "<Words>0</Words>", texte)
  texte = _re.sub(r"<HeadingPairs>.*?</HeadingPairs>", "", texte, flags=_re.S)
  texte = _re.sub(r"<TitlesOfParts>.*?</TitlesOfParts>", "", texte, flags=_re.S)
  open(app, "w", encoding="utf-8").write(texte)
 coeur = os.path.join(racine, "docProps", "core.xml")
 if os.path.exists(coeur):
  texte = open(coeur, encoding="utf-8").read()
  auteur = auteur or _organisation()
  valeurs = {"dc:title": titre_garde, "dc:creator": auteur,
    "cp:lastModifiedBy": auteur}
  for balise in ("dc:title", "dc:subject", "dc:creator", "cp:lastModifiedBy",
     "cp:keywords", "dc:description", "cp:category"):
   valeur = valeurs.get(balise, "")
   texte = _re.sub(f"<{balise}>.*?</{balise}>", f"<{balise}>{valeur}</{balise}>",
       texte, flags=_re.S)
  open(coeur, "w", encoding="utf-8").write(texte)


def _dossier_inscriptible():
 for base in ("/app/workspace", "/mnt/user-data/outputs",
    os.path.expanduser("~/bibliotheque"), os.getcwd()):
  try:
   os.makedirs(base, exist_ok=True)
   temoin = os.path.join(base, ".ecriture")
   with open(temoin, "w", encoding="utf-8") as flux:
    flux.write("ok")
   os.remove(temoin)
   return base
  except OSError:
   continue
 raise SystemExit("aucun dossier inscriptible parmi /app/workspace, "
     "/mnt/user-data/outputs, ~/bibliotheque, le dossier courant")


def _controler_queue(donnees):
 import struct
 marqueur = donnees.rfind(b"PK\x05\x06")
 if marqueur < 0:
  raise SystemExit(f"archive ZIP sans fin de repertoire central "
      f"({len(donnees)} octets) : contenu tronque.")
 commentaire = struct.unpack("<H", donnees[marqueur + 20:marqueur + 22])[0]
 fin = marqueur + 22 + commentaire
 if len(donnees) > fin:
  raise SystemExit(
   f"{len(donnees) - fin} octet(s) en trop apres la fin de l'archive "
   f"(archive : {fin} octets, recu : {len(donnees)}).\n"
   "Le fichier s'ouvrirait quand meme, mais le contenu n'est pas celui "
   "de la source. Ne recopier que la valeur du champ base64, sans le "
   "texte ni les metadonnees qui l'entourent dans le resultat de l'outil.")


def recevoir(nom, source_base64=None, dossier=None):
 import base64
 import binascii
 brut = (open(source_base64, encoding="utf-8").read() if source_base64
   else sys.stdin.read())
 brut = "".join(brut.split())
 if not brut:
  raise SystemExit("aucun contenu base64 recu (--base64-fichier ou entree standard)")
 if brut.startswith("data:"):
  brut = brut.split(",", 1)[-1]
 try:
  donnees = base64.b64decode(brut, validate=True)
 except (binascii.Error, ValueError) as erreur:
  raise SystemExit(f"contenu base64 invalide : {erreur}. Verifier qu'il s'agit "
      "bien du champ base64Content du resultat de l'outil, sans "
      "texte autour.")
 if donnees[:2] != b"PK":
  raise SystemExit(f"les octets decodes ne sont pas un fichier Office "
      f"(en-tete {donnees[:4]!r}, {len(donnees)} octets). "
      "Un .potx ou un .ppt ne convient pas : il faut un vrai .pptx.")
 _controler_queue(donnees)
 if not nom.lower().endswith(".pptx"):
  nom += ".pptx"
 chemin = os.path.join(dossier or _dossier_inscriptible(), os.path.basename(nom))
 with open(chemin, "wb") as flux:
  flux.write(donnees)
 import hashlib
 print(f"{chemin} — {len(donnees)} octets — "
  f"sha256 {hashlib.sha256(donnees).hexdigest()[:16]}")
 try:
  inventaire(chemin)
 except Exception as erreur:
  raise SystemExit(f"fichier ecrit mais illisible par python-pptx : "
      f"{type(erreur).__name__} — {erreur}")
 return 0




NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
RID = f"{{{NS_R}}}id"


def _rels_de(partie):
 import posixpath
 dossier, base = posixpath.split(partie)
 return (posixpath.join(dossier, "_rels", base + ".rels") if dossier
   else posixpath.join("_rels", base + ".rels"))


def _lire_rels(racine, partie):
 import posixpath
 import xml.etree.ElementTree as ET
 chemin = os.path.join(racine, _rels_de(partie))
 if not os.path.exists(chemin):
  return []
 sortie = []
 for rel in ET.parse(chemin).getroot():
  cible, mode = rel.get("Target"), rel.get("TargetMode")
  if mode == "External" or cible.startswith(("http://", "https://", "mailto:")):
   sortie.append((rel.get("Id"), rel.get("Type"), None))
   continue
  sortie.append((rel.get("Id"), rel.get("Type"),
     posixpath.normpath(posixpath.join(posixpath.dirname(partie), cible))))
 return sortie


def _ecrire_xml(chemin, arbre):
 import xml.etree.ElementTree as ET
 ET.ElementTree(arbre).write(chemin, xml_declaration=True, encoding="UTF-8")


def _retirer_rels(racine, partie, ids):
 import xml.etree.ElementTree as ET
 chemin = os.path.join(racine, _rels_de(partie))
 arbre = ET.parse(chemin).getroot()
 for rel in list(arbre):
  if rel.get("Id") in ids:
   arbre.remove(rel)
 _ecrire_xml(chemin, arbre)


def amincir(entree, sortie, numero=1, garder_customxml=False, auteur=None):
 import posixpath
 import re as _re
 import shutil
 import tempfile
 import xml.etree.ElementTree as ET
 import zipfile

 for prefixe, uri in (("p", NS_P), ("r", NS_R), ("p14", NS_P14)):
  ET.register_namespace(prefixe, uri)
 NS = {"p": NS_P, "r": NS_R, "p14": NS_P14}

 racine = tempfile.mkdtemp(prefix="amincir-")
 try:
  with zipfile.ZipFile(entree) as archive:
   archive.extractall(racine)

  pres = "ppt/presentation.xml"
  arbre = ET.parse(os.path.join(racine, pres)).getroot()
  liste = arbre.find("p:sldIdLst", NS)
  entrees = list(liste)
  if not 1 <= numero <= len(entrees):
   raise SystemExit(f"slide {numero} absente ({len(entrees)} slides)")
  garde = entrees[numero - 1]
  rid_garde = garde.get(RID)
  rids_slides = {e.get(RID) for e in entrees}
  for e in entrees:
   if e is not garde:
    liste.remove(e)
  for section in arbre.iter(f"{{{NS_P14}}}sldIdLst"):
   for e in list(section):
    if e.get("id") != garde.get("id"):
     section.remove(e)

  polices = arbre.find("p:embeddedFontLst", NS)
  rids_polices = set()
  if polices is not None:
   for noeud in polices.iter():
    if noeud.get(RID):
     rids_polices.add(noeud.get(RID))
   arbre.remove(polices)
  _ecrire_xml(os.path.join(racine, pres), arbre)

  rids_customxml = set()
  if not garder_customxml:
   rids_customxml = {i for i, t, c in _lire_rels(racine, pres)
       if c and c.startswith("customXml/")}
  _retirer_rels(racine, pres,
     (rids_slides - {rid_garde}) | rids_polices | rids_customxml)

  slide = next(c for i, t, c in _lire_rels(racine, pres) if i == rid_garde)
  titre = _titre(Presentation(entree).slides[numero - 1])
  layout = next(c for _, t, c in _lire_rels(racine, slide)
     if t.endswith("/slideLayout"))
  dossier_maitres = os.path.join(racine, "ppt", "slideMasters")
  for maitre in sorted(f for f in os.listdir(dossier_maitres) if f.endswith(".xml")):
   partie = f"ppt/slideMasters/{maitre}"
   arbre_m = ET.parse(os.path.join(racine, partie)).getroot()
   lst = arbre_m.find("p:sldLayoutIdLst", NS)
   if lst is None:
    continue
   par_rid = {i: c for i, t, c in _lire_rels(racine, partie)
     if t.endswith("/slideLayout")}
   jetes = set()
   for e in list(lst):
    if par_rid.get(e.get(RID)) != layout:
     jetes.add(e.get(RID))
     lst.remove(e)
   _ecrire_xml(os.path.join(racine, partie), arbre_m)
   _retirer_rels(racine, partie, jetes)

  atteintes, pile, vus = set(), ["_rels/.rels"], set()
  while pile:
   partie = pile.pop()
   if partie in vus:
    continue
   vus.add(partie)
   atteintes.add(partie)
   if partie.endswith(".rels"):
    hote = posixpath.normpath(partie.replace("_rels/", "", 1)[:-5])
    if os.path.exists(os.path.join(racine, hote)):
     pile.append(hote)
    base = posixpath.dirname(partie).rsplit("/_rels", 1)[0]
    if base == "_rels":
     base = ""
    for rel in ET.parse(os.path.join(racine, partie)).getroot():
     if rel.get("TargetMode") == "External":
      continue
     cible = rel.get("Target")
     if cible.startswith(("http://", "https://", "mailto:")):
      continue
     pile.append(posixpath.normpath(posixpath.join(base, cible)))
    continue
   propre = _rels_de(partie)
   if os.path.exists(os.path.join(racine, propre)):
    pile.append(propre)

  toutes = set()
  for dossier, _, fichiers in os.walk(racine):
   for nom in fichiers:
    toutes.add(os.path.relpath(os.path.join(dossier, nom), racine)
      .replace(os.sep, "/"))
  jetables = toutes - atteintes - {"[Content_Types].xml"}
  for partie in jetables:
   os.remove(os.path.join(racine, partie))

  _nettoyer_proprietes(racine, titre, auteur)

  ct = os.path.join(racine, "[Content_Types].xml")
  texte = open(ct, encoding="utf-8").read()
  texte = _re.sub(r'<Override PartName="([^"]+)"[^>]*/>',
      lambda m: m.group(0) if m.group(1).lstrip("/") in atteintes else "",
      texte)
  open(ct, "w", encoding="utf-8").write(texte)

  with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
   for dossier, _, fichiers in os.walk(racine):
    for nom in sorted(fichiers):
     chemin = os.path.join(dossier, nom)
     archive.write(chemin,
        os.path.relpath(chemin, racine).replace(os.sep, "/"))
 finally:
  shutil.rmtree(racine, ignore_errors=True)

 avant, apres = os.path.getsize(entree), os.path.getsize(sortie)
 print(f"{os.path.basename(sortie)} — {avant / 1e6:.2f} Mo -> {apres / 1024:.0f} Ko "
  f"({len(jetables)} parts retirees), base64 {apres * 4 / 3 / 1024:.0f} Ko")
 print(f"  titre conserve : « {titre[:60]} »")
 print("  Relancer la porte de livraison sur le fichier aminci avant de le deposer.")
 return 0


def main():
 analyseur = argparse.ArgumentParser(
  description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
 sous = analyseur.add_subparsers(dest="action", required=True)
 a = sous.add_parser("inventaire"); a.add_argument("fichier")
 b = sous.add_parser("chercher")
 b.add_argument("racine", nargs="?", default="auto",
    help="fichier .pptx, dossier, ou « auto » : les emplacements connus")
 b.add_argument("--mots", required=True, help="mots-cles separes par des virgules")
 b.add_argument("--max", type=int, default=10)
 b.add_argument("--masquees", action="store_true",
    help="inclure les slides masquees de la source")
 c = sous.add_parser("recevoir")
 c.add_argument("nom", help="nom du fichier a ecrire, par exemple atouts.pptx")
 c.add_argument("--base64-fichier", dest="b64",
    help="fichier contenant le base64 (defaut : entree standard)")
 c.add_argument("--dossier", help="dossier de destination (defaut : le premier inscriptible)")
 d = sous.add_parser("amincir")
 d.add_argument("entree"); d.add_argument("sortie")
 d.add_argument("--slide", type=int, default=1, help="numero de la slide a garder")
 d.add_argument("--garder-customxml", action="store_true",
    help="conserver les metadonnees documentaires du template")
 d.add_argument("--auteur", default=None,
    help="auteur inscrit dans les proprietes (defaut : l'organisation de la charte)")
 o = analyseur.parse_args()
 if o.action == "inventaire":
  return inventaire(o.fichier)
 if o.action == "recevoir":
  return recevoir(o.nom, o.b64, o.dossier)
 if o.action == "amincir":
  return amincir(o.entree, o.sortie, o.slide, o.garder_customxml, o.auteur)
 return chercher(o.racine, o.mots.split(","), o.max, o.masquees)


if __name__ == "__main__":
 sys.exit(main())
