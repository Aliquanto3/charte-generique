#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

MARQUEURS = {"les", "des", "pour", "avec", "une", "est", "sont", "dans", "sur", "par",
   "pas", "plus", "que", "qui", "aux", "ce", "cette", "ces", "nous", "vous"}

LEXIQUE = """a-la à la|a-l' à l'|jusqu'a jusqu'à|au-dela au-delà|
abonnes abonnés|acces accès|achete acheté|acheves achevés|aleatoire aléatoire|amelioration amélioration|ameliorer améliorer|annee année|annees années|apres après|arret arrêt|arrete arrêté|
benefice bénéfice|benefices bénéfices|budgetaire budgétaire|
capacite capacité|capacites capacités|caractere caractère|caracteres caractères|cle clé|cles clés|competence compétence|competences compétences|complete complète|conformite conformité|controle contrôle|controles contrôles|cout coût|coute coûte|couter coûter|couts coûts|credit crédit|credits crédits|cree créé|creer créer|creee créée|criteres critères|critere critère|
debut début|decide décidé|decision décision|decisions décisions|deja déjà|dela delà|demarche démarche|departement département|departemental départemental|depense dépense|depenses dépenses|deploiement déploiement|deployer déployer|derniere dernière|desormais désormais|detail détail|details détails|determinant déterminant|developpement développement|developper développer|developpeur développeur|differe différé|difference différence|differentes différentes|differents différents|disponibilite disponibilité|donnee donnée|donnees données|duree durée|
echelle échelle|economie économie|economique économique|economiques économiques|ecrire écrire|ecrit écrit|electricite électricité|electrique électrique|element élément|elements éléments|eleve élevé|elevee élevée|eleves élevés|emergee émergée|energie énergie|entree entrée|entrees entrées|entrainement entraînement|entrainer entraîner|equipe équipe|equipes équipes|etape étape|etapes étapes|etat état|etats états|ete été|etre être|etude étude|etudes études|evaluation évaluation|evaluer évaluer|evolution évolution|evoluer évoluer|
facon façon|facons façons|fiabilite fiabilité|financable finançable|financables finançables|financiere financière|frequence fréquence|frontiere frontière|
general général|generale générale|generatif génératif|generation génération|generative générative|genere généré|generer générer|gere géré|gerer gérer|
hebergement hébergement|heberge hébergé|hypothese hypothèse|hypotheses hypothèses|
idee idée|idees idées|ingenierie ingénierie|ingenieur ingénieur|integration intégration|integrer intégrer|interet intérêt|interets intérêts|
legende légende|liee liée|liees liées|
maitrise maîtrise|marche marché|materiel matériel|meme même|memes mêmes|memoire mémoire|methode méthode|methodes méthodes|metier métier|metiers métiers|modele modèle|modeles modèles|montee montée|
necessaire nécessaire|necessaires nécessaires|negociation négociation|negocier négocier|numero numéro|
operation opération|operations opérations|operationnel opérationnel|
parametre paramètre|parametres paramètres|periode période|possibilite possibilité|precis précis|precise précise|precision précision|preferer préférer|premiere première|preparation préparation|preparer préparer|presentation présentation|presente présente|prevision prévision|prevu prévu|prevue prévue|priorite priorité|priorites priorités|probleme problème|problemes problèmes|procedure procédure|proces procès|
qualite qualité|
realise réalisé|realiser réaliser|recuperer récupérer|redaction rédaction|reduction réduction|reduire réduire|reduit réduit|reel réel|reelle réelle|reels réels|reference référence|references références|referent référent|referentiel référentiel|regle règle|regles règles|regulierement régulièrement|reponse réponse|reponses réponses|requete requête|requetes requêtes|reseau réseau|reseaux réseaux|reservee réservée|responsabilite responsabilité|responsabilites responsabilités|resultat résultat|resultats résultats|reunion réunion|revision révision|role rôle|roles rôles|
sante santé|scenario scénario|scenarios scénarios|securite sécurité|securise sécurisé|selection sélection|siege siège|sieges sièges|societe société|specifique spécifique|specifiques spécifiques|strategie stratégie|strategique stratégique|strategiques stratégiques|succes succès|superieur supérieur|synthese synthèse|systeme système|systemes systèmes|
tache tâche|taches tâches|telechargement téléchargement|tres très|
unite unité|unites unités|utilite utilité|
verifier vérifier|verite vérité|visibilite visibilité|"""

SANS = {}
for ligne in LEXIQUE.replace("\n", "").split("|"):
 ligne = ligne.strip()
 if ligne:
  k, v = ligne.split(" ", 1)
  SANS[k] = v
PHRASES = {"a-la": r"\ba la\b", "a-l'": r"\ba l'", "jusqu'a": r"\bjusqu'a\b", "au-dela": r"\bau-dela\b"}


def textes_du_pptx(chemin):
 with zipfile.ZipFile(chemin) as z:
  for nom in sorted(z.namelist()):
   if nom.startswith("ppt/slides/slide") and nom.endswith(".xml"):
    racine = ET.fromstring(z.read(nom))
    for t in racine.iter(A + "t"):
     if t.text:
      yield t.text


VARIANTES = {"e": "eéèêë", "a": "aàâ", "i": "iîï", "o": "oô", "u": "uùûü", "c": "cç"}
_DICO = None


def _dico_embarque():
 import os
 import sys
 vendor = os.path.dirname(os.path.abspath(__file__))
 fichier = os.path.join(os.path.dirname(vendor), "assets", "dictionnaire-fr.json")
 if not os.path.exists(fichier):
  return None
 try:
  sys.path.insert(0, vendor)
  from spellchecker import SpellChecker
  return SpellChecker(language=None, local_dictionary=fichier).word_frequency.dictionary
 except Exception:
  try:
   import json
   return json.load(open(fichier, encoding="utf-8"))
  except Exception:
   return None


def _dico():
 global _DICO
 if _DICO is None:
  try:
   from spellchecker import SpellChecker
   _DICO = SpellChecker(language="fr").word_frequency.dictionary
  except Exception:
   _DICO = _dico_embarque()
  if _DICO is None:
   print("AVIS - non exécuté : contrôle orthographique au dictionnaire (ni pyspellchecker ni assets/dictionnaire-fr.json) ; "
    "accents contrôlés sur le lexique seul")
   _DICO = {}
 return _DICO


def forme_accentuee(mot):
 dico = _dico()
 if not dico or len(mot) < 3 or mot in dico or not mot.isascii() or not mot.isalpha():
  return None
 for fin in ("ent", "es", "e", "ons", "ez"):
  if mot.endswith(fin) and mot[: -len(fin)] + "er" in dico:
   return None
 positions = [i for i, c in enumerate(mot) if c in VARIANTES]
 if not positions or len(positions) > 8:
  return None
 formes = [""]
 for c in mot:
  formes = [f + v for f in formes for v in VARIANTES.get(c, c)]
  if len(formes) > 20000:
   return None
 for f in formes:
  if f != mot and f in dico:
   return f
 return None


def controler_textes(textes):
 textes = list(textes)
 propres, communs = set(), set()
 for t in textes:
  for rang, m in enumerate(re.findall(r"[A-Za-zÀ-ÿ']+", t)):
   (propres if m[:1].isupper() and rang > 0 else communs).add(m.lower())
 try:
  import charte
  exceptions = {m.lower() for m in charte.CONTRAT.get("accents_exceptions", [])}
 except Exception:
  exceptions = set()
 ignores = (propres - communs) | exceptions
 corpus = " ".join(textes).lower()
 corpus = re.sub(r"https?://\S+|www\.\S+|\S+\.(?:com|fr|io|org|eu|net|ai|gouv)\b\S*", " ", corpus)
 corpus = re.sub(r"\S+\.(?:py|json|md|pptx|potx|svg|png|zip|txt|csv|xlsx|docx)\b|\S*_\S*", " ", corpus)
 mots = re.findall(r"[a-zàâéèêëîïôùûüç']+", corpus)
 marqueurs = sum(1 for m in mots if m in MARQUEURS)
 francais = marqueurs >= 15
 defauts = {}
 if francais:
  for m in mots:
   if m in SANS:
    defauts[m] = defauts.get(m, 0) + 1
   elif m not in ignores and forme_accentuee(m):
    SANS.setdefault(m, forme_accentuee(m))
    defauts[m] = defauts.get(m, 0) + 1
  for cle, motif in PHRASES.items():
   n = len(re.findall(motif, corpus))
   if n:
    defauts[cle] = n
 return francais, defauts, marqueurs


def controler(chemin):
 francais, defauts, marqueurs = controler_textes(list(textes_du_pptx(chemin)))
 print(f"== Accents du francais : {chemin.rsplit('/', 1)[-1]} ==")
 if not francais:
  print(f"PASS - support non francais ({marqueurs} mots-outils), controle sans objet.")
  return 0
 _dico()  # sans dictionnaire, la ligne « AVIS - non exécuté » sort même si aucun mot ne l'a consulté
 if not defauts:
  print("PASS - le francais porte ses accents.")
  return 0
 total = sum(defauts.values())
 print(f"FAIL - {total} mot(s) francais sans accent, {len(defauts)} forme(s) distincte(s) :")
 for k, v in sorted(defauts.items(), key=lambda kv: -kv[1])[:20]:
  print(f"  - {k} x{v} -> {SANS.get(k, PHRASES.get(k, ''))}")
 print("Reprendre les textes du plan en francais accentue (le rendu les affiche sans probleme).")
 return 1


if __name__ == "__main__":
 if len(sys.argv) < 2:
  print("usage : validate_accents.py <fichier.pptx>")
  sys.exit(2)
 sys.exit(controler(sys.argv[1]))
