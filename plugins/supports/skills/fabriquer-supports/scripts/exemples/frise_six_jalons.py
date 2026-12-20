import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import teintes
from composition.commun import (POLICE, VIOLET, GRIS_TEXTE, ecrire, svg)

LARGEUR, HAUTEUR = 1280, 470
AXE = 250
X0, XN = 90, 1190

JALONS = [
 (0,  "Fév. 2026",  ["Registre des agents ouvert"],            False, "haut"),
 (4,  "Juin 2026",  ["Sponsors nommés", "par direction"],      False, "bas"),
 (8,  "Oct. 2026",  ["Politique d'accès publiée"],             True,  "haut"),
 (12, "Fév. 2027",  ["Journaux branchés au SIEM"],             False, "bas"),
 (16, "Juin 2027",  ["Première vague homologuée"],             True,  "haut"),
 (22, "Déc. 2027",  ["Évaluation automatisée"],                False, "bas"),
]
ETENDUE = 22


def position(mois):
 return X0 + (mois / ETENDUE) * (XN - X0)


def construire():
 corps = [f'<path d="M {X0 - 28} {AXE} L {XN + 30} {AXE}" '
   f'stroke="{teintes.teinte("filet")}" stroke-width="3"/>']

 for mois, date, lignes, fort, cote in JALONS:
  x = position(mois)
  couleur = VIOLET if fort else teintes.teinte("encre+36")
  rayon = 9 if fort else 5.5
  corps.append(
   f'<circle cx="{x:.0f}" cy="{AXE}" r="{rayon}" '
   f'fill="{"#FFFFFF" if fort else couleur}" stroke="{couleur}" '
   f'stroke-width="{3 if fort else 0}"/>')

  if cote == "haut":
   bout, y_date = AXE - 34, AXE - 108
   corps.append(f'<path d="M {x:.0f} {bout} L {x:.0f} {AXE - 12}" '
      f'stroke="{couleur}" stroke-width="1.4"/>')
   y_lignes = y_date + 22
  else:
   bout, y_date = AXE + 34, AXE + 52
   corps.append(f'<path d="M {x:.0f} {AXE + 12} L {x:.0f} {bout}" '
      f'stroke="{couleur}" stroke-width="1.4"/>')
   y_lignes = y_date + 22

  ancre, x_texte = "middle", x
  if mois == 0:
   ancre, x_texte = "start", x - 12
  elif mois == ETENDUE:
   ancre, x_texte = "end", x + 12

  corps.append(
   f'<text x="{x_texte:.0f}" y="{y_date}" text-anchor="{ancre}" '
   f'font-family="{POLICE}" font-size="{15 if fort else 13.5}" '
   f'font-weight="700" fill="{VIOLET if fort else GRIS_TEXTE}">{date}</text>')
  for rang, ligne in enumerate(lignes):
   corps.append(
    f'<text x="{x_texte:.0f}" y="{y_lignes + rang * 17}" '
    f'text-anchor="{ancre}" font-family="{POLICE}" font-size="12.5" '
    f'fill="{GRIS_TEXTE}">{ligne}</text>')

 return svg(LARGEUR, HAUTEUR, "\n".join(corps))


if __name__ == "__main__":
 ici = os.path.dirname(os.path.abspath(__file__))
 ecrire(os.path.join(ici, "frise-six-jalons"), construire())
