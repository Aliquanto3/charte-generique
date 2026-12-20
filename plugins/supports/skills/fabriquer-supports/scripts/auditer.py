#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit d'un PowerPoint existant, en lecture seule : un rapport, aucun fichier modifié.

    python atelier.py auditer support.pptx [-o rapport.md]

Le fichier est copié dans un dossier de travail et tout se fait sur la copie. Le rapport classe les
constats en quatre rubriques : bloquant, à corriger, remarques, non vérifié. Il reprend les contrôles de
la porte de livraison et ajoute ce qui compte avant de diffuser un support qu'on n'a pas produit : notes
du présentateur, commentaires, slides masquées, zones laissées à remplir, polices hors charte.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys

os.environ.setdefault("PYTHONIOENCODING", "utf-8")  # sorties des scripts enfants en UTF-8, y compris sous Windows

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from positions import annoter

BLOQUANT, CORRIGER, REMARQUE = "Bloquant", "À corriger", "Remarques"
PORTE = [
 ("validate_ooxml.py", BLOQUANT, "Fichier abîmé : PowerPoint proposera de le réparer à l'ouverture"),
 ("validate_cardinalite.py", BLOQUANT, "Fichier abîmé : une partie est référencée deux fois"),
 ("validate_rids.py", BLOQUANT, "Fichier abîmé : une relation interne désigne le mauvais objet"),
 ("validate_amorces.py", BLOQUANT, "Texte d'amorce du modèle resté sur une slide"),
 ("validate_contraste.py", CORRIGER, "Texte peu lisible : contraste sous le seuil"),
 ("validate_accents.py", CORRIGER, "Français écrit sans ses accents"),
 ("validate_proprietes.py", CORRIGER, "Propriétés du fichier : ce qui s'affiche chez le destinataire"),
 ("validate_liens.py", REMARQUE, "Liens à vérifier"),
 ("validate_rendu.py", CORRIGER, "Mise en page : à confirmer sur le rendu de la slide"),
]
A_REMPLIR = re.compile(r"\[(?:X+|à compléter|a completer|to be completed|[A-ZÀ-Ý][A-ZÀ-Ý0-9 _’'-]{2,})\]|<[^<>\n]{3,40}>|\bX{3,}\b|lorem ipsum|\?\?\?", re.I)
ETIQUETTES = re.compile(r"^\s*(?:UPDATED?|NEW|TBC|TBD|TODO|DRAFT|WIP|BROUILLON|À COMPLÉTER|A COMPLETER|À MAJ|A MAJ)\s*$")


def empreinte(chemin):
 with open(chemin, "rb") as flux:
  return hashlib.md5(flux.read()).hexdigest()


class Constats:

 def __init__(self):
  self.lignes = {BLOQUANT: {}, CORRIGER: {}, REMARQUE: {}}
  self.masquees = set()

 def ajouter(self, rubrique, nature, slide=None, exemple=None):
  fiche = self.lignes[rubrique].setdefault(nature, {"slides": {}, "exemples": []})
  fiche["slides"][slide] = fiche["slides"].get(slide, 0) + 1
  if exemple and exemple not in fiche["exemples"] and len(fiche["exemples"]) < 2:
   fiche["exemples"].append(exemple)

 def texte(self, rubrique):
  sortie = []
  for nature, fiche in sorted(self.lignes[rubrique].items(), key=lambda kv: -sum(kv[1]["slides"].values())):
   total = sum(fiche["slides"].values())
   slides = sorted(k for k in fiche["slides"] if k is not None)
   ou = ""
   if slides:
    detail = [f"{n}{' (masquée)' if n in self.masquees else ''}" + (f" : {fiche['slides'][n]}" if fiche["slides"][n] > 1 else "")
      for n in slides[:14]]
    ou = (f" Slide{'s' if len(slides) > 1 else ''} " + ", ".join(detail) + (f" et {len(slides) - 14} autres" if len(slides) > 14 else "") + ".")
   exemples = (" Exemple" + ("s" if len(fiche["exemples"]) > 1 else "") + " : " + " ; ".join(fiche["exemples"]) + ".") if fiche["exemples"] else ""
   sortie.append(f"- **{nature}**" + (f" ({total} fois)" if total > 1 else "") + f".{ou}{exemples}")
  return sortie or ["- Rien."]

 def nombre(self, rubrique):
  return len(self.lignes[rubrique])


def propre(texte):
 texte = re.sub(r"\s*\(boite\(\).*?\)|\s*-\s*le rentrer dans le cadre.*$|\s*:\s*regenerer.*$|\s*-\s*decrire l'image.*$", "", texte)
 texte = re.sub(r"^(?:FAIL|WARN)\s*[-—]?\s*|^[-—]\s*|slide \d+ \(slide\d+\.xml\)\s*:\s*|slide \d+\s*:\s*", "", texte.strip())
 for a, b in ((" exiges ", " exigés "), ("a cheval", "à cheval"), ("deborde", "déborde"), ("masquee", "masquée"), ("superpose", "superposé")):
  texte = texte.replace(a, b)
 return re.sub(r"'([^']{2,})'", r"« \1 »", texte).strip()


def porte(copie, constats, non_verifie):
 amorces = set()
 for script, rubrique, sens in PORTE:
  commande = [sys.executable, os.path.join(ICI, script), copie] + (["--planche"] if script == "validate_rendu.py" else [])
  r = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace")
  if r.returncode not in (0, 1):
   non_verifie.append(f"{sens.split(' :')[0]} : le contrôle n'a pas pu tourner ({(r.stderr.strip().splitlines() or ['erreur'])[-1][:120]})")
   continue
  formes = []
  for brute in r.stdout.splitlines():
   ligne = annoter(brute.strip(), copie)
   if "police de charte absente" in ligne:
    non_verifie.append("Retours à la ligne exacts : le rendu a été fait avec une police de substitution, PowerPoint peut couper autrement")
   if not ligne.startswith(("FAIL", "WARN", "- ")):
    continue
   m = re.search(r"slide (\d+)", ligne)
   slide = int(m.group(1)) if m else None
   detail = propre(ligne)
   if script == "validate_amorces.py":
    if "texte alternatif" in ligne:
     constats.ajouter(CORRIGER, "Image sans texte alternatif : un lecteur d'écran ne peut pas la décrire", slide)
    else:
     amorces.update(re.findall(r"[a-zà-ÿ]+", detail.lower()))
     constats.ajouter(BLOQUANT, "Texte d'exemple du modèle resté sur une slide", slide, detail if len(detail) <= 62 else detail[:60].rstrip() + "… »")
   elif script == "validate_contraste.py":
    constats.ajouter(CORRIGER, "Texte peu lisible : contraste sous le seuil d'accessibilité", slide, detail[:80].replace(" - «", " : «").replace(".", ",", 2) if "pour" in detail else None)
   elif script == "validate_accents.py":
    m = re.match(r"-\s*(\S+) x(\d+) -> (\S+)", ligne)
    if m:
     formes.append((m.group(1), int(m.group(2)), m.group(3)))
   elif script == "validate_rendu.py":
    familles = (("a cheval", "Texte à cheval sur le bord d'un cadre"), ("chevauchement", "Deux éléments qui se chevauchent"),
       ("hors de son cadre", "Texte qui déborde de son cadre"), ("recouverte a", "Image recouverte par une autre forme"),
       ("hors de la slide", "Élément qui sort de la slide"), ("bord bas de la slide", "Contenu au ras du bord bas de la slide"),
       ("couverte a", "Slide peu remplie"), ("traverse par un trait", "Libellé traversé par un trait"))
    nature = next((nom for cle, nom in familles if cle in ligne), None)
    if nature == "Slide peu remplie":
     constats.ajouter(REMARQUE, nature, slide)
    else:
     constats.ajouter(CORRIGER if r.returncode == 1 else REMARQUE, (nature or "Mise en page : " + re.sub(r"« .*? »", "…", detail)[:70]) + " (à confirmer sur le rendu)",
         slide, None if nature else detail[:80])
   elif r.returncode == 1 or rubrique == REMARQUE:
    constats.ajouter(rubrique, f"{sens}", slide, detail[:160])
  formes = [f for f in formes if f[0].lower() not in amorces]
  if formes:
   constats.ajouter(CORRIGER, f"Français écrit sans ses accents, {sum(f[1] for f in formes)} mot(s). Un mot anglais ou un terme de métier peut y figurer à tort",
       None, ", ".join(f"{a} → {c}" + (f" ×{n}" if n > 1 else "") for a, n, c in formes[:14]))


def diffusion(copie, constats, non_verifie):
 from pptx import Presentation
 from pptx.oxml.ns import qn
 prs = Presentation(copie)
 if len(prs.slide_masters) > 1:
  constats.ajouter(CORRIGER, f"{len(prs.slide_masters)} masques dans le fichier : un support à la charte n'en a qu'un. Des slides ont été collées en gardant leur mise en forme d'origine")
 try:
  import charte
  admises = {str(x).lower().split()[0] for x in [charte.POLICE_TITRES, charte.POLICE_CORPS, *charte.ALIAS_RENDU]}
 except Exception:
  admises = set()
  non_verifie.append("Polices : la charte n'a pas pu être lue")
 notes = []
 for n, slide in enumerate(prs.slides, 1):
  if slide.element.get("show") == "0":
   constats.masquees.add(n)
  if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None and slide.notes_slide.notes_text_frame.text.strip():
   notes.append(n)
  for relation in slide.part.rels.values():
   if "omment" in relation.reltype and not relation.is_external and "Author" not in relation.reltype:
    try:
     extrait = " / ".join(re.findall(r"<a:t>(.*?)</a:t>", relation.target_part.blob.decode("utf-8", "replace"))[:2])[:140]
    except Exception:
     extrait = ""
    constats.ajouter(CORRIGER, "Commentaire de relecture resté dans le fichier : il part avec lui", n, f"« {extrait} »" if extrait else None)
  for forme in slide.shapes:
   if not forme.has_text_frame:
    continue
   texte = forme.text_frame.text
   if ETIQUETTES.match(texte):
    constats.ajouter(BLOQUANT, "Étiquette de travail restée sur une slide", n, f"« {texte.strip()} »")
   for m in A_REMPLIR.finditer(texte):
    constats.ajouter(CORRIGER, "Zone laissée à remplir", n, f"« {m.group(0)[:40]} »")
   for run in (r for p in forme.text_frame.paragraphs for r in p.runs):
    rpr = run._r.find(qn("a:rPr"))
    latin = rpr.find(qn("a:latin")) if rpr is not None else None
    police = (latin.get("typeface") or "").strip() if latin is not None else ""
    if police and not police.startswith("+") and admises and police.lower().split()[0] not in admises:
     constats.ajouter(CORRIGER, f"Police hors charte « {police} »", n)
    if run.font.size is not None and run.font.size.pt < 9 and len(run.text.strip()) > 80:
     constats.ajouter(CORRIGER, "Paragraphe de plus de 80 caractères sous 9 pt : raccourcir plutôt que réduire", n)
 if notes:
  constats.ajouter(REMARQUE, f"Notes du présentateur sur {len(notes)} slide(s) ({', '.join(map(str, notes[:15]))}) : elles partent avec le fichier. Les relire ou les retirer avant diffusion")
 if constats.masquees:
  constats.ajouter(REMARQUE, f"Slides masquées : {', '.join(map(str, sorted(constats.masquees)))}. Elles restent lisibles par le destinataire ; les supprimer plutôt que les masquer si elles ne doivent pas partir")
 non_verifie += [
  "Droit de citer : noms de clients, logos et chiffres confidentiels ne se détectent pas. À relire par l'auteur",
  "Fond : exactitude des chiffres, cohérence des titres entre eux, une idée par slide",
  "Charte au-delà des polices et du masque : couleurs, pictogrammes, place du logo",
 ]
 return len(prs.slides)


def rapport(fichier, constats, non_verifie, dossier, nombre):
 masquees = f", dont {len(constats.masquees)} masquée(s)" if constats.masquees else ""
 lignes = [f"# Audit de {os.path.basename(fichier)} : {constats.nombre(BLOQUANT)} constat(s) bloquant(s), {constats.nombre(CORRIGER)} à corriger, {constats.nombre(REMARQUE)} remarque(s)", "",
   f"{nombre} slides{masquees}. Le fichier n'a pas été modifié. Un constat compte une fois par nature ; le nombre",
   "d'occurrences et les slides concernées suivent. Les constats de mise en page se confirment sur le rendu :",
   f"`{dossier}`.", ""]
 for rubrique in (BLOQUANT, CORRIGER, REMARQUE):
  lignes += [f"## {rubrique}", ""] + constats.texte(rubrique) + [""]
 lignes += ["## Non vérifié", ""] + [f"- {c}" for c in dict.fromkeys(non_verifie)] + [""]
 return "\n".join(lignes)


def auditer(fichier, sortie=None):
 if not os.path.exists(fichier):
  sys.exit(f"fichier introuvable : {fichier}")
 fichier = os.path.abspath(fichier)
 avant = empreinte(fichier)
 base = os.path.splitext(os.path.abspath(sortie))[0] if sortie else os.path.join(os.getcwd(), os.path.splitext(os.path.basename(fichier))[0] + "-audit")
 dossier = base + "_travail"
 os.makedirs(dossier, exist_ok=True)
 copie = os.path.join(dossier, "copie.pptx")
 shutil.copyfile(fichier, copie)
 constats, non_verifie, nombre = Constats(), [], "?"
 try:
  from pptx import Presentation
  constats.masquees = {n for n, sl in enumerate(Presentation(copie).slides, 1) if sl.element.get("show") == "0"}
 except Exception:
  pass
 porte(copie, constats, non_verifie)
 try:
  nombre = diffusion(copie, constats, non_verifie)
 except Exception as erreur:
  non_verifie.append(f"Notes, commentaires, polices et zones à remplir : lecture impossible ({str(erreur)[:100]})")
 texte = rapport(fichier, constats, non_verifie, os.path.join(dossier, "copie_rendu"), nombre)
 chemin = base + ".md"
 with open(chemin, "w", encoding="utf-8") as flux:
  flux.write(texte)
 print(texte)
 print(f"rapport : {chemin}")
 if empreinte(fichier) != avant:
  sys.exit("ÉCHEC : le fichier audité a changé pendant l'audit. Ne pas se fier au rapport.")
 print("fichier audité inchangé (empreinte vérifiée)")


if __name__ == "__main__":
 if len(sys.argv) < 2:
  sys.exit(__doc__)
 auditer(sys.argv[1], sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "-o" else None)
