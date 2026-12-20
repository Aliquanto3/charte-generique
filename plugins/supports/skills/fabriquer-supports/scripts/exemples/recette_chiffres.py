import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composition.commun import ecrire, svg
from composition import recettes as r

corps = r.bandeau("Les ordres de grandeur retenus", degrade="violet_bleu") + "\n" + \
 r.chiffres([
  ("4 mois", "de pilote", ["avant la premiere mesure", "de gain reel"], "101"),
  ("3 metiers", "au perimetre", ["retenus sur onze", "candidats"], "42"),
  ("11", "agents homologues", ["a la fin de la premiere", "vague"], "52"),
 ], hauteur=300)

if __name__ == "__main__":
 ecrire(os.path.join(os.path.dirname(os.path.abspath(__file__)),
      "recette-chiffres"), svg(1280, 500, corps))
