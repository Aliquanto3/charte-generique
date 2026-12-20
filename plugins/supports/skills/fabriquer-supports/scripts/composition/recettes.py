# -*- coding: utf-8 -*-
import base64

from . import commun as _commun
from .commun import (BLANC, ENCRE, GRIS_TEXTE, MARGE_HAUTE, POLICE, e, logo,
     VIOLET, boite, fleche, picto, px_min, largeur_texte, replier)

import teintes

_PARA, _FLUX = ' data-para="1"', ' data-flux="1"'


def _plancher():
 return _commun.PLANCHER_PX


PLANCHER_PX = _commun.PLANCHER_PX

_ch = _commun._charte
PANNEAU = _ch.couleur("panneau")
GRIS_SEC = _ch.couleur("gris_sec")
VIOLET_MID = _ch.couleur("marque_mid")
BLEU_PROFOND = _ch.couleur("profond")
BLEU_MID = _ch.couleur("profond_mid")
VERT_CHARTE = _ch.couleur("accent")
VERT_SOMBRE = _ch.couleur("accent_sombre")
BANDEAU_H = 40
SEGMENTS_DEGRADE = 30

TITRE_PX = 23
CORPS_PX = 18
INTERLIGNE_PX = 25

GRIS_FILET = _ch.couleur("filet")
GRIS_FOND = _ch.couleur("fond_doux")

ZONE = {"x": 40, "largeur": 1200, "hauteur": 537}
CANEVAS = (1280, 660)


def _texte(x, y, contenu, taille=CORPS_PX, couleur=GRIS_TEXTE, gras=False,
  ancre="start"):
 poids = ' font-weight="700"' if gras else ""
 return (f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{ancre}" '
   f'font-family="{POLICE}" font-size="{taille}"{poids} '
   f'fill="{couleur}">{e(contenu)}</text>')


def _replier(texte, largeur, taille, gras=False):
 return replier(texte, max(largeur - 6, 20), taille, gras)


def _bloc(x, y, lignes, taille=CORPS_PX, interligne=INTERLIGNE_PX,
  couleur=GRIS_TEXTE, ancre="start", gras=False, largeur=None,
  centre_vertical=None, paragraphes=False, espace=None):
 if paragraphes:
  if largeur is None:
   raise ValueError("_bloc : paragraphes=True exige une largeur")
  espace = round(taille * 0.5) if espace is None else espace
  lignes = [str(l) for l in lignes if str(l).strip()] or [""]
  n = sum(len(_replier(l, largeur, taille, gras)) for l in lignes)
  h = (n - 1) * interligne + (len(lignes) - 1) * espace
  if centre_vertical is not None:
   y = centre_vertical - h / 2 + taille * 0.15
  spans, premier = [], True
  for l in lignes:
   for i, part in enumerate(_replier(l, largeur, taille, gras)):
    dy = 0 if premier else interligne + (espace if i == 0 else 0)
    spans.append(f'<tspan x="{x:.0f}" dy="{dy:.0f}"{_PARA if i == 0 else ""}>{e(part)}</tspan>')
    premier = False
  poids = ' font-weight="700"' if gras else ""
  return (f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{ancre}" '
    f'font-family="{POLICE}" font-size="{taille}"{poids} '
    f'fill="{couleur}" data-largeur="{largeur:.0f}" '
    f'data-interligne="{interligne:.0f}" data-espace="{espace:.0f}">{"".join(spans)}</text>')
 if centre_vertical is not None and largeur is not None:
  n = sum(len(_replier(l, largeur, taille, gras)) for l in lignes)
  y = centre_vertical - (n - 1) * interligne / 2 + taille * 0.15
 """Un paragraphe multi-ligne = UNE seule zone de texte dans le PPTX.

    Emettre une ligne par <text> produirait autant de zones de texte : le
    destinataire doit alors reprendre chaque ligne a la main des qu'il
    reformule. `data-largeur` dit au convertisseur de creer une seule boite
    de cette largeur, chaque <tspan> devenant un paragraphe.
    """
 flux = largeur is not None
 if flux:
  repliees = []
  for l in lignes:
   repliees += _replier(l, largeur, taille, gras)
  lignes = repliees or [""]
 if largeur is None:
  largeur = max(len(l) for l in lignes) * taille * (0.60 if gras else 0.53) + 12
 poids = ' font-weight="700"' if gras else ""
 spans = "".join(
  f'<tspan x="{x:.0f}" dy="{0 if rang == 0 else interligne:.0f}">{e(l)}</tspan>'
  for rang, l in enumerate(lignes))
 return (f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{ancre}" '
   f'font-family="{POLICE}" font-size="{taille}"{poids} '
   f'fill="{couleur}" data-largeur="{largeur:.0f}" '
   f'data-interligne="{interligne:.0f}"'
   f'{_FLUX if flux else ""}>{spans}</text>')


def _lignes(x, y, lignes, taille=CORPS_PX, interligne=INTERLIGNE_PX,
   couleur=GRIS_TEXTE, ancre="start", largeur=None):
 if not lignes:
  return []
 return [_bloc(x, y, lignes, taille, interligne, couleur, ancre,
    largeur=largeur)]


def hauteur_bloc(lignes, largeur, taille, interligne=None, gras=False, paragraphes=False, espace=None):
 interligne = interligne or round(taille * 1.4)
 lignes = [str(l) for l in lignes if str(l).strip()]
 if not lignes:
  return 0
 n = sum(len(_replier(l, largeur, taille, gras)) for l in lignes)
 espace = (round(taille * 0.5) if espace is None else espace) if paragraphes else 0
 return n * interligne + (len(lignes) - 1) * espace


def texte_en_boite(x, y, w, h, lignes, taille=None, couleur=GRIS_TEXTE, gras=False,
    ancre="start", ancrage="haut", paragraphes=True, marge=0,
    taille_min=None, nom=""):
 taille = taille or CORPS_PX
 taille_min = taille_min or _plancher()
 lignes = [str(l) for l in (lignes if isinstance(lignes, (list, tuple)) else [lignes])]
 largeur = w - 2 * marge
 def h_a(t):
  return hauteur_bloc(lignes, largeur, t, round(t * 1.4), gras, paragraphes)
 while taille > taille_min and h_a(taille) > h - 2 * marge:
  taille -= 1
 hu = h_a(taille)
 corps = []
 if hu > h - 2 * marge + 1:
  corps.append(f"<!-- avertissement : texte {(nom or lignes[0])[:30]!r} : {hu:.0f} px a {taille:g} px "
     f"ne tiennent pas dans {h:.0f} px de boite, le texte deborde : raccourcir ou agrandir -->")
 inter = round(taille * 1.4)
 tx = {"start": x + marge, "middle": x + w / 2, "end": x + w - marge}[ancre]
 if ancrage == "centre":
  y0 = y + h / 2 - hu / 2 + taille * 0.85
 else:
  y0 = y + marge + taille
 corps.append(_bloc(tx, y0, lignes, taille, inter, couleur, ancre, gras,
     largeur=largeur, paragraphes=paragraphes))
 return "\n".join(corps), hu


def puces(x, y, items, taille=None, interligne=None, couleur=None, couleur_puce=VIOLET,
  largeur=400, espace=None, retrait=None, taille_puce=1.2):
 taille = px_min(taille or _plancher())
 interligne = interligne or round(taille * 1.4)
 espace = round(taille * 0.55) if espace is None else espace
 retrait = retrait or round(taille * 1.1)
 couleur = couleur or GRIS_SEC
 items = [str(i) for i in items if str(i).strip()] or [""]
 corps, spans, yl = [], [], y
 for rang, item in enumerate(items):
  for i, ligne in enumerate(_replier(item, largeur - retrait, taille)):
   dy = 0 if (rang == 0 and i == 0) else interligne + (espace if i == 0 else 0)
   yl += dy
   if i == 0:
    corps.append(f'<circle cx="{x + taille * 0.3:.0f}" cy="{yl - taille * 0.33:.0f}" '
       f'r="{taille * 0.2:.1f}" fill="{couleur_puce}" data-apercu="1"/>')
   spans.append(f'<tspan x="{x + retrait:.0f}" dy="{dy:.0f}"{_PARA if i == 0 else ""}>{e(ligne)}</tspan>')
 corps.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="{POLICE}" font-size="{taille:g}" '
    f'fill="{couleur}" data-largeur="{largeur:.0f}" data-interligne="{interligne:.0f}" '
    f'data-puces="{couleur_puce}" data-espace="{espace:.0f}" data-retrait="{retrait:.0f}" '
    f'data-taille-puce="{taille_puce:g}">{"".join(spans)}</text>')
 return "\n".join(corps), yl - y + taille


_puces = puces


def grille_blocs(items, colonnes=3, x=None, y=None, largeur=None, hauteur=None,
    gouttiere=24, encadre=True):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 24 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 hauteur = ZONE["hauteur"] if hauteur is None else hauteur

 if not items:
  raise ValueError("grille_blocs : aucun item")
 if colonnes < 1:
  raise ValueError(f"grille_blocs : colonnes={colonnes}, il en faut au moins une")
 rangees = -(-len(items) // colonnes)
 largeur_bloc = (largeur - gouttiere * (colonnes - 1)) / colonnes
 hauteur_bloc = (hauteur - gouttiere * (rangees - 1)) / rangees
 marge = 24
 corps = []
 besoin = TITRE_PX + 14 + max(len(i[1]) for i in items) * INTERLIGNE_PX + 2 * marge
 if hauteur_bloc < besoin:
  corps.append(f"<!-- avertissement : grille_blocs {len(items)} blocs sur {colonnes} colonnes, "
     f"hauteur de bloc {hauteur_bloc:.0f} px pour {besoin:.0f} px de texte : "
     f"scinder la slide ou reduire les lignes -->")

 for rang, item in enumerate(items):
  titre, lignes = item[0], item[1]
  accent = item[2] if len(item) > 2 else VIOLET
  pictogramme = item[3] if len(item) > 3 else None
  bx = x + (rang % colonnes) * (largeur_bloc + gouttiere)
  by = y + (rang // colonnes) * (hauteur_bloc + gouttiere)
  if encadre:
   corps.append(f'<rect x="{bx:.0f}" y="{by:.0f}" '
      f'width="{largeur_bloc:.0f}" height="{hauteur_bloc:.0f}" '
      f'rx="8" fill="{BLANC}" stroke="{GRIS_FILET}" '
      f'stroke-width="1.2"/>')
   corps.append(f'<rect x="{bx:.0f}" y="{by:.0f}" width="4" '
      f'height="{hauteur_bloc:.0f}" rx="2" fill="{accent}"/>')
  else:
   corps.append(f'<path d="M {bx:.0f} {by:.0f} '
      f'L {bx + largeur_bloc:.0f} {by:.0f}" '
      f'stroke="{accent}" stroke-width="2.5"/>')
  hauteur_texte = ((56 if pictogramme else 0) + TITRE_PX + 14
      + len(lignes) * INTERLIGNE_PX)
  ty = by + (hauteur_bloc - hauteur_texte) / 2 + TITRE_PX
  if pictogramme:
   corps.append(picto(pictogramme, bx + marge, ty - TITRE_PX, 40))
   ty += 56
  corps.append(_texte(bx + marge, ty, titre, TITRE_PX, ENCRE, True))
  corps.extend(_lignes(bx + marge, ty + TITRE_PX + 6, lignes,
       largeur=largeur_bloc - 2 * marge))
 return "\n".join(corps)


def liste_numerotee(items, colonnes=1, x=None, y=None, largeur=None,
     hauteur=None, accent=VIOLET):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 24 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 hauteur = ZONE["hauteur"] if hauteur is None else hauteur

 par_colonne = -(-len(items) // colonnes)
 largeur_colonne = (largeur - 48 * (colonnes - 1)) / colonnes
 interligne = hauteur / par_colonne

 corps = []
 for rang, item in enumerate(items):
  titre, description = (item, None) if isinstance(item, str) else item
  cx = x + (rang // par_colonne) * (largeur_colonne + 48)
  cy = y + 18 + (rang % par_colonne) * interligne
  corps.append(f'<circle cx="{cx + 21}" cy="{cy}" r="21" fill="{accent}"/>')
  corps.append(_texte(cx + 21, cy + 6, f"{rang + 1:02d}", CORPS_PX, BLANC,
       True, "middle"))
  corps.append(_texte(cx + 58, cy + 1, titre, TITRE_PX - 3, ENCRE, True))
  if description:
   corps.append(_texte(cx + 58, cy + 28, description, CORPS_PX))
  if (rang % par_colonne) < par_colonne - 1 and rang < len(items) - 1:
   corps.append(f'<path d="M {cx + 58} {cy + 52:.0f} '
      f'L {cx + largeur_colonne:.0f} {cy + 52:.0f}" '
      f'stroke="{GRIS_FILET}" stroke-width="1.2"/>')
 return "\n".join(corps)


def opposition(gauche, droite, x=40, y=None, largeur=1200, hauteur=440,
   couleur_gauche=VIOLET, couleur_droite=_ch.couleur("oppose")):
 y = MARGE_HAUTE + 20 if y is None else y
 largeur_colonne = (largeur - 40) / 2
 t_titre = px_min(19)
 corps = []
 for rang, ((titre, lignes), couleur) in enumerate(
   ((gauche, couleur_gauche), (droite, couleur_droite))):
  cx = x + rang * (largeur_colonne + 40)
  titre_l = _replier(titre, largeur_colonne - 40, t_titre, True)
  h_tete = 26 + len(titre_l) * t_titre * 1.2
  corps.append(f'<rect x="{cx}" y="{y}" width="{largeur_colonne}" '
     f'height="{hauteur}" rx="10" fill="{BLANC}" '
     f'stroke="{couleur}" stroke-width="1.6"/>')
  corps.append(f'<rect x="{cx}" y="{y}" width="{largeur_colonne}" '
     f'height="{h_tete:.0f}" rx="10" fill="{couleur}"/>')
  corps.append(f'<rect x="{cx}" y="{y + h_tete - 12:.0f}" width="{largeur_colonne}" '
     f'height="12" fill="{couleur}"/>')
  corps.append(_bloc(cx + 20, y + 13 + t_titre, [titre], t_titre, t_titre * 1.2, BLANC,
      gras=True, largeur=largeur_colonne - 40))
  taille = CORPS_PX
  while taille > _plancher() and hauteur_bloc(lignes, largeur_colonne - 60, taille,
             round(taille * 1.4), paragraphes=True) > hauteur - h_tete - 40:
   taille -= 1
  liste, hu = puces(cx + 22, y + h_tete + 22 + taille, list(lignes), taille, None, GRIS_SEC,
      couleur, largeur=largeur_colonne - 44)
  if hu > hauteur - h_tete - 30:
   corps.append(f"<!-- avertissement : opposition {titre[:30]!r} : {hu:.0f} px de liste pour "
      f"{hauteur - h_tete - 30:.0f} px disponibles, le texte deborde -->")
  corps.append(liste)
 return "\n".join(corps)


def chaine_etapes(etapes, x=40, y=None, largeur=1200, hauteur=110,
    accent=VIOLET):
 y = MARGE_HAUTE + 40 if y is None else y
 nombre = len(etapes)
 fleche_largeur = 34
 largeur_etape = (largeur - fleche_largeur * (nombre - 1)) / nombre

 corps = []
 for rang, (titre, lignes) in enumerate(etapes):
  ex = x + rang * (largeur_etape + fleche_largeur)
  corps.append(boite(ex, y, largeur_etape, hauteur, titre, lignes,
      accent=accent))
  if rang < nombre - 1:
   milieu = y + hauteur / 2
   corps.append(fleche(ex + largeur_etape + 6, milieu,
        ex + largeur_etape + fleche_largeur - 6, milieu,
        couleur=accent))
 return "\n".join(corps)


def barres(series, x=40, y=None, largeur=1000, hauteur=380, unite="",
  accent=VIOLET):
 valeurs = [v for _, v in series]
 if any(v < 0 for v in valeurs):
  raise ValueError(f"barres : valeur negative dans {valeurs} — une barre ne se dessine pas en negatif")
 if not valeurs or max(valeurs) <= 0:
  raise ValueError("barres : toutes les valeurs sont nulles")
 y = MARGE_HAUTE + 20 if y is None else y
 maximum = max(valeur for _, valeur in series) or 1
 pas = hauteur / len(series)
 largeur_libelle = max(220, max(largeur_texte(l, px_min(13.5)) for l, _ in series) + 24)
 largeur_barre = largeur - largeur_libelle - 90
 if pas < px_min(13.5) * 1.6:
  corps_avert = (f"<!-- avertissement : barres : {len(series)} barres sur {hauteur} px, "
     f"pas de {pas:.0f} px trop serre pour le plancher -->")
 else:
  corps_avert = None

 corps = [corps_avert] if corps_avert else []
 for rang, (libelle, valeur) in enumerate(series):
  by = y + rang * pas
  longueur = largeur_barre * valeur / maximum
  corps.append(_texte(x + largeur_libelle - 12, by + 18, libelle, px_min(13.5),
       ENCRE, False, "end"))
  corps.append(f'<rect x="{x + largeur_libelle}" y="{by + 2}" '
     f'width="{longueur:.0f}" height="22" rx="3" fill="{accent}"/>')
  corps.append(_texte(x + largeur_libelle + longueur + 12, by + 18,
       f"{valeur}{unite}", px_min(13.5), ENCRE, True))
 return "\n".join(corps)


def proportions(parts, x=40, y=None, rayon=70, ecart=300, accent=VIOLET):
 y = MARGE_HAUTE + 60 if y is None else y
 circonference = 2 * 3.14159 * (rayon - 11)
 corps = []
 for rang, part in enumerate(parts):
  libelle, pourcentage = part[0], part[1]
  lignes = part[2] if len(part) > 2 else ()
  cx = x + rayon + rang * ecart
  cy = y + rayon
  corps.append(f'<circle cx="{cx}" cy="{cy}" r="{rayon - 11}" fill="none" '
     f'stroke="{GRIS_FOND}" stroke-width="22"/>')
  corps.append(
   f'<circle cx="{cx}" cy="{cy}" r="{rayon - 11}" fill="none" '
   f'stroke="{accent}" stroke-width="22" stroke-linecap="butt" '
   f'stroke-dasharray="{circonference * pourcentage / 100:.1f} '
   f'{circonference:.1f}" transform="rotate(-90 {cx} {cy})"/>')
  corps.append(_texte(cx, cy + 8, f"{pourcentage} %", 22, ENCRE, True,
       "middle"))
  corps.append(_texte(cx, cy + rayon + 34, libelle, px_min(14.5), VIOLET, True,
       "middle"))
  corps.extend(_lignes(cx, cy + rayon + 58, lignes, ancre="middle"))
 return "\n".join(corps)


def chiffres(items, x=None, y=None, largeur=None, hauteur=300, accent=VERT_SOMBRE,
   sur_panneau=True, taille_valeur=44):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 corps = [panneau(x - 14, y - 16, largeur + 28, hauteur + 32)] if sur_panneau else []
 lc = (largeur - 22 * (len(items) - 1)) / len(items)
 t_lib = px_min(19)
 t_lignes = px_min(17)
 for rang, item in enumerate(items):
  valeur, libelle = item[0], item[1]
  lignes = list(item[2]) if len(item) > 2 else []
  pic = item[3] if len(item) > 3 else None
  cx = x + rang * (lc + 22)
  corps.append(f'<rect x="{cx:.0f}" y="{y}" width="{lc:.0f}" '
     f'height="{hauteur}" rx="10" fill="{BLANC}"/>')
  tv = taille_valeur
  while tv > 24 and largeur_texte(valeur, tv, True) > lc - 24:
   tv -= 2
  if largeur_texte(valeur, tv, True) > lc - 24:
   corps.append(f"<!-- avertissement : chiffres : valeur {valeur!r} plus large que sa carte -->")
  lib_l = _replier(libelle, lc - 24, t_lib, True)
  lig_l = []
  for l in lignes:
   lig_l += _replier(l, lc - 24, t_lignes)
  h_pic = 62 if pic else 0
  h_val = tv * 1.1
  h_lib = len(lib_l) * t_lib * 1.25
  h_filet = 22
  h_lig = len(lig_l) * t_lignes * 1.45
  total = h_pic + h_val + 10 + h_lib + h_filet + h_lig
  if total > hauteur - 20:
   corps.append(f"<!-- avertissement : chiffres : carte {libelle[:25]!r} : {total:.0f} px de contenu "
      f"pour {hauteur} px, le texte deborde : raccourcir ou agrandir -->")
  yc = y + max(14, (hauteur - total) / 2)
  if pic:
   corps.append(picto(pic, cx + lc / 2 - 24, yc, 48))
   yc += h_pic
  yc += h_val
  corps.append(_texte(cx + lc / 2, yc - tv * 0.15, valeur, tv, accent, True, "middle"))
  yc += 10 + t_lib
  corps.append(_bloc(cx + lc / 2, yc, [libelle], t_lib, t_lib * 1.25, ENCRE, "middle", True, largeur=lc - 24))
  yc += (len(lib_l) - 1) * t_lib * 1.25 + 12
  corps.append(f'<rect x="{cx + lc / 2 - 30:.0f}" y="{yc:.0f}" width="60" '
     f'height="3" rx="1.5" fill="{GRIS_FILET}"/>')
  yc += 12 + t_lignes
  if lignes:
   corps.append(_bloc(cx + lc / 2, yc, lignes, t_lignes, t_lignes * 1.45, GRIS_SEC, "middle",
       largeur=lc - 24, paragraphes=True, espace=0))
 return "\n".join(corps)


CATALOGUE = {
 "grille_blocs": "n blocs titre + description (remplace 39, 43)",
 "liste_numerotee": "liste d'items numerotes (remplace 57, 65)",
 "opposition": "deux colonnes opposees (remplace 60, 61, 72, 73)",
 "chaine_etapes": "etapes reliees par des fleches (remplace 15, 62, 68)",
 "barres": "barres horizontales de comparaison (remplace 33, 35)",
 "proportions": "anneaux de pourcentage (remplace 30)",
 "chiffres": "chiffres cles alignes (remplace 21, 31, 36, 66)",
 "puces": "liste a puces en UNE zone de texte, puces natives (primitive)",
 "texte_en_boite": "texte contraint a une boite, taille descendue au plancher, avertit (primitive)",
 "grille_cartes": "grille de cartes a pictogramme — variante par defaut de grille_blocs (regle 9)",
 "duo_cartes": "opposition en deux cartes a en-tete plein et pictogramme",
 "etapes_cartes": "liste numerotee en cartes, pastille pleine",
 "chevrons": "processus en chevrons (formes natives)",
 "losanges": "options en losanges",
 "bandeau": "bandeau de section (primitive)",
 "panneau": "panneau de profondeur gris chaud (primitive)",
 "carte": "carte blanche a filet d'accent (primitive)",
}



def _hex(c):
 return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def _melange(a, b, t):
 ra, rb = _hex(a), _hex(b)
 return "#%02X%02X%02X" % tuple(round(ra[i] + (rb[i] - ra[i]) * t)
        for i in range(3))


def _degrade(x, y, w, h, arrets, arrondi=False):
 corps = []
 x0, xn = (x + h / 2, x + w - h / 2) if arrondi else (x, x + w)
 pas = (xn - x0) / SEGMENTS_DEGRADE
 for i in range(SEGMENTS_DEGRADE):
  t = i / (SEGMENTS_DEGRADE - 1)
  c = (_melange(arrets[0], arrets[1], t / 0.5) if t <= 0.5
   else _melange(arrets[1], arrets[2], (t - 0.5) / 0.5))
  corps.append(f'<rect x="{x0 + i * pas:.1f}" y="{y}" '
     f'width="{pas + 1.2:.1f}" height="{h}" fill="{c}"/>')
 if arrondi:
  corps.insert(0, f'<circle cx="{x + h / 2}" cy="{y + h / 2}" '
      f'r="{h / 2}" fill="{arrets[0]}"/>')
  corps.append(f'<circle cx="{x + w - h / 2}" cy="{y + h / 2}" '
     f'r="{h / 2}" fill="{arrets[2]}"/>')
 return corps


DEGRADES = {
 "violet_vert": [VIOLET, VIOLET_MID, VERT_SOMBRE],
 "vert_violet": [VERT_CHARTE, VIOLET, BLEU_PROFOND],
 "violet_bleu": [VIOLET, BLEU_MID, BLEU_PROFOND],
}


def bandeau(texte, x=None, y=None, largeur=None, numero=None,
   degrade="violet_vert", natif=True):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 20 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 arrets = DEGRADES[degrade]
 if natif:
  corps = [f'<rect x="{x}" y="{y}" width="{largeur}" height="{BANDEAU_H}" '
    f'rx="{BANDEAU_H / 2}" fill="{arrets[0]}" '
    f'data-degrade="{",".join(arrets)}" data-angle="20"/>']
 else:
  corps = _degrade(x, y, largeur, BANDEAU_H, arrets, arrondi=True)
 tx = x + 26
 if numero is not None:
  corps.append(f'<circle cx="{x + 24}" cy="{y + BANDEAU_H / 2}" r="13" '
     f'fill="{BLANC}"/>')
  corps.append(_texte(x + 24, y + BANDEAU_H / 2 + 6, str(numero), 18,
       VIOLET, True, "middle"))
  tx = x + 50
 corps.append(_texte(tx, y + BANDEAU_H / 2 + 6, texte, 18, BLANC, True))
 return "\n".join(corps)


def panneau(x, y, w, h):
 return (f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" '
   f'rx="14" fill="{PANNEAU}"/>')


def carte(x, y, w, h, titre, lignes=(), pictogramme=None, accent=VIOLET,
  taille_titre=21, taille_corps=None, ancrage="centre", puces_natives=False):
 corps = [f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" '
   f'rx="10" fill="{BLANC}"/>',
   f'<rect x="{x:.0f}" y="{y:.0f}" width="5" height="{h:.0f}" '
   f'rx="2.5" fill="{accent}"/>']
 lignes = [str(l) for l in lignes if str(l).strip()]
 titre_l = _replier(titre, w - 48, taille_titre, True)
 h_titre = 34 + (len(titre_l) - 1) * taille_titre * 1.15
 h_picto = 62 if pictogramme else 0
 taille = taille_corps or CORPS_PX
 def h_lignes(t):
  return hauteur_bloc(lignes, w - 48 - (24 if puces_natives else 0), t, round(t * 1.45),
       paragraphes=True) if lignes else 0
 while taille > _plancher() and h_picto + h_titre + h_lignes(taille) > h - 30:
  taille -= 1
 if lignes and h_picto + h_titre + h_lignes(taille) > h - 30:
  corps.append(f"<!-- avertissement : carte {titre[:30]!r} : {h_lignes(taille):.0f} px de texte a {taille} px ne tiennent pas "
     f"dans {h:.0f} px de carte, le texte deborde : raccourcir ou agrandir la carte -->")
 haut = h_picto + h_titre + h_lignes(taille)
 y0 = y + (22 if ancrage == "haut" else max(22, (h - haut) / 2))
 if pictogramme:
  corps.append(picto(pictogramme, x + 24, y0, 44))
  y0 += 62
 corps.append(_bloc(x + 24, y0 + 14, [titre], taille_titre, taille_titre * 1.15, ENCRE, gras=True, largeur=w - 48))
 yl = y0 + 48 + (len(titre_l) - 1) * taille_titre * 1.15
 if lignes and puces_natives:
  liste, _ = puces(x + 24, yl, lignes, taille, round(taille * 1.45), GRIS_SEC, accent, largeur=w - 48)
  corps.append(liste)
 elif lignes:
  corps.append(_bloc(x + 24, yl, lignes, taille, round(taille * 1.45), GRIS_SEC, largeur=w - 48,
      paragraphes=True))
 return "\n".join(corps)


def grille_cartes(items, colonnes=2, x=None, y=None, largeur=None, hauteur=380,
    gouttiere=22, sur_panneau=True):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 corps = [panneau(x - 14, y - 16, largeur + 28, hauteur + 32)] if sur_panneau else []
 rangees = -(-len(items) // colonnes)
 lw = (largeur - gouttiere * (colonnes - 1)) / colonnes
 lh = (hauteur - gouttiere * (rangees - 1)) / rangees
 for rang, item in enumerate(items):
  pic = item[2] if len(item) > 2 else None
  acc = item[3] if len(item) > 3 else VIOLET
  corps.append(carte(x + (rang % colonnes) * (lw + gouttiere),
      y + (rang // colonnes) * (lh + gouttiere),
      lw, lh, item[0], item[1], pic, acc))
 return "\n".join(corps)


def duo_cartes(gauche, droite, x=None, y=None, largeur=None, hauteur=340,
   couleur_gauche=VIOLET, couleur_droite=_ch.couleur("oppose")):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 corps = [panneau(x - 14, y - 16, largeur + 28, hauteur + 32)]
 lw = (largeur - 36) / 2
 t_titre = px_min(19)
 for rang, (bloc, couleur) in enumerate(((gauche, couleur_gauche),
           (droite, couleur_droite))):
  titre, lignes = bloc[0], list(bloc[1])
  pic = bloc[2] if len(bloc) > 2 else None
  cx = x + rang * (lw + 36)
  titre_l = _replier(titre, lw - 44, t_titre, True)
  h_tete = 24 + len(titre_l) * t_titre * 1.2
  corps.append(f'<rect x="{cx:.0f}" y="{y}" width="{lw:.0f}" '
     f'height="{hauteur}" rx="10" fill="{BLANC}"/>')
  corps.append(f'<rect x="{cx:.0f}" y="{y}" width="{lw:.0f}" height="{h_tete:.0f}" '
     f'rx="10" fill="{couleur}"/>')
  corps.append(f'<rect x="{cx:.0f}" y="{y + h_tete - 12:.0f}" width="{lw:.0f}" '
     f'height="12" fill="{couleur}"/>')
  corps.append(_bloc(cx + 22, y + 12 + t_titre, [titre], t_titre, t_titre * 1.2, BLANC,
      gras=True, largeur=lw - 44))
  if pic:
   corps.append(picto(pic, cx + lw - 62, y + h_tete + 16, 40))
  largeur_liste = lw - 48 - (56 if pic else 0)
  dispo = hauteur - h_tete - 44
  taille = CORPS_PX
  while taille > _plancher() and hauteur_bloc(lignes, largeur_liste - 20, taille,
             round(taille * 1.4), paragraphes=True) > dispo:
   taille -= 1
  liste, hu = puces(cx + 24, y + h_tete + 22 + taille, lignes, taille, None, GRIS_SEC,
      couleur, largeur=largeur_liste)
  if hu > dispo + 10:
   corps.append(f"<!-- avertissement : duo_cartes {titre[:30]!r} : {hu:.0f} px de liste pour "
      f"{dispo:.0f} px disponibles, le texte deborde -->")
  corps.append(liste)
 return "\n".join(corps)


def etapes_cartes(items, colonnes=2, x=None, y=None, largeur=None, hauteur=300,
    accent=VIOLET):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 corps = [panneau(x - 14, y - 16, largeur + 28, hauteur + 32)]
 rangees = -(-len(items) // colonnes)
 lw = (largeur - 22 * (colonnes - 1)) / colonnes
 lh = (hauteur - 16 * (rangees - 1)) / rangees
 for rang, (titre, ligne) in enumerate(items):
  cx = x + (rang % colonnes) * (lw + 22)
  cy = y + (rang // colonnes) * (lh + 16)
  corps.append(f'<rect x="{cx:.0f}" y="{cy:.0f}" width="{lw:.0f}" '
     f'height="{lh:.0f}" rx="10" fill="{BLANC}"/>')
  corps.append(f'<circle cx="{cx + 34}" cy="{cy + lh / 2}" r="17" '
     f'fill="{accent}"/>')
  corps.append(_texte(cx + 34, cy + lh / 2 + 7, f"{rang + 1:02d}", 17,
       BLANC, True, "middle"))
  corps.append(_texte(cx + 66, cy + lh / 2 - 6, titre, 19, ENCRE, True))
  lignes_ = [ligne] if isinstance(ligne, str) else list(ligne)
  corps.append(_bloc(cx + 66, cy + lh / 2 + 22, lignes_, _plancher(), 24, GRIS_SEC, largeur=lw - 90,
      paragraphes=True))
 return "\n".join(corps)


def chevrons(items, x=None, y=None, largeur=None, hauteur=52, ecart=10,
   degrade="violet_bleu"):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 pointe = 26
 arrets = DEGRADES[degrade]
 corps = []
 for rang, libelle in enumerate(items):
  cy = y + rang * (hauteur + ecart)
  teinte = _melange(arrets[0], arrets[-1],
      rang / max(1, len(items) - 1))
  sommets = [(x, cy), (x + largeur - pointe, cy),
    (x + largeur, cy + hauteur / 2),
    (x + largeur - pointe, cy + hauteur),
    (x, cy + hauteur)]
  pts = " ".join(f"{px:.0f},{py:.0f}" for px, py in sommets)
  corps.append(f'<polygon points="{pts}" fill="{teinte}"/>')
  corps.append(_texte(x + 24, cy + hauteur / 2 + 7, libelle, _plancher(),
       BLANC, True))
 return "\n".join(corps)


def losanges(items, x=None, y=None, largeur=None, cote=180, accent=VIOLET):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 90 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 pas = (largeur - cote) / max(1, len(items) - 1)
 corps = []
 for rang, item in enumerate(items):
  libelle = item[0] if isinstance(item, (tuple, list)) else item
  pic = item[1] if isinstance(item, (tuple, list)) and len(item) > 1 else None
  cx = x + rang * pas + cote / 2
  cy = y + cote / 2 + (0 if rang % 2 == 0 else cote * 0.42)
  sommets = [(cx, cy - cote / 2), (cx + cote / 2, cy),
    (cx, cy + cote / 2), (cx - cote / 2, cy)]
  pts = " ".join(f"{px:.0f},{py:.0f}" for px, py in sommets)
  corps.append(f'<polygon points="{pts}" fill="{GRIS_FOND}" '
     f'stroke="{accent}" stroke-width="2"/>')
  if pic:
   corps.append(picto(pic, cx - 20, cy - 46, 40))
  corps.append(_texte(cx, cy + (22 if pic else 6), libelle, _plancher(),
       ENCRE, True, "middle"))
 return "\n".join(corps)



ROUGE_SOMBRE = "#B3261E"  # jeton `clair.erreur` de la charte générique, figé
AMBRE_FONCE = teintes.teinte("oppose")
STATUTS = {
 "oui": (teintes.teinte("accent_sombre"), BLANC, "\u2713"),
 "non": (ROUGE_SOMBRE, BLANC, "\u2715"),
 "partiel": (AMBRE_FONCE, BLANC, "!"),
 "": (None, None, ""),
}
LIBELLES_STATUTS = {"oui": "couvert", "partiel": "partiel", "non": "non couvert"}
POLICE_GLYPHES = "DejaVu Sans, Segoe UI Symbol, Arial Unicode MS, sans-serif"


def _pastille_statut(x, y, statut, cote=18):
 fond, encre, glyphe = STATUTS.get(statut, STATUTS[""])
 if not fond:
  return ""
 return (f'<circle cx="{x + cote / 2:.0f}" cy="{y + cote / 2:.0f}" r="{cote / 2:.0f}" fill="{fond}"/>'
   f'<text x="{x + cote / 2:.0f}" y="{y + cote * 0.74:.0f}" text-anchor="middle" '
   f'font-family="{POLICE_GLYPHES}" font-size="{cote * 0.72:.0f}" font-weight="700" '
   f'fill="{encre}">{glyphe}</text>')


def legende_statuts(x, y, libelles=None, taille=None, statuts=("oui", "partiel", "non")):
 taille = px_min(taille or 13)
 libelles = {**LIBELLES_STATUTS, **(libelles or {})}
 corps, cx = [], x
 for st in statuts:
  corps.append(_pastille_statut(cx, y - taille * 0.9, st, cote=round(taille * 1.1)))
  cx += taille * 1.5
  corps.append(_texte(cx, y, libelles[st], taille, GRIS_TEXTE))
  encre = largeur_texte(libelles[st], taille)
  zone_deposee = (encre * 1.12 + 14 if _ch.MESURE.get("exacte")
      else len(libelles[st]) * taille * 0.62 + 26)
  cx += max(encre, zone_deposee) + taille * 0.6
 return "\n".join(corps)


def matrice_cases(lignes, colonnes, en_tete_lignes="Cas d'usage", x=None, y=None,
    largeur=None, hauteur=None, part_gauche=0.36, gouttiere=14,
    taille=None, takeaway=None, libelle_takeaway="À retenir",
    legende=True, libelles_statuts=None):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 20 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 hauteur = ZONE["hauteur"] if hauteur is None else hauteur
 taille = taille or max(_commun.PLANCHER_PX, 13)
 if not lignes or not colonnes:
  raise ValueError("matrice_cases : lignes et colonnes ne peuvent etre vides")
 for lib, cellules in lignes:
  if len(cellules) != len(colonnes):
   raise ValueError(f"matrice_cases : la ligne {lib!r} porte {len(cellules)} cellule(s) pour "
       f"{len(colonnes)} colonne(s). `colonnes` ne decrit que les colonnes de "
       "valeurs : l'en-tete des libelles de ligne se passe par `en_tete_lignes`.")
 statuts_employes = any(isinstance(c, tuple) and c[0] for _, cells in lignes for c in cells)
 legende = legende and statuts_employes
 t_ent = max(14, _commun.PLANCHER_PX)
 lg = largeur * part_gauche
 lc = (largeur - lg - gouttiere * len(colonnes)) / len(colonnes)
 libs = [c if isinstance(c, str) else c[0] for c in colonnes]
 n_ent = 1
 for lib in libs:
  while t_ent > _commun.PLANCHER_PX and len(_replier(lib, lc - 60, t_ent, True)) > 2:
   t_ent -= 1
  n_ent = max(n_ent, len(_replier(lib, lc - 60, t_ent, True)))
  if len(_replier(lib, lc - 60, t_ent, True)) > 2:
   corps_avert = f"<!-- avertissement : matrice_cases : en-tete {lib!r} trop long pour sa colonne -->"
  else:
   corps_avert = None
 h_entete = 24 + n_ent * t_ent * 1.2
 n_take = 0 if not takeaway else len(_replier(takeaway, largeur - 170, taille))
 h_take = (30 + n_take * taille * 1.3) if takeaway else 0
 h_leg = (px_min(13) * 1.8) if legende else 0
 hl = (hauteur - h_entete - h_take - h_leg
  - gouttiere * (len(lignes) + (1 if takeaway else 0))) / len(lignes)
 corps = [corps_avert] if corps_avert else []
 corps.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{lg:.0f}" height="{h_entete:.0f}" rx="6" fill="{BLEU_PROFOND}"/>')
 corps.append(_bloc(x + 16, 0, [en_tete_lignes.upper()], t_ent, t_ent * 1.2, BLANC, gras=True,
     largeur=lg - 32, centre_vertical=y + h_entete / 2))
 for j, col in enumerate(colonnes):
  libelle, pic = (col, None) if isinstance(col, str) else (col[0], col[1] if len(col) > 1 else None)
  cx = x + lg + gouttiere + j * (lc + gouttiere)
  corps.append(f'<rect x="{cx:.0f}" y="{y:.0f}" width="{lc:.0f}" height="{h_entete:.0f}" rx="6" '
     f'fill="{VIOLET}" data-degrade="{VIOLET.lstrip("#")},{VIOLET_MID.lstrip("#")},{BLEU_PROFOND.lstrip("#")}" data-angle="0"/>')
  corps.append(_bloc(cx + 16, 0, [libelle], t_ent, t_ent * 1.2, BLANC, gras=True,
      largeur=lc - (60 if pic is not None else 32), centre_vertical=y + h_entete / 2))
  if pic is not None:
   corps.append(picto(pic, cx + lc - 42, y + 8, 28))
 cy = y + h_entete + gouttiere
 for libelle, cellules in lignes:
  corps.append(f'<rect x="{x:.0f}" y="{cy:.0f}" width="{lg - 30:.0f}" height="{hl:.0f}" rx="4" '
     f'fill="{BLANC}" stroke="{GRIS_FILET}" stroke-width="1.2"/>')
  corps.append(_bloc(x + 16, 0, [libelle], taille, taille * 1.3,
      ENCRE, gras=True, largeur=lg - 60, centre_vertical=cy + hl / 2))
  corps.append(f'<polygon points="{x + lg - 24:.0f},{cy + hl / 2 - 8:.0f} {x + lg - 8:.0f},{cy + hl / 2:.0f} '
     f'{x + lg - 24:.0f},{cy + hl / 2 + 8:.0f}" fill="{VIOLET}"/>')
  for j in range(len(colonnes)):
   cell = cellules[j] if j < len(cellules) else ""
   statut, texte = (cell if isinstance(cell, tuple) else ("", cell))
   cx = x + lg + gouttiere + j * (lc + gouttiere)
   corps.append(f'<rect x="{cx:.0f}" y="{cy:.0f}" width="{lc:.0f}" height="{hl:.0f}" rx="4" '
      f'fill="{BLANC}" stroke="{GRIS_FILET}" stroke-width="1.2"/>')
   corps.append(f'<rect x="{cx:.0f}" y="{cy:.0f}" width="4" height="{hl:.0f}" fill="{VIOLET}"/>')
   corps.append(_pastille_statut(cx + 12, cy + hl / 2 - 9, statut))
   tx = cx + (40 if statut else 14)
   corps.append(_bloc(tx, 0, [texte], taille, taille * 1.3,
       GRIS_TEXTE, largeur=lc - (tx - cx) - 10, centre_vertical=cy + hl / 2))
  cy += hl + gouttiere
 if takeaway:
  corps.append(f'<rect x="{x:.0f}" y="{cy:.0f}" width="{largeur:.0f}" height="{h_take:.0f}" rx="6" fill="{BLEU_PROFOND}"/>')
  t_lib = max(15, _commun.PLANCHER_PX)
  l_lib = largeur_texte(libelle_takeaway, t_lib, True) + 24
  corps.append(_texte(x + 18, cy + 15 + taille * 1.1, libelle_takeaway, t_lib, VERT_CHARTE, True))
  corps.append(_bloc(x + 18 + l_lib, cy + 15 + taille * 1.1, [takeaway], taille, taille * 1.3, BLANC,
      largeur=largeur - 38 - l_lib))
  cy += h_take + gouttiere
 if legende:
  corps.append(legende_statuts(x, cy + px_min(13) * 1.1, libelles_statuts))
 return "\n".join(corps)


def matrice_en_tetes_degrade(en_tetes, lignes, x=None, y=None, largeur=None,
       part_gauche=0.16, h_entete=44, taille=None, bande=None,
       logos=None, couleurs_en_tetes=None, couleurs_bande=None,
       legendes_logos=False, retour_geometrie=False):
 x = ZONE["x"] if x is None else x
 y = MARGE_HAUTE + 20 if y is None else y
 largeur = ZONE["largeur"] if largeur is None else largeur
 taille = taille or max(_commun.PLANCHER_PX, 14)
 n_col = sum(n for _, n in en_tetes)
 if not n_col or not lignes:
  raise ValueError("matrice_en_tetes_degrade : en_tetes et lignes ne peuvent etre vides")
 for lib, cellules in lignes:
  if len(cellules) != n_col:
   raise ValueError(
    f"matrice_en_tetes_degrade : la ligne {lib!r} porte {len(cellules)} cellule(s), "
    f"`en_tetes` couvre {n_col} colonne(s). `en_tetes` ne decrit que les colonnes de "
    "valeurs : la colonne des libelles de ligne, a gauche, n'a pas d'en-tete.")
 if logos and len(logos) != n_col:
  raise ValueError(f"matrice_en_tetes_degrade : `logos` compte {len(logos)} entree(s) pour "
      f"{n_col} colonne(s) de valeurs ; une liste de slugs par colonne, vide au besoin.")
 if bande and sum(n for _, n, _ in bande) != n_col:
  raise ValueError(f"matrice_en_tetes_degrade : `bande` couvre {sum(n for _, n, _ in bande)} "
      f"colonne(s), `en_tetes` en couvre {n_col}.")
 lg = largeur * part_gauche
 lc = (largeur - lg) / n_col
 def _couleur(liste, k, n):
  if not liste:
   return VIOLET, VIOLET
  deb = liste[k % len(liste)]
  fin = liste[min(k + 1, len(liste) - 1)] if len(liste) > 1 and n > 1 else deb
  return deb, fin
 corps = []
 cx = x + lg
 t_ent = px_min(17)
 for k, (lib, n) in enumerate(en_tetes):
  w = lc * n
  pointe = 18
  pts = f"{cx:.0f},{y:.0f} {cx + w - pointe:.0f},{y:.0f} {cx + w:.0f},{y + h_entete / 2:.0f} {cx + w - pointe:.0f},{y + h_entete:.0f} {cx:.0f},{y + h_entete:.0f}"
  if k > 0:
   pts += f" {cx + pointe:.0f},{y + h_entete / 2:.0f}"
  deb, fin = _couleur(couleurs_en_tetes, k, len(en_tetes))
  degr = f' data-degrade="{deb.lstrip("#")},{fin.lstrip("#")}" data-angle="0"' if deb != fin else ""
  corps.append(f'<polygon points="{pts}" fill="{deb}"{degr}/>')
  te = t_ent
  while te > _plancher() and largeur_texte(lib.upper(), te, True) > w - 2 * pointe - 12:
   te -= 1
  corps.append(_texte(cx + w / 2, y + h_entete / 2 + te * 0.35, lib.upper(), te, BLANC, True, "middle"))
  cx += w
 hl = max(taille * 1.3 * 3 + 20, 60)
 cy = y + h_entete + 10
 for lib, cellules in lignes:
  corps.append(_bloc(x + lg / 2, 0, [lib], taille + 1, taille * 1.3, VIOLET,
      ancre="middle", gras=True, largeur=lg - 10, centre_vertical=cy + hl / 2))
  for j in range(n_col):
   t = cellules[j] if j < len(cellules) else ""
   corps.append(_bloc(x + lg + lc * j + lc / 2, 0, [t], taille, taille * 1.3,
       ENCRE, ancre="middle", largeur=lc - 24, centre_vertical=cy + hl / 2))
  cy += hl
  corps.append(f'<path d="M {x:.0f} {cy:.0f} L {x + largeur:.0f} {cy:.0f}" stroke="{VIOLET}" '
     f'stroke-width="1" stroke-dasharray="2,3"/>')
 if bande:
  cy += 12; hb = 46; bx = x + lg
  for k, (lib, n, sous) in enumerate(bande):
   w = lc * n; pointe = 16
   pts = f"{bx:.0f},{cy:.0f} {bx + w - pointe:.0f},{cy:.0f} {bx + w:.0f},{cy + hb / 2:.0f} {bx + w - pointe:.0f},{cy + hb:.0f} {bx:.0f},{cy + hb:.0f}"
   if k > 0:
    pts += f" {bx + pointe:.0f},{cy + hb / 2:.0f}"
   deb, fin = _couleur(couleurs_bande, k, len(bande))
   degr = f' data-degrade="{deb.lstrip("#")},{fin.lstrip("#")}" data-angle="0"' if deb != fin else ""
   corps.append(f'<polygon points="{pts}" fill="{deb}"{degr}/>')
   corps.append(_texte(bx + w / 2, cy + (hb / 2 + 5 if not sous else hb / 2 - 2), lib.upper(), px_min(14), BLANC, True, "middle"))
   if sous:
    corps.append(_texte(bx + w / 2, cy + hb / 2 + 15, sous, max(_commun.PLANCHER_PX, 12), BLANC, False, "middle"))
   bx += w
  cy += hb + 10
 if logos:
  h_logo = 30
  t_leg = px_min(12)
  y_fin = cy
  for j, slugs in enumerate(logos):
   slugs = [s_ for s_ in slugs if s_]
   if not slugs:
    continue
   fente = (lc - 12) / len(slugs)
   for i, s_ in enumerate(slugs):
    fx = x + lg + lc * j + 6 + i * fente
    try:
     img, w = logo(s_, fx, cy, h_logo, l_max=fente - 10)
    except FileNotFoundError:
     corps.append(f"<!-- avertissement : logo {s_!r} absent de la banque -->")
     continue
    dx = (fente - 10 - w) / 2
    corps.append(img.replace(f'x="{fx:.1f}"', f'x="{fx + dx:.1f}"', 1))
    if legendes_logos:
     corps.append(_texte(fx + (fente - 10) / 2, cy + h_logo + t_leg + 4, s_, t_leg,
          GRIS_SEC, False, "middle"))
   y_fin = max(y_fin, cy + h_logo + (t_leg + 8 if legendes_logos else 0))
  cy = y_fin
 if retour_geometrie:
  return "\n".join(corps), cy
 return "\n".join(corps)


def canevas_fond_perdu(zone=None, largeur=1280):
 if zone is None:
  y = round(_ch.ZONE_CONTENU[1] - 0.22, 3)
  zone = (0, y, 13.333, round(_ch.ZONE_SOURCES[1] - 0.1 - y, 3))
 return largeur, round(largeur * zone[3] / zone[2])


def panneau_fond_perdu(cote, largeur_panneau, titre, lignes=(), degrade="violet_bleu",
     canevas=None, zone=None, accroche=None):
 if canevas is None:
  W, H = canevas_fond_perdu(zone)
 else:
  W, H = canevas
 arrets = [c.lstrip("#") for c in DEGRADES[degrade]]
 if cote == "gauche":
  px, py, pw, ph = 0, 0, largeur_panneau, H
 elif cote == "droite":
  px, py, pw, ph = W - largeur_panneau, 0, largeur_panneau, H
 elif cote == "bas":
  px, py, pw, ph = 0, H - largeur_panneau, W, largeur_panneau
 else:
  raise ValueError(f"panneau_fond_perdu : cote {cote!r} inconnu")
 corps = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="{VIOLET}" '
   f'data-degrade="{",".join(arrets)}" data-angle="{90 if cote == "bas" else 20}" data-cadre="canevas"/>']
 marge = 36
 t_titre, t_acc, t_corps = 26, px_min(19), max(_commun.PLANCHER_PX, 15)
 ty = max(py + marge, MARGE_HAUTE + 10)
 largeur = pw - 2 * marge
 titre_l = _replier(titre, largeur, t_titre, True)
 corps.append(_bloc(px + marge, ty + t_titre, [titre], t_titre, t_titre * 1.25, BLANC, gras=True, largeur=largeur))
 yc = ty + t_titre + len(titre_l) * t_titre * 1.25 + 14
 if accroche:
  acc_l = _replier(accroche, largeur, t_acc, True)
  corps.append(_bloc(px + marge, yc + t_acc, [accroche], t_acc, t_acc * 1.3, VERT_CHARTE, gras=True, largeur=largeur))
  yc += t_acc + len(acc_l) * t_acc * 1.3 + 14
 if lignes:
  lignes = list(lignes)
  h_dispo = py + ph - marge - yc
  while t_corps > _plancher() and hauteur_bloc(lignes, largeur, t_corps, round(t_corps * 1.4), paragraphes=True) > h_dispo:
   t_corps -= 1
  hu = hauteur_bloc(lignes, largeur, t_corps, round(t_corps * 1.4), paragraphes=True)
  if hu > h_dispo:
   corps.append(f"<!-- avertissement : panneau_fond_perdu : {hu:.0f} px de texte pour {h_dispo:.0f} px "
      f"disponibles, le texte deborde -->")
  corps.append(_bloc(px + marge, yc + t_corps, lignes, t_corps, round(t_corps * 1.4), BLANC,
      largeur=largeur, paragraphes=True))
 return "\n".join(c for c in corps if c)


def capture_encadree(chemin_png, x, y, largeur, legende=None, arrondi=10):
 from PIL import Image
 im = Image.open(chemin_png)
 hauteur = largeur * im.height / im.width
 b64 = base64.b64encode(open(chemin_png, "rb").read()).decode()
 mime = "image/jpeg" if chemin_png.lower().endswith((".jpg", ".jpeg")) else "image/png"
 corps = [f'<rect x="{x + 6:.0f}" y="{y + 6:.0f}" width="{largeur:.0f}" height="{hauteur:.0f}" rx="{arrondi}" fill="{GRIS_FILET}"/>',
   f'<rect x="{x:.0f}" y="{y:.0f}" width="{largeur:.0f}" height="{hauteur:.0f}" rx="{arrondi}" fill="{BLANC}" stroke="{GRIS_FILET}" stroke-width="2"/>',
   f'<image x="{x + 4:.0f}" y="{y + 4:.0f}" width="{largeur - 8:.0f}" height="{hauteur - 8:.0f}" '
   f'preserveAspectRatio="xMidYMid meet" xlink:href="data:{mime};base64,{b64}"/>']
 if legende:
  corps.append(_texte(x + largeur / 2, y + hauteur + 26, legende, max(_commun.PLANCHER_PX, 13), GRIS_SEC, False, "middle"))
 return "\n".join(corps)


def citation(texte, auteur=None, x=None, y=None, largeur=None, taille=30, sur_fond=True):
 x = ZONE["x"] + 80 if x is None else x
 y = MARGE_HAUTE + 60 if y is None else y
 largeur = ZONE["largeur"] - 160 if largeur is None else largeur
 corps = []
 lignes_ = _replier(texte, largeur, taille, True)
 h = len(lignes_) * taille * 1.3 + 130 + (px_min(15) * 1.6 if auteur else 0)
 if sur_fond:
  corps.append(f'<rect x="{x - 40:.0f}" y="{y - 30:.0f}" width="{largeur + 80:.0f}" height="{h:.0f}" rx="12" '
     f'fill="{PANNEAU}" data-rotation="-1.5"/>')
 corps.append(picto(111, x, y, 44))
 corps.append(_bloc(x, y + 90, [texte], taille, taille * 1.3, ENCRE, gras=True, largeur=largeur))
 if auteur:
  corps.append(_texte(x, y + 90 + len(lignes_) * taille * 1.3 + 14, auteur, px_min(15), VIOLET, True))
 return "\n".join(corps)


CATALOGUE.update({
 "matrice_cases": "matrice cas d'usage x colonnes a pastilles de statut, key takeaway (favoris 20)",
 "matrice_en_tetes_degrade": "matrice a en-tetes chevrons degrades, bande basse, logos (favoris 9)",
 "panneau_fond_perdu": "aplat degrade a fond perdu, avec zone etendue (favoris 5, 11, 14, 17)",
 "capture_encadree": "capture d'ecran fournie, encadree et legendee (favoris 12, 18)",
 "citation": "citation pleine page avec guillemets du fonds (favoris 5)",
 "legende_statuts": "ligne de lecture des pastilles oui / partiel / non (primitive)",
})
