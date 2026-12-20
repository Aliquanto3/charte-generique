import json
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _chemin_contrat():
 return os.environ.get("CONTRAT_CHARTE") or os.path.join(RACINE, "contrat.json")


def _charger():
 chemin = _chemin_contrat()
 if not os.path.exists(chemin):
  raise FileNotFoundError(
   f"contrat de charte introuvable ({chemin}) : lancer le moteur via le "
   "`scripts/generer.py` d'un skill de charte, ou definir CONTRAT_CHARTE")
 with open(chemin, encoding="utf-8") as f:
  c = json.load(f)
 c["_racine"] = os.path.dirname(os.path.abspath(chemin))
 return c


CONTRAT = _charger()
RACINE_CHARTE = CONTRAT["_racine"]
NOM = CONTRAT["nom"]
ORGANISATION = CONTRAT.get("organisation", NOM)
# Le module commercial (proposition, chiffrage, CV, référence) n'est pas livré avec ce moteur :
# un contrat qui le demanderait est refusé par la commande, jamais construit à moitié.
COMMERCIAL = False


def chemin(relatif):
 if not relatif:
  return None
 return relatif if os.path.isabs(relatif) else os.path.join(RACINE_CHARTE, relatif)


TEMPLATE = chemin(CONTRAT["template"])
OSSATURE = CONTRAT["ossature"]
CONTENU = CONTRAT["contenu"]


def _zone(cle):
 z = CONTENU[cle]
 return (z["x"], z["y"], z["largeur"], z["hauteur"])


ZONE_CONTENU = _zone("zone")
ZONE_SOURCES = _zone("zone_sources")
LAYOUT_TITRE_SEUL = CONTENU["layout_titre_seul"]
IDX_SUR_TITRE = CONTENU.get("sur_titre")
IDX_MENTION = CONTENU.get("mention")
LAYOUTS_AUTORISES = CONTENU.get("layouts_autorises")
ZONE_GABARITS = CONTENU.get("zone_gabarits")
HABILLAGE = CONTENU.get("habillage")

import teintes as _teintes

_PAL = PALETTE = _teintes.completer(CONTRAT["palette_moteur"])


def couleur(role, diese=True):
 valeur = _PAL[role].lstrip("#").upper()
 return "#" + valeur if diese else valeur


TYPO = CONTRAT["typographie"]
POLICE_TITRES = TYPO["titres"]
POLICE_CORPS = TYPO["corps"]
POLICE_SVG = ", ".join(TYPO.get("pile_svg", [POLICE_CORPS, "Liberation Sans", "sans-serif"]))
MESURE = TYPO.get("mesure", {})
POLICES_MESURE = {False: chemin(MESURE.get("normal")), True: chemin(MESURE.get("gras"))}
MARGE_MESURE = MESURE.get("marge", 1.0)
AJUSTEMENT_MESURE = MESURE.get("ajustement")
ALIAS_RENDU = TYPO.get("alias_rendu", {})
DOSSIER_POLICES = chemin(TYPO.get("dossier_polices"))

PATTERNS = CONTRAT.get("patterns_retenus", {})
PATTERNS_RETENUS = {int(k) for k in PATTERNS}
ELEMENTS_FIXES = {int(k): v["elements"] for k, v in PATTERNS.items() if v.get("elements")}
LISTE_NOIRE = {int(k): v for k, v in CONTRAT.get("liste_noire", {}).items()}
AMORCES = CONTRAT.get("amorces", [])
