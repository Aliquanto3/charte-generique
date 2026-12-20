# -*- coding: utf-8 -*-
import teintes
from composition.commun import MARQUE, boite, fleche, largeur_texte, legende, polyligne, px_min, replier
from langue import t as traduire

GRIS = teintes.teinte("encre+34")
FOND_CENTRE = teintes.teinte("marque+91")
PLACES = ("centre", "haut", "gauche", "droite", "bas")
X = {"gauche": (34, 270), "centre": (490, 300), "droite": (976, 270), "haut": (490, 300), "bas": (490, 300)}
Y = {"haut": (92, 118), "centre": (274, 160), "bas": (498, 118), "gauche": (279, 150), "droite": (279, 150)}
ECART = 6
HAUTEUR = 634


def _besoin(acteur, largeur):
 taille = px_min(0)
 titre = replier(str(acteur["nom"]), largeur - 28, taille + 2, True)
 corps = [l for ligne in acteur.get("lignes", ()) for l in replier(str(ligne), largeur - 28, taille)]
 return len(titre) * (taille + 2) * 1.2 + (len(corps) * taille * 1.3 + 8 if corps else 0) + 28


def acteurs_flux(acteurs, flux, legendes=None):
 legendes = legendes or (traduire("Flux principal"), traduire("Suivi et information"))
 if not isinstance(acteurs, dict) or "centre" not in acteurs:
  raise ValueError("`acteurs` attend un acteur `centre`, celui par qui passent les flux")
 inconnues = [p for p in acteurs if p not in PLACES]
 if inconnues:
  raise ValueError(f"place(s) inconnue(s) : {', '.join(inconnues)} (places admises : {', '.join(PLACES)})")
 if not 3 <= len(acteurs) <= 5:
  raise ValueError(f"{len(acteurs)} acteur(s) : il en faut 3 à 5, dont `centre`. Au-delà, écrire un `schema` en composition libre")
 erreurs, c = [], []
 for place, a in acteurs.items():
  (x, w), (y, h) = X[place], Y[place]
  if not isinstance(a, dict) or not str(a.get("nom", "")).strip():
   erreurs.append(f"acteur `{place}` : `nom` manque")
   continue
  if _besoin(a, w) > h + 1:
   lignes_max = 4 if place == "centre" else 2 if place in ("haut", "bas") else 4
   erreurs.append(f"acteur `{place}` (« {str(a['nom'])[:30]} ») : texte trop long pour sa boîte, {lignes_max} lignes "
      f"d'environ {int((w - 28) / 8.6)} caractères au plus, titre compris sur une ligne")
   continue
  c.append(boite(x, y, w, h, str(a["nom"]), [str(l) for l in a.get("lignes", ())], accent=MARQUE,
     fond=FOND_CENTRE if place == "centre" else "#FFFFFF"))
 cx, cy = X["centre"][0] + X["centre"][1] / 2, Y["centre"][0] + Y["centre"][1] / 2
 taille_lib = px_min(12.5)
 paires = {}
 for i, f in enumerate(flux or ()):
  de, vers = f.get("de"), f.get("vers")
  if de not in acteurs or vers not in acteurs or de == vers:
   erreurs.append(f"flux[{i}] : `de` et `vers` doivent nommer deux acteurs présents ({', '.join(acteurs)})")
   continue
  if not str(f.get("label", "")).strip():
   erreurs.append(f"flux[{i}] ({de} vers {vers}) : `label` manque, une flèche sans libellé ne dit rien")
   continue
  paire = frozenset((de, vers))
  if "centre" not in paire and (paire in (frozenset(("gauche", "droite")), frozenset(("haut", "bas")))):
   erreurs.append(f"flux[{i}] : {de} et {vers} sont de part et d'autre du centre, leur flèche le traverserait. "
      "Faire passer le flux par le centre, ou changer un acteur de place")
   continue
  paires.setdefault(paire, []).append(f)
 for paire, fs in paires.items():
  if len(fs) > 2:
   erreurs.append(f"{len(fs)} flux entre {' et '.join(sorted(paire))} : deux au plus, regrouper les libellés")
   continue
  autre = next(iter(paire - {"centre"})) if "centre" in paire else None
  for k, f in enumerate(fs):
   style, couleur = ("tirets", GRIS) if f.get("nature") == "suivi" else ("plein", MARQUE)
   decal = 0 if len(fs) == 1 else (-22 if k == 0 else 22)
   label = str(f["label"])
   long_lib = largeur_texte(label, taille_lib, True)
   if autre in ("gauche", "droite"):
    xa = X["gauche"][0] + X["gauche"][1] + ECART if autre == "gauche" else X["centre"][0] + X["centre"][1] + ECART
    xb = X["centre"][0] - ECART if autre == "gauche" else X["droite"][0] - ECART
    x1, x2 = (xa, xb) if (f["de"] == "gauche" or f["vers"] == "droite") else (xb, xa)
    if long_lib > abs(xb - xa) - 8:
     erreurs.append(f"libellé « {label} » trop long entre {f['de']} et {f['vers']} : 18 caractères au plus")
    c.append(fleche(x1, cy + decal, x2, cy + decal, style, couleur, label, dy=-8 if decal <= 0 else taille_lib + 7))
   elif autre in ("haut", "bas"):
    ya = Y["haut"][0] + Y["haut"][1] + ECART if autre == "haut" else Y["centre"][0] + Y["centre"][1] + ECART
    yb = Y["centre"][0] - ECART if autre == "haut" else Y["bas"][0] - ECART
    y1, y2 = (ya, yb) if (f["de"] == "haut" or f["vers"] == "bas") else (yb, ya)
    if long_lib > 250:
     erreurs.append(f"libellé « {label} » trop long entre {f['de']} et {f['vers']} : 28 caractères au plus")
    x = cx + decal * 1.2
    c.append(fleche(x, y1, x, y2, style, couleur, label, dx=-1 if decal < 0 else 0))
   else:
    vert = "haut" if "haut" in paire else "bas"
    cote = "droite" if "droite" in paire else "gauche"
    yh = Y[vert][0] + Y[vert][1] / 2 + decal
    x_bord = X[vert][0] + X[vert][1] + ECART if cote == "droite" else X[vert][0] - ECART
    x_coude = X[cote][0] + X[cote][1] / 2 + (decal if cote == "droite" else -decal)
    y_bord = Y[cote][0] - ECART if vert == "haut" else Y[cote][0] + Y[cote][1] + ECART
    points = [(x_bord, yh), (x_coude, yh), (x_coude, y_bord)]
    if f["de"] == cote:
     points.reverse()
    if long_lib > abs(x_coude - x_bord) - 12:
     erreurs.append(f"libellé « {label} » trop long entre {f['de']} et {f['vers']} : 34 caractères au plus")
    c.append(polyligne(points, style, couleur, label, ancre_libelle=((x_bord + x_coude) / 2, yh - 8)))
 if erreurs:
  raise ValueError(" ; ".join(erreurs))
 if len({("suivi" if f.get("nature") == "suivi" else "principal") for f in flux}) > 1:
  occupe = sum(32 + largeur_texte(str(l), px_min(12.5)) for l in legendes[:2]) + 26
  if "bas" in acteurs and occupe > X["bas"][0] - 34 - 14:
   raise ValueError(f"légendes trop longues ({occupe:.0f} px pour {X['bas'][0] - 48}) : elles touchent l'acteur du bas. "
       "Les écrire en 40 caractères au total (« Flux principal », « Suivi et information »)")
  c.append(legende(34, Y["bas"][0] + Y["bas"][1] - 4, [("plein", MARQUE, legendes[0]), ("tirets", GRIS, legendes[1])]))
 return "\n".join(c)
