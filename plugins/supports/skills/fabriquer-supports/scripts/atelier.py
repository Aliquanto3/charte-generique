#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Commande de construction d'un skill de supports : gabarits HTML déposés en formes PowerPoint, moteur du masque, contrôles.

Usage :
  python scripts/atelier.py construire plan.json -o sortie.pptx
  python scripts/atelier.py gabarits            # liste des gabarits

Le plan est celui de ce skill. Une slide qui porte `gabarit` et `contenu` est
composée ici ; toutes les autres (couverture, chapitres, tableaux, graphiques, contacts, fin)
restent produites par le moteur de ce skill, qui fournit aussi le masque et les contrôles.

Étapes de `construire` :
  1. contrôle du contenu de chaque gabarit, puis écriture de la page HTML ;
  2. mise en page par le navigateur et contrôle de capacité (rien ne déborde) ;
  3. construction du deck par le moteur (slides à gabarit posées en « Headline only ») ;
  4. dépôt des formes natives sur ces slides ;
  5. contrôles de livraison du moteur (rendu et planche compris).
"""
import argparse
import copy
import html
import json
import os
import pathlib
import re
import subprocess
import sys

os.environ.setdefault("PYTHONIOENCODING", "utf-8")  # sorties des scripts enfants en UTF-8, y compris sous Windows
import unicodedata

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
sys.path.insert(0, ICI)
import gabarits as G
import natifs as N
import patterns as P

import charte

LAYOUT_TITRE_SEUL = charte.LAYOUT_TITRE_SEUL


class Contexte:

 def __init__(self, destination):
  self.avis = []
  self.destination = destination

 def logo(self, slug, nom=None):
  # Pas de banque de logos embarquée : un logo se fournit en fichier, à la demande.
  if not os.path.isfile(str(slug)):
   self.avis.append(f"logo `{slug}` : aucun fichier fourni, la slide garde le nom en texte. Demander le fichier à l'utilisateur")
   return ""
  chemin = os.path.abspath(slug)
  return f'<img src="{html.escape(pathlib.Path(chemin).as_uri())}" alt="{html.escape(G.typo(nom or slug))}">'


def slides_portant(noeud, cle_cherchee, trouvees=None):
 trouvees = [] if trouvees is None else trouvees
 if isinstance(noeud, dict):
  if cle_cherchee in noeud and ("titre" in noeud or cle_cherchee == "gabarit"):
   trouvees.append(noeud)
  else:
   for valeur in noeud.values():
    slides_portant(valeur, cle_cherchee, trouvees)
 elif isinstance(noeud, list):
  for valeur in noeud:
   slides_portant(valeur, cle_cherchee, trouvees)
 return trouvees


def toutes_les_slides(noeud, trouvees=None):
 trouvees = [] if trouvees is None else trouvees
 if isinstance(noeud, dict):
  for k, v in noeud.items():
   if k == "slides" and isinstance(v, list):
    trouvees += [x for x in v if isinstance(x, dict)]
   else:
    toutes_les_slides(v, trouvees)
 elif isinstance(noeud, list):
  for v in noeud:
   toutes_les_slides(v, trouvees)
 return trouvees


def slides_a_gabarit(noeud):
 return slides_portant(noeud, "gabarit")


def est_propale(plan):
 if plan.get("genre") == "propale" or slides_portant(plan, "chiffrage") or slides_portant(plan, "phase"):
  return True
 return any(str(s.get("pattern")) in ("2", "3") for s in slides_portant(plan, "pattern"))


def cle(texte):
 t = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode().lower()
 return re.sub(r"[^a-z0-9]", "", t)


TECHNIQUE = re.compile(r"^https?://|^\S+@\S+$|^\S*[\\/]\S*$|\.(png|jpe?g|svg|gif|emf|wmf|webp|pptx|json)$", re.I)
INSECABLE = "\u00a0"
NOMBRES = {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10}


def insecables(texte):
 t = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", INSECABLE, texte)
 t = re.sub(r"(?<=\d) (?=(?:€|%|k€|M€|Md€|jours?\b|j\b|h\b))", INSECABLE, t)
 return re.sub(r"(?<=€) (?=(?:HT|TTC)\b)", INSECABLE, t)


def apostrophes(noeud):
 if isinstance(noeud, dict):
  return {k: apostrophes(v) for k, v in noeud.items()}
 if isinstance(noeud, list):
  return [apostrophes(v) for v in noeud]
 if isinstance(noeud, str) and not TECHNIQUE.search(noeud):
  return insecables(noeud.replace("'", "\u2019"))
 return noeud


REMPLISSAGE = re.compile(r"non renseign|à compléter|a completer|à documenter|à renseigner|n[’']a(?:vait)? été (?:fourni|communiqu|ajout)"
      r"|\bnon (?:fourni|communiqu)|pas inventé|données d[’']entrée|volontairement laissé", re.I)
A_REMPLACER = re.compile(r"\[[A-ZÀ-Ý][A-ZÀ-Ý0-9 _’'-]{2,}\]")
CONDITIONS_DEFAUT = {
 "forfait": ["Proposition valable 1 mois à compter de sa date d'émission.",
    "Facturation : 40 % à la commande, 60 % à la terminaison.",
    "Frais de déplacement refacturés au réel."],
 "temps_passe": ["Proposition valable 1 mois à compter de sa date d'émission.",
     "Facturation mensuelle sur le temps réellement consommé.",
     "Frais de déplacement refacturés au réel."],
}
ZONES_EXPERIENCES = ("68", "40", "52", "54", "56", "58")
CONFIDENTIALITE = re.compile(r"confidenti\w+|diffusion restreinte|usage interne|internal use(?: only)?|restricted", re.I)
MONTANT_FRANCAIS = re.compile(r"\d+(?:[   .,]\d+)*[   ]?(?:k|m|md)?€|€\s?\d{1,3}(?:[   ]\d{3})+", re.I)
FICTIF = re.compile(r"ficti(?:fs?|ves?|tious|onal)\b", re.I)
MOTS_ANGLAIS = frozenset("the and of to for with is are each from by our your this that on at as be will its their which".split())
MOTS_FRANCAIS = frozenset("le la les des et de du pour avec est sont une un nos vos ce cette sur au aux par qui que dans".split())


def textes(noeud):
 if isinstance(noeud, dict):
  for v in noeud.values():
   yield from textes(v)
 elif isinstance(noeud, list):
  for v in noeud:
   yield from textes(v)
 elif isinstance(noeud, str) and not TECHNIQUE.search(noeud):
  yield noeud


GABARITS_COMMERCIAUX = ("cartes-references", "matrice-references")


def demandes_commerciales(plan):
 formes = []
 if plan.get("genre") == "propale":
  formes.append("`genre: propale`")
 formes += [f"clé `{cle}`" for cle in ("chiffrage", "phase") if slides_portant(plan, cle)]
 formes += sorted({f"pattern {s.get('pattern')}" for s in slides_portant(plan, "pattern") if str(s.get("pattern")) in ("2", "3", "10")})
 formes += sorted({f"gabarit `{s.get('gabarit')}`" for s in slides_a_gabarit(plan) if s.get("gabarit") in GABARITS_COMMERCIAUX})
 if any((s["recette"].get("nom") if isinstance(s["recette"], dict) else s["recette"]) == "dispositif" for s in slides_portant(plan, "recette")):
  formes.append("recette `dispositif`")
 return formes


def controler_plan(plan):
 refus = []
 if not charte.COMMERCIAL:
  formes = demandes_commerciales(plan)
  if formes:
   return [f"hors périmètre de ce moteur : il ne produit pas de slides commerciales (proposition, chiffrage, CV, référence de mission). "
     f"Retirer {', '.join(formes)}. "
     "Les autres formes restent disponibles : `python scripts/atelier.py gabarits` en donne la liste"]
 if plan.get("langue") not in (None, "fr", "en"):
  refus.append(f"`langue` : « {plan.get('langue')} » n'est pas géré. Écrire \"fr\" (défaut) ou \"en\" ; les textes du plan s'écrivent dans cette langue")
 mots = re.findall(r"[a-zà-ÿ']+", " ".join(textes(plan.get("chapitres") or [])).lower())
 anglais = sum(m in MOTS_ANGLAIS for m in mots)
 francais = sum(m in MOTS_FRANCAIS for m in mots)
 if plan.get("langue") != "en" and anglais >= 12 and anglais > 3 * francais:
  refus.append("le plan est écrit en anglais sans le dire : ajouter `\"langue\": \"en\"` à la racine du plan. Sans cette clé, les libellés "
     "que la commande pose elle-même (« À retenir », « Données fictives », conditions du prix) resteraient en français")
 if plan.get("langue") == "en" and francais >= 12 and francais > 3 * anglais:
  refus.append("`\"langue\": \"en\"` est posé mais le plan est écrit en français : écrire tout le plan en anglais, ou retirer la clé")
 mentions = [str((plan.get("couverture") or {}).get("mention") or "")] + [str(s.get("mention") or "") for s in toutes_les_slides(plan)]
 niveau = next((m.group(0) for m in map(CONFIDENTIALITE.search, mentions) if m), None)
 if niveau and "confidentialite" not in (plan.get("formes_assumees") or []):
  refus.append(f"`mention` : « {niveau} » est un niveau de confidentialité. Ne l'écrire que si l'utilisateur l'a demandé : sinon le retirer ; "
     "s'il l'a demandé, ajouter \"confidentialite\" à `formes_assumees`")
 if plan.get("langue") == "en":
  montant = next((m.group(0) for m in map(MONTANT_FRANCAIS.search, textes(plan)) if m), None)
  if montant:
   refus.append(f"montant écrit à la française dans un support en anglais : « {montant} ». Écrire le symbole devant et la virgule des milliers "
      "(« €61,500 », « €12,000 excl. VAT »), de la même façon dans les titres, les tableaux et les options")
 assumees = plan.get("formes_assumees") or []
 couverture = plan.get("couverture") if isinstance(plan.get("couverture"), dict) else {}
 if ("chapitres" in plan or "slides" in plan) and not str(plan.get("titre") or couverture.get("titre") or "").strip():
  refus.append("le plan n'a pas de `titre` à la racine : la couverture sortirait sans titre et le fichier s'appellerait « Support " + charte.ORGANISATION + " ». "
     ""
     "Ajouter `\"titre\": \"…\"` au premier niveau du plan, à côté de `couverture`")
 if not plan.get("donnees_fictives") and "fictif-partiel" not in assumees:
  en_couverture = FICTIF.search(" ".join(str(couverture.get(k) or "") for k in ("mention", "sous_titre")))
  marquees = [s for s in toutes_les_slides(plan) if FICTIF.search(" ".join(str(s.get(k) or "") for k in ("tampon", "mention", "sur_titre")))]
  if en_couverture or len(marquees) >= 2:
   ou = "en couverture" if en_couverture else f"sur {len(marquees)} slides"
   refus.append(f"données fictives marquées à la main {ou} sans `\"donnees_fictives\": true` : poser cette clé à la racine du plan. Elle marque la "
      "couverture et chaque slide de contenu, slide de prix comprise ; retirer alors les tampons et sur-titres « fictif » écrits à la main. "
      "Si seules quelques slides d'un support réel portent un exemple fictif, ajouter \"fictif-partiel\" à `formes_assumees`")
 chapitres = plan.get("chapitres") or []
 annonce = str(plan.get("titre_agenda") or "")
 for mot in re.findall(r"[a-zà-ÿ]+|\d+", annonce.lower()):
  nombre = NOMBRES.get(mot) or (int(mot) if mot.isdigit() and int(mot) < 13 else None)
  if nombre and chapitres and nombre != len(chapitres):
   refus.append(f"`titre_agenda` annonce « {mot} » pour {len(chapitres)} chapitre(s) : « {annonce} » - accorder le titre du sommaire")
   break
 for s in slides_portant(plan, "pattern"):
  if str(s.get("pattern")).isdigit() and int(s["pattern"]) in P.DENSES and not s.get("texte_large"):
   refus += [f"slide « {str(s.get('titre', ''))[:50]} » ({P.DENSES[int(s['pattern'])]['nom']}) : {r}" for r in P.controler(s)]
  if str(s.get("pattern")) == "10":
   experiences = s.get("experiences") or []
   anciennes = any((s.get("zones") or {}).get(z) for z in ZONES_EXPERIENCES)
   if len(experiences) < 3 and not anciennes:
    refus.append(f"slide « {str(s.get('titre', ''))[:50]} » (CV) : {len(experiences)} expérience(s) : un CV en porte 6 à 9 (3 au moins). "
       "Demander ses missions à l'utilisateur, ou retirer la slide et le lui dire")
 for s in toutes_les_slides(plan):
  ou = f"slide « {str(s.get('titre', ''))[:50]} »"
  for texte in textes(s):
   trouve = REMPLISSAGE.search(texte) or A_REMPLACER.search(texte)
   if trouve:
    refus.append(f"{ou} : « {trouve.group(0)} » est un texte de remplissage (« {texte[:60]} ») : une slide ne décrit pas ce qui "
       "lui manque. Demander la matière à l'utilisateur, ou retirer l'élément ou la slide et le lui dire")
    break
  if isinstance(s.get("chiffrage"), dict) and "€" not in json.dumps(s["chiffrage"], ensure_ascii=False):
   refus.append(f"{ou} (chiffrage) : aucun montant en euros. Demander les taux journaliers ou le montant à l'utilisateur, "
      "ou retirer la slide et le lui dire")
  options = s["chiffrage"].get("options") if isinstance(s.get("chiffrage"), dict) else None
  if isinstance(s.get("chiffrage"), dict):
   dans_tableaux = []
   for n, t in enumerate(s["chiffrage"].get("tableaux") or []):
    if not isinstance(t, dict):
     continue
    lignes_t = [l for l in (t.get("donnees") or []) if isinstance(l, list) and l]
    if n >= 1 and (re.search(r"\boption", str(t.get("titre", "")), re.I) or (lignes_t and re.search(r"\boption", str(lignes_t[0][0]), re.I))):
     dans_tableaux.append(f"le tableau {n + 1}")
    elif any(re.match(r"\s*options?\b", str(l[0]), re.I) for l in lignes_t[1:]):
     dans_tableaux.append(f"des lignes du tableau {n + 1}")
   if dans_tableaux:
    refus.append(f"{ou} (chiffrage) : des options sont écrites dans les tableaux de charges ({', '.join(dans_tableaux)}). Elles ne s'écrivent pas dans `tableaux` : "
       "les donner par la clé `options`, 1 à 3 éléments {\"nom\", \"condition\", \"montant\"}, et les retirer des tableaux. "
       "La commande les pose dans un second tableau, hors du montant ferme. Au-delà de 3 options : une slide `tableau-donnees` à part")
  if options is not None:
   correct = isinstance(options, list) and 1 <= len(options) <= 3 and all(
    isinstance(o, dict) and o.get("nom") and o.get("condition") and "€" in str(o.get("montant", "")) for o in options)
   if not correct:
    refus.append(f"{ou} (chiffrage) : `options` attend 1 à 3 éléments {{\"nom\", \"condition\", \"montant\"}}, le montant en euros. "
       "Une option sans condition de déclenchement ou sans prix n'en est pas une : demander ce qui manque à l'utilisateur")
   elif len(s["chiffrage"].get("tableaux") or []) > 1:
    refus.append(f"{ou} (chiffrage) : `options` s'ajoute à un seul tableau de charges. Retirer le second tableau ou porter les options sur une autre slide")
 return refus + controler_formes(plan)


REPETITION_MAX = 3
ROLE_MAX = 34
CHAPITRE_CV = re.compile(r"\bcv\b|équipe|intervenants?\b", re.I)
CHAPITRE_REFERENCE = re.compile(r"références?\b", re.I)


def controler_formes(plan):
 refus, assumees = [], set(plan.get("formes_assumees") or [])
 compte = {}
 for s in slides_portant(plan, "gabarit"):
  compte[s["gabarit"]] = compte.get(s["gabarit"], 0) + 1
 repetes = [(nom, n) for nom, n in sorted(compte.items(), key=lambda kv: -kv[1]) if n > REPETITION_MAX and f"repetition:{nom}" not in assumees]
 if repetes:
  refus.append("GABARIT RÉPÉTÉ : " + ", ".join(f"`{nom}` sert {n} fois" for nom, n in repetes) + f" ({REPETITION_MAX} au plus par gabarit). "
     "Un gabarit porte une forme de raisonnement : plaqué partout, il ne dit plus rien. Reprendre ces slides une par une avec "
     "le tableau « Quelle forme pour quel contenu » du SKILL.md : un CV s'écrit en pattern 10, une référence en pattern 3, un "
     "contexte en pattern 2, un schéma avec `schema`. Si une répétition est voulue : "
     f"\"formes_assumees\": [\"repetition:{repetes[0][0]}\"]")
 if est_propale(plan):
  for ch in plan.get("chapitres") or []:
   titre = str(ch.get("titre") or "")
   patterns = {str(s.get("pattern")) for s in slides_portant(ch, "pattern")}
   if CHAPITRE_CV.search(titre) and "10" not in patterns and "sans-cv" not in assumees:
    refus.append(f"chapitre « {titre[:50]} » : aucun CV au format du modèle. Dans une propale, chaque intervenant a sa slide de CV "
       "(pattern 10, clé `experiences`), jamais un gabarit de texte. Si ce chapitre ne présente aucun CV : "
       "\"formes_assumees\": [\"sans-cv\"]")
   if CHAPITRE_REFERENCE.search(titre) and "3" not in patterns and "sans-reference" not in assumees:
    refus.append(f"chapitre « {titre[:50]} » : aucune référence au format du modèle. Dans une propale, chaque référence détaillée a sa "
       "slide (pattern 3), jamais un gabarit de texte. Si ce chapitre ne détaille aucune référence : "
       "\"formes_assumees\": [\"sans-reference\"]")
 return refus


def chemins_absolus(noeud, dossier):
 if isinstance(noeud, dict):
  return {k: (v if k == "sources" else chemins_absolus(v, dossier)) for k, v in noeud.items()}
 if isinstance(noeud, list):
  return [chemins_absolus(v, dossier) for v in noeud]
 if isinstance(noeud, str) and re.search(r"\.\w{2,5}$", noeud) and not os.path.isabs(noeud) and os.path.isfile(os.path.join(dossier, noeud)):
  return os.path.join(dossier, noeud)
 return noeud


def habillage(s):
 extra = ""
 tampon = s.get("tampon")
 if tampon:
  G.exiger(isinstance(tampon, str) and len(tampon) <= 18, "`tampon` attend un texte court (18 caractères au plus) : Illustratif, Préliminaire, Données fictives")
  extra += f'<div class="tampon">{G.maj(tampon)}</div>'
 prog = s.get("progression")
 if prog:
  etapes, active = prog.get("etapes"), prog.get("active")
  G.exiger(isinstance(etapes, list) and 2 <= len(etapes) <= 5 and all(len(str(x)) <= 14 for x in etapes),
    "`progression.etapes` attend 2 à 5 étapes de 14 caractères au plus")
  G.exiger(isinstance(active, int) and 1 <= active <= len(etapes), f"`progression.active` attend un numéro d'étape de 1 à {len(etapes)}")
  extra += '<div class="past">' + "".join(f'<div class="{"on" if k + 1 == active else ""}">{G.maj(x)}</div>' for k, x in enumerate(etapes)) + "</div>"
 bandeau = s.get("bandeau")
 if bandeau:
  G.exiger(isinstance(bandeau, str) and len(bandeau) <= 190, "`bandeau` attend une phrase de 190 caractères au plus")
  G.exiger(s.get("gabarit") not in G.SANS_BANDEAU, f"le gabarit `{s.get('gabarit')}` occupe toute la zone : il ne se combine pas avec `bandeau`")
  bandeau = f'<div class="conv" data-champ="bandeau">{G.riche(bandeau)}</div>'
 return (f'<div class="extra">{extra}</div>' if extra else ""), bandeau or ""


def geometrie_de_charte():
 px = lambda pouces: round(pouces * 96)
 regles = ""
 z = charte.ZONE_GABARITS
 if z:
  regles += f'.zone{{left:{px(z["x"])}px;top:{px(z["y"])}px;width:{px(z["largeur"])}px;height:{px(z["hauteur"])}px}}'
  regles += f'.cz-g{{height:{G.ZONE_H - 77}px}}'
 h = charte.HABILLAGE
 if h:
  regles += f'.extra{{right:{1280 - px(h["x_droite"])}px;top:{px(h["y"])}px}}'
 return regles


def ecrire_html(slides, ctx, chemin):
 polices = os.path.join(RACINE, "assets", "polices")
 css = (G.CSS.replace("@@REGULIER@@", pathlib.Path(polices, "Carlito-Regular.ttf").resolve().as_uri())
  .replace("@@GRAS@@", pathlib.Path(polices, "Carlito-Bold.ttf").resolve().as_uri()))
 css += geometrie_de_charte()
 if charte.AJUSTEMENT_MESURE:
  for graisse, cle, reference in (("400", "normal", 108), ("700", "gras", 112)):
   k = reference / charte.AJUSTEMENT_MESURE[cle]
   css = re.sub(rf"(font-weight:{graisse};size-adjust:)\d+%",
      rf"\g<1>{int(charte.AJUSTEMENT_MESURE[cle])}%;ascent-override:{95.215 * k:.2f}%;descent-override:{26.855 * k:.2f}%;line-gap-override:0%", css)
 corps, erreurs = [], []
 for i, s in enumerate(slides):
  nom = s.get("gabarit")
  ou = f"slide « {str(s.get('titre', ''))[:50]} »"
  if nom not in G.GABARITS:
   erreurs.append(f"{ou} : gabarit `{nom}` inconnu ({', '.join(G.GABARITS)})")
   continue
  if not s.get("titre"):
   erreurs.append(f"slide {i + 1} à gabarit `{nom}` : `titre` manque")
  try:
   zone = G.GABARITS[nom](s.get("contenu") or {}, ctx)
  except G.ErreurPlan as err:
   erreurs.append(f"{ou} : {err}")
   continue
  except (AttributeError, TypeError, KeyError, ValueError) as err:
   erreurs.append(f"{ou} : contenu de `{nom}` mal formé ({err}) - voir reference/gabarits.md")
   continue
  try:
   extra, bandeau = habillage(s)
  except G.ErreurPlan as err:
   erreurs.append(f"{ou} : {err}")
   continue
  if bandeau:
   zone = f'{bandeau}<div class="corps">{zone}</div>'
  corps.append(f'<section class="slide" id="g{i}"><div class="tete"><div class="sur">{G.e(s.get("sur_titre") or "")}</div>'
     f'<h1>{G.e(s.get("titre") or "")}</h1></div>{extra}<div class="zone{" zb" if bandeau else ""}">{zone}</div></section>')
 if erreurs:
  sys.exit("PLAN REFUSÉ\n  - " + "\n  - ".join(erreurs))
 with open(chemin, "w", encoding="utf-8") as flux:
  flux.write(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(corps)}</body></html>')


CAUSES_CONNUES = (
 ("image introuvable", "Une image se désigne par le chemin d'un fichier fourni par l'utilisateur, ou par un nom lu dans la banque du "
      "modèle. Ne pas inventer de nom : retirer la clé `images` de la slide et demander l'image à l'utilisateur."),
)


def lancer(commande, etiquette, dossier_trace=None):
 print(f"\n== {etiquette} ==")
 r = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace")
 sortie = (r.stdout + r.stderr).strip()
 if r.returncode and "Traceback (most recent call last)" in sortie:
  avant, _, trace = sortie.partition("Traceback (most recent call last)")
  cause = next((l.strip() for l in reversed(trace.splitlines()) if l.strip()), "erreur inconnue")
  if avant.strip():
   print(avant.strip())
  print(f"ERREUR DU MOTEUR : {cause}")
  for motif, conseil in CAUSES_CONNUES:
   if motif in cause:
    print(conseil)
  if dossier_trace:
   os.makedirs(dossier_trace, exist_ok=True)
   chemin = os.path.join(dossier_trace, "erreur-moteur.txt")
   with open(chemin, "w", encoding="utf-8") as flux:
    flux.write("Traceback (most recent call last)" + trace)
   print(f"trace complète : {chemin}")
 elif sortie:
  print(sortie)
 return r.returncode, sortie


def identite():
 racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
 nom, version = "supports", "?"
 try:
  with open(os.path.join(racine, "SKILL.md"), encoding="utf-8") as flux:
   texte = flux.read()
  m = re.search(r"^name:\s*['\"]?([^'\"\s]+)", texte, re.M)
  nom = m.group(1) if m else nom
  m = re.search(r"^version:\s*['\"]?([^'\"\s]+)", texte, re.M) or re.search(r"Version (\d[\d.-]*\d)", texte)
  version = m.group(1) if m else version
 except OSError:
  pass
 fichiers = sum(len([f for f in fs if not f.endswith(".pyc")]) for _, _, fs in os.walk(racine))
 return nom, version, fichiers


VERDICT_ACCENTS = (("controles", "contrôles"), ("controle(s)", "contrôle(s)"), ("en echec", "en échec"), ("a lire", "à lire"),
    ("peut etre livre", "peut être livré"))


def accentuer_verdict(journal):
 lignes = []
 for ligne in journal.splitlines():
  if re.match(r"\s*(Les \d+ controles passent|\d+ controle\(s\) en echec)", ligne):
   for a, b in VERDICT_ACCENTS:
    ligne = ligne.replace(a, b)
  lignes.append(ligne)
 return "\n".join(lignes)


def construire(chemin_plan, sortie):
 nom_skill, version_skill, nombre_fichiers = identite()
 print(f"skill : {nom_skill} | version {version_skill} | {nombre_fichiers} fichiers")
 with open(chemin_plan, encoding="utf-8") as flux:
  plan = json.load(flux)
 import langue
 langue.definir(plan.get("langue"))
 couverture = plan.get("couverture") if isinstance(plan.get("couverture"), dict) else {}
 if not str(plan.get("titre") or "").strip() and str(couverture.get("titre") or "").strip():
  plan["titre"] = couverture["titre"]
  print("avis : titre lu dans `couverture.titre`. Sa place est à la racine du plan : `\"titre\": \"…\"`")
 if plan.get("donnees_fictives"):
  for s in toutes_les_slides(plan):
   if isinstance(s.get("tampon"), str) and FICTIF.search(s["tampon"]):
    del s["tampon"]
 supports = RACINE if os.path.exists(os.path.join(RACINE, "scripts", "generer.py")) else None
 if not supports:
  sys.exit("moteur du masque introuvable : `scripts/generer.py` manque dans ce skill. Le paquet est incomplet : le réinstaller.")
 generer = os.path.join(supports, "scripts", "generer.py")
 sortie = os.path.abspath(sortie)
 travail = os.path.splitext(sortie)[0] + "_atelier"
 os.makedirs(travail, exist_ok=True)

 refus_plan = controler_plan(plan)
 try:
  with open(os.path.join(supports, "contrat.json"), encoding="utf-8") as flux:
   limite = int(json.load(flux)["ossature"]["couverture"]["sous_titre_max"])
 except (OSError, KeyError, ValueError, TypeError):
  limite = 52
 sous_titre = str((plan.get("couverture") or {}).get("sous_titre") or "")
 if len(sous_titre) > limite:
  refus_plan.append(f"couverture : sous-titre de {len(sous_titre)} caractères pour {limite} au plus : sur deux lignes, il touche la mention "
      f"placée dessous. Le raccourcir (« {sous_titre[:40]}… »)")
 if refus_plan:
  sys.exit("PLAN REFUSÉ\n  - " + "\n  - ".join(refus_plan))
 slides = slides_a_gabarit(plan)
 avis_denses = []
 ctx = Contexte(plan.get("destination", "lecture"))
 for s_ in slides:
  if s_.get("gabarit") == "planning" and any(isinstance(lv, dict) and lv.get("format") for ph in (s_.get("contenu") or {}).get("phases") or []
            if isinstance(ph, dict) for lv in ph.get("livrables") or []):
   ctx.avis.append("planning : des livrables sont nommés avec leur format. Vérifier avec l'utilisateur que chaque format (PowerPoint, Word, Excel, PDF) correspond bien à la demande.")
 slides_html, ids_html = [], []
 erreurs_nat, natives = [], set()
 for i, s_ in enumerate(slides):
  nom_g = s_.get("gabarit")
  est_natif, refus_natif = N.demande(s_)
  if refus_natif:
   erreurs_nat.append(f"slide « {str(s_.get('titre', ''))[:50]} » : {refus_natif}")
   continue
  if est_natif:
   natives.add(i)
   try:
    contenu_n = s_.get("contenu") or {}
    G.GABARITS[nom_g](contenu_n, ctx)
    if nom_g == "tableau-donnees":
     trop = N.capacite_tableau_donnees(contenu_n)
     if trop:
      raise G.ErreurPlan(trop[0])
    if nom_g == "matrice-statuts":
     trop = N.capacite_matrice_statuts(contenu_n)
     if trop:
      raise G.ErreurPlan(" ; ".join(trop[:4]) + (f" ; et {len(trop) - 4} autre(s) cellule(s)" if len(trop) > 4 else ""))
    if nom_g == "barres-annotees":
     perdus = [k for k in ("cible", "periode") if contenu_n.get(k)]
     if perdus:
      ctx.avis.append(f"barres-annotees en graphique natif : {' et '.join('`' + k + '`' for k in perdus)} "
          "ne sont pas dessinés (le libellé de la cible passe en note). Pour les garder, retirer `\"natif\": true`.")
     note_n = (contenu_n.get("annotation") or {}).get("texte") or ""
     if len(note_n) > N.ANNOTATION_NATIVE_MAX:
      raise G.ErreurPlan(f"barres-annotees.annotation.texte : {len(note_n)} caractères, {N.ANNOTATION_NATIVE_MAX} au plus en graphique natif")
   except G.ErreurPlan as err:
    erreurs_nat.append(f"slide « {str(s_.get('titre', ''))[:50]} » : {err}")
   except (AttributeError, TypeError, KeyError, ValueError) as err:
    erreurs_nat.append(f"slide « {str(s_.get('titre', ''))[:50]} » : contenu de `{nom_g}` mal formé ({err})")
  else:
   slides_html.append(s_)
   ids_html.append(f"g{i}")
 if erreurs_nat:
  sys.exit("PLAN REFUSÉ\n  - " + "\n  - ".join(erreurs_nat))
 page = os.path.join(travail, "gabarits.html")
 primitives, ids = {}, [f"g{i}" for i in range(len(slides))]
 if slides_html:
  ecrire_html(slides_html, ctx, page)
  html_raw = open(page, encoding="utf-8").read()
  for k, real_id in enumerate(ids_html):
   html_raw = html_raw.replace(f'id="g{k}"', f'id="__tmp_{k}"', 1)
  for k, real_id in enumerate(ids_html):
   html_raw = html_raw.replace(f'id="__tmp_{k}"', f'id="{real_id}"', 1)
  open(page, "w", encoding="utf-8").write(html_raw)
  import dom2pptx
  try:
   primitives, problemes = dom2pptx.extraire(page, ids_html, apercus=travail)
  except ImportError:
   sys.exit("NAVIGATEUR INDISPONIBLE : Playwright pour Python manque dans cet environnement, les gabarits ne peuvent pas "
     "être mis en page. Le dire à l'utilisateur, puis lui proposer le même support sans gabarit (tableaux, recettes, patterns, schémas).")
  except Exception as err:
   if "police de mesure" in str(err):
    raise
   sys.exit(f"NAVIGATEUR INDISPONIBLE : Chromium n'a pas pu mettre en page les gabarits ({type(err).__name__} : {str(err)[:300]}). "
     "Le dire à l'utilisateur, ne pas contourner par une composition à la main.")
  refus = [f"slide « {str(s.get('titre'))[:50]} » ({s['gabarit']}) : {p}" for s, i in zip(slides_html, ids_html) for p in problemes[i]]
  if refus:
   sys.exit("CAPACITÉ DÉPASSÉE : le contenu ne tient pas dans son gabarit. Réécrire plus court, ne pas réduire la police.\n  - "
     + "\n  - ".join(refus) + f"\nAperçus : {travail}")
  print(f"{len(slides_html)} slide(s) HTML mise(s) en page, {len(slides) - len(slides_html)} slide(s) Office natif(s)")

 base = apostrophes(chemins_absolus(copy.deepcopy(plan), os.path.dirname(os.path.abspath(chemin_plan))))
 if plan.get("donnees_fictives"):
  for s in toutes_les_slides(base):
   if isinstance(s.get("sur_titre"), str):
    s["sur_titre"] = re.sub(r"\s*[-–—·|(]?\s*donn[ée]es fictives\)?\s*$", "", s["sur_titre"], flags=re.I)
 for s in toutes_les_slides(base):
  ch = s.get("chiffrage")
  if isinstance(ch, dict) and not ch.get("conditions"):
   ch["conditions"] = apostrophes([langue.t(x) for x in CONDITIONS_DEFAUT.get(ch.get("engagement"), CONDITIONS_DEFAUT["forfait"])])
   ctx.avis.append("chiffrage : conditions par défaut posées (validité 1 mois, facturation, frais au réel) : "
       "les faire confirmer par l'utilisateur")
 for s in slides_a_gabarit(base):
  s.pop("contenu", None)
  s.pop("gabarit", None)
  for propre in ("progression", "tampon", "bandeau"):
   s.pop(propre, None)
  s["layout"] = LAYOUT_TITRE_SEUL
  s["_gabarit"] = True
 demandes = []
 for n, s in enumerate(slides_portant(base, "recette")):
  r = s.pop("recette")
  r = {"nom": r} if isinstance(r, str) else dict(r)
  fichier = f"recette-{n + 1:02d}-{re.sub(r'[^a-z_]', '', str(r.get('nom', '')))}"
  demandes.append({"nom": r.get("nom"), "arguments": r.get("arguments", {}), "hauteur": r.get("hauteur"),
      "fichier": fichier, "titre": str(s.get("titre", ""))})
  s["schema"] = os.path.join(travail, fichier + ".svg")
  s.setdefault("ancrage", "centre")
 if demandes:
  fichier_demandes = os.path.join(travail, "recettes.json")
  with open(fichier_demandes, "w", encoding="utf-8") as flux:
   json.dump(demandes, flux, ensure_ascii=False)
  echec, journal_recettes = lancer([sys.executable, generer, os.path.join(ICI, "schemas_recettes"), fichier_demandes, travail],
          f"moteur : {len(demandes)} schéma(s) de recette", travail)
  if echec:
   sys.exit("\nÉCHEC : une recette a refusé ses données. Corriger `arguments` selon le message ci-dessus.")
  comprimees = re.findall(r"^\s*(\w+) : contenu comprime de (\d+) px", journal_recettes, flags=re.M)
  if comprimees:
   sys.exit("\nCAPACITÉ DÉPASSÉE : " + " ; ".join(f"la recette `{nom}` a dû comprimer son contenu de {px} px" for nom, px in comprimees)
     + ". Les textes chevaucheraient le bord de leurs cartes : raccourcir les missions et les atouts (une ligne chacun), "
     "ou retirer un élément. Ne pas réduire la police.")
 denses = [s for s in slides_portant(base, "pattern") if str(s.get("pattern")).isdigit() and int(s["pattern"]) in P.DENSES
   and not s.get("texte_large") and (int(s["pattern"]) != 10 or s.get("experiences"))]
 for s in denses:
  try:
   P.preparer(s)
  except ValueError as err:
   sys.exit(f"PLAN REFUSÉ\n  - {err}")
  s["texte_large"] = True
 constructeur = "build_deck"  # les plans commerciaux sont refusés plus haut (controler_plan)
 plan_base, deck_base = os.path.join(travail, "plan-base.json"), os.path.join(travail, "base.pptx")
 with open(plan_base, "w", encoding="utf-8") as flux:
  json.dump(json.loads(json.dumps(base), object_hook=lambda d: {k: v for k, v in d.items() if k != "_gabarit"}), flux, ensure_ascii=False, indent=1)
 if os.path.exists(deck_base):
  os.remove(deck_base)
 if lancer([sys.executable, generer, constructeur, plan_base, "-o", deck_base], f"moteur : construction ({constructeur})", travail)[0] or not os.path.exists(deck_base):
  sys.exit("\nÉCHEC : le moteur n'a pas construit le deck. Corriger le plan selon le message ci-dessus.")

 from pptx import Presentation
 import dom2pptx
 sys.path.insert(0, os.path.join(supports, "scripts"))
 from composition import svg2pptx
 dom2pptx.NATIF = svg2pptx.dessiner
 prs = Presentation(deck_base)
 file_gabarits = dict(zip((id(s) for s in slides_a_gabarit(plan)), ids))
 a_gabarit = iter(slides)
 attendues = []
 for s in toutes_les_slides(base):
  if s.get("_gabarit"):
   origine = next(a_gabarit)
   attendues.append(("gabarit", origine, file_gabarits[id(origine)]))
  elif any(s is d for d in denses):
   attendues.append(("dense", s, None))
  elif s.get("chiffrage") and s.get("titre"):
   attendues.append(("chiffrage", s, None))
 refus, avis_denses, numeros_denses = [], [], set()
 for numero, slide in enumerate(prs.slides, 1):
  if not attendues:
   break
  titre = slide.shapes.title.text_frame.text if slide.shapes.title is not None else ""
  genre, s, i = attendues[0]
  if cle(titre) and cle(titre) == cle(G.typo(s["titre"])):
   attendues.pop(0)
   if genre == "gabarit":
    if i not in primitives and int(i[1:]) in natives:
     deja = [f._element for f in slide.shapes]
     N.NATIFS[s["gabarit"]](slide, s.get("contenu") or {}, ctx)
     if charte.ZONE_GABARITS:
      N.recaler([f for f in slide.shapes if not any(f._element is e for e in deja)], charte.ZONE_GABARITS)
     print(f"slide {numero} : gabarit {s['gabarit']} (natif PowerPoint)")
    else:
     ecartes = dom2pptx.deposer(slide, primitives[i])
     if ecartes:
      sys.exit(f"ÉCHEC : le gabarit {s['gabarit']} contient un dessin que le convertisseur ne sait pas rejouer : " + " ; ".join(ecartes)[:400])
     print(f"slide {numero} : gabarit {s['gabarit']}, {len(primitives[i])} éléments déposés")
   elif genre == "chiffrage":
    refus += P.ajuster_chiffrage(slide, str(s["titre"]))
   else:
    problemes_p, avis_p = P.densifier(slide, s["pattern"], str(s["titre"]))
    refus += problemes_p
    numeros_denses.add(numero)
    avis_denses += avis_p
    print(f"slide {numero} : pattern {s['pattern']} densifié ({P.DENSES[int(s['pattern'])]['nom']})")
    if str(s["pattern"]) == "3" and "15" not in {str(k) for k in (s.get("images") or {})}:
     avis_denses.append(f"référence « {str(s.get('titre', ''))[:40]} » : la photo est celle du modèle, sans rapport avec la mission. "
         "Rien à corriger dans le plan : le signaler à l'utilisateur dans la réponse. Ne pas choisir d'image soi-même")
 if attendues:
  sys.exit("ÉCHEC : slide(s) non retrouvée(s) dans le deck : " + " ; ".join(str(s["titre"])[:50] for _, s, _ in attendues))
 prs.core_properties.category = ""
 if langue.anglais():
  from pptx.oxml.ns import qn as _qn
  prs.core_properties.language = "en-GB"
  for _slide in prs.slides:
   for _run in _slide.element.iter(_qn("a:r")):
    _rpr = _run.find(_qn("a:rPr"))
    if _rpr is None:
     _rpr = _run.makeelement(_qn("a:rPr"), {})
     _run.insert(0, _rpr)
    _rpr.set("lang", "en-GB")
 prs.save(sortie)
 import zipfile as _zf
 with _zf.ZipFile(sortie, "r") as _zin:
  a_purger = any(n.startswith("[trash]/") for n in _zin.namelist())
  if a_purger:
   tmp_clean = sortie + ".clean.tmp"
   with _zf.ZipFile(tmp_clean, "w", _zf.ZIP_DEFLATED) as _zout:
    for _it in _zin.infolist():
     if not _it.filename.startswith("[trash]/"):
      _zout.writestr(_it, _zin.read(_it.filename))
 if a_purger:
  os.replace(tmp_clean, sortie)
 import teintes
 ramenees, retablis = teintes.recolorer(sortie)
 if ramenees or retablis:
  print(f"charte : {retablis} textes rétablis sur leur fond")
 if refus:
  sys.exit("CAPACITÉ DÉPASSÉE (estimation) sur un pattern dense ou un chiffrage. Réécrire plus court, ne pas réduire la police.\n  - " + "\n  - ".join(refus))

 print("\n== moteur : contrôles de livraison ==")
 r = subprocess.run([sys.executable, generer, "verifier", sortie, "--rendu", "--planche"], capture_output=True, text=True, encoding="utf-8", errors="replace")
 journal = (r.stdout + r.stderr).strip()
 print(accentuer_verdict(journal))
 code = r.returncode
 for avis in dict.fromkeys(ctx.avis + avis_denses):
  print("AVIS -", avis)
 assumees = set(plan.get("maigres_assumees") or []) | numeros_denses
 sans_objet = sorted(int(n) for n in re.findall(r"WARN - slide (\d+) : zone de contenu couverte", journal) if int(n) in numeros_denses)
 if sans_objet:
  print(f"NOTE - avertissement « slide maigre » sans objet pour {', '.join(f'la slide {n}' for n in sans_objet)} : "
   "ces patterns denses sont mesurés par leur propre contrôle de remplissage.")
 maigres = [(int(n), int(p)) for n, p in re.findall(r"slide (\d+) : zone de contenu couverte a (\d+)%", journal) if int(n) not in assumees]
 manques = re.findall(r"WARN - (slide \d+) \([^)]*\) : formule de manque visible '([^']*)", journal)
 if manques:
  print("\nTEXTE DE REMPLISSAGE : " + " ; ".join(f"{n} (« {t[:40]} »)" for n, t in manques))
  print("  Une slide ne décrit pas ce qui lui manque : demander la matière à l'utilisateur, ou retirer l'élément.")
  code = code or 1
 if maigres:
  print("\nSLIDE(S) TROP VIDE(S) : " + ", ".join(f"slide {n} ({p} % de la zone)" for n, p in maigres))
  print("  Agrandir le contenu, choisir un gabarit qui occupe la zone, ou fusionner la slide avec une voisine.")
  print("  Une slide volontairement aérée s'assume dans le plan : \"maigres_assumees\": [numéros].")
  code = code or 1
 print(f"\nfichier : {sortie}\naperçus HTML et fichiers de travail : {travail}")
 if code:
  sys.exit("\nLIVRAISON BLOQUÉE : corriger ce que les contrôles signalent, puis reconstruire.")


def lister():
 for nom, fonction in G.GABARITS.items():
  if nom in GABARITS_COMMERCIAUX and not charte.COMMERCIAL:
   continue
  print(f"{nom:30s} {fonction.__doc__.strip()}")
 print("\nContenu attendu et capacités : reference/gabarits.md")


if __name__ == "__main__":
 analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
 commandes = analyseur.add_subparsers(dest="commande", required=True)
 c = commandes.add_parser("construire")
 c.add_argument("plan")
 c.add_argument("-o", "--sortie", required=True)
 commandes.add_parser("gabarits")
 a = commandes.add_parser("auditer")
 a.add_argument("fichier")
 a.add_argument("-o", "--sortie")
 arguments = analyseur.parse_args()
 if arguments.commande == "gabarits":
  lister()
 elif arguments.commande == "auditer":
  import auditer
  os.environ.setdefault("CONTRAT_CHARTE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "contrat.json"))
  auditer.auditer(arguments.fichier, arguments.sortie)
 else:
  construire(arguments.plan, arguments.sortie)
