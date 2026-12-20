#!/usr/bin/env python3
"""Genere une presentation a la charte d'une organisation a partir d'un plan JSON et de son modele.

Deux mecanismes, selon la famille de layout :
  - layouts 0 a 27  : add_slide(layout) puis remplissage par idx de placeholder
  - layouts 28 a 94 : clonage de la slide de demonstration, car les formes qui portent
                      le sens visuel (connecteurs, pictogrammes, cartouches) vivent sur
                      la slide et non sur le layout

Usage : python build_deck.py plan.json -o sortie.pptx [--template chemin.pptx]
"""
import argparse, copy, json, os, re, sys
from pptx import Presentation
from pptx.opc.package import Part, _Relationship
from pptx.opc.constants import RELATIONSHIP_TARGET_MODE as RTM
from pptx.oxml.ns import nsdecls, qn
from pptx.oxml import parse_xml
from pptx.util import Emu, Inches, Pt
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

import charte
import teintes
import patterns_denses
from langue import t as traduire
PATTERNS_RETENUS = charte.PATTERNS_RETENUS

ELEMENTS_FIXES = charte.ELEMENTS_FIXES

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = charte.TEMPLATE

def _dossier_images():
 if os.environ.get("IMAGES_CHARTE"):
  return os.environ["IMAGES_CHARTE"]
 rel = (charte.CONTRAT.get("assets") or {}).get("images")
 if not rel:
  return None
 local = charte.chemin(rel)
 if os.path.isdir(os.path.join(local, "covers")):
  return local
 return os.path.join(os.path.expanduser("~"), ".cache", charte.NOM, "images")


IMAGES = _dossier_images()
# Dossier de logos facultatif, fourni par l'utilisateur : aucune banque n'est embarquée.
BANQUE = os.environ.get("LOGOS_CHARTE")

BLACKLIST = charte.LISTE_NOIRE

OSS = charte.OSSATURE
IDX_SUR_TITRE, IDX_MENTION = charte.IDX_SUR_TITRE, charte.IDX_MENTION

NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

STYLE_NEUTRE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
EPAISSEUR_FILET = 6350
SEPARATEUR = 19050
MARGE_GAUCHE = 180000
MARGE_HAUTE_CELLULE = 82000
ACCENT_LIGNE = charte.couleur("ligne_tableau", diese=False)

VARIANTES = {
 "bandes":   {"pt": 14, "entete_pleine": True, "alternance": True,
    "separateur_vertical": True, "filet_horizontal": None},
 "grille":   {"pt": 14, "entete_pleine": True, "alternance": False, "fond_corps": True,
    "separateur_vertical": True, "filet_horizontal": None},
 "lignes":   {"pt": 14, "entete_pleine": False, "alternance": False,
    "separateur_vertical": False, "filet_horizontal": "accent6"},
 "dense":    {"pt": 11, "entete_pleine": True, "alternance": True,
    "separateur_vertical": True, "filet_horizontal": None},
}
VARIANTE_DEFAUT = "lignes"
ZONE_TABLEAU = tuple(charte.CONTENU["zone_tableau"][k] for k in ("x", "y", "largeur", "hauteur"))
TAILLE_MINIMALE_PT = 12
ATTRS_REL = ("id", "embed", "link", "dm", "lo", "qs", "cs", "pict")



def ouvrir_template(chemin):
 prs = Presentation(chemin)
 for noeud in prs.part._element.iter():
  if noeud.tag.endswith("}sectionLst"):
   noeud.getparent().remove(noeud)
   break
 return prs


def purger_demos(prs, conserver):
 a_garder = {s._element for s in conserver}
 for sldId in list(prs.slides._sldIdLst):
  rid = sldId.get(NS_R + "id")
  part = prs.part.related_part(rid)
  if part._element in a_garder:
   continue
  prs.part.drop_rel(rid)
  prs.slides._sldIdLst.remove(sldId)


RELTYPE_UNIQUES = ("/chart", "/chartStyle", "/chartColorStyle", "/package",
    "/diagramData", "/diagramLayout", "/diagramColors",
    "/diagramQuickStyle", "/diagramDrawing", "/notesSlide",
    "/oleObject")


def _relier_avec_rid(part, rid, reltype, cible, externe):
 rels = part.rels
 rels._rels[rid] = _Relationship(
  rels._base_uri, rid, reltype,
  target_mode=RTM.EXTERNAL if externe else RTM.INTERNAL, target=cible)
 return rid


def _copier_part(source, paquet):
 modele = re.sub(r"\d+(?=\.[^.]+$)", "%d", str(source.partname))
 if "%d" not in modele:
  racine, extension = str(source.partname).rsplit(".", 1)
  modele = f"{racine}%d.{extension}"
 nouvelle = Part.load(paquet.next_partname(modele), source.content_type,
      paquet, source.blob)
 for rid, sous in source.rels.items():
  if sous.is_external:
   cible = sous.target_ref
  elif any(sous.reltype.endswith(t) for t in RELTYPE_UNIQUES):
   cible = _copier_part(sous.target_part, paquet)
  else:
   cible = sous.target_part
  _relier_avec_rid(nouvelle, rid, sous.reltype, cible, sous.is_external)
 return nouvelle


def _dupliquer_part(cible, relation):
 nouvelle = _copier_part(relation.target_part, cible.part.package)
 return cible.part.relate_to(nouvelle, relation.reltype)


def _retirer_pictogrammes(slide, journal):
 retires = 0
 for forme in list(slide.shapes):
  if forme.shape_type is None or "PICTURE" not in str(forme.shape_type):
   continue
  largeur = Emu(forme.width or 0).inches
  hauteur = Emu(forme.height or 0).inches
  if largeur <= 0.7 and hauteur <= 0.7 and abs(largeur - hauteur) < 0.15:
   forme._element.getparent().remove(forme._element)
   retires += 1
 if retires:
  journal.append(f"  {retires} pictogramme(s) de demonstration retire(s) - "
     f"\"garder_pictogrammes\": true pour les conserver, ou "
     f"composer avec une recette a pictogramme")
 return retires


def cloner(prs, source):
 cible = prs.slides.add_slide(source.slide_layout)
 for forme in list(cible.shapes):
  forme._element.getparent().remove(forme._element)

 arbre = cible.shapes._spTree
 for forme in source.shapes:
  arbre.append(copy.deepcopy(forme._element))

 for noeud in list(cible._element.iter()):
  if noeud.tag.endswith("}custDataLst"):
   noeud.getparent().remove(noeud)

 correspondance = {}
 for element in arbre.iter():
  for attribut in ATTRS_REL:
   ancien = element.get(NS_R + attribut)
   if not ancien:
    continue
   if ancien not in correspondance:
    relation = source.part.rels[ancien]
    if any(relation.reltype.endswith(t) for t in RELTYPE_UNIQUES):
     correspondance[ancien] = _dupliquer_part(cible, relation)
     element.set(NS_R + attribut, correspondance[ancien])
     continue
    if relation.is_external:
     nouveau = cible.part.relate_to(
      relation.target_ref, relation.reltype, is_external=True)
    else:
     nouveau = cible.part.relate_to(relation.target_part, relation.reltype)
    correspondance[ancien] = nouveau
   element.set(NS_R + attribut, correspondance[ancien])
 return cible


def _nom_theme(prs):
 try:
  from lxml import etree
  for rel in prs.slide_masters[0].part.rels.values():
   if rel.reltype.endswith("/theme"):
    return etree.fromstring(rel.target_part.blob).get("name")
 except Exception:
  pass
 return None


def _controler_meme_charte(prs, source_prs, specification, chemin, journal):
 ecarts = []
 if (prs.slide_width, prs.slide_height) != (source_prs.slide_width, source_prs.slide_height):
  ecarts.append("format de page")
 theme_cible, theme_source = _nom_theme(prs), _nom_theme(source_prs)
 if theme_cible and theme_source and theme_cible != theme_source:
  ecarts.append(f"theme (« {theme_cible} » contre « {theme_source} »)")
 if not ecarts:
  return
 resume = (f"{os.path.basename(chemin)} ne vient pas du meme template : "
   + " ; ".join(ecarts))
 if specification.get("charte_differente") == "assumee":
  journal.append(f"  externe : {resume} - charte etrangere assumee, relire la slide")
  return
 raise ValueError(
  f"externe : {resume}.\nLa slide garderait ses couleurs et ses polices d'origine. "
  "Regenerer ce contenu dans la charte cible, ou poser "
  '"charte_differente": "assumee" si l\'ecart est voulu.')


def greffer_externe(prs, specification, journal):
 import io
 from pptx import Presentation as _Pres
 chemin = specification["fichier"]
 if not os.path.isabs(chemin):
  import composer
  for base in (composer.DOSSIER_PLAN, os.getcwd()):
   if base and os.path.exists(os.path.join(base, chemin)):
    chemin = os.path.join(base, chemin)
    break
 if not os.path.exists(chemin):
  raise FileNotFoundError(f"externe : fichier {specification['fichier']!r} introuvable")
 source_prs = _Pres(chemin)
 _controler_meme_charte(prs, source_prs, specification, chemin, journal)
 numero = int(specification.get("slide", 1))
 if not 1 <= numero <= len(source_prs.slides):
  raise ValueError(f"externe : {chemin} n'a pas de slide {numero} ({len(source_prs.slides)} slides)")
 source = source_prs.slides[numero - 1]
 layouts = {l.name: l for l in prs.slide_masters[0].slide_layouts}
 layout = layouts.get(source.slide_layout.name)
 if layout is None:
  layout = prs.slide_masters[0].slide_layouts[charte.LAYOUT_TITRE_SEUL]
  journal.append(f"  externe : layout {source.slide_layout.name!r} absent du template cible - "
     f"slide posee sur « Headline only », verifier le rendu")
 cible = prs.slides.add_slide(layout)
 for forme in list(cible.shapes):
  forme._element.getparent().remove(forme._element)
 arbre = cible.shapes._spTree
 for forme in source.shapes:
  arbre.append(copy.deepcopy(forme._element))
 for noeud in list(cible._element.iter()):
  if noeud.tag.endswith("}custDataLst"):
   noeud.getparent().remove(noeud)
 correspondance, ecartes = {}, 0
 for element in list(arbre.iter()):
  for attribut in ATTRS_REL:
   ancien = element.get(NS_R + attribut)
   if not ancien:
    continue
   if ancien in correspondance:
    element.set(NS_R + attribut, correspondance[ancien])
    continue
   relation = source.part.rels.get(ancien)
   if relation is None:
    element.attrib.pop(NS_R + attribut, None)
    continue
   if relation.is_external:
    nouveau = cible.part.relate_to(relation.target_ref, relation.reltype, is_external=True)
   elif relation.reltype.endswith("/image"):
    part = relation.target_part
    _, nouveau = cible.part.get_or_add_image_part(io.BytesIO(part.blob))
   elif any(relation.reltype.endswith(t) for t in ("/notesSlide", "/tags", "/slideLayout")):
    ecartes += 1
    element.attrib.pop(NS_R + attribut, None)
    continue
   else:
    paquet_source = relation.target_part
    nouvelle = Part.load(prs.part.package.next_partname(
     re.sub(r"\d+(?=\.[^.]+$)", "%d", str(paquet_source.partname))),
     paquet_source.content_type, prs.part.package, paquet_source.blob)
    for rid, sous in paquet_source.rels.items():
     if sous.is_external:
      _relier_avec_rid(nouvelle, rid, sous.reltype, sous.target_ref, True)
     else:
      sub = Part.load(prs.part.package.next_partname(
       re.sub(r"\d+(?=\.[^.]+$)", "%d", str(sous.target_part.partname))),
       sous.target_part.content_type, prs.part.package, sous.target_part.blob)
      _relier_avec_rid(nouvelle, rid, sous.reltype, sub, False)
    nouveau = cible.part.relate_to(nouvelle, relation.reltype)
   correspondance[ancien] = nouveau
   element.set(NS_R + attribut, nouveau)
 par_idx = {p.placeholder_format.idx: p for p in cible.placeholders}
 if specification.get("sur_titre"):
  if IDX_SUR_TITRE in par_idx:
   par_idx[IDX_SUR_TITRE].text_frame.paragraphs[0].text = specification["sur_titre"]
  else:
   boite = cible.shapes.add_textbox(Inches(0.47), Inches(0.16), Inches(8.52), Inches(0.28))
   boite.name = "Sur-titre"
   r = boite.text_frame.paragraphs[0].add_run()
   r.text = specification["sur_titre"]; r.font.size = Pt(9); r.font.name = charte.POLICE_CORPS
   r.font.color.rgb = teintes.rvb("marque")
 if specification.get("normaliser_charte"):
  _normaliser_charte(cible, journal)
 journal.append(f"  externe : slide {numero} de {os.path.basename(chemin)} greffee"
    + (f", {ecartes} relation(s) de notes ou de tags ecartee(s)" if ecartes else "")
    + " - controle visuel et police d'origine a verifier dans PowerPoint")
 cible._externe = True
 return cible


ACCENTS_CHARTE = {charte.couleur("accent", diese=False), "ACCENT1"}


def _normaliser_charte(slide, journal):
 from pptx.dml.color import RGBColor
 change = 0
 for forme in slide.shapes:
  if not forme.has_text_frame:
   continue
  sombre = False
  try:
   f = forme.fill
   if f.type is not None and "SOLID" in str(f.type):
    rgb = str(f.fore_color.rgb)
    sombre = sum(int(rgb[i:i + 2], 16) for i in (0, 2, 4)) < 3 * 110
  except (AttributeError, TypeError, ValueError):
   pass
  if sombre:
   continue
  for para in forme.text_frame.paragraphs:
   for run in para.runs:
    rpr = run._r.find(qn("a:rPr"))
    if rpr is None:
     continue
    srgb = rpr.find(qn("a:solidFill"))
    if srgb is None:
     continue
    s_ = srgb.find(qn("a:srgbClr")); sc = srgb.find(qn("a:schemeClr"))
    vert = (s_ is not None and (s_.get("val") or "").upper() in ACCENTS_CHARTE) or \
     (sc is not None and (sc.get("val") or "").lower() == "accent1")
    if vert:
     run.font.color.rgb = RGBColor.from_string(charte.couleur("profond", diese=False))
     change += 1
 if change:
  journal.append(f"  externe : {change} passage(s) de texte vert sur fond clair repasses en violet "
     "profond (normaliser_charte) - contenu d'un tiers modifie, le signaler a son auteur")



def ecrire(placeholder, contenu):
 cadre = placeholder.text_frame
 lignes = contenu if isinstance(contenu, list) else [contenu]
 modele = cadre.paragraphs[0]
 for champ in modele._p.findall(qn("a:fld")):
  run = modele._p.makeelement(qn("a:r"), {})
  rpr = champ.find(qn("a:rPr"))
  if rpr is not None:
   run.append(copy.deepcopy(rpr))
  t = run.makeelement(qn("a:t"), {}); t.text = ""; run.append(t)
  champ.addprevious(run)
  modele._p.remove(champ)

 for para in list(cadre.paragraphs[1:]):
  para._p.getparent().remove(para._p)

 for rang, ligne in enumerate(lignes):
  if rang == 0:
   para = modele
  else:
   para = copy.deepcopy(modele._p)
   modele._p.getparent().append(para)
   para = cadre.paragraphs[-1]
  runs = para.runs
  if runs:
   runs[0].text = str(ligne)
   for extra in runs[1:]:
    extra._r.getparent().remove(extra._r)
  else:
   para.add_run().text = str(ligne)


def assurer_banque_images():
 """Sans objet : le paquet n'extrait aucune banque d'images d'un modèle nommé. Les images se fournissent à la demande."""
 return None


def inserer_image(placeholder, nom_fichier):
 if os.path.exists(nom_fichier):
  chemin = nom_fichier
  if hasattr(placeholder, "insert_picture"):
   _poser_alternative(placeholder.insert_picture(chemin), chemin)
   return chemin
 assurer_banque_images()
 chemin = None
 if IMAGES is None:
  raise FileNotFoundError(f"image introuvable : {nom_fichier} (la charte n'a pas de "
        "banque d'images : donner un chemin de fichier)")
 base, ext = os.path.splitext(nom_fichier)
 candidats_noms = [nom_fichier] + [base + e for e in (".jpg", ".jpeg", ".png") if e != ext]
 for dossier in ("covers", "thumbnails", "autres"):
  for nom in candidats_noms:
   candidat = os.path.join(IMAGES, dossier, nom)
   if os.path.exists(candidat):
    chemin = candidat
    break
  if chemin:
   break
 if chemin is None:
  raise FileNotFoundError(f"image introuvable dans assets/images/ : {nom_fichier}")

 if hasattr(placeholder, "insert_picture"):
  _poser_alternative(placeholder.insert_picture(chemin), chemin)
  return chemin

 image, rId = placeholder.part.get_or_add_image_part(chemin)
 pic = placeholder._element
 pic.blipFill.blip.rEmbed = rId
 _recadrer(pic, image, (placeholder.width, placeholder.height))
 _poser_alternative(pic, chemin)
 return chemin


_MANIFESTE_IMAGES = None


def _poser_alternative(forme, chemin):
 global _MANIFESTE_IMAGES
 if _MANIFESTE_IMAGES is None:
  _MANIFESTE_IMAGES = {}
  rel = (charte.CONTRAT.get("assets") or {}).get("manifeste")
  for candidat in [charte.chemin(rel) if rel else None,
      os.path.join(os.path.dirname(IMAGES or ""), "manifeste.json")]:
   if candidat and os.path.exists(candidat):
    try:
     for e in json.load(open(candidat, encoding="utf-8")):
      if e.get("description"):
       _MANIFESTE_IMAGES[os.path.splitext(e["fichier"])[0]] = e["description"]
    except Exception:
     pass
    break
 description = _MANIFESTE_IMAGES.get(os.path.splitext(os.path.basename(chemin))[0])
 cible = forme._element if hasattr(forme, "_element") else forme
 nv = cible.find(qn("p:nvPicPr"))
 cnv = nv.find(qn("p:cNvPr")) if nv is not None else None
 if cnv is not None:
  cnv.set("descr", description or os.path.basename(chemin))


def _recadrer(pic, image, herite=None):
 taille = getattr(image, "size", None) or getattr(getattr(image, "image", None), "size", None)
 if not taille:
  return
 cadre = pic.spPr.find(qn("a:xfrm"))
 ext = cadre.find(qn("a:ext")) if cadre is not None else None
 if ext is not None:
  largeur, hauteur = int(ext.get("cx")), int(ext.get("cy"))
 else:
  largeur, hauteur = (int(v or 0) for v in (herite or (0, 0)))
 if not largeur or not hauteur:
  return

 ratio_cadre = largeur / hauteur
 ratio_image = taille[0] / taille[1]
 if ratio_image > ratio_cadre:
  marge = int(round((1 - ratio_cadre / ratio_image) / 2 * 100000))
  bords = {"l": marge, "r": marge, "t": 0, "b": 0}
 else:
  marge = int(round((1 - ratio_image / ratio_cadre) / 2 * 100000))
  bords = {"l": 0, "r": 0, "t": marge, "b": marge}

 blipFill = pic.blipFill
 for ancien in blipFill.findall(qn("a:srcRect")):
  blipFill.remove(ancien)
 attributs = " ".join(f'{cote}="{valeur}"' for cote, valeur in bords.items() if valeur)
 srcRect = parse_xml(f'<a:srcRect {nsdecls("a")} {attributs}/>')
 blipFill.insert(list(blipFill).index(blipFill.find(qn("a:blip"))) + 1, srcRect)


def _bloc(xml):
 balise = xml.split(">", 1)[0].split()[0].lstrip("<").rstrip("/")
 return parse_xml(xml.replace(f"<{balise}", f"<{balise} {nsdecls('a')}", 1))


_TAB = {"entete": "bg2", "alternance": "accent6", "filet": "accent6",
  "accentuee": ACCENT_LIGNE, "texte_entete_plein": "FFFFFF",
  **charte.CONTRAT.get("tableau", {})}


def _clr(couleur, enfants=""):
 if re.fullmatch(r"[0-9A-Fa-f]{6}", couleur):
  return f'<a:srgbClr val="{couleur.upper()}">{enfants}</a:srgbClr>'
 return f'<a:schemeClr val="{couleur}">{enfants}</a:schemeClr>'


def _couleur_run(run, couleur):
 if re.fullmatch(r"[0-9A-Fa-f]{6}", couleur):
  run.font.color.rgb = RGBColor.from_string(couleur.upper())
 else:
  run.font.color.theme_color = {"bg2": MSO_THEME_COLOR.BACKGROUND_2,
         "tx1": MSO_THEME_COLOR.TEXT_1}[couleur]


def _ligne(cote, couleur, largeur=6350, attenuer=False):
 if couleur is None:
  return _bloc(f'<a:{cote} w="12700" cmpd="sng"><a:noFill/></a:{cote}>')
 lum = '<a:lumMod val="75000"/>' if attenuer else ""
 return _bloc(f'<a:{cote} w="{largeur}" cap="flat" cmpd="sng" algn="ctr">'
    f'<a:solidFill>{_clr(couleur, lum)}</a:solidFill>'
    f'<a:prstDash val="solid"/><a:round/></a:{cote}>')


def _mettre_en_forme(cellule, style, entete, rang, derniere_ligne, premiere_colonne,
     derniere_colonne, accentuee=False):
 proprietes = cellule._tc.get_or_add_tcPr()
 for balise in ("a:lnL", "a:lnR", "a:lnT", "a:lnB", "a:solidFill", "a:noFill"):
  for noeud in proprietes.findall(qn(balise)):
   proprietes.remove(noeud)

 if style.get("separateur_vertical") and not entete:
  proprietes.append(_ligne("lnL", None if premiere_colonne else "lt1", SEPARATEUR))
  proprietes.append(_ligne("lnR", None if derniere_colonne else "lt1", SEPARATEUR))
 else:
  proprietes.append(_ligne("lnL", None))
  proprietes.append(_ligne("lnR", None))

 proprietes.append(_ligne("lnT", "lt1", SEPARATEUR)
     if style.get("separateur_vertical") and not entete
     else _ligne("lnT", None))

 filet = style.get("filet_horizontal")
 if entete and not style.get("entete_pleine"):
  proprietes.append(_ligne("lnB", _TAB["entete"]))
 elif filet and not derniere_ligne:
  proprietes.append(_ligne("lnB", _TAB["filet"] if filet == "accent6" else filet, attenuer=True))
 elif style.get("separateur_vertical") and not derniere_ligne:
  proprietes.append(_ligne("lnB", "lt1", SEPARATEUR))
 else:
  proprietes.append(_ligne("lnB", None))

 if entete and style.get("entete_pleine"):
  proprietes.append(_bloc(f'<a:solidFill>{_clr(_TAB["entete"])}</a:solidFill>'))
 elif not entete and accentuee:
  proprietes.append(_bloc(
   f'<a:solidFill>{_clr(_TAB["accentuee"])}</a:solidFill>'))
 elif not entete and (style.get("fond_corps") or
      (style.get("alternance") and rang % 2 == 1)):
  proprietes.append(_bloc(f'<a:solidFill>{_clr(_TAB["alternance"])}</a:solidFill>'))
 else:
  proprietes.append(_bloc("<a:noFill/>"))

 proprietes.set("marL", str(MARGE_GAUCHE))
 proprietes.set("marR", str(MARGE_GAUCHE))
 proprietes.set("marT", str(MARGE_HAUTE_CELLULE))
 proprietes.set("marB", str(MARGE_HAUTE_CELLULE))
 proprietes.set("anchor", "ctr")


def _poser_legende_tableau(slide, legende, x, y, largeur):
 boite = slide.shapes.add_textbox(Inches(x), Inches(min(y + 0.08, 6.9)),
         Inches(largeur), Inches(0.3))
 cadre = boite.text_frame
 cadre.word_wrap = True
 cadre.margin_left = cadre.margin_right = 0
 cadre.margin_top = cadre.margin_bottom = 0
 paragraphe = cadre.paragraphs[0]
 pastille = paragraphe.add_run()
 pastille.text = "\u25a0  "
 pastille.font.size = Pt(10)
 pastille.font.color.rgb = teintes.rvb("accent_sombre+60")
 texte = paragraphe.add_run()
 texte.text = legende
 texte.font.size = Pt(10)
 texte.font.italic = True
 texte.font.color.rgb = teintes.rvb("gris_texte")
 return boite


def ajouter_tableau(slide, tableau, journal):
 donnees = tableau.get("donnees") or []
 if not donnees or not any(donnees):
  raise ValueError("tableau : `donnees` est vide — au moins une ligne d'une cellule")
 lignes, colonnes = len(donnees), max(len(l) for l in donnees)
 if tableau.get("largeurs") is not None:
  largeurs_ = list(tableau["largeurs"])
  if len(largeurs_) != colonnes:
   journal.append(f"  tableau : {len(largeurs_)} largeurs pour {colonnes} colonnes - "
      "les manquantes sont reparties a egalite, les surnumeraires ignorees")
   largeurs_ = (largeurs_ + [1] * colonnes)[:colonnes]
  if sum(largeurs_) <= 0:
   raise ValueError(f"tableau : largeurs {largeurs_} de somme nulle")
  tableau["largeurs"] = largeurs_
 for a in tableau.get("alignements") or []:
  if a not in ("gauche", "centre", "droite"):
   raise ValueError(f"tableau : alignement {a!r} inconnu (gauche, centre, droite)")
 for i in tableau.get("lignes_accentuees") or ():
  if not 0 <= i < lignes:
   journal.append(f"  tableau : ligne accentuee {i} hors du tableau ({lignes} lignes) - ignoree")
 x, y, largeur, hauteur = tableau.get("position") or ZONE_TABLEAU
 variante = tableau.get("variante", VARIANTE_DEFAUT)
 lignes_accentuees = set(tableau.get("lignes_accentuees") or ())
 legende = tableau.get("legende")
 alignements = tableau.get("alignements")
 if variante not in VARIANTES:
  journal.append(f"  tableau : variante {variante!r} inconnue - "
     f"{VARIANTE_DEFAUT!r} appliquee")
  variante = VARIANTE_DEFAUT
 style = VARIANTES[variante]
 pt_corps = style["pt"]
 colonne_accentuee = tableau.get("colonne_accentuee", False)
 avec_entete = tableau.get("entete", True)

 if lignes_accentuees and len(lignes_accentuees) > max(1, (lignes - 1) // 3):
  journal.append(f"  tableau : {len(lignes_accentuees)} lignes accentuees sur "
     f"{lignes - 1} - au-dela d'un tiers, l'accent ne ressort plus")
 if (lignes_accentuees or colonne_accentuee) and not legende:
  raise ValueError(
   "accentuation de tableau sans cle de lecture : ajouter \"legende\" "
   "pour dire ce que l'accent signifie, ou retirer l'accentuation")

 cadre = slide.shapes.add_table(lignes, colonnes, Inches(x), Inches(y),
        Inches(largeur), Inches(hauteur))
 table = cadre.table

 proprietes = table._tbl.find(qn("a:tblPr"))
 identifiant = proprietes.find(qn("a:tableStyleId"))
 if identifiant is None:
  identifiant = proprietes.makeelement(qn("a:tableStyleId"), {})
  proprietes.append(identifiant)
 identifiant.text = STYLE_NEUTRE
 proprietes.set("firstRow", "0")
 proprietes.set("bandRow", "0")

 if tableau.get("largeurs"):
  for colonne, part in zip(table.columns, tableau["largeurs"]):
   colonne.width = Inches(largeur * part / sum(tableau["largeurs"]))

 from composition import commun as _commun
 destination = "lecture" if tableau.get("_masquee") else _commun.DESTINATION
 plancher = _commun.PLANCHERS_PT[destination]
 points = tableau.get("taille_pt") or max(plancher,
           min(pt_corps,
            int((hauteur * 72) / (lignes * 2.0))))
 if points < plancher:
  journal.append(f"  tableau {lignes}x{colonnes} : {points} pt sous le plancher de "
     f"{plancher} pt ({destination}) - reduire le contenu ou passer la slide en masquee")
 elif variante == "dense" and destination == "projection" and not tableau.get("_masquee"):
  journal.append(f"  tableau dense a {points} pt sur une slide projetee : au-dela de dix lignes, "
     "preferer une slide masquee d'annexe (plancher 9 pt) ou scinder")

 for rang, ligne in enumerate(donnees):
  entete = avec_entete and rang == 0
  for colonne in range(colonnes):
   valeur = ligne[colonne] if colonne < len(ligne) else ""
   cellule = table.cell(rang, colonne)
   _mettre_en_forme(cellule, style, entete, rang, rang == lignes - 1,
       colonne == 0, colonne == colonnes - 1,
       accentuee=rang in lignes_accentuees)
   if variante == "dense":
    cellule.margin_top = cellule.margin_bottom = Inches(0.015)
   paragraphe = cellule.text_frame.paragraphs[0]
   run = paragraphe.runs[0] if paragraphe.runs else paragraphe.add_run()
   morceaux = ("" if valeur is None else str(valeur)).split("\n")
   run.text = morceaux[0].strip() if len(morceaux) > 1 else morceaux[0]

   run.font.size = Pt(points + 1 if entete else points)
   paragraphe.font.size = Pt(points + 1 if entete else points)
   if entete:
    run.font.name = "+mj-lt"
    run.font.bold = True
    if style.get("entete_pleine"):
     _couleur_run(run, _TAB["texte_entete_plein"])
    else:
     _couleur_run(run, _TAB["entete"])
   elif colonne_accentuee and colonne == 0:
    run.font.name = "+mj-lt"
    run.font.bold = True
    _couleur_run(run, _TAB["entete"])
   elif rang in lignes_accentuees:
    run.font.name = "+mj-lt"
    run.font.bold = True
    run.font.color.theme_color = MSO_THEME_COLOR.TEXT_1
   else:
    run.font.color.theme_color = MSO_THEME_COLOR.TEXT_1

   suites = []
   for morceau in morceaux[1:]:
    saut = run._r.makeelement(qn("a:br"), {})
    suite = copy.deepcopy(run._r)
    suite.find(qn("a:t")).text = morceau.strip()
    (suites[-1] if suites else run._r).addnext(saut)
    saut.addnext(suite)
    suites.append(suite)

   if alignements and colonne < len(alignements):
    paragraphe.alignment = {"gauche": PP_ALIGN.LEFT,
          "droite": PP_ALIGN.RIGHT,
          "centre": PP_ALIGN.CENTER}[alignements[colonne]]
  if len(ligne) < colonnes:
   journal.append(f"  tableau : ligne {rang + 1} a {len(ligne)} cellules "
      f"au lieu de {colonnes} - completee a vide")

 marge_cellule = 0.15
 for index, colonne in enumerate(table.columns):
  utile = Emu(colonne.width).inches - marge_cellule
  par_ligne = max(1, int((utile * 72) / (points * 0.5)))
  plus_long = max((len(str(l[index])) for l in donnees
      if index < len(l) and l[index]), default=0)
  if plus_long > par_ligne * 2:
   journal.append(f"  tableau : colonne {index + 1} trop etroite "
      f"({par_ligne} car./ligne pour un contenu de {plus_long}) - "
      f"elargir via 'largeurs' ou raccourcir le libelle")

 from mesures import bas_estime_tableau, hauteur_ligne_tableau
 if not tableau.get("etirer"):
  largeurs_in = [Emu(c.width).inches for c in table.columns]
  for ligne_ in table.rows:
   ligne_.height = Emu(0)
   ligne_.height = Inches(max(0.2, hauteur_ligne_tableau(ligne_, largeurs_in)))
  cadre.height = Inches(sum(Emu(l.height).inches for l in table.rows))
 bas_reel = bas_estime_tableau(cadre)
 if bas_reel > 6.85:
  journal.append(f"  tableau : bas estime a {bas_reel:.2f} po, il passe sous la source et le pied - "
     "moins de lignes ou moins de texte par cellule")
 if legende:
  _poser_legende_tableau(slide, legende, x, bas_reel, largeur)
  bas_reel += 0.38
 slide._bas_contenu = bas_reel

 hauteur_estimee = lignes * (points * 1.6) / 72
 if hauteur_estimee > hauteur * 1.1:
  journal.append(f"  tableau {lignes}x{colonnes} : hauteur estimee "
     f"{hauteur_estimee:.1f} in pour {hauteur} in disponibles - "
     f"scinder le tableau ou reduire le nombre de lignes")
 return cadre


def remplir(slide, specification, journal):
 ecrites = set()
 par_idx = {p.placeholder_format.idx: p for p in slide.placeholders}
 if 0 not in par_idx:
  for p in slide.placeholders:
   if "TITLE" in str(p.placeholder_format.type):
    par_idx[0] = p

 if specification.get("titre"):
  if 0 in par_idx:
   ecrire(par_idx[0], specification["titre"])
   ecrites.add(par_idx[0].placeholder_format.idx)
  else:
   journal.append("  titre ignore : la slide n'a pas de placeholder de titre")

 for idx, contenu in (specification.get("zones") or {}).items():
  idx = int(idx)
  if idx not in par_idx:
   modele = next((p for p in slide.slide_layout.placeholders
      if p.placeholder_format.idx == idx), None)
   if modele is not None:
    clone = copy.deepcopy(modele._element)
    slide.shapes._spTree.append(clone)
    par_idx = {p.placeholder_format.idx: p for p in slide.placeholders}
    if 0 not in par_idx:
     for p in slide.placeholders:
      if "TITLE" in str(p.placeholder_format.type):
       par_idx[0] = p
  if idx in par_idx:
   ecrire(par_idx[idx], contenu)
   ecrites.add(idx)
  else:
   journal.append(f"  zone {idx} absente de cette slide - texte ignore")

 if specification.get("tableau"):
  ajouter_tableau(slide, specification["tableau"], journal)

 for idx, fichier in (specification.get("images") or {}).items():
  idx = int(idx)
  if idx in par_idx:
   inserer_image(par_idx[idx], fichier)
   ecrites.add(idx)
  else:
   journal.append(f"  placeholder image {idx} absent - image ignoree")

 return ecrites



def _poser_sources(slide, plan_slide, journal):
 sources = plan_slide.get("sources")
 if not sources:
  return None
 import composer
 return composer.poser_sources(slide, sources)


def _ajuster_frise(slide, journal, faits=None):
 from pptx.util import Inches
 DERNIER_CARTOUCHE = Inches(12.2)
 RETRAIT = Inches(0.6)
 retires = 0
 for forme in list(slide.shapes):
  if forme.is_placeholder or forme.left is None:
   continue
  if forme.shape_type == MSO_SHAPE_TYPE.GROUP and forme.left >= DERNIER_CARTOUCHE:
   forme._element.getparent().remove(forme._element)
   retires += 1
  elif forme.shape_type == MSO_SHAPE_TYPE.PICTURE and forme.left >= DERNIER_CARTOUCHE:
   forme._element.getparent().remove(forme._element)
   retires += 1
  elif forme.shape_type == MSO_SHAPE_TYPE.LINE and forme.width > 0:
   forme.left = forme.left + RETRAIT
   forme.width = forme.width - RETRAIT
 if faits is not None:
  from pptx.enum.shapes import MSO_SHAPE
  groupes = sorted((f for f in slide.shapes
      if f.shape_type == MSO_SHAPE_TYPE.GROUP and f.left is not None),
      key=lambda f: f.left)
  for rang, groupe in enumerate(groupes):
   if rang < faits:
    continue
   gauche, haut = groupe.left, groupe.top
   cote = min(groupe.width, groupe.height)
   groupe._element.getparent().remove(groupe._element)
   pastille = slide.shapes.add_shape(MSO_SHAPE.OVAL, gauche, haut, cote, cote)
   pastille.fill.solid()
   pastille.fill.fore_color.rgb = teintes.rvb("marque")
   pastille.line.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
   pastille.line.width = Pt(2)
   pastille.shadow.inherit = False
  journal.append(f"  frise : {len(groupes) - max(0, faits)} pastille(s) "
     f"d'avancement neutralisee(s)")
 if retires:
  journal.append(f"  frise : {retires} forme(s) d'etat sans jalon retiree(s), "
     f"filets pointilles raccourcis")


def _poser_images_libres(slide, plan_slide, journal):
 entrees = plan_slide.get("images_libres") or []
 if not entrees:
  return
 from pptx.util import Inches
 for entree in entrees:
  chemin = entree["fichier"]
  if not os.path.isabs(chemin):
   for racine in (os.path.join(d, chemin) for d in (BANQUE, IMAGES) if d):
    if os.path.exists(racine):
     chemin = racine
     break
  if not os.path.exists(chemin):
   journal.append(f"  image libre introuvable : {entree['fichier']}")
   continue
  slide.shapes.add_picture(chemin, Inches(entree["x"]), Inches(entree["y"]),
        height=Inches(entree["hauteur"]))


def poser_sur_titre_libre(slide, texte):
 z = charte.CONTENU["zone_sur_titre"]
 boite = slide.shapes.add_textbox(Inches(z["x"]), Inches(z["y"]), Inches(z["largeur"]), Inches(z["hauteur"]))
 boite.name = "Sur-titre"
 cadre = boite.text_frame
 cadre.margin_left = cadre.margin_right = cadre.margin_top = cadre.margin_bottom = 0
 cadre.word_wrap = True
 cadre.paragraphs[0].alignment = PP_ALIGN.LEFT
 passage = cadre.paragraphs[0].add_run()
 passage.text = texte
 passage.font.size = Pt(z.get("taille_pt", 12))
 passage.font.color.rgb = RGBColor.from_string(charte.couleur("marque", diese=False))
 return boite


def ajouter(prs, plan_slide, demos, journal):
 if "schema" in plan_slide:
  import composer
  return composer.composer(prs, plan_slide, journal)
 if "externe" in plan_slide:
  slide = greffer_externe(prs, plan_slide["externe"], journal)
  _poser_sources(slide, plan_slide, journal)
  return slide
 if "pattern" in plan_slide:
  numero = int(plan_slide["pattern"])
  if numero in BLACKLIST:
   raise ValueError(f"slide {numero} en liste noire : {BLACKLIST[numero]}")
  if numero not in PATTERNS_RETENUS:
   raise ValueError(
    f"slide {numero} hors catalogue : les patterns retenus sont "
    f"{sorted(PATTERNS_RETENUS)}. Composer librement — voir "
    f"reference/recettes.md pour la forme equivalente")
  slide = cloner(prs, demos[numero - 1])
  if not plan_slide.get("garder_pictogrammes"):
   _retirer_pictogrammes(slide, journal)
  if numero == 16:
   _ajuster_frise(slide, journal, plan_slide.get("jalons_faits"))
 else:
  slide = prs.slides.add_slide(
   prs.slide_masters[0].slide_layouts[int(plan_slide["layout"])])
 if "source" in plan_slide and "sources" not in plan_slide:
  plan_slide["sources"] = [plan_slide["source"]]
 if isinstance(plan_slide.get("sources"), str):
  plan_slide["sources"] = [plan_slide["sources"]]
 dense = "pattern" in plan_slide and patterns_denses.concerne(plan_slide)
 if dense:
  plan_slide = dict(plan_slide, zones=dict(plan_slide.get("zones") or {}))
  patterns_denses.preparer(plan_slide)
 zones = dict(plan_slide.get("zones") or {})
 k_st = str(IDX_SUR_TITRE)
 sur_titre = plan_slide.get("sur_titre") or (zones.get(k_st) or zones.get(IDX_SUR_TITRE) if IDX_SUR_TITRE is not None else "") or ""
 if plan_slide.get("masquee") and "masqu" not in str(sur_titre).lower():
  sur_titre = (traduire("Slide masquée") + " | " + sur_titre) if sur_titre else traduire("Slide masquée")
 if sur_titre:
  if IDX_SUR_TITRE is None and charte.CONTENU.get("zone_sur_titre"):
   poser_sur_titre_libre(slide, sur_titre)
  elif IDX_SUR_TITRE is None:
   journal.append("  sur_titre ignore : la charte n'a pas de zone de sur-titre")
  else:
   zones.pop(IDX_SUR_TITRE, None); zones[k_st] = sur_titre
 if plan_slide.get("mention"):
  if IDX_MENTION is None:
   journal.append("  mention ignoree : la charte n'a pas de zone de mention")
  else:
   zones.pop(IDX_MENTION, None); zones[str(IDX_MENTION)] = plan_slide["mention"]
 if zones:
  plan_slide = dict(plan_slide, zones=zones)
 if plan_slide.get("tableau") and plan_slide.get("masquee"):
  plan_slide["tableau"] = dict(plan_slide["tableau"], _masquee=True)
 if "items" in plan_slide:
  numero = plan_slide.get("pattern")
  attendu = ELEMENTS_FIXES.get(numero) if numero else None
  raise ValueError(
   "la cle \"items\" n'existe plus : " + (f"le pattern {numero} s'emploie " if numero else "une slide `layout` se remplit par `zones` ; elle s'emploie ")
   + (f"a {attendu} elements exactement. " if attendu else "tel quel. ")
   + "Pour un autre nombre, composer librement (reference/recettes.md)")
 ecrites = remplir(slide, plan_slide, journal)
 if "pattern" in plan_slide:
  _nettoyer_clone(slide, ecrites, journal)
 if dense:
  patterns_denses.appliquer(slide, plan_slide, journal)
 _poser_images_libres(slide, plan_slide, journal)
 _poser_message(slide, plan_slide, journal)
 _poser_sources(slide, plan_slide, journal)
 return slide


def _poser_message(slide, plan_slide, journal):
 message = (plan_slide.get("message") or "").strip()
 if not message:
  return None
 import composer
 from mesures import bas_estime_tableau
 bas = getattr(slide, "_bas_contenu", 0.0)
 for f in slide.shapes:
  if getattr(f, "has_table", False) and f.has_table:
   bas = max(bas, bas_estime_tableau(f))
  elif not f.is_placeholder and f.top is not None and f.height is not None \
    and Emu(f.top + f.height).inches < composer.ZONE_SOURCES[1]:
   bas = max(bas, Emu(f.top + f.height).inches)
 if bas <= 0:
  bas = ZONE_TABLEAU[1] + ZONE_TABLEAU[3]
 y = bas + 0.12
 if y + 0.6 > composer.ZONE_SOURCES[1] - 0.05:
  journal.append(f"  message : la bande ({y:.2f} po) descendrait sur la ligne de sources - "
     "reduire le tableau ou passer le message dans le titre")
  y = composer.ZONE_SOURCES[1] - 0.65
 return composer._poser_message(slide, message, composer.ZONE_CONTENU[0], y, composer.ZONE_CONTENU[2], 0.6)


def _nettoyer_clone(slide, remplies, journal):
 remplies = {int(k) for k in remplies}
 retirees = 0
 for forme in list(slide.placeholders):
  idx = forme.placeholder_format.idx
  if idx in remplies or not forme.has_text_frame:
   continue
  if "PICTURE" in str(forme.placeholder_format.type):
   continue
  forme._element.getparent().remove(forme._element)
  retirees += 1
 if retirees:
  journal.append(f"  {retirees} zone(s) de demonstration non remplies retirees du clone")


def _masquer(prs, ajoutees, masquees, journal):
 if not masquees:
  return 0
 identifiants = {id(s) for s in masquees}
 posees = 0
 for slide in prs.slides:
  if id(slide) in identifiants:
   slide._element.set("show", "0")
   posees += 1
 journal.append(f"  {posees} slide(s) masquee(s) : la pagination les compte, "
    f"le numero affiche est decale d'autant")
 return posees



ALIAS_CONTACT = {
 "nom": ("nom", "name"),
 "niveau": ("niveau", "role", "fonction", "titre", "grade"),
 "tel": ("tel", "telephone", "téléphone", "phone", "mobile", "portable"),
 "email": ("email", "mail", "courriel", "e-mail", "adresse"),
}


def _normaliser_contact(personne, journal):
 sortie, vues = {}, set()
 for canonique, variantes in ALIAS_CONTACT.items():
  for variante in variantes:
   if personne.get(variante):
    sortie[canonique] = personne[variante]
    vues.add(variante)
    break
 inconnues = [k for k in personne if k not in vues and personne.get(k)]
 if inconnues:
  journal.append(
   f"  contact « {sortie.get('nom', '?')} » : cle(s) {', '.join(sorted(inconnues))} "
   f"inconnue(s) - cles reconnues : {', '.join(sorted(ALIAS_CONTACT))}")
 return sortie


_TECHNIQUE = re.compile(r"^https?://|^\S+@\S+$|^\S*[\\/]\S*$|\.(png|jpe?g|svg|gif|emf|wmf|webp|pptx|json)$", re.I)


def insecables(noeud):
 if isinstance(noeud, dict):
  return {k: insecables(v) for k, v in noeud.items()}
 if isinstance(noeud, list):
  return [insecables(v) for v in noeud]
 if isinstance(noeud, str) and not _TECHNIQUE.search(noeud):
  t = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", noeud)
  t = re.sub(r"(?<=\d) (?=(?:€|%|k€|M€|Md€|jours?\b|j\b|h\b))", "\u00a0", t)
  return re.sub(r"(?<=€) (?=(?:HT|TTC)\b)", "\u00a0", t)
 return noeud


def construire(plan, chemin_template, sortie):
 plan = insecables(plan)
 import recettes_plan
 recettes_plan.resoudre(plan, os.path.splitext(os.path.abspath(sortie))[0] + "_schemas")
 prs = ouvrir_template(chemin_template)
 demos = list(prs.slides)
 journal = []

 chapitres = plan.get("chapitres", [])
 if not chapitres and plan.get("slides"):
  raise ValueError(
   "plan : les slides de contenu se rangent sous `chapitres[].slides`, "
   "pas a la racine. Exemple : "
   '{"titre": "...", "chapitres": [{"titre": "...", "slides": [...]}]} '
   "- voir reference/format-du-plan.md")
 ajoutees = []
 masquees = []

 from composition import commun as _commun
 destination = plan.get("destination", "lecture")
 plancher = _commun.regler_destination(destination)
 journal.append(f"  destination {destination} : plancher {_commun.PLANCHERS_PT[destination]} pt "
    f"({plancher} px SVG)")
 try:
  from validate_accents import controler_textes
  def _textes(o):
   if isinstance(o, str): yield o
   elif isinstance(o, dict):
    for v in o.values(): yield from _textes(v)
   elif isinstance(o, (list, tuple)):
    for v in o: yield from _textes(v)
  francais, defauts, _ = controler_textes([t for t in _textes(plan) if " " in t])
  if francais and len(defauts) >= 3:
   journal.append(f"  ACCENTS : {sum(defauts.values())} mot(s) francais sans accent dans le plan "
      f"({', '.join(sorted(defauts)[:6])}...) - la porte de livraison refusera le fichier")
 except ImportError:
  pass
 structure = plan.get("structure", "complete")
 if plan.get("sans_structure"):
  structure = "aucune"
 if structure not in ("complete", "plate", "aucune"):
  journal.append(f"  structure {structure!r} inconnue - 'complete' appliquee")
  structure = "complete"
 ossature = structure != "aucune"
 separateurs = structure == "complete"
 if plan.get("donnees_fictives"):
  couv = plan.setdefault("couverture", {})
  if not re.search(r"fictive|fictitious|fictional", couv.get("mention") or "", re.I):
   couv["mention"] = ((couv.get("mention") or "").rstrip(" |") + " | " + traduire("Données fictives")).strip(" |")
  for chapitre in chapitres:
   for slide in chapitre.get("slides", []) + [s_ for sc in chapitre.get("sous_chapitres", [])
              for s_ in sc.get("slides", [])]:
    st = slide.get("sur_titre") or ""
    if not re.search(r"fictive|fictitious|fictional", st, re.I):
     slide["sur_titre"] = (st + " · " if st else "") + traduire("Données fictives")
  journal.append("  donnees fictives : marquage pose sur la couverture et chaque slide de contenu")

 couverture = plan.get("couverture", {})
 oc = OSS.get("couverture")
 if ossature and oc:
  avec_image = bool(couverture.get("image")) and oc.get("image") is not None
  layout = oc["layout"] if avec_image or oc.get("sans_image") is None else oc["sans_image"]
  if "image" not in couverture and oc.get("image") is not None:
   journal.append("  couverture sans image : proposer deux images a l'utilisateur "
      "avant livraison (regle 5), ou \"image\": false pour l'assumer")
  sous_titre = couverture.get("sous_titre") or ""
  if oc.get("sous_titre_max") and len(sous_titre) > oc["sous_titre_max"]:
   journal.append(f"  couverture : sous-titre de {len(sous_titre)} caracteres - "
      f"au-dela de {oc['sous_titre_max']} il passe sur deux lignes")
  zones = {}
  for cle in ("sous_titre", "mention", "date"):
   if oc.get(cle) is not None and couverture.get(cle):
    zones[oc[cle]] = couverture[cle]
   elif cle == "mention" and couverture.get(cle) and oc.get("sous_titre") is not None:
    zones[oc["sous_titre"]] = [l for l in (zones.get(oc["sous_titre"]), couverture[cle]) if l]
   elif couverture.get(cle) and cle != "date":
    journal.append(f"  couverture : `{cle}` sans zone dans cette charte - ignore")
  _controler_titre(plan.get("titre"), oc, "couverture", journal)
  spec = {"layout": layout, "titre": plan.get("titre"), "zones": zones,
    "images": {oc["image"]: couverture["image"]} if avec_image else {}}
  if oc.get("titre") not in (None, 0):
   spec["zones"][oc["titre"]] = spec.pop("titre")
  couv = ajouter(prs, spec, demos, journal)
  _retirer_vides(couv)
  ajoutees.append(couv)

  oa = OSS.get("agenda")
  if oa and separateurs and len(chapitres) >= oa.get("seuil_chapitres", 3):
   variantes = sorted(oa["variantes"], key=lambda v: v["max"])
   variante = next((v for v in variantes if len(chapitres) <= v["max"]), variantes[-1])
   if len(chapitres) > variante["max"]:
    journal.append(f"  agenda : {len(chapitres)} chapitres pour {variante['max']} entrees au plus - "
       "les suivants n'y figurent pas, regrouper")
   gabarit = prs.slide_masters[0].slide_layouts[variante["layout"]]
   agenda = prs.slides.add_slide(gabarit)
   par_idx = {p.placeholder_format.idx: p for p in agenda.placeholders}
   for p in agenda.placeholders:
    if "TITLE" in str(p.placeholder_format.type):
     ecrire(p, plan.get("titre_agenda", oa.get("titre_defaut", "Agenda")))
   retenus = chapitres[:variante["max"]]
   if oa.get("remplissage") == "liste":
    ecrire(par_idx[oa["zone"]], [c["titre"] for c in retenus])
    if oa.get("numerotation"):
     for para in par_idx[oa["zone"]].text_frame.paragraphs:
      ppr = para._p.get_or_add_pPr()
      ppr.set("marL", "342900"); ppr.set("indent", "-342900")
      for vieux in ppr.findall(qn("a:buNone")) + ppr.findall(qn("a:buAutoNum")):
       ppr.remove(vieux)
      ppr.append(ppr.makeelement(qn("a:buFont"), {"typeface": "+mj-lt"}))
      ppr.append(ppr.makeelement(qn("a:buAutoNum"), {"type": oa["numerotation"]}))
   else:
    numeros = sorted(p.placeholder_format.idx for p in agenda.placeholders
        if p.placeholder_format.idx >= 38 and
        Emu(p.left or 0).inches < 2)
    titres = sorted((p.placeholder_format.idx for p in agenda.placeholders
        if 1.5 < Emu(p.left or 0).inches < 8),
        key=lambda i: Emu(par_idx[i].top).inches)
    for rang, chapitre in enumerate(retenus):
     if rang < len(numeros):
      ecrire(par_idx[numeros[rang]], oa.get("format_numero", "{n}.").format(n=rang + 1))
     if rang < len(titres):
      ecrire(par_idx[titres[rang]], chapitre["titre"])
   _retirer_vides(agenda)
   ajoutees.append(agenda)

 def _ajouter_contenu(slide):
  avant = len(journal)
  _controler_titre(slide.get("titre"), charte.CONTENU, "titre", journal)
  produite = ajouter(prs, slide, demos, journal)
  _ajuster_titre(produite, journal)
  position = len(ajoutees) + 1
  titre = (slide.get("titre") or "")[:32]
  for i in range(avant, len(journal)):
   journal[i] = f"  slide {position} (« {titre} ») :" + journal[i][1:] \
    if journal[i].startswith("  ") else journal[i]
  ajoutees.append(produite)
  if slide.get("masquee"):
   masquees.append(produite)
  return produite

 def _separateur(o, titre, numero, image=None):
  layout = o["layout"] if image or o.get("sans_image") is None else o["sans_image"]
  spec = {"layout": layout, "zones": {}}
  l2 = o.get("titre_ligne_2")
  if l2 is not None:
   premiere, reste = _couper_titre(titre, o)
   if reste and _couper_titre(reste, o)[1]:
    journal.append(f"  separateur {numero} : titre trop long pour deux lignes "
       f"({titre!r}) - le raccourcir")
   titre = premiere
   if reste:
    spec["zones"][l2] = reste
  if o.get("titre", 0) == 0:
   spec["titre"] = titre
  else:
   spec["zones"][o["titre"]] = titre
  if o.get("numero") is not None:
   spec["zones"][o["numero"]] = numero
  if image and o.get("image") is not None:
   spec["images"] = {o["image"]: image}
  produite = ajouter(prs, spec, demos, journal)
  _retirer_vides(produite)
  return produite

 och, osc = OSS.get("chapitre"), OSS.get("sous_chapitre")
 if osc is None and any(c.get("sous_chapitres") for c in chapitres):
  journal.append("  sous-chapitres : la charte n'a pas de separateur dedie - "
     "leurs slides s'enchainent sans separateur ; numeroter dans le sous-titre")
 for rang, chapitre in enumerate(chapitres, 1):
  if separateurs and och:
   ajoutees.append(_separateur(och, chapitre["titre"],
          och.get("format_numero", "{n}.").format(n=rang)))

  if not chapitre.get("slides") and not chapitre.get("sous_chapitres") \
    and not chapitre.get("contenu_externe"):
   journal.append(f"  chapitre {chapitre.get('titre')!r} sans slide : separateur orphelin "
      "(\"contenu_externe\": true si le contenu vient d'ailleurs)")
  for slide in chapitre.get("slides", []):
   _ajouter_contenu(slide)

  for sous_rang, sous in enumerate(chapitre.get("sous_chapitres", []), 1):
   if separateurs and osc:
    ajoutees.append(_separateur(
     osc, sous["titre"],
     osc.get("format_numero", "{n}.{m}").format(n=rang, m=sous_rang),
     sous.get("image")))
   for slide in sous.get("slides", []):
    _ajouter_contenu(slide)

 oct_, ofin = OSS.get("contacts"), OSS.get("fin")
 if ossature and oct_:
  contacts = plan.get("contacts") or []
  zones = {}
  emplacements = [tuple(e) for e in oct_["emplacements"]]
  if len(contacts) > len(emplacements):
   journal.append(f"  contacts : {len(contacts)} fournis pour {len(emplacements)} emplacements - "
      f"{', '.join(c.get('nom', '?') for c in contacts[len(emplacements):])} non poses ; "
      "ajouter une seconde slide de contacts")
  for personne, (i_nom, i_niveau, i_tel, i_mail) in zip(contacts, emplacements):
   personne = _normaliser_contact(personne, journal)
   zones.update({i_nom: personne.get("nom"), i_niveau: personne.get("niveau"),
      i_tel: personne.get("tel"), i_mail: personne.get("email")})
  zones = {k: v for k, v in zones.items() if v}
  if not contacts:
   zones[oct_["vide"]] = traduire("Contacts a completer")
   journal.append("  aucun contact fourni : mention « Contacts a completer » posee, "
      "la porte de livraison la bloquera (demander les contacts)")
  ajoutees.append(ajouter(prs, {"layout": oct_["layout"], "zones": zones}, demos, journal))
 elif ossature and plan.get("contacts"):
  journal.append("  contacts fournis mais la charte n'a pas de page contacts - non poses")
 if ossature and ofin:
  zones = {}
  if ofin.get("texte") is not None:
   zones[ofin["texte"]] = plan.get("texte_fin") or ofin.get("texte_defaut", "")
  for nom, idx in (ofin.get("zones") or {}).items():
   if (plan.get("fin") or {}).get(nom):
    zones[idx] = plan["fin"][nom]
  fin = ajouter(prs, {"layout": ofin["layout"],
       "zones": {k: v for k, v in zones.items() if v}}, demos, journal)
  _retirer_vides(fin)
  ajoutees.append(fin)

 if charte.CONTENU.get("pied_du_modele"):
  _reprendre_pieds(demos, ajoutees, plan)
 if charte.CONTENU.get("mise_en_forme_du_modele"):
  _reprendre_mise_en_forme(demos, ajoutees)
 _masquer(prs, ajoutees, masquees, journal)
 purger_demos(prs, ajoutees)
 _purger_layouts(prs, journal)
 journal += detecter_amorces(prs)
 journal += detecter_debordements(prs)
 poser_proprietes(prs, plan, destination)
 _recaler_proprietes_etendues(prs, len(prs.slides.__iter__.__self__._sldIdLst))
 prs.save(sortie)
 return len(ajoutees), journal


def _reprendre_mise_en_forme(demos, ajoutees):
 import copy
 ignores = ("lang", "dirty", "smtClean", "err", "noProof", "altLang")
 modeles = {}
 for demo in demos:
  for ph in demo.placeholders:
   if ph._element.tag != qn("p:sp"):
    continue
   regle = {}
   cadre = ph._element.find(qn("p:spPr") + "/" + qn("a:xfrm"))
   if cadre is not None:
    regle["cadre"] = cadre
   corps = ph._element.find(qn("p:txBody") + "/" + qn("a:bodyPr"))
   if corps is not None and (corps.attrib or len(corps)):
    regle["corps"] = corps
   rpr = next(iter(ph._element.iter(qn("a:rPr"))), None)
   if rpr is not None:
    attributs = {k: v for k, v in rpr.attrib.items() if k not in ignores}
    enfants = [e for e in rpr if e.tag != qn("a:extLst")]
    if attributs or enfants:
     regle["passage"] = (attributs, enfants)
   if regle:
    modeles.setdefault((demo.slide_layout.part.partname, ph.placeholder_format.idx), regle)
 if not modeles:
  return
 for slide in ajoutees:
  for ph in slide.placeholders:
   regle = modeles.get((slide.slide_layout.part.partname, ph.placeholder_format.idx))
   if not regle or ph._element.tag != qn("p:sp"):
    continue
   sppr = ph._element.find(qn("p:spPr"))
   if "cadre" in regle and sppr is not None and sppr.find(qn("a:xfrm")) is None:
    sppr.insert(0, copy.deepcopy(regle["cadre"]))
   corps = ph._element.find(qn("p:txBody") + "/" + qn("a:bodyPr"))
   if "corps" in regle and corps is not None:
    for k, v in regle["corps"].attrib.items():
     if k not in corps.attrib:
      corps.set(k, v)
    if not len(corps):
     for e in regle["corps"]:
      corps.append(copy.deepcopy(e))
   if "passage" in regle and ph.has_text_frame:
    attributs, enfants = regle["passage"]
    for paragraphe in ph.text_frame.paragraphs:
     for passage in paragraphe.runs:
      rpr = passage._r.get_or_add_rPr()
      for k, v in attributs.items():
       if k not in rpr.attrib:
        rpr.set(k, v)
      if enfants and not len(rpr):
       for e in enfants:
        rpr.append(copy.deepcopy(e))


def _reprendre_pieds(demos, ajoutees, plan):
 import copy
 import datetime
 types_pied = ("dt", "ftr", "sldNum")

 def pieds(slide):
  trouves = {}
  for sp in slide._element.cSld.spTree.iterchildren(qn("p:sp")):
   ph = sp.find(".//" + qn("p:ph"))
   if ph is not None and ph.get("type") in types_pied:
    trouves[ph.get("type")] = sp
  return trouves

 par_disposition, defaut = {}, {}
 for demo in demos:
  trouves = pieds(demo)
  if trouves:
   par_disposition.setdefault(demo.slide_layout.part.partname, trouves)
   if demo.slide_layout.part.partname.endswith(f"slideLayout{charte.LAYOUT_TITRE_SEUL + 1}.xml") or not defaut:
    defaut = trouves
 jour = (plan.get("couverture") or {}).get("date") or datetime.date.today().strftime("%d/%m/%Y")
 for slide in ajoutees:
  deja = pieds(slide)
  prevus = {ph.get("type") for ph in slide.slide_layout._element.iter(qn("p:ph"))}
  modele = par_disposition.get(slide.slide_layout.part.partname) or defaut
  arbre = slide._element.cSld.spTree
  for genre in types_pied:
   if genre in deja or genre not in prevus or genre not in modele:
    continue
   copie = copy.deepcopy(modele[genre])
   cnv = copie.find(".//" + qn("p:cNvPr"))
   cnv.set("id", str(max((int(e.get("id")) for e in arbre.iter(qn("p:cNvPr")) if e.get("id", "").isdigit()), default=1) + 1))
   for ext in cnv.findall(qn("a:extLst")):
    cnv.remove(ext)
   if genre == "dt" and copie.find(".//" + qn("a:fld")) is None:
    textes = list(copie.iter(qn("a:t")))
    if textes:
     textes[0].text = jour
     for autre in textes[1:]:
      autre.text = ""
   arbre.append(copie)


def _couper_titre(titre, o):
 from PIL import ImageFont
 police = charte.chemin(charte.TYPO.get("mesure_titres"))
 largeur_pt, taille = o.get("titre_largeur_pt"), o.get("titre_taille_pt")
 if not (police and largeur_pt and taille and os.path.exists(police)):
  return titre, ""
 f = ImageFont.truetype(police, 100)
 tient = lambda t: f.getlength(t) / 100 * taille <= largeur_pt
 if tient(titre):
  return titre, ""
 mots, ligne = titre.split(), ""
 for rang, mot in enumerate(mots):
  essai = (ligne + " " + mot).strip()
  if ligne and not tient(essai):
   return ligne, " ".join(mots[rang:])
  ligne = essai
 return titre, ""


def _ajuster_titre(slide, journal):
 o = charte.CONTENU.get("titre_ajuste")
 titre = slide.shapes.title
 if not o or titre is None or not titre.text_frame.text.strip():
  return
 from PIL import ImageFont
 police = charte.POLICES_MESURE.get(True)
 if not (police and os.path.exists(police)):
  return
 mesure = ImageFont.truetype(police, 100)
 chasse, pas = o.get("chasse", 1.0), o.get("interligne", 1.2)
 texte = titre.text_frame.text

 def lignes(taille):
  n, ligne = 1, ""
  for mot in texte.split():
   essai = (ligne + " " + mot).strip()
   if ligne and mesure.getlength(essai) / 100 * taille * chasse > o["largeur_pt"]:
    n, ligne = n + 1, mot
   else:
    ligne = essai
  return n

 taille = o["taille_pt"]
 while taille > o.get("taille_min_pt", 20) and lignes(taille) * taille * pas > o["hauteur_pt"]:
  taille -= 1
 if lignes(taille) * taille * pas > o["hauteur_pt"]:
  journal.append(f"  titre trop long pour sa zone, meme en {taille} pt ({len(texte)} car.) - le raccourcir")
 for paragraphe in titre.text_frame.paragraphs:
  for passage in paragraphe.runs:
   passage.font.size = Pt(taille)


def _lignes_titre(titre, o):
 n, reste = 0, titre
 while reste and n < 9:
  _, reste = _couper_titre(reste, o)
  n += 1
 return n


def _controler_titre(titre, o, etiquette, journal):
 if not (titre and o and o.get("titre_largeur_pt") and o.get("titre_lignes_max")):
  return
 n = _lignes_titre(titre, o)
 if n > o["titre_lignes_max"]:
  journal.append(f"  {etiquette} : titre sur {n} lignes pour {o['titre_lignes_max']} au plus "
     f"({len(titre)} car.) - le raccourcir")


def _retirer_vides(slide):
 for ph in list(slide.placeholders):
  if ph.has_text_frame and not ph.text_frame.text.strip() \
    and "PICTURE" not in str(ph.placeholder_format.type):
   ph._element.getparent().remove(ph._element)


def _purger_layouts(prs, journal):
 plage = charte.CONTENU.get("purger_layouts")
 if not plage:
  return
 layouts = list(prs.slide_masters[0].slide_layouts)
 retires = 0
 for rang in range(min(plage[1], len(layouts) - 1), plage[0] - 1, -1):
  layout = layouts[rang]
  if not layout.used_by_slides:
   prs.slide_masters[0].slide_layouts.remove(layout)
   retires += 1
 if retires:
  journal.append(f"  {retires} layouts hors charte retires du fichier produit")



def _recaler_proprietes_etendues(prs, nombre_slides):
 partie = next((p for p in prs.part.package.iter_parts()
    if str(p.partname) == "/docProps/app.xml"), None)
 if partie is None:
  return
 try:
  texte = partie.blob.decode("utf-8")
 except (AttributeError, UnicodeDecodeError):
  return
 texte = re.sub(r"<HeadingPairs>.*?</HeadingPairs>", "", texte, flags=re.S)
 texte = re.sub(r"<TitlesOfParts>.*?</TitlesOfParts>", "", texte, flags=re.S)
 texte = re.sub(r"<Slides>\d+</Slides>", f"<Slides>{nombre_slides}</Slides>", texte)
 for balise in ("Words", "Paragraphs", "Notes", "HiddenSlides", "MMClips"):
  texte = re.sub(f"<{balise}>\\d+</{balise}>", f"<{balise}>0</{balise}>", texte)
 for balise in ("Company", "Manager"):
  texte = re.sub(f"<{balise}>.*?</{balise}>",
     f"<{balise}>{charte.ORGANISATION}</{balise}>" if balise == "Company"
     else f"<{balise}></{balise}>", texte, flags=re.S)
 partie._blob = texte.encode("utf-8")


def poser_proprietes(prs, plan, destination):
 cp = prs.core_properties
 contacts = plan.get("contacts") or []
 auteur = plan.get("auteur") or (contacts[0].get("nom") if contacts else "") or charte.ORGANISATION
 cp.title = plan.get("titre") or f"Support {charte.ORGANISATION}"
 cp.author = auteur
 cp.last_modified_by = auteur
 cp.subject = (plan.get("couverture") or {}).get("sous_titre") or ""
 cp.keywords = f"destination={destination}; {charte.NOM}"
 cp.comments = ""
 cp.category = charte.ORGANISATION
 try:
  import datetime
  cp.created = cp.modified = datetime.datetime.now()
 except (TypeError, ValueError):
  pass


AMORCES = ("click here", "click to", "insert your", "insert title", "insert text",
  "keep your message", "keep this text", "replace the placeholder",
  "this demonstrates", "the text demonstrates", "placeholder for", "lorem",
  "first name", "last name", "project title", "insert paragraph")


def capacite(largeur_in, hauteur_in, points):
 lignes = max(1, int((hauteur_in * 72) / (points * 1.2)))
 par_ligne = max(1, int((largeur_in * 72) / (points * 0.5)))
 return lignes * par_ligne


def detecter_debordements(prs, marge=1.15):
 alertes = []
 for rang, slide in enumerate(prs.slides, 1):
  identite = "identity" in slide.slide_layout.name.lower()
  for forme in slide.shapes:
   if not forme.has_text_frame or not forme.text_frame.text.strip():
    continue
   if any(forme._element is e for e in patterns_denses.TRAITEES):
    continue
   if identite and " ".join(forme.text_frame.text.split()).strip(" :*").lower() in LIBELLES_IDENTITE:
    continue
   if identite and forme.is_placeholder and forme.text_frame.word_wrap is not False:
    continue
   points = None
   for para in forme.text_frame.paragraphs:
    points = points or (para.font.size.pt if para.font.size else None)
    for run in para.runs:
     points = points or (run.font.size.pt if run.font.size else None)
   points = points or 16.0
   largeur = Emu(forme.width or 0).inches
   hauteur = Emu(forme.height or 0).inches
   if largeur < 0.2 or hauteur < 0.2:
    continue
   maximum = capacite(largeur, hauteur, points)
   longueur = len(forme.text_frame.text)
   if longueur > maximum * marge:
    alertes.append(f"  slide {rang} : debordement probable "
       f"({longueur} car. pour ~{maximum}) - {forme.text_frame.text[:45]!r}")
 return alertes


LIBELLES_IDENTITE = {"client", "project title", "practice", "project team", "start date", "man days",
     "budget", "year", "proposal code(s)", "projet code(s)", "project code(s)",
     "client contact", "geographical scope", "industry", "keywords"}


def detecter_amorces(prs):
 restes = []
 for rang, slide in enumerate(prs.slides, 1):
  identite = "identity" in slide.slide_layout.name.lower()
  for forme in slide.shapes:
   if not forme.has_text_frame:
    continue
   texte = " ".join(forme.text_frame.text.split())
   if identite and texte.strip(" :*").lower() in LIBELLES_IDENTITE:
    continue
   if any(a in texte.lower() for a in AMORCES):
    restes.append(f"  slide {rang} : texte d'amorce non remplace - "
       f"{texte[:60]!r}")
 return restes


_MOTIFS_INFO = (r"donnees fictives : marquage", r"destination \w+ : plancher", r"pictogramme\(s\) de demonstration retire",
    r"slide\(s\) masquee\(s\)", r"^\s*0 pastille", r"forme\(s\) d'etat sans jalon retiree",
    r"couverture sans image", r"zone du schema abaissee", r"images du template extraites",
    r"layouts hors charte retires", r"zone\(s\) de demonstration non remplies retirees")


def niveau(ligne):
 return "INFO" if any(re.search(m, ligne) for m in _MOTIFS_INFO) else "WARN"


def imprimer_journal(journal):
 avertissements = 0
 for ligne in journal:
  n = niveau(ligne)
  avertissements += n == "WARN"
  print(f"{n} {ligne.strip()}")
 if avertissements:
  print(f"\n{avertissements} avertissement(s) : verifier avant livraison.")
 else:
  print("\naucun avertissement.")
 return avertissements


def main():
 parseur = argparse.ArgumentParser(description=__doc__)
 parseur.add_argument("plan", help="fichier JSON decrivant le support")
 parseur.add_argument("-o", "--sortie", required=True)
 parseur.add_argument("--template", default=TEMPLATE)
 arguments = parseur.parse_args()

 plan = json.load(open(arguments.plan, encoding="utf-8"))
 if plan.get("langue"):
  import langue
  langue.definir(plan["langue"])
 import composer
 composer.DOSSIER_PLAN = os.path.dirname(os.path.abspath(arguments.plan))
 import time
 debut = time.time()
 nombre, journal = construire(plan, arguments.template, arguments.sortie)
 print(f"{nombre} slides -> {arguments.sortie} ({time.time() - debut:.1f} s)")
 imprimer_journal(journal)


if __name__ == "__main__":
 sys.exit(main())
