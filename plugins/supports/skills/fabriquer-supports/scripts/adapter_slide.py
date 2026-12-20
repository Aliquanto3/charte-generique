#!/usr/bin/env python3
"""Adapte les textes d'une slide existante sans la reconstruire.

Cas d'usage : cibler un CV sur une mission, mettre à jour une slide d'atouts ou une
référence reprise de SharePoint. La slide garde sa mise en page, ses images et sa
mise en forme ; seuls les textes désignés changent. C'est l'inverse du clonage
d'un pattern, dont les budgets de caractères font perdre la matière d'un vrai CV.

  # 1. Choisir la slide (langue, titre, volume de texte)
  python adapter_slide.py lister cv.pptx

  # 2. Extraire les blocs de texte de la slide retenue
  python adapter_slide.py extraire cv.pptx --slide 1 -o textes.json

  # 3. Écrire modifs.json (voir reference/adapter-une-slide.md), puis appliquer
  python adapter_slide.py appliquer cv.pptx --slide 1 modifs.json -o cv_adapte.pptx

  # 4. Contrôler : seuls les défauts absents de la source comptent
  python adapter_slide.py controler cv.pptx cv_adapte.pptx --slide 1

La sortie est un fichier d'une seule slide. Le journal compare la matière avant et
après, bloc par bloc : tout avertissement se lit et se traite avant livraison.
"""
import argparse
import copy
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"a": A}
EMU = 914400
IGNORES = {PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE}
MOTS_FR = set("le la les des du une un et est pour dans sur avec au aux en de d'un qui que".split())
MOTS_EN = set("the of and for with in on to a an is as by at from that this".split())
TOLERANCE_HAUSSE = 0.15
SEUIL_PERTE = 0.30


def q(nom):
 return "{%s}%s" % (A, nom)


def _formes(shapes, dans_groupe=False):
 for sh in shapes:
  if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
   yield from _formes(sh.shapes, True)
   continue
  if not getattr(sh, "has_text_frame", False) or not sh.text_frame.text.strip():
   continue
  if sh.is_placeholder and sh.placeholder_format.type in IGNORES:
   continue
  yield sh, dans_groupe


def _signature(rpr):
 if rpr is None:
  return ()
 attrs = tuple(sorted((k, v) for k, v in rpr.attrib.items()
      if k in ("b", "i", "u", "sz", "cap", "strike", "baseline")))
 couleur = ""
 plein = rpr.find("a:solidFill", NS)
 if plein is not None and len(plein):
  c = plein[0]
  couleur = c.get("val") or ""
 police = ""
 latin = rpr.find("a:latin", NS)
 if latin is not None:
  police = latin.get("typeface") or ""
 lien = "lien" if rpr.find("a:hlinkClick", NS) is not None else ""
 return attrs + (("couleur", couleur), ("police", police), ("lien", lien))


def _decrire(sig):
 d = dict(sig)
 mots = []
 if d.get("b") == "1":
  mots.append("gras")
 if d.get("i") == "1":
  mots.append("italique")
 if d.get("u") and d.get("u") != "none":
  mots.append("souligné")
 if d.get("sz"):
  mots.append("%g pt" % (int(d["sz"]) / 100))
 if d.get("couleur"):
  mots.append("couleur " + d["couleur"])
 if d.get("lien"):
  mots.append("lien")
 return ", ".join(mots) or "normal"


def _styles(sh):
 styles, ordre = {}, []
 for r in sh._element.txBody.iter(q("r")):
  sig = _signature(r.find("a:rPr", NS))
  if sig not in styles:
   styles[sig] = r.find("a:rPr", NS)
   ordre.append(sig)
 lettres = {sig: chr(ord("a") + i) if i < 26 else "s%d" % i for i, sig in enumerate(ordre)}
 return styles, lettres


def _segments(p, lettres):
 segs = []
 for enfant in p:
  if enfant.tag == q("r"):
   lettre = lettres.get(_signature(enfant.find("a:rPr", NS)), "a")
   texte = "".join(t.text or "" for t in enfant.iter(q("t")))
  elif enfant.tag == q("br"):
   lettre, texte = (segs[-1][0] if segs else "a"), "\n"
  elif enfant.tag == q("fld"):
   lettre, texte = (segs[-1][0] if segs else "a"), "".join(t.text or "" for t in enfant.iter(q("t")))
  else:
   continue
  if segs and segs[-1][0] == lettre:
   segs[-1][1] += texte
  else:
   segs.append([lettre, texte])
 return segs


def _puce(p):
 ppr = p.find("a:pPr", NS)
 if ppr is None:
  return None
 if ppr.find("a:buNone", NS) is not None:
  return False
 if ppr.find("a:buChar", NS) is not None or ppr.find("a:buAutoNum", NS) is not None:
  return True
 return None


def _taille_pt(sh):
 tailles = [int(r.get("sz")) for r in sh._element.txBody.iter(q("rPr")) if r.get("sz")]
 return (statistics.median(tailles) / 100) if tailles else 12.0


def _lignes(paragraphes, par_ligne):
 return sum(max(1, -(-len(m) // par_ligne)) for texte in paragraphes for m in (texte.split("\n") or [""]))


def _calibrer(pile, avant):
 h_ligne = 1.2 * statistics.median(_taille_pt(sh) for sh in pile) / 72
 donnees = [(avant[sh.shape_id]["textes"], avant[sh.shape_id]["hauteur"] / EMU) for sh in pile]
 meilleur = None
 for centieme in range(0, 31, 2):
  cst = centieme / 100
  vrais = [max(1, round((h - cst) / h_ligne)) for _, h in donnees]
  for par_ligne in range(50, 240, 2):
   estimes = [_lignes(t, par_ligne) for t, _ in donnees]
   score = (sum(e == v for e, v in zip(estimes, vrais)), -sum(abs(e - v) for e, v in zip(estimes, vrais)))
   if meilleur is None or score > meilleur[0]:
    meilleur = (score, par_ligne)
 return meilleur[1], h_ligne


def _textes(sh):
 return ["".join(t.text or "" for t in p.iter(q("t"))) for p in sh._element.txBody.findall("a:p", NS)]


def _auto(sh):
 return sh._element.txBody.find("a:bodyPr/a:spAutoFit", NS) is not None


def _piles(formes):
 colonnes = []
 for sh, groupe in formes:
  if groupe or sh.is_placeholder or not _auto(sh):
   continue
  for col in colonnes:
   ref = col[0]
   if abs(sh.left - ref.left) <= 0.1 * EMU and abs(sh.width - ref.width) <= 0.1 * EMU:
    col.append(sh)
    break
  else:
   colonnes.append([sh])
 return [sorted(v, key=lambda s: s.top) for v in colonnes if len(v) >= 3]


def _langue(texte):
 mots = re.findall(r"[a-zà-ÿ']+", texte.lower())
 fr, en = sum(m in MOTS_FR for m in mots), sum(m in MOTS_EN for m in mots)
 return "français" if fr >= en else "anglais"


def lister(chemin):
 prs = Presentation(chemin)
 res = []
 for i, s in enumerate(prs.slides, 1):
  blocs = list(_formes(s.shapes))
  texte = " ".join(sh.text_frame.text for sh, _ in blocs)
  titre = s.shapes.title.text_frame.text.strip() if s.shapes.title is not None and s.shapes.title.has_text_frame else ""
  res.append({"slide": i, "titre": titre, "langue": _langue(texte), "blocs": len(blocs),
     "caracteres": len(texte), "masquee": s._element.get("show") == "0"})
 return {"fichier": chemin, "slides": res}


def extraire(chemin, numero):
 prs = Presentation(chemin)
 s = prs.slides[numero - 1]
 formes = list(_formes(s.shapes))
 piles = _piles(formes)
 rang = {sh.shape_id: (k, j) for k, pile in enumerate(piles) for j, sh in enumerate(pile)}
 blocs = []
 for sh, groupe in sorted(formes, key=lambda f: (round(f[0].left / EMU, 1), f[0].top)):
  styles, lettres = _styles(sh)
  paras = []
  for i, p in enumerate(sh._element.txBody.findall("a:p", NS)):
   segs = _segments(p, lettres)
   if not segs:
    paras.append({"p": i, "vide": True})
    continue
   d = {"p": i, "segments": segs}
   ppr = p.find("a:pPr", NS)
   if ppr is not None and ppr.get("lvl"):
    d["niveau"] = int(ppr.get("lvl"))
   if _puce(p) is not None:
    d["puce"] = _puce(p)
   paras.append(d)
  bloc = {"id": sh.shape_id, "nom": sh.name,
    "position_po": [round(v / EMU, 2) for v in (sh.left, sh.top, sh.width, sh.height)],
    "caracteres": len(sh.text_frame.text),
    "styles": {lettres[sig]: _decrire(sig) for sig in styles},
    "paragraphes": paras}
  if sh.is_placeholder and sh.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
   bloc["role"] = "titre"
  if sh.shape_id in rang:
   bloc["pile"] = {"numero": rang[sh.shape_id][0] + 1, "rang": rang[sh.shape_id][1] + 1}
  if groupe:
   bloc["dans_groupe"] = True
  blocs.append(bloc)
 return {"fichier": chemin, "slide": numero, "langue": _langue(" ".join(sh.text_frame.text for sh, _ in formes)),
   "piles": [[sh.shape_id for sh in pile] for pile in piles],
   "caracteres_total": sum(b["caracteres"] for b in blocs), "blocs": blocs}


def _run(texte, rpr_modele):
 r = etree.SubElement(etree.Element("x"), q("r"))
 if rpr_modele is not None:
  rpr = copy.deepcopy(rpr_modele)
  for attr in ("err", "dirty"):
   rpr.attrib.pop(attr, None)
  r.append(rpr)
 t = etree.SubElement(r, q("t"))
 t.text = texte
 return r


def _paragraphe(spec, originaux, styles, lettres, journal, ident):
 if "garder" in spec:
  return copy.deepcopy(originaux[spec["garder"]])
 modele = originaux[min(spec.get("modele", 0), len(originaux) - 1)]
 p = etree.Element(q("p"))
 ppr = modele.find("a:pPr", NS)
 if ppr is not None:
  p.append(copy.deepcopy(ppr))
 par_lettre = {v: styles[k] for k, v in lettres.items()}
 premier = modele.find("a:r/a:rPr", NS)
 segs = spec.get("segments")
 if segs is None:
  segs = [[None, spec.get("texte", "")]]
 for lettre, texte in segs:
  if lettre is not None and lettre not in par_lettre:
   journal.append(f"WARN - bloc {ident} : style « {lettre} » inconnu, style du paragraphe modèle utilisé")
  rpr = par_lettre.get(lettre, premier) if lettre is not None else premier
  morceaux = texte.split("\n")
  for k, morceau in enumerate(morceaux):
   if k:
    etree.SubElement(p, q("br"))
   if morceau:
    p.append(_run(morceau, rpr))
 fin = modele.find("a:endParaRPr", NS)
 if fin is not None:
  p.append(copy.deepcopy(fin))
 return p


def _reecrire(sh, specs, journal):
 corps = sh._element.txBody
 originaux = corps.findall("a:p", NS)
 styles, lettres = _styles(sh)
 nouveaux = [_paragraphe(s if isinstance(s, dict) else {"texte": s, "modele": i}, originaux, styles, lettres,
       journal, sh.shape_id) for i, s in enumerate(specs)]
 for p in originaux:
  corps.remove(p)
 for p in nouveaux:
  corps.append(p)


def _restacker(pile, ordre, supprimes, avant, journal, hauteur_slide):
 restants = [sh for sh in pile if sh.shape_id not in supprimes]
 if ordre:
  par_id = {sh.shape_id: sh for sh in restants}
  inconnus = [i for i in ordre if i not in par_id]
  if inconnus or set(ordre) != set(par_id):
   journal.append(f"WARN - ordre ignoré pour la pile {[s.shape_id for s in pile]} : il doit lister "
      f"exactement les blocs conservés {sorted(par_id)}")
  else:
   restants = [par_id[i] for i in ordre]
 hauts = sorted(pile, key=lambda s: s.top)
 ecarts = [b.top - (a.top + a.height) for a, b in zip(hauts, hauts[1:])]
 ecart = int(statistics.median(ecarts)) if ecarts else 0
 y = hauts[0].top
 par_ligne, h_ligne = _calibrer(pile, avant)
 prudent = max(10, int(par_ligne * 0.93))
 for sh in restants:
  ancien = avant[sh.shape_id]
  avant_l = _lignes(ancien["textes"], par_ligne)
  apres_l = sum(_lignes([t], par_ligne if t in ancien["textes"] else prudent) for t in _textes(sh))
  sh.height = max(int(0.2 * EMU), int(ancien["hauteur"] + (apres_l - avant_l) * h_ligne * EMU))
  sh.top = y
  y += sh.height + ecart
 bas = (y - ecart) / EMU
 limite = hauteur_slide / EMU - 0.25
 fin_origine = max(s["top"] + s["hauteur"] for s in avant.values() if s["id"] in {x.shape_id for x in pile}) / EMU
 if bas > max(limite, fin_origine + 0.05):
  journal.append(f"FAIL - la pile de blocs descend à {bas:.2f} po (limite {max(limite, fin_origine):.2f}) : "
     "raccourcir les textes de cette colonne puis réappliquer")
 return bas


def appliquer(chemin, numero, modifs, sortie):
 import importer_slides
 journal = []
 temporaire = sortie + ".tmp.pptx"
 importer_slides.amincir(chemin, temporaire, numero)
 prs = Presentation(temporaire)
 s = prs.slides[0]
 formes = list(_formes(s.shapes))
 par_id = {sh.shape_id: sh for sh, _ in formes}
 piles = _piles(formes)
 avant = {sh.shape_id: {"id": sh.shape_id, "textes": _textes(sh), "car": len(sh.text_frame.text),
      "hauteur": sh.height, "top": sh.top, "nom": sh.name} for sh, _ in formes}
 supprimes = set(modifs.get("supprimer") or [])
 for ident in supprimes:
  if ident in par_id:
   sh = par_id[ident]
   sh._element.getparent().remove(sh._element)
   journal.append(f"WARN - bloc {ident} supprimé ({avant[ident]['car']} caractères : « "
      f"{avant[ident]['textes'][0][:50]} ») : à faire seulement si l'utilisateur l'a demandé, et à lui dire")
 touches = set()
 for bloc in modifs.get("blocs") or []:
  ident = bloc.get("id")
  if ident not in par_id or ident in supprimes:
   journal.append(f"WARN - bloc {ident} introuvable sur la slide : modification ignorée")
   continue
  _reecrire(par_id[ident], bloc.get("paragraphes") or [], journal)
  touches.add(ident)
 en_pile = {sh.shape_id for pile in piles for sh in pile}
 for ident in sorted(touches):
  a, n = avant[ident]["car"], len(par_id[ident].text_frame.text)
  ecart = (n - a) / a if a else 0
  ligne = f"bloc {ident} ({avant[ident]['nom']}) : {a} -> {n} caractères ({ecart:+.0%})"
  if ecart < -SEUIL_PERTE:
   journal.append(f"WARN - {ligne} : matière retirée, à justifier auprès de l'utilisateur")
  elif ecart > TOLERANCE_HAUSSE and ident not in en_pile:
   journal.append(f"WARN - {ligne} : cadre de taille fixe, risque de débordement, raccourcir ou vérifier au rendu")
  else:
   journal.append(f"INFO - {ligne}")
 ordres = modifs.get("ordre") or []
 if ordres and not isinstance(ordres[0], list):
  ordres = [ordres]
 for pile in piles:
  ids = {sh.shape_id for sh in pile}
  if not (ids & (touches | supprimes)) and not any(set(o) & ids for o in ordres):
   continue
  ordre = next((o for o in ordres if set(o) & ids), None)
  _restacker(pile, ordre, supprimes, avant, journal, prs.slide_height)
 prs.save(sortie)
 os.remove(temporaire)
 total_avant = sum(v["car"] for v in avant.values())
 total_apres = sum(len(sh.text_frame.text) for sh, _ in _formes(Presentation(sortie).slides[0].shapes))
 journal.append(f"INFO - matière de la slide : {total_avant} -> {total_apres} caractères "
    f"({(total_apres - total_avant) / total_avant:+.0%})")
 if total_apres < total_avant * (1 - 0.15):
  journal.append("WARN - la slide a perdu plus de 15 % de sa matière : une adaptation reformule et "
     "réordonne, elle ne résume pas. Rétablir le contenu ou le justifier.")
 non_touches = [i for i in avant if i not in touches and i not in supprimes]
 journal.append(f"INFO - {len(touches)} bloc(s) modifié(s), {len(non_touches)} inchangé(s), {len(supprimes)} supprimé(s)")
 return journal


def _categorie(ligne):
 if "chevauchement" in ligne:
  return "chevauchement de textes"
 if "hors de son cadre" in ligne:
  return "texte hors de son cadre"
 if "bord bas" in ligne:
  return "contenu au bord bas de la slide"
 if ":1 pour" in ligne:
  return "contraste insuffisant"
 if "sans accent" in ligne:
  return "mots sans accent"
 return re.sub(r"^.*?FAIL\W+(slide \d+\W+)?(\([^)]*\)\W+)?", "", ligne).strip()[:45]


def _defauts(fichier):
 import subprocess
 os.environ.setdefault("PYTHONIOENCODING", "utf-8")
 generer = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generer.py")
 r = subprocess.run([sys.executable, generer, "verifier", fichier, "--rendu", "--planche"],
     capture_output=True, text=True, encoding="utf-8", errors="replace")
 compte, lignes = {}, {}
 for ligne in (r.stdout + r.stderr).splitlines():
  if "FAIL" not in ligne:
   continue
  cat = _categorie(ligne)
  n = 1
  if cat == "mots sans accent":
   m = re.search(r"(\d+) mot", ligne)
   n = int(m.group(1)) if m else 1
  compte[cat] = compte.get(cat, 0) + n
  lignes.setdefault(cat, []).append(ligne.strip())
 return compte, lignes


def controler(source, sortie, numero):
 import importer_slides
 temoin = sortie + ".source.tmp.pptx"
 importer_slides.amincir(source, temoin, numero)
 avant, lignes_avant = _defauts(temoin)
 apres, lignes = _defauts(sortie)
 for reste in (temoin, temoin[:-5] + "_planche.png"):
  if os.path.exists(reste):
   os.remove(reste)
 import shutil
 shutil.rmtree(temoin[:-5] + "_rendu", ignore_errors=True)
 nouveaux = {c: n - avant.get(c, 0) for c, n in apres.items() if n > avant.get(c, 0)}
 cat = "chevauchement de textes"
 paires = lambda ls: {tuple(sorted(x[:18] for x in re.findall(r"'([^']*)'", l))) for l in ls}
 inedites = paires(lignes.get(cat, [])) - paires(lignes_avant.get(cat, []))
 if inedites and cat not in nouveaux:
  nouveaux[cat] = len(inedites)
  lignes[cat] = [l for l in lignes[cat] if tuple(sorted(x[:18] for x in re.findall(r"'([^']*)'", l))) in inedites]
 print("Défauts déjà présents dans la slide source (non corrigés, à signaler en une ligne) :")
 print("  " + (", ".join(f"{c} x{n}" for c, n in sorted(avant.items())) or "aucun"))
 if nouveaux:
  print("Défauts NOUVEAUX introduits par l'adaptation :")
  for c, n in sorted(nouveaux.items()):
   print(f"  FAIL - {c} : +{n}")
   for ligne in lignes[c][-min(n, 4):]:
    print("        " + ligne[:200])
  print("Verdict : NE PAS LIVRER. Corriger modifs.json (raccourcir, rétablir) puis réappliquer et recontrôler.")
  return 1
 planche = sortie[:-5] + "_planche.png"
 print(f"Verdict : aucun défaut nouveau, la slide adaptée peut être livrée. Regarder {planche} avant de livrer.")
 return 0


def main():
 p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
 sous = p.add_subparsers(dest="action", required=True)
 a = sous.add_parser("lister"); a.add_argument("fichier")
 b = sous.add_parser("extraire"); b.add_argument("fichier"); b.add_argument("--slide", type=int, default=1)
 b.add_argument("-o", "--sortie")
 c = sous.add_parser("appliquer"); c.add_argument("fichier"); c.add_argument("modifs")
 c.add_argument("--slide", type=int, default=1); c.add_argument("-o", "--sortie", required=True)
 d = sous.add_parser("controler"); d.add_argument("source"); d.add_argument("sortie")
 d.add_argument("--slide", type=int, default=1)
 o = p.parse_args()
 if o.action == "controler":
  sys.exit(controler(o.source, o.sortie, o.slide))
 if o.action == "lister":
  print(json.dumps(lister(o.fichier), ensure_ascii=False, indent=1))
 elif o.action == "extraire":
  res = json.dumps(extraire(o.fichier, o.slide), ensure_ascii=False, indent=1)
  if o.sortie:
   open(o.sortie, "w", encoding="utf-8").write(res)
   print(f"{o.sortie} écrit : {res.count(chr(10)) + 1} lignes")
  else:
   print(res)
 else:
  journal = appliquer(o.fichier, o.slide, json.load(open(o.modifs, encoding="utf-8")), o.sortie)
  print("\n".join(journal))
  print(f"\n{o.sortie} écrit. Contrôle obligatoire avant livraison :\n"
   f"  python scripts/adapter_slide.py controler {o.fichier} {o.sortie} --slide {o.slide}")
  if any(l.startswith("FAIL") for l in journal):
   sys.exit(1)


if __name__ == "__main__":
 main()
