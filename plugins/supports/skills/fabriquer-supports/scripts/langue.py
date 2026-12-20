import os

VARIABLE = "LANGUE_SUPPORT"

EN = {
 "À retenir": "Key takeaway",
 "À retenir   ": "Key takeaway   ",
 "Ce qui décide": "What decides",
 "Notre conviction": "Our conviction",
 "Mûr": "Mature", "En essor": "Growing", "Émergent": "Emerging",
 "Le constat": "What we see",
 "RECOMMANDÉ": "RECOMMENDED",
 "POURQUOI CE CHOIX": "WHY THIS OPTION",
 "Vous êtes ici": "You are here",
 "Le mécanisme": "How it works",
 "Le message": "The message",
 "Plus le disque est plein, mieux l’option répond au critère": "The fuller the disc, the better the option meets the criterion",
 "Prioritaire": "Priority", "À structurer": "To be structured", "Hors périmètre": "Out of scope",
 "CE QU’ELLE DÉCIDE": "WHAT IT DECIDES",
 "Côté client": "Client side",
 "RITUELS": "RITUALS",
 "Inclus et dimensionné": "Included and sized",
 "Prérequis côté client": "Client prerequisites",
 "Flux principal": "Main flow", "Suivi et information": "Monitoring and information",
 "Démo": "Demo", "Votre contribution": "Your contribution", "Total": "Total", "jours": "days", "j": "d",
 "Données fictives": "Fictitious data",
 "Slide masquée": "Hidden slide",
 "Contacts a completer": "Contacts to be completed",
 "Sources : ": "Sources: ",
 "Expériences principales": "Main experience",
 "Pilotage": "Steering",
 "Options, hors montant ferme": "Options, outside the firm amount",
 "Ce qui la déclenche": "What triggers it",
 "Montant € HT": "Amount € excl. VAT",
 "Signature, cachet, date\net bon pour accord": "Signature, stamp, date\nand approval",
 "Sous réserve du respect des hypothèses décrites dans la présente proposition, le montant total ferme et forfaitaire de notre accompagnement est de {montant}.":
  "Subject to the assumptions described in this proposal, the firm fixed price of our support is {montant}.",
 "Sur la base d'un engagement au temps passé aux conditions de charge décrites ci-dessous, le montant estimé de notre accompagnement est de {montant}.":
  "On a time-and-materials basis, under the effort assumptions described below, the estimated amount of our support is {montant}.",
 "Proposition valable 1 mois à compter de sa date d'émission.": "Proposal valid for 1 month from its date of issue.",
 "Facturation : 40 % à la commande, 60 % à la terminaison.": "Invoicing: 40% on order, 60% on completion.",
 "Facturation mensuelle sur le temps réellement consommé.": "Monthly invoicing on time actually spent.",
 "Frais de déplacement refacturés au réel.": "Travel expenses invoiced at cost.",
}


def definir(code):
 os.environ[VARIABLE] = "en" if str(code or "").strip().lower().startswith("en") else "fr"
 return os.environ[VARIABLE]


def anglais():
 return os.environ.get(VARIABLE, "fr") == "en"


def t(texte):
 return EN.get(texte, texte) if anglais() else texte
