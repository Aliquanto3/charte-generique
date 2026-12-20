import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import teintes
from composition.commun import GRIS_TEXTE, ecrire, svg

LARGEUR, HAUTEUR = 1280, 500
AXE = 250
X0, XN = 110, 1170

ROUGE_SOMBRE = "#B3261E"  # jeton `clair.erreur` de la charte générique, figé
VERT_SOMBRE = teintes.teinte("accent-52")

JALONS = [
 (0.0, "Déc. 2025", "DÉPLOIEMENT", ["Claude Code ouvert à des", "milliers d'ingénieurs"],
 GRIS_TEXTE, "haut"),
 (4.0, "Avr. 2026", "DÉRIVE", ["Budget IA de l'année", "épuisé en quatre mois"],
 ROUGE_SOMBRE, "bas"),
 (5.7, "1er juin 2026", "DÉRIVE", ["L'unité de facturation", "passe au token"],
 ROUGE_SOMBRE, "haut"),
 (6.7, "30 juin 2026", "REPRISE", ["Sortie de l'outil,", "plafonds par personne"],
 VERT_SOMBRE, "bas"),
]
ETENDUE = 7.0


def position(mois):
 return X0 + (mois / ETENDUE) * (XN - X0)


def construire():
 corps = [f'<path d="M {X0 - 30} {AXE} L {XN + 34} {AXE}" '
   f'stroke="{teintes.teinte("filet")}" stroke-width="3"/>']

 corps.append(
  f'<path d="M {position(0):.0f} {AXE} L {position(4):.0f} {AXE}" '
  f'stroke="{teintes.teinte("filet")}" stroke-width="9" stroke-linecap="round"/>')
 corps.append(
  f'<text x="{position(2):.0f}" y="{AXE - 16}" text-anchor="middle" '
  f'font-family="Aptos, sans-serif" font-size="13" fill="{GRIS_TEXTE}">'
  f'quatre mois sans alerte</text>')

 for mois, date, nature, lignes, couleur, cote in JALONS:
  x = position(mois)
  corps.append(
   f'<circle cx="{x:.0f}" cy="{AXE}" r="9" fill="#FFFFFF" '
   f'stroke="{couleur}" stroke-width="4"/>')

  if cote == "haut":
   y_nature = AXE - 118
   corps.append(f'<path d="M {x:.0f} {AXE - 44} L {x:.0f} {AXE - 14}" '
      f'stroke="{couleur}" stroke-width="1.6"/>')
  else:
   y_nature = AXE + 56
   corps.append(f'<path d="M {x:.0f} {AXE + 14} L {x:.0f} {AXE + 44}" '
      f'stroke="{couleur}" stroke-width="1.6"/>')

  corps.append(
   f'<text x="{x:.0f}" y="{y_nature}" text-anchor="middle" '
   f'font-family="Aptos, sans-serif" font-size="12" font-weight="700" '
   f'letter-spacing="0.8" fill="{couleur}">{nature}</text>')
  corps.append(
   f'<text x="{x:.0f}" y="{y_nature + 24}" text-anchor="middle" '
   f'font-family="Aptos, sans-serif" font-size="17" font-weight="700" '
   f'fill="{teintes.teinte("encre")}">{date}</text>')
  for rang, ligne in enumerate(lignes):
   corps.append(
    f'<text x="{x:.0f}" y="{y_nature + 48 + rang * 19}" '
    f'text-anchor="middle" font-family="Aptos, sans-serif" '
    f'font-size="14" fill="{GRIS_TEXTE}">{ligne}</text>')

 return svg(LARGEUR, HAUTEUR, "\n".join(corps))


if __name__ == "__main__":
 ecrire("frise-finops-libre", construire())
