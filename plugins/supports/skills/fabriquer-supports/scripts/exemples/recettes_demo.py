import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composition.commun import ecrire, svg
from composition.recettes import (barres, chaine_etapes, chiffres, grille_blocs,
        liste_numerotee, opposition, proportions)

ICI = os.path.dirname(os.path.abspath(__file__))


def rendre(nom, corps, hauteur=660):
 ecrire(os.path.join(ICI, nom), svg(1280, hauteur, corps))


def main():
 rendre("recette-grille-blocs", grille_blocs([
  ("Identité", ["Chaque agent porte une identité", "vérifiable dans le tenant."]),
  ("Sponsor", ["Un humain nommé répond", "de chaque agent déployé."]),
  ("Politique", ["L'accès conditionnel s'applique", "aux agents comme aux salariés."]),
  ("Journaux", ["Les traces alimentent le SIEM", "déjà en place."]),
  ("Homologation", ["Aucune mise en production", "sans dossier instruit."]),
  ("Retrait", ["Un agent orphelin est retiré", "sous quinze jours."]),
 ], colonnes=3))

 rendre("recette-liste-numerotee", liste_numerotee([
  ("Ouvrir le registre des agents", "Tenu par la filière IA, mis à jour en continu."),
  ("Nommer un sponsor par direction", "La responsabilité suit la personne, pas l'outil."),
  ("Publier la politique d'accès", "Mêmes règles pour les agents et les salariés."),
  ("Brancher les journaux au SIEM", "Aucune chaîne de traitement parallèle."),
  ("Homologuer la première vague", "Périmètre de données déclaré à l'avance."),
  ("Arbitrer le budget 2027", "Sur la base du coût par requête observé."),
 ], colonnes=2))

 rendre("recette-opposition", opposition(
  ("Ce que couvre le cadre", [
   "Les agents déclarés dans le tenant",
   "Les accès aux données métier qualifiées",
   "Les journaux exposés au SIEM",
   "Les montées de version évaluées"]),
  ("Ce qu'il ne couvre pas", [
   "Les comptes personnels hors tenant",
   "Les extensions installées par les métiers",
   "Les modèles appelés depuis un poste local",
   "Les jeux de test non anonymisés"])))

 rendre("recette-chaine-etapes", chaine_etapes([
  ("Cadrage", ["registre et périmètre"]),
  ("Pilote", ["une direction, six mois"]),
  ("Industrialisation", ["par vagues métier"]),
  ("Revue", ["annuelle, en comité"]),
 ]), hauteur=340)

 rendre("recette-barres", barres([
  ("Assurance", 61), ("Banque de détail", 48), ("Secteur public", 34),
  ("Industrie", 29), ("Distribution", 17),
 ], unite=" %"), hauteur=520)

 rendre("recette-proportions", proportions([
  ("Agents déclarés", 94, ["sur le périmètre ouvert"]),
  ("Sponsors nommés", 61, ["reste huit directions"]),
  ("Journaux branchés", 17, ["chantier prioritaire"]),
 ]), hauteur=440)

 rendre("recette-chiffres", chiffres([
  ("40", "ETP sur la filière", ["dont 12 à temps plein"]),
  ("3 sem.", "délai d'homologation", ["contre 9 en janvier"]),
  ("0,04 €", "coût par requête", ["en baisse de 38 %"]),
  ("220", "agents au registre", ["sur 9 directions"]),
 ]), hauteur=340)


if __name__ == "__main__":
 main()
