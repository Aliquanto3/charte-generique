#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys

from pptx.util import Emu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from composition import commun

EMU_IN = 914400
INTERLIGNE = 1.2


def lignes_cellule(texte, largeur_utile_in, pt, gras=False):
 n = 0
 for para in str(texte).replace("\v", "\n").split("\n"):
  px = pt * 96 / 72
  n += len(commun.replier(para, largeur_utile_in * 96, px, gras)) if para.strip() else 1
 return max(1, n)


def hauteur_ligne_tableau(ligne, largeurs_in, pt_defaut=12):
 hauteur = 0.0
 for j, cellule in enumerate(ligne.cells):
  tf = cellule.text_frame
  pt = pt_defaut
  gras = False
  for para in tf.paragraphs:
   for r in para.runs:
    if r.font.size:
     pt = r.font.size.pt
    if r.font.bold:
     gras = True
  mar_l = cellule.margin_left or Emu(91440)
  mar_r = cellule.margin_right or Emu(91440)
  mar_t = cellule.margin_top if cellule.margin_top is not None else Emu(45720)
  mar_b = cellule.margin_bottom if cellule.margin_bottom is not None else Emu(45720)
  utile = largeurs_in[j] - (int(mar_l) + int(mar_r)) / EMU_IN
  n = sum(lignes_cellule(p.text, max(utile, 0.2), pt, gras) for p in tf.paragraphs) or 1
  h = n * pt * INTERLIGNE / 72 + (int(mar_t) + int(mar_b)) / EMU_IN
  hauteur = max(hauteur, h)
 return max(hauteur, Emu(ligne.height).inches)


def bas_estime_tableau(forme):
 table = forme.table
 largeurs = [Emu(c.width).inches for c in table.columns]
 y = Emu(forme.top).inches
 for ligne in table.rows:
  y += hauteur_ligne_tableau(ligne, largeurs)
 return y
