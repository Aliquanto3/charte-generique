import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composition.commun import (GRIS_TEXTE, POLICE, VIOLET,
        ZONE_CLIENT, ZONE_CSP, ZONE_US,
        boite, ecrire, fleche, legende, svg, zone)

LARGEUR, HAUTEUR = 1280, 620


def construire():
 corps = []

 corps.append(zone(34, 60, 560, 400, "Périmètre client", ZONE_CLIENT))
 corps.append(boite(58, 128, 244, 62, "Identité d'agent",
     ["une identité vérifiable", "par agent déployé"], taille=12))
 corps.append(boite(326, 128, 244, 62, "Sponsor humain",
     ["nommé, responsable,", "transféré au départ"], taille=12))
 corps.append(boite(58, 224, 244, 62, "Politique d'accès",
     ["accès conditionnel,", "périmètre de données"], taille=12))
 corps.append(boite(326, 224, 244, 62, "Homologation",
     ["dossier instruit", "avant production"], taille=12))
 corps.append(boite(58, 320, 512, 62, "Collecteur de journaux",
     ["vers le SIEM déjà en place — aucune chaîne parallèle"],
     taille=12))

 corps.append(zone(700, 60, 250, 224, "Fournisseur du modèle", ZONE_US))
 corps.append(boite(724, 128, 202, 56, "Inférence",
     ["région contractuelle"], accent=ZONE_US["trait"], taille=12))
 corps.append(boite(724, 200, 202, 56, "Journaux d'activité",
     ["Compliance API"], accent=ZONE_US["trait"], taille=12))

 corps.append(zone(700, 320, 250, 140, "Exploitation", ZONE_CSP))
 corps.append(boite(724, 384, 202, 56, "Registre des agents",
     ["source de vérité"], accent=ZONE_CSP["trait"], taille=12))

 corps.append(fleche(594, 156, 694, 156, "plein", VIOLET, "prompts"))
 corps.append(fleche(594, 244, 694, 232, "tirets", ZONE_US["trait"], "politique",
      dy=-12))
 corps.append(fleche(824, 262, 824, 314, "points", ZONE_CSP["trait"]))
 corps.append(fleche(594, 352, 694, 396, "points", ZONE_CSP["trait"], "journaux",
      dy=-14))

 corps.append(legende(34, 512, [
  ("plein", VIOLET, "Donnée métier"),
  ("tirets", ZONE_US["trait"], "Politique et télémétrie"),
  ("points", ZONE_CSP["trait"], "Journaux"),
  ("pastille", ZONE_CLIENT, "Sous contrôle client"),
  ("pastille", ZONE_US, "Hors UE"),
 ]))

 corps.append(f'<text x="34" y="556" font-family="{POLICE}" font-size="12.5" '
    f'fill="{GRIS_TEXTE}">Un agent sans sponsor identifié est retiré '
    f'du tenant sous quinze jours.</text>')
 return svg(LARGEUR, HAUTEUR, "\n".join(corps))


if __name__ == "__main__":
 ici = os.path.dirname(os.path.abspath(__file__))
 ecrire(os.path.join(ici, "chaine-de-controle"), construire())
