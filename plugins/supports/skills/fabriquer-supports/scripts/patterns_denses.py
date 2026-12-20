#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import copy
import re

from lxml import etree
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from langue import t as traduire
import teintes

PX = 9525
MARQUE = teintes.rvb("marque")
TRAITEES = []

DENSES = {
 2: {"tailles": {55: 12, 56: 12}, "nom": "contexte et enjeux"},
 3: {"tailles": {27: 11, 26: 11}, "nom": "référence"},
 10: {"tailles": {60: 10.5, 63: 10.5, 64: 10.5, 68: 10}, "nom": "CV"},
}
ESPACE_AVANT = 4
ZONE_EXPERIENCES = 68


RUBRIQUES_CV = ((18, 60), (37, 63), (49, 64))
EMPHASE = {2: (55, 56), 3: (27, 26)}


def _texte(valeur):
 return "\n".join(str(v) for v in valeur) if isinstance(valeur, list) else str(valeur or "")


def controler(slide):
 motif, refus = int(slide["pattern"]), []
 zones = slide.get("zones") or {}
 for idx in EMPHASE.get(motif, ()):
  texte = _texte(zones.get(str(idx)))
  if len(texte) < 200:
   continue
  gras = sum(len(m) for m in re.findall(r"\*\*(.+?)\*\*", texte, flags=re.S))
  if not gras:
   refus.append(f"zone {idx} sans passage mis en avant : encadrer de `**` 1 à 3 passages par paragraphe, "
      "ceux qu'un lecteur pressé doit lire")
  elif gras > 0.4 * len(texte.replace("*", "")):
   refus.append(f"zone {idx} : {gras / len(texte.replace('*', '')):.0%} du texte est mis en avant, plus rien ne ressort : "
      "garder 1 à 3 passages courts par paragraphe")
 return refus


def preparer(slide):
 motif = str(slide.get("pattern"))
 zones = slide.setdefault("zones", {})
 if motif == "10":
  if slide.get("experiences"):
   lignes = []
   for i, exp in enumerate(slide.pop("experiences")):
    if not isinstance(exp, dict) or not exp.get("titre") or not exp.get("texte"):
     raise ValueError(f"CV : experiences[{i}] attend `titre` et `texte`")
    lignes += [f"**{str(exp['titre']).strip()}**", str(exp["texte"]).strip()]
   for idx in ("40", "52", "54", "56", "58", "69", "70", "71", "72"):
    zones.pop(idx, None)
   zones[str(ZONE_EXPERIENCES)] = lignes
  if zones.get(str(ZONE_EXPERIENCES)) and not zones.get("39"):
   zones["39"] = traduire("Expériences principales")
  for titre, liste in RUBRIQUES_CV:
   if not zones.get(str(liste)):
    zones.pop(str(titre), None)
    zones.pop(str(liste), None)
 if motif == "2":
  for idx in ("55", "56"):
   lignes = zones.get(idx)
   if (isinstance(lignes, list) and len(lignes) >= 2 and not any(str(l).lstrip().startswith("/ ") for l in lignes)
     and all(len(str(l)) <= 160 and not str(l).rstrip().endswith((".", ":", "?", "!")) for l in lignes)):
    zones[idx] = ["/ " + str(l).strip() for l in lignes]
 if motif == "3":
  demarche = zones.get("26")
  if (isinstance(demarche, list) and len(demarche) >= 3 and not any(str(l).lstrip().startswith("/ ") for l in demarche)
    and all(len(str(l)) <= 220 for l in demarche)):
   zones["26"] = ["/ " + str(l).strip() for l in demarche]


def _cadre(forme, x, y, w, h):
 forme.left, forme.top, forme.width, forme.height = Emu(int(x * PX)), Emu(int(y * PX)), Emu(int(w * PX)), Emu(int(h * PX))


def _geometrie_contexte(slide):
 for forme in slide.shapes:
  if forme.is_placeholder:
   idx = forme.placeholder_format.idx
   if idx in (55, 56):
    _cadre(forme, forme.left / PX, 221, forme.width / PX, 304)
   elif idx == 27:
    _cadre(forme, 440, 594, 794, 72)
   continue
  if forme.left is None:
   continue
  x, y, w, h = forme.left / PX, forme.top / PX, forme.width / PX, forme.height / PX
  nom = forme.name.lower()
  if w > 1200 and y > 400:
   _cadre(forme, x, 574, w, 112)
  elif abs(y - 140) < 6 and abs(h - 320) < 12:
   _cadre(forme, x, y, w, 401)
  elif "logo" in nom:
   _cadre(forme, x, 630 - h * 0.43, w * 0.86, h * 0.86)
  elif w < 3 and y > 480:
   _cadre(forme, x, 603, w, 54)


def _geometrie_cv(slide):
 for forme in slide.placeholders:
  if forme.placeholder_format.idx == ZONE_EXPERIENCES:
   _cadre(forme, 340, 192, 574, 466)


def _empiler_colonne_cv(slide, besoins):
 zones = {f.placeholder_format.idx: f for f in slide.placeholders}
 filets = sorted((f for f in slide.shapes if not f.is_placeholder and f.left is not None and abs(f.left / PX - 44) < 3
     and 20 < f.height / PX < 45 and f.width / PX < 320), key=lambda f: f.top)
 reperes = len(filets) == len(RUBRIQUES_CV)
 bas, premiere = 191.0, True
 for rang, (titre, liste) in enumerate(RUBRIQUES_CV):
  if liste not in zones:
   for forme in ([filets[rang]] if reperes else []) + ([zones[titre]] if titre in zones else []):
    forme._element.getparent().remove(forme._element)
   continue
  if not premiere or rang:
   haut = 150 if premiere else bas + 24
   if reperes:
    filets[rang].top = Emu(int(haut * PX))
   if titre in zones:
    _cadre(zones[titre], 78, haut - 2, 223, 25)
   bas = haut + 41
  premiere = False
  hauteur = max(40.0, besoins.get(liste, 60.0))
  _cadre(zones[liste], 44, bas, 256, hauteur)
  bas += hauteur
 return bas


def ajuster_chiffrage(slide, titre):
 tableaux = [f for f in slide.shapes if getattr(f, "has_table", False) and f.has_table]
 if not tableaux:
  return []
 for tableau in tableaux:
  for ligne in tableau.table.rows:
   for cellule in ligne.cells:
    for para in cellule.text_frame.paragraphs:
     for run in list(para.runs):
      zone = run._r.find(qn("a:t"))
      if zone is None or "\n" not in (zone.text or ""):
       continue
      morceaux = [m.strip() for m in zone.text.split("\n")]
      zone.text, precedent = morceaux[0], run._r
      for morceau in morceaux[1:]:
       saut = etree.Element(qn("a:br"))
       suite = copy.deepcopy(run._r)
       suite.find(qn("a:t")).text = morceau
       precedent.addnext(saut)
       saut.addnext(suite)
       precedent = suite
 cadre = max(tableaux, key=lambda f: f.top)
 sous = [f for f in slide.shapes if not f.is_placeholder and f is not cadre and f.top is not None
   and cadre.top + 60 * PX < f.top < 680 * PX and f.height > 30 * PX]
 if not sous:
  return []
 plafond = min(f.top for f in sous) / PX - 12
 from pptx.util import Inches
 from mesures import hauteur_ligne_tableau
 lignes = list(cadre.table.rows)
 largeurs = [Emu(c.width).inches for c in cadre.table.columns]
 corps = lignes[1:]
 if not corps:
  return []

 def poser(marge=None):
  for ligne in lignes:
   if marge is not None and ligne is not lignes[0]:
    for cellule in ligne.cells:
     cellule.margin_top = cellule.margin_bottom = Emu(int(marge * PX))
   ligne.height = Emu(0)
   ligne.height = Inches(max(0.2, hauteur_ligne_tableau(ligne, largeurs)))
  cadre.height = Emu(sum(l.height for l in lignes))
  return (cadre.top + cadre.height) / PX

 if poser() <= plafond:
  return []
 for marge in (7, 6, 5, 4, 3):
  bas = poser(marge)
  if bas <= plafond:
   return []
 return [f"slide « {titre[:50]} » (chiffrage) : le tableau de {len(corps)} lignes recouvre l'encadré des conditions "
   f"d'environ {bas - plafond:.0f} px, même resserré : retirer une ligne, une condition, ou la clause de revoyure"]


GEOMETRIES = {2: _geometrie_contexte, 10: _geometrie_cv}


def _mesureur(taille_pt, gras):
 from composition import commun
 return lambda texte: commun.largeur_texte(texte, taille_pt * 96 / 72, gras)


def _lignes(morceaux, largeur, taille_pt):
 mesures = {False: _mesureur(taille_pt, False), True: _mesureur(taille_pt, True)}
 espace, lignes, courant = mesures[False](" "), 1, 0.0
 for texte, gras in morceaux:
  for mot in texte.split():
   l = mesures[gras](mot)
   if courant and courant + espace + l > largeur:
    lignes, courant = lignes + 1, l
   else:
    courant += (espace if courant else 0) + l
 return lignes


TAILLE_MASQUE = 16


def _besoin(forme, taille_pt):
 largeur = forme.width / PX - 2 * 9.6
 hauteur = 0.0
 for rang, para in enumerate(forme.text_frame.paragraphs):
  texte = "".join(r.text for r in para.runs)
  liste = texte.lstrip().startswith("/ ")
  morceaux = [(m, i % 2 == 1) for i, m in enumerate((texte.lstrip()[2:] if liste else texte).split("**")) if m]
  hauteur += (ESPACE_AVANT * 96 / 72 if rang else 0) + _lignes(morceaux, largeur - (16 if liste else 0), taille_pt) * taille_pt * 96 / 72 * 1.2
 return hauteur + 2 * 4.8


def _reecrire(forme, taille_pt, poser_taille=True):
 cadre = forme.text_frame
 cadre.word_wrap = True
 corps = cadre._txBody.find(qn("a:bodyPr"))
 for auto in corps.findall(qn("a:normAutofit")) + corps.findall(qn("a:spAutoFit")):
  corps.remove(auto)
 marge = 2 * 9.6
 largeur = forme.width / PX - marge
 interligne_px = taille_pt * 96 / 72 * 1.2
 hauteur = 0.0
 for rang, para in enumerate(cadre.paragraphs):
  texte = "".join(r.text for r in para.runs)
  modele = copy.deepcopy(para.runs[0]._r.find(qn("a:rPr"))) if para.runs and para.runs[0]._r.find(qn("a:rPr")) is not None else None
  for r in list(para.runs):
   r._r.getparent().remove(r._r)
  liste = texte.lstrip().startswith("/ ")
  if liste:
   texte = texte.lstrip()[2:]
  morceaux = [(m, i % 2 == 1) for i, m in enumerate(texte.split("**")) if m]
  if liste:
   morceaux.insert(0, ("/\t", True))
   pPr = para._p.get_or_add_pPr()
   pPr.set("marL", str(int(16 * PX)))
   pPr.set("indent", str(-int(16 * PX)))
   for n in pPr.findall(qn("a:buNone")) + pPr.findall(qn("a:buChar")) + pPr.findall(qn("a:buAutoNum")):
    pPr.remove(n)
   pPr.append(etree.fromstring('<a:buNone xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))
  for morceau, gras in morceaux:
   run = para.add_run()
   if modele is not None:
    ancien = run._r.find(qn("a:rPr"))
    if ancien is not None:
     run._r.remove(ancien)
    run._r.insert(0, copy.deepcopy(modele))
   run.text = morceau
   if poser_taille:
    run.font.size = Pt(taille_pt)
   if gras:
    run.font.bold = True
    run.font.color.rgb = MARQUE
  if rang:
   para.space_before = Pt(ESPACE_AVANT)
   hauteur += ESPACE_AVANT * 96 / 72
  hauteur += _lignes(morceaux, largeur - (16 if liste else 0), taille_pt) * interligne_px
 return hauteur + 2 * 4.8


def densifier(slide, pattern, titre):
 motif = int(pattern)
 regle = DENSES[motif]
 if motif in GEOMETRIES:
  GEOMETRIES[motif](slide)
 zones = [f for f in slide.placeholders if f.placeholder_format.idx in regle["tailles"]
   and f.has_text_frame and f.text_frame.text.strip()]
 dense = motif == 10 or any(_besoin(f, TAILLE_MASQUE) > f.height / PX for f in zones)
 problemes, avis, besoins = [], [], {}
 for forme in zones:
  idx = forme.placeholder_format.idx
  taille = regle["tailles"][idx] if dense else TAILLE_MASQUE
  besoin, place = _reecrire(forme, taille, poser_taille=dense), forme.height / PX
  besoins[idx] = besoin
  TRAITEES.append(forme._element)
  if not dense or (motif == 10 and idx in (60, 63, 64)):
   continue
  if besoin > place * 1.06:
   problemes.append(f"la zone {idx} demande environ {besoin / place:.0%} de sa hauteur : raccourcir ou retirer un élément")
  elif besoin < place * 0.45 and idx in (55, 56, 68, 26):
   avis.append(f"la zone {idx} n'est remplie qu'à {besoin / place:.0%} : le texte est trop synthétique pour ce pattern : le détailler, ou si la matière n'en dit pas plus, passer à un gabarit (`vis-a-vis` pour des enjeux et leurs réponses)")
 if motif == 10:
  bas = _empiler_colonne_cv(slide, besoins)
  if bas > 664:
   problemes.append(f"la colonne de gauche dépasse d'environ {bas - 660:.0f} px : raccourcir une liste "
       "(compétences, expertises, publications)")
 return problemes, avis, dense


def concerne(plan_slide):
 motif = str(plan_slide.get("pattern"))
 if not motif.isdigit() or int(motif) not in DENSES or plan_slide.get("texte_large"):
  return False
 return int(motif) != 10 or bool(plan_slide.get("experiences"))


def appliquer(slide, plan_slide, journal):
 problemes, avis, dense = densifier(slide, plan_slide["pattern"], str(plan_slide.get("titre") or ""))
 nom = DENSES[int(plan_slide["pattern"])]["nom"]
 for constat in (controler(plan_slide) if dense else []) + problemes + avis:
  journal.append(f"  {nom} : {constat}")
