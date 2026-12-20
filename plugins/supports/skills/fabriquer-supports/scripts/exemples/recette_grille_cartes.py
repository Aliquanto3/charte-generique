import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composition.commun import ecrire, svg
from composition import recettes as r

corps = r.bandeau("Quatre leviers commandent l'acceleration", numero=1) + "\n" + \
 r.grille_cartes([
  ("Donnees", ["Qualifier et exposer les donnees", "metier, au bon niveau de fraicheur."],
  "60", r.MARQUE),
  ("Outillage", ["Standardiser la chaine de", "developpement et de deploiement."],
  "103", r.MARQUE),
  ("Competences", ["Former les equipes metier avant", "l'ouverture du service."],
  "42", r.MARQUE),
  ("Gouvernance", ["Homologuer chaque agent et", "nommer son sponsor humain."],
  "50", r.ACCENT_SOMBRE),
 ], colonnes=2, hauteur=400)

if __name__ == "__main__":
 ecrire(os.path.join(os.path.dirname(os.path.abspath(__file__)),
      "recette-grille-cartes"), svg(1280, 620, corps))
