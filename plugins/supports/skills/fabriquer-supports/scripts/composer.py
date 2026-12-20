#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Troisieme mode de generation : composition libre en formes natives.

Les deux premiers modes reprennent le template : `add_slide` sur un layout
structurel, clonage d'un pattern de contenu. Le troisieme ne reprend que le
masque : une slide `Headline only` (layout 5), qui conserve la police et la
couleur de titre, les deux sur-titres et la pagination, puis un schema dessine
en formes PowerPoint natives — rectangles, connecteurs, zones de texte, toutes
editables par le consultant qui reprendra le support.

C'est le mode par defaut des que le besoin sort des quatre patterns retenus :
voir la regle de bascule dans le SKILL.md.

Chaine :
  1. un script Python assemble les primitives de `composition/commun.py` et
     produit un SVG (plus un PNG pour le controle visuel) ;
  2. `composition/svg2pptx.dessiner()` rejoue ce SVG en formes natives, mis a
     l'echelle sur la zone de contenu de la slide ;
  3. la ligne de sources est posee a part, en hyperliens.
"""
import os
import sys

from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from composition import svg2pptx

import charte
import teintes
from langue import t as traduire
LAYOUT_TITRE_SEUL = charte.LAYOUT_TITRE_SEUL
ZONE_CONTENU = charte.ZONE_CONTENU
ZONE_SOURCES = charte.ZONE_SOURCES
GRIS_SOURCE = teintes.rvb("encre+36")


RACINE_SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_PLAN = None
TITRE_PT, TITRE_LARGEUR_IN, TITRE_LIGNE_IN = 24, 12.4, 0.4


def _resoudre(chemin, dossier_plan=None):
 dossier_plan = dossier_plan or DOSSIER_PLAN
 candidats = [chemin]
 if dossier_plan:
  candidats.append(os.path.join(dossier_plan, chemin))
 candidats.append(os.path.join(RACINE_SKILL, chemin))
 for candidat in candidats:
  if os.path.exists(candidat):
   return candidat
 for candidat in candidats:
  png = os.path.splitext(candidat)[0] + ".png"
  if candidat.lower().endswith(".svg") and os.path.exists(png):
   return png
 raise FileNotFoundError(
  f"schema introuvable : {chemin} (cherche depuis le dossier du plan "
  f"{dossier_plan or '(non renseigne)'}, le repertoire courant et {RACINE_SKILL})")


def lignes_titre(titre):
 from composition import commun
 if not titre:
  return 1
 largeur_px = TITRE_LARGEUR_IN * 96
 taille_px = TITRE_PT * 96 / 72
 lignes, courante = [], ""
 for mot in str(titre).split():
  essai = (courante + " " + mot).strip()
  if courante and commun.largeur_texte(essai, taille_px, True) * 1.15 / commun.MARGE_REPLI > largeur_px:
   lignes.append(courante); courante = mot
  else:
   courante = essai
 lignes.append(courante)
 return len(lignes)


def zone_sous_titre(zone, titre, journal=None):
 n = lignes_titre(titre)
 if n <= 2:
  return tuple(zone)
 zx, zy, zw, zh = zone
 decalage = TITRE_LIGNE_IN * (n - 2)
 if journal is not None:
  journal.append(f"  titre sur {n} lignes : zone du schema abaissee de {decalage:.2f} po - "
     f"raccourcir le titre si possible (deux lignes au plus)")
 return (zx, zy + decalage, zw, zh - decalage)


def sources_prevues(specification):
 return bool(specification.get("sources") or specification.get("source"))


def normaliser_source(source):
 if isinstance(source, str):
  return source, None
 if isinstance(source, (list, tuple)):
  if len(source) == 2:
   return str(source[0]), (source[1] or None)
  if len(source) == 1:
   return str(source[0]), None
  raise ValueError(f"source {source!r} : attendu [libelle, url]")
 if isinstance(source, dict):
  return str(source.get("libelle") or source.get("label") or source.get("url") or ""), source.get("url")
 raise ValueError(f"source {source!r} : attendu une chaine, [libelle, url] ou {{\"libelle\", \"url\"}}")


def poser_sources(slide, sources, alignement=PP_ALIGN.LEFT, couleur=None, x=None, largeur=None):
 if not sources:
  return None
 zx, y, zl, hauteur = ZONE_SOURCES
 x = zx if x is None else x
 largeur = (zl - (x - zx)) if largeur is None else largeur
 boite = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(largeur),
         Inches(hauteur))
 boite.name = "Sources"
 cadre = boite.text_frame
 cadre.word_wrap = True
 cadre.margin_left = cadre.margin_right = 0
 cadre.margin_top = cadre.margin_bottom = 0
 paragraphe = cadre.paragraphs[0]
 paragraphe.alignment = alignement

 couleur = couleur or GRIS_SOURCE
 prefixe = paragraphe.add_run()
 prefixe.text = traduire("Sources : ")
 prefixe.font.size = Pt(9)
 prefixe.font.color.rgb = couleur

 for rang, source in enumerate(sources):
  if rang:
   separateur = paragraphe.add_run()
   separateur.text = " · "
   separateur.font.size = Pt(9)
   separateur.font.color.rgb = couleur
  libelle, url = normaliser_source(source)
  lien = paragraphe.add_run()
  lien.text = libelle
  lien.font.size = Pt(9)
  lien.font.color.rgb = couleur
  if url:
   lien.hyperlink.address = url
 return boite


def _poser_message(slide, texte, x, y, largeur, hauteur):
 from pptx.util import Inches, Pt
 from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
 from composition import commun
 boite = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(largeur), Inches(hauteur))
 tf = boite.text_frame
 tf.word_wrap = True
 tf.vertical_anchor = MSO_ANCHOR.MIDDLE
 p = tf.paragraphs[0]
 p.alignment = PP_ALIGN.CENTER
 r = p.add_run()
 r.text = texte
 r.font.bold = True
 r.font.size = Pt(max(commun.PLANCHERS_PT[commun.DESTINATION], 11))
 r.font.color.rgb = RGBColor.from_string(charte.couleur("marque", diese=False))
 r.font.name = charte.POLICE_CORPS
 return boite


def composer(prs, specification, journal=None):
 journal = journal if journal is not None else []
 slide = prs.slides.add_slide(
  prs.slide_masters[0].slide_layouts[LAYOUT_TITRE_SEUL])

 par_idx = {p.placeholder_format.idx: p for p in slide.placeholders}
 sur_titre = specification.get("sur_titre") or ""
 if specification.get("masquee") and "masqu" not in sur_titre.lower():
  sur_titre = (traduire("Slide masquée") + " | " + sur_titre) if sur_titre else traduire("Slide masquée")
 for idx, cle in ((0, "titre"), (charte.IDX_SUR_TITRE, "sur_titre"), (charte.IDX_MENTION, "mention")):
  valeur = sur_titre if cle == "sur_titre" else specification.get(cle)
  if not valeur:
   continue
  if idx is None and cle == "sur_titre" and charte.CONTENU.get("zone_sur_titre"):
   import build_deck
   build_deck.poser_sur_titre_libre(slide, valeur)
   continue
  if idx is None:
   journal.append(f"  {cle} ignore : la charte n'a pas de zone pour lui")
   continue
  if idx in par_idx:
   par_idx[idx].text_frame.paragraphs[0].text = valeur
  else:
   journal.append(f"  zone {idx} absente du layout titre seul")

 for idx in (charte.IDX_SUR_TITRE, charte.IDX_MENTION):
  if idx is not None and idx in par_idx and not par_idx[idx].text_frame.text.strip():
   element = par_idx[idx]._element
   element.getparent().remove(element)

 chemin = specification.get("schema")
 source_svg = None
 if chemin:
  chemin = _resoudre(chemin)
  zone = tuple(specification.get("zone") or ZONE_CONTENU)
  if not specification.get("zone"):
   zone = zone_sous_titre(zone, specification.get("titre"), journal)
  if sources_prevues(specification) and zone[1] + zone[3] > ZONE_SOURCES[1] - 0.05:
   journal.append(f"  zone du schema jusqu'a {zone[1] + zone[3]:.2f} po : elle recouvre la ligne "
      f"de sources ({ZONE_SOURCES[1]:.2f} po) - hauteur maximale "
      f"{ZONE_SOURCES[1] - 0.1 - zone[1]:.2f} po")
  message = (specification.get("message") or "").strip()
  if message:
   zx, zy, zw, zh = zone
   bande = 0.7
   zone = (zx, zy, zw, zh - bande)
   _poser_message(slide, message, zx, zy + zh - bande + 0.1, zw, bande - 0.1)
  if chemin.lower().endswith(".png"):
   from PIL import Image
   zx, zy, zl, zh = zone
   im = Image.open(chemin)
   echelle = min(zl / (im.width / 96), zh / (im.height / 96))
   largeur, hauteur = im.width / 96 * echelle, im.height / 96 * echelle
   slide.shapes.add_picture(chemin, Inches(zx + (zl - largeur) / 2),
         Inches(zy + (zh - hauteur) / 2), Inches(largeur), Inches(hauteur))
   journal.append("  schema pose en image (PNG pre-rasterise), pas en formes natives")
   source_svg, ignores = None, []
  else:
   source_svg, ignores = svg2pptx.dessiner(
    slide, chemin, zone, specification.get("ancrage", "centre"))
  avertissements = [t for t in ignores if t.startswith(("avertissement", "<"))]
  titres = [t for t in ignores if t not in avertissements]
  for a in avertissements:
   journal.append(f"  {a}")
  if titres:
   journal.append(
    f"  {len(titres)} texte(s) ignore(s) car au-dessus de "
    f"y={svg2pptx.MARGE_HAUTE} : "
    + ", ".join(repr(t) for t in titres[:4])
    + (" ..." if len(titres) > 4 else ""))

 sources = specification.get("sources")
 if not sources and source_svg:
  sources = [source_svg]
 poser_sources(slide, sources)
 return slide


def surface_utilisee(slide):
 _, _, largeur, hauteur = ZONE_CONTENU
 disponible = Inches(largeur).emu * Inches(hauteur).emu
 if not disponible:
  return 0.0
 x0 = y0 = None
 x1 = y1 = 0
 for forme in slide.shapes:
  if forme.is_placeholder or forme.left is None:
   continue
  x0 = forme.left if x0 is None else min(x0, forme.left)
  y0 = forme.top if y0 is None else min(y0, forme.top)
  x1 = max(x1, forme.left + (forme.width or 0))
  y1 = max(y1, forme.top + (forme.height or 0))
 if x0 is None:
  return 0.0
 return round((x1 - x0) * (y1 - y0) / disponible * 100, 1)


if __name__ == "__main__":
 import argparse

 analyseur = argparse.ArgumentParser(description=__doc__)
 analyseur.add_argument("schema", help="chemin du SVG a poser")
 analyseur.add_argument("-t", "--titre", default="")
 analyseur.add_argument("-o", "--sortie", default="schema.pptx")
 analyseur.add_argument("--ancrage", choices=("haut", "centre"), default="centre")
 analyseur.add_argument("--template", default=charte.TEMPLATE)
 options = analyseur.parse_args()

 sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
 import build_deck

 presentation = build_deck.ouvrir_template(options.template)
 slide = composer(presentation, {"titre": options.titre, "schema": options.schema,
         "ancrage": options.ancrage})
 build_deck.purger_demos(presentation, [slide])
 presentation.save(options.sortie)
 print(f"{options.sortie} — zone de contenu couverte a "
  f"{surface_utilisee(slide)} %")
