#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import posixpath
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"

BLANC = (255, 255, 255)

ALIAS = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}


def _canal(valeur):
 valeur /= 255
 return valeur / 12.92 if valeur <= 0.03928 else ((valeur + 0.055) / 1.055) ** 2.4


def luminance(couleur):
 r, v, b = (_canal(c) for c in couleur)
 return 0.2126 * r + 0.7152 * v + 0.0722 * b


def contraste(premier, second):
 a, b = luminance(premier), luminance(second)
 clair, sombre = max(a, b), min(a, b)
 return (clair + 0.05) / (sombre + 0.05)


def _rgb(valeur):
 if not valeur or not re.fullmatch(r"[0-9A-Fa-f]{6}", valeur):
  return None
 return tuple(int(valeur[i:i + 2], 16) for i in (0, 2, 4))


def charger_theme(archive):
 noms = [n for n in archive.namelist()
   if re.match(r"ppt/theme/theme\d+\.xml$", n)]
 if not noms:
  return {}
 racine = ET.fromstring(archive.read(sorted(noms)[0]))
 schema = racine.find(f"{A}themeElements/{A}clrScheme")
 palette = {}
 for entree in (schema if schema is not None else []):
  slug = entree.tag.split("}")[-1]
  srgb = entree.find(A + "srgbClr")
  systeme = entree.find(A + "sysClr")
  if srgb is not None:
   palette[slug] = _rgb(srgb.get("val"))
  elif systeme is not None:
   palette[slug] = _rgb(systeme.get("lastClr"))
 return {slug: teinte for slug, teinte in palette.items() if teinte}


def _vers_hsl(couleur):
 r, v, b = (c / 255 for c in couleur)
 haut, bas = max(r, v, b), min(r, v, b)
 lumiere = (haut + bas) / 2
 if haut == bas:
  return 0.0, 0.0, lumiere
 delta = haut - bas
 saturation = delta / (2 - haut - bas if lumiere > 0.5 else haut + bas)
 if haut == r:
  teinte = ((v - b) / delta) % 6
 elif haut == v:
  teinte = (b - r) / delta + 2
 else:
  teinte = (r - v) / delta + 4
 return teinte * 60, saturation, lumiere


def _vers_rgb(teinte, saturation, lumiere):
 chroma = (1 - abs(2 * lumiere - 1)) * saturation
 secondaire = chroma * (1 - abs((teinte / 60) % 2 - 1))
 base = lumiere - chroma / 2
 tables = [(chroma, secondaire, 0), (secondaire, chroma, 0),
   (0, chroma, secondaire), (0, secondaire, chroma),
   (secondaire, 0, chroma), (chroma, 0, secondaire)]
 r, v, b = tables[int(teinte // 60) % 6]
 return tuple(max(0, min(255, round((canal + base) * 255)))
    for canal in (r, v, b))


def _transformer(couleur, noeud):
 def part(balise):
  element = noeud.find(A + balise)
  return None if element is None else int(element.get("val")) / 100000

 lum_mod, lum_off = part("lumMod"), part("lumOff")
 if lum_mod is not None or lum_off is not None:
  teinte, saturation, lumiere = _vers_hsl(couleur)
  lumiere = lumiere * (lum_mod if lum_mod is not None else 1)
  lumiere = min(1.0, lumiere + (lum_off or 0))
  couleur = _vers_rgb(teinte, saturation, lumiere)
 clair, sombre = part("tint"), part("shade")
 if clair is not None:
  couleur = tuple(round(c * clair + 255 * (1 - clair)) for c in couleur)
 if sombre is not None:
  couleur = tuple(round(c * sombre) for c in couleur)
 return couleur


def resoudre_couleur(noeud, theme):
 if noeud is None:
  return None
 balise = noeud.tag.split("}")[-1]
 if balise == "srgbClr":
  base = _rgb(noeud.get("val"))
 elif balise == "schemeClr":
  slug = noeud.get("val")
  base = theme.get(ALIAS.get(slug, slug))
 else:
  return None
 return _transformer(base, noeud) if base else None


def _premiere_couleur(conteneur, theme):
 if conteneur is None:
  return None
 for balise in ("srgbClr", "schemeClr"):
  trouve = conteneur.find(A + balise)
  if trouve is not None:
   return resoudre_couleur(trouve, theme)
 return None


def fonds_de_forme(forme, theme):
 spPr = forme.find(P + "spPr")
 if spPr is None:
  return []
 aplat = spPr.find(A + "solidFill")
 if aplat is not None:
  couleur = _premiere_couleur(aplat, theme)
  return [couleur] if couleur else []
 degrade = spPr.find(A + "gradFill")
 if degrade is not None:
  arrets = degrade.find(A + "gsLst")
  couleurs = [_premiere_couleur(arret, theme)
     for arret in (arrets if arrets is not None else [])]
  return [c for c in couleurs if c]
 return []


def _cadres_du_layout(archive, nom_slide):
 rels = "ppt/slides/_rels/" + os.path.basename(nom_slide) + ".rels"
 try:
  racine = ET.fromstring(archive.read(rels))
 except KeyError:
  return {}
 cible = None
 for rel in racine:
  if rel.get("Type", "").endswith("/slideLayout"):
   cible = os.path.normpath(
    os.path.join("ppt/slides", rel.get("Target"))).replace(os.sep, "/")
 if not cible:
  return {}
 try:
  layout = ET.fromstring(archive.read(cible))
 except KeyError:
  return {}
 cadres = {}
 for forme in layout.iter(P + "sp"):
  cadre = _cadre(forme)
  ph = _placeholder(forme)
  if ph is not None and cadre:
   cadres[ph.get("idx", "0")] = cadre
 return cadres


def _placeholder(forme):
 nv = forme.find(P + "nvSpPr")
 nvPr = nv.find(P + "nvPr") if nv is not None else None
 return nvPr.find(P + "ph") if nvPr is not None else None


def _cadre_resolu(forme, cadres_layout):
 cadre = _cadre(forme)
 if cadre:
  return cadre
 ph = _placeholder(forme)
 return cadres_layout.get(ph.get("idx", "0")) if ph is not None else None


def _cadre(forme):
 spPr = forme.find(P + "spPr")
 xfrm = spPr.find(A + "xfrm") if spPr is not None else None
 if xfrm is None:
  return None
 origine, taille = xfrm.find(A + "off"), xfrm.find(A + "ext")
 if origine is None or taille is None:
  return None
 x, y = int(origine.get("x")), int(origine.get("y"))
 return x, y, x + int(taille.get("cx")), y + int(taille.get("cy"))


def _polygone(forme, cadre):
 spPr = forme.find(P + "spPr")
 geom = spPr.find(A + "custGeom") if spPr is not None else None
 if geom is None or cadre is None:
  return None
 x0, y0, x1, y1 = cadre
 sommets = []
 for chemin in geom.iter(A + "path"):
  w, h = float(chemin.get("w") or 0), float(chemin.get("h") or 0)
  if not w or not h:
   continue
  for noeud in chemin:
   pts = list(noeud.iter(A + "pt"))
   if not pts:
    continue
   pt = pts[-1]
   sommets.append((x0 + float(pt.get("x")) / w * (x1 - x0),
       y0 + float(pt.get("y")) / h * (y1 - y0)))
 return sommets if len(sommets) >= 3 else None


def _dans_polygone(px, py, sommets):
 dedans = False
 n = len(sommets)
 for i in range(n):
  ax, ay = sommets[i]; bx, by = sommets[(i + 1) % n]
  if (ay > py) != (by > py):
   xi = ax + (py - ay) * (bx - ax) / (by - ay)
   if px < xi:
    dedans = not dedans
 return dedans


def _fonds_sous(cadre, fonds):
 if cadre is None:
  return []
 x0, y0, x1, y1 = cadre
 teintes = []
 for i in range(5):
  for j in range(3):
   px = x0 + (x1 - x0) * (0.2 + 0.6 * (i + 0.5) / 5)
   py = y0 + (y1 - y0) * (0.25 + 0.5 * (j + 0.5) / 3)
   dessus = None
   for entree in fonds:
    (fx0, fy0, fx1, fy1), couleurs = entree[0], entree[1]
    poly = entree[2] if len(entree) > 2 else None
    if fx0 <= px <= fx1 and fy0 <= py <= fy1 and (poly is None or _dans_polygone(px, py, poly)):
     dessus = couleurs
   for teinte in (dessus or [BLANC]):
    if teinte not in teintes:
     teintes.append(teinte)
 return teintes


def _seuil(points, gras):
 return 3.0 if points >= 18 or (points >= 14 and gras) else 4.5


def controler(fichier):
 archive = zipfile.ZipFile(fichier)
 theme = charger_theme(archive)
 noms = sorted(n for n in archive.namelist()
    if re.match(r"ppt/slides/slide\d+\.xml$", n))
 anomalies = []
 mesures = 0

 for nom in noms:
  racine = ET.fromstring(archive.read(nom))
  formes = list(racine.iter(P + "sp"))
  cadres_layout = _cadres_du_layout(archive, nom)
  fonds = [(_cadre_resolu(f, cadres_layout), fonds_de_forme(f, theme), f)
    for f in formes]
  fonds = [(cadre, teintes, _polygone(f, cadre)) for cadre, teintes, f in fonds if cadre and teintes]
  for forme in formes:
   arriere = (fonds_de_forme(forme, theme)
     or _fonds_sous(_cadre_resolu(forme, cadres_layout), fonds)
     or [BLANC])
   for paragraphe in forme.iter(A + "p"):
    for passage in paragraphe.iter(A + "r"):
     proprietes = passage.find(A + "rPr")
     if proprietes is None:
      continue
     remplissage = proprietes.find(A + "solidFill")
     teinte = _premiere_couleur(remplissage, theme)
     if teinte is None:
      continue
     texte = passage.find(A + "t")
     contenu = (texte.text or "") if texte is not None else ""
     if not contenu.strip():
      continue
     if not any(c.isalnum() for c in contenu):
      continue
     points = int(proprietes.get("sz", 1800)) / 100
     gras = proprietes.get("b") == "1"
     mesures += 1
     rapport = min(contraste(teinte, fond) for fond in arriere)
     exige = _seuil(points, gras)
     if rapport < exige:
      anomalies.append(
       f"{posixpath.basename(nom)} : {rapport:.2f}:1 pour "
       f"{exige}:1 exiges ({points:.0f} pt) - "
       f"{contenu.strip()[:44]!r}")

 for nom in noms:
  racine = ET.fromstring(archive.read(nom))
  for cellule in racine.iter(A + "tc"):
   tcpr = cellule.find(A + "tcPr")
   fond = _premiere_couleur(tcpr.find(A + "solidFill"), theme) if tcpr is not None \
    and tcpr.find(A + "solidFill") is not None else None
   arriere = [fond or BLANC]
   for passage in cellule.iter(A + "r"):
    proprietes = passage.find(A + "rPr")
    if proprietes is None or proprietes.find(A + "solidFill") is None:
     continue
    teinte = _premiere_couleur(proprietes.find(A + "solidFill"), theme)
    texte = passage.find(A + "t")
    contenu = (texte.text or "") if texte is not None else ""
    if teinte is None or not any(c.isalnum() for c in contenu):
     continue
    points = int(proprietes.get("sz", 1800)) / 100
    exige = _seuil(points, proprietes.get("b") == "1")
    mesures += 1
    rapport = min(contraste(teinte, f) for f in arriere)
    if rapport < exige:
     anomalies.append(f"{posixpath.basename(nom)} (tableau) : {rapport:.2f}:1 pour "
         f"{exige}:1 exiges ({points:.0f} pt) - {contenu.strip()[:44]!r}")

 print(f"== Contraste : {posixpath.basename(fichier)} ==")
 if not anomalies:
  print(f"PASS — {mesures} passages mesures, tous au-dessus du seuil.")
  return 0
 for ligne in anomalies:
  print(f"FAIL — {ligne}")
 print("Assombrir la couleur du texte, ou eclaircir son fond.")
 return 1


if __name__ == "__main__":
 sys.exit(controler(sys.argv[1]))
