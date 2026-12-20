import os
import re
import zipfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BLANC, NOIR = (255, 255, 255), (0, 0, 0)


def rgb(h):
 h = h.lstrip("#")
 return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
 return "%02X%02X%02X" % tuple(c)


def melange(base, vers, pct):
 cible = BLANC if vers == "blanc" else NOIR
 return tuple(round(b + (c - b) * pct / 100) for b, c in zip(rgb(base) if isinstance(base, str) else base, cible))


def luminance(c):
 def canal(v):
  v /= 255
  return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
 r, g, b = (canal(v) for v in c)
 return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
 la, lb = sorted((luminance(a), luminance(b)), reverse=True)
 return (la + 0.05) / (lb + 0.05)


def assombrir_jusqu_a(couleur, seuil=4.5, fond=BLANC, teinte_propre=None):
 """Assombrit `couleur` jusqu'au `seuil` de contraste contre `fond` et, si `teinte_propre` est donné,
 contre sa propre teinte claire (`role+teinte_propre`), fond sur lequel les gabarits la posent aussi."""
 fond = rgb(fond) if isinstance(fond, str) else fond
 for pct in range(0, 101, 2):
  c = melange(couleur, "noir", pct)
  fonds = [fond] + ([melange(c, "blanc", teinte_propre)] if teinte_propre else [])
  if min(contraste(c, f) for f in fonds) >= seuil:
   return c
 return NOIR


def _tsl(base, teinte=None, saturation=None, clarte=None):
 """Couleur dérivée de `base` en teinte, saturation, clarté (chaque valeur entre 0 et 1, None la garde)."""
 import colorsys
 h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in (rgb(base) if isinstance(base, str) else base)))
 h = h if teinte is None else teinte % 1
 s = s if saturation is None else saturation
 l = l if clarte is None else clarte
 return tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s))


def completer(palette):
 p = {k: (v.lstrip("#").upper() if isinstance(v, str) else v) for k, v in palette.items()}
 if "marque" not in p:
  raise KeyError("palette_moteur : le role `marque` est obligatoire")
 def poser(role, valeur):
  p.setdefault(role, valeur if isinstance(valeur, str) else hexa(valeur))
 poser("accent", p["marque"])
 poser("marque_mid", p["marque"])
 poser("marque_clair", melange(p["marque"], "blanc", 92))
 poser("profond", melange(p["marque"], "noir", 45))
 poser("profond_mid", melange(p["profond"], "blanc", 5))
 poser("accent_sombre", assombrir_jusqu_a(rgb(p["accent"]), teinte_propre=90))
 poser("encre", melange(p["profond"], "noir", 55))
 poser("gris_texte", melange(p["encre"], "blanc", 22))
 # Rôles dérivés du contrat quand il ne les donne pas : panneau = fond très clair teinté de la marque ;
 # gris_sec = gris teinté de la marque, lisible (4,5:1) sur ce panneau ; oppose = teinte complémentaire
 # de la marque, lisible sur le blanc et sur sa propre teinte claire.
 import colorsys
 poser("panneau", melange(p["marque"], "blanc", 96))
 teinte_marque, _, saturation_marque = colorsys.rgb_to_hls(*(v / 255 for v in rgb(p["marque"])))
 if saturation_marque < 0.1:  # marque grise : l'accent donne la teinte, sinon un orangé
  teinte_accent, _, saturation_accent = colorsys.rgb_to_hls(*(v / 255 for v in rgb(p["accent"])))
  teinte_marque = teinte_accent if saturation_accent >= 0.1 else 30 / 360 + 0.5
 poser("gris_sec", assombrir_jusqu_a(_tsl(p["marque"], saturation=min(0.12, saturation_marque), clarte=0.42), fond=p["panneau"]))
 poser("filet", melange(p["profond"], "blanc", 83))
 poser("fond_doux", melange(p["profond"], "blanc", 95))
 poser("ligne_tableau", melange(p["accent"], "blanc", 78))
 # alerte (statut « non couvert », dérive) : rouge lisible sur le blanc et sur sa teinte claire, sauf rôle donné par le contrat.
 poser("alerte", assombrir_jusqu_a(_tsl(p["marque"], teinte=0, saturation=0.7, clarte=0.42), teinte_propre=90))
 poser("oppose", assombrir_jusqu_a(_tsl(p["marque"], teinte=teinte_marque + 0.5, saturation=0.85, clarte=0.42), teinte_propre=90))
 return p


_SPEC = re.compile(r"([a-z_]+)(?:([+-])(\d+))?")


def teinte(spec, diese=True, palette=None):
 """Couleur d'un rôle de `palette_moteur`, éventuellement mêlée de blanc (`marque+30`) ou de noir (`oppose-19`)."""
 m = _SPEC.fullmatch(spec)
 if not m:
  raise ValueError(f"teinte : spécification illisible {spec!r} (attendu `role`, `role+N` ou `role-N`)")
 role, signe, pct = m.groups()
 if palette is None:
  import charte
  palette = charte.PALETTE
 valeur = hexa(melange(completer(palette)[role], "blanc" if signe == "+" else "noir", int(pct or 0)))
 return "#" + valeur if diese else valeur


def rvb(spec, palette=None):
 from pptx.dml.color import RGBColor
 return RGBColor.from_string(teinte(spec, False, palette))


_CSS = re.compile(r"@\{([a-z_]+(?:[+-]\d+)?)(?:,(\.\d+))?\}")


def remplir_css(texte, palette=None):
 """Remplace dans une feuille de style `@{role}`, `@{role+N}` par la couleur, et `@{role,.12}` par un `rgba(...)`."""
 def remplacer(m):
  if m.group(2):
   return "rgba(%d,%d,%d,%s)" % (*rgb(teinte(m.group(1), False, palette)), m.group(2))
  return teinte(m.group(1), palette=palette)
 return _CSS.sub(remplacer, texte)




def _retablir_textes(xml, archive, nom, palette):
 from lxml import etree
 import validate_contraste as V
 racine = etree.fromstring(xml)
 theme = V.charger_theme(archive)
 encre = rgb(palette["encre"])
 formes = list(racine.iter(V.P + "sp"))
 cadres_layout = V._cadres_du_layout(archive, nom)
 fonds = [(V._cadre_resolu(f, cadres_layout), V.fonds_de_forme(f, theme), f) for f in formes]
 fonds = [(cadre, teintes, V._polygone(f, cadre)) for cadre, teintes, f in fonds if cadre and teintes]
 repris = 0

 def reprendre(passages, arriere):
  nonlocal repris
  for passage in passages:
   proprietes = passage.find(V.A + "rPr")
   if proprietes is None:
    continue
   remplissage = proprietes.find(V.A + "solidFill")
   explicite = remplissage.find(V.A + "srgbClr") if remplissage is not None else None
   if explicite is None or len(explicite):
    continue
   texte = passage.find(V.A + "t")
   contenu = (texte.text or "") if texte is not None else ""
   if not any(c.isalnum() for c in contenu):
    continue
   teinte = rgb(explicite.get("val"))
   exige = V._seuil(int(proprietes.get("sz", 1800)) / 100, proprietes.get("b") == "1")
   if min(contraste(teinte, fond) for fond in arriere) >= exige:
    continue
   candidats = sorted((BLANC, encre, NOIR), key=lambda c: -min(contraste(c, f) for f in arriere))
   explicite.set("val", hexa(candidats[0]))
   repris += 1

 for forme in formes:
  arriere = (V.fonds_de_forme(forme, theme)
    or V._fonds_sous(V._cadre_resolu(forme, cadres_layout), fonds)
    or [BLANC])
  reprendre(forme.iter(V.A + "r"), arriere)
 for cellule in racine.iter(V.A + "tc"):
  tcpr = cellule.find(V.A + "tcPr")
  fond = None
  if tcpr is not None and tcpr.find(V.A + "solidFill") is not None:
   fond = V._premiere_couleur(tcpr.find(V.A + "solidFill"), theme)
  reprendre(cellule.iter(V.A + "r"), [fond or BLANC])
 if not repris:
  return xml, 0
 return etree.tostring(racine, xml_declaration=True, encoding="UTF-8", standalone=True), repris


def recolorer(fichier, palette=None):
 """Reprend les textes devenus illisibles sur leur fond. Les couleurs viennent déjà des rôles du contrat
 (`teinte`, `remplir_css`) : il n'y a plus de couleurs de référence à ramener à la palette, d'où 0 en premier."""
 if palette is None:
  import charte
  palette = charte.PALETTE
 palette = completer(palette)
 retablis = 0
 with zipfile.ZipFile(fichier) as source:
  reprises = {}
  for nom in source.namelist():
   if re.match(r"ppt/slides/slide\d+\.xml$", nom):
    xml, n = _retablir_textes(source.read(nom), source, nom, palette)
    if n:
     reprises[nom] = xml
     retablis += n
  if reprises:
   provisoire = fichier + ".teintes.tmp"
   with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED) as sortie:
    for info in source.infolist():
     sortie.writestr(info, reprises.get(info.filename, source.read(info.filename)))
 if reprises:
  os.replace(provisoire, fichier)
 return 0, retablis


if __name__ == "__main__":
 import sys
 sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
 n, t = recolorer(sys.argv[1])
 print(f"{n} couleur(s) ramenee(s) a la palette de la charte, {t} texte(s) retabli(s)")
