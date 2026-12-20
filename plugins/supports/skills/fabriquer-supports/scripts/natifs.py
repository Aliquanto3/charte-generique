#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re

from lxml import etree
from PIL import Image as PILImage
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

import gabarits as G
import teintes
from langue import t as traduire

PX = 9525
NS_A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'

MARQUE = teintes.rvb("marque")
MARQUE_MOYEN = teintes.rvb("marque+30")
MARQUE_CLAIR = teintes.rvb("marque+62")
PROFOND = teintes.rvb("profond")
NUIT = teintes.rvb("encre")
ACCENT = teintes.rvb("accent")
ACCENT_FONCE = teintes.rvb("accent_sombre+1")
OPPOSE_FONCE = teintes.rvb("oppose-19")
OPPOSE_VIF = teintes.rvb("oppose-6")
GRIS_STATUT = teintes.rvb("encre+29")
TEXTE = teintes.rvb("gris_texte")
FILET = teintes.rvb("filet")
BLANC = RGBColor(0xFF, 0xFF, 0xFF)


def _finaliser_groupe(grp, x_in, y_in, w_in, h_in):
 ox, oy = int(x_in * 96 * PX), int(y_in * 96 * PX)
 ex, ey = max(1, int(w_in * 96 * PX)), max(1, int(h_in * 96 * PX))
 xfrm = grp._element.grpSpPr.xfrm
 xfrm.off.x, xfrm.off.y = ox, oy
 xfrm.ext.cx, xfrm.ext.cy = ex, ey
 xfrm.chOff.x, xfrm.chOff.y = ox, oy
 xfrm.chExt.cx, xfrm.chExt.cy = ex, ey


def _decrire(pic, alt):
 pic._element.nvPicPr.cNvPr.set("descr", alt or "Élément décoratif")


def _panneau_violet(slide, x_in, y_in, w_in, h_in, etiquette, valeur, legende, paragraphes):
 grp = slide.shapes.add_group_shape()
 S = grp.shapes
 bg = S.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
 bg.adjustments[0] = 0.05
 bg.line.fill.background()
 bg.shadow.inherit = False
 spPr = bg._element.spPr
 for tag in ("a:solidFill", "a:gradFill", "a:noFill"):
  for n in spPr.findall(qn(tag)):
   spPr.remove(n)
 grad_xml = (
  f'<a:gradFill {NS_A} rotWithShape="1"><a:gsLst>'
  '<a:gs pos="0"><a:srgbClr val="' + teintes.teinte("marque", False) + '"/></a:gs>'
  '<a:gs pos="100000"><a:srgbClr val="' + teintes.teinte("profond", False) + '"/></a:gs>'
  '</a:gsLst><a:lin ang="4200000" scaled="0"/></a:gradFill>'
 )
 spPr.find(qn("a:prstGeom")).addnext(etree.fromstring(grad_xml))

 tb1 = S.add_textbox(Inches(x_in + 0.25), Inches(y_in + 0.24), Inches(w_in - 0.5), Inches(2.05))
 tf1 = tb1.text_frame
 tf1.word_wrap = True
 tf1.margin_left = tf1.margin_right = tf1.margin_top = tf1.margin_bottom = 0

 p0 = tf1.paragraphs[0]
 r0 = p0.add_run()
 r0.text = G.typo(etiquette).upper()
 r0.font.size = Pt(10.5)
 r0.font.bold = True
 r0.font.color.rgb = teintes.rvb("marque+82")

 p1 = tf1.add_paragraph()
 p1.space_before = Pt(6)
 r1 = p1.add_run()
 r1.text = G.typo(valeur)
 r1.font.size = Pt(50 if len(str(valeur)) <= 7 else 42)
 r1.font.bold = True
 r1.font.color.rgb = ACCENT

 p2 = tf1.add_paragraph()
 p2.space_before = Pt(6)
 r2 = p2.add_run()
 r2.text = G.typo(legende)
 r2.font.size = Pt(14)
 r2.font.color.rgb = BLANC

 textes = [paragraphes] if isinstance(paragraphes, str) else list(paragraphes or [])
 if textes:
  line = S.add_connector(
   MSO_CONNECTOR.STRAIGHT,
   Inches(x_in + 0.25), Inches(y_in + 2.38),
   Inches(x_in + w_in - 0.25), Inches(y_in + 2.38),
  )
  line.line.color.rgb = teintes.rvb("marque+41")
  line.line.width = Pt(1)

  tb2 = S.add_textbox(Inches(x_in + 0.25), Inches(y_in + 2.60), Inches(w_in - 0.5), Inches(h_in - 2.8))
  tf2 = tb2.text_frame
  tf2.word_wrap = True
  tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
  for idx, para_txt in enumerate(textes):
   par = tf2.paragraphs[0] if idx == 0 else tf2.add_paragraph()
   if idx:
    par.space_before = Pt(13)
   par.line_spacing = Pt(19.5)
   for part in re.split(r"(\*\*.*?\*\*)", G.typo(para_txt)):
    if not part:
     continue
    run = par.add_run()
    if part.startswith("**") and part.endswith("**"):
     run.text = part[2:-2]
     run.font.bold = True
     run.font.color.rgb = ACCENT
    else:
     run.text = part
     run.font.color.rgb = teintes.rvb("marque+91")
    run.font.size = Pt(14)

 _finaliser_groupe(grp, x_in, y_in, w_in, h_in)


def _source(slide, texte, x_in=0.52, y_in=6.46, w_in=8.35):
 if not texte:
  return
 tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(0.32))
 tf = tb.text_frame
 tf.word_wrap = True
 tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
 r = tf.paragraphs[0].add_run()
 r.text = G.typo(texte)
 r.font.italic = True
 r.font.size = Pt(9.5)
 r.font.color.rgb = TEXTE


def _bandeau_retenir(slide, texte, x_in=0.46, y_in=6.40, w_in=12.40):
 if not texte:
  return
 band = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_in), Inches(y_in), Inches(w_in), Inches(0.46))
 band.adjustments[0] = 0.16
 band.fill.solid()
 band.fill.fore_color.rgb = PROFOND
 band.line.fill.background()
 band.shadow.inherit = False
 tf = band.text_frame
 tf.word_wrap = True
 tf.vertical_anchor = MSO_ANCHOR.MIDDLE
 tf.margin_left = Inches(0.20)
 tf.margin_right = Inches(0.18)
 tf.margin_top = tf.margin_bottom = 0
 p = tf.paragraphs[0]
 p.alignment = PP_ALIGN.LEFT
 r1 = p.add_run()
 r1.text = traduire("À retenir   ")
 r1.font.bold = True
 r1.font.size = Pt(11)
 r1.font.color.rgb = ACCENT
 for part in re.split(r"(\*\*.*?\*\*)", G.typo(texte)):
  if not part:
   continue
  r = p.add_run()
  if part.startswith("**") and part.endswith("**"):
   r.text = part[2:-2]
   r.font.bold = True
   r.font.color.rgb = ACCENT
  else:
   r.text = part
   r.font.color.rgb = BLANC
  r.font.size = Pt(11)


def deposer_barres_annotees(slide, c, ctx):
 barres = c["barres"]
 unite = (c.get("unite") or "").strip()
 vals = [float(b["valeur"]) for b in barres]
 dec = G.decimales(vals)

 chart_data = CategoryChartData()
 chart_data.categories = [G.typo(b["libelle"]) for b in barres]
 chart_data.add_series(unite or "Valeur", tuple(vals))

 constat = c.get("constat")
 larg_g = 8.40 if constat else 12.30
 gf = slide.shapes.add_chart(
  XL_CHART_TYPE.COLUMN_CLUSTERED,
  Inches(0.48), Inches(1.62), Inches(larg_g), Inches(4.72),
  chart_data,
 )
 chart = gf.chart
 chart.has_legend = False
 chart.has_title = False

 plot = chart.plots[0]
 plot.gap_width = 80
 plot.has_data_labels = True
 dl = plot.data_labels
 fmt_num = "#,##0" + (".0" if dec == 1 else ".00" if dec >= 2 else "")
 dl.number_format = f'{fmt_num}" {unite}"' if unite else fmt_num
 dl.position = XL_LABEL_POSITION.OUTSIDE_END
 dl.font.size = Pt(11)
 dl.font.bold = True
 dl.font.color.rgb = NUIT

 per = c.get("periode") or {}
 de, a = per.get("de"), per.get("a")
 has_explicit_accent = any(b.get("accent") for b in barres)
 series = plot.series[0]
 for i, b in enumerate(barres):
  est_accent = bool(b.get("accent")) if has_explicit_accent else (i == len(barres) - 1)
  dans_per = bool(de and a and de <= i + 1 <= a)
  col = MARQUE if est_accent else (MARQUE_MOYEN if (dans_per or not per) else MARQUE_CLAIR)
  pt = series.points[i]
  pt.format.fill.solid()
  pt.format.fill.fore_color.rgb = col

 cible = c.get("cible")
 maxi = max(vals + ([float(cible["valeur"])] if cible else []))
 val_ax = chart.value_axis
 val_ax.minimum_scale = 0.0
 val_ax.maximum_scale = round(maxi * 1.22, 2)
 val_ax.has_major_gridlines = True
 val_ax.major_gridlines.format.line.color.rgb = teintes.rvb("profond+89")
 val_ax.format.line.fill.background()
 val_ax.tick_labels.font.size = Pt(10)
 val_ax.tick_labels.font.color.rgb = TEXTE

 cat_ax = chart.category_axis
 cat_ax.format.line.color.rgb = FILET
 cat_ax.tick_labels.font.size = Pt(11)
 cat_ax.tick_labels.font.bold = True
 cat_ax.tick_labels.font.color.rgb = NUIT

 note = c.get("annotation")
 if note:
  b_idx = int(note["barre"])
  x_note = 0.65 if b_idx > len(barres) / 2 else min(larg_g - 3.2, 5.20)
  callout = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_note), Inches(1.56), Inches(3.35), Inches(0.82))
  callout.adjustments[0] = 0.14
  callout.fill.solid()
  callout.fill.fore_color.rgb = teintes.rvb("marque+96")
  callout.line.color.rgb = MARQUE
  callout.line.width = Pt(1.25)
  callout.shadow.inherit = False
  tf = callout.text_frame
  tf.word_wrap = True
  tf.vertical_anchor = MSO_ANCHOR.MIDDLE
  tf.margin_left = tf.margin_right = Inches(0.14)
  tf.margin_top = tf.margin_bottom = Inches(0.06)
  p = tf.paragraphs[0]
  for part in re.split(r"(\*\*.*?\*\*)", G.typo(note["texte"])):
   if not part:
    continue
   r = p.add_run()
   if part.startswith("**") and part.endswith("**"):
    r.text = part[2:-2]
    r.font.bold = True
    r.font.color.rgb = MARQUE
   else:
    r.text = part
    r.font.color.rgb = NUIT
   r.font.size = Pt(10.5)

 mentions = []
 if cible and cible.get("libelle"):
  mentions.append(cible["libelle"])
 if c.get("source"):
  mentions.append(c["source"])
 _source(slide, " · ".join(mentions), w_in=larg_g)

 if constat:
  _panneau_violet(
   slide, 9.22, 1.52, 3.62, 5.25,
   constat.get("etiquette") or "Le constat",
   constat["valeur"], constat["legende"], constat.get("texte"),
  )


def deposer_barres_classees(slide, c, ctx):
 series_in = c["series"]
 unite = (c.get("unite") or "").strip()
 chart_data = CategoryChartData()
 chart_data.categories = [G.typo(s["libelle"]) for s in series_in]
 vals = [float(s["valeur"]) for s in series_in]
 chart_data.add_series(unite or "Valeur", tuple(vals))

 cle = c.get("cle")
 larg_g = 8.40 if cle else 12.30
 gf = slide.shapes.add_chart(
  XL_CHART_TYPE.BAR_CLUSTERED,
  Inches(0.48), Inches(1.56), Inches(larg_g), Inches(4.78),
  chart_data,
 )
 chart = gf.chart
 chart.has_legend = False
 chart.has_title = False

 plot = chart.plots[0]
 plot.gap_width = 75
 plot.has_data_labels = True
 dl = plot.data_labels
 dec = G.decimales(vals)
 fmt_num = "#,##0" + (".0" if dec == 1 else ".00" if dec >= 2 else "")
 dl.number_format = f'{fmt_num}" {unite}"' if (unite and len(unite) <= 3) else fmt_num
 dl.position = XL_LABEL_POSITION.OUTSIDE_END
 dl.font.size = Pt(11)
 dl.font.bold = True
 dl.font.color.rgb = NUIT

 s0 = plot.series[0]
 for i, item in enumerate(series_in):
  pt = s0.points[i]
  pt.format.fill.solid()
  pt.format.fill.fore_color.rgb = MARQUE if item.get("accent") else teintes.rvb("marque+75")

 cat_ax = chart.category_axis
 cat_ax.reverse_order = True
 cat_ax.format.line.color.rgb = NUIT
 cat_ax.tick_labels.font.size = Pt(11)
 cat_ax.tick_labels.font.color.rgb = NUIT

 val_ax = chart.value_axis
 val_ax.visible = False
 val_ax.has_major_gridlines = False
 val_ax.minimum_scale = 0.0
 val_ax.maximum_scale = round(max(vals) * 1.24, 2)

 _source(slide, c.get("note"), w_in=larg_g)

 if cle:
  _panneau_violet(
   slide, 9.22, 1.52, 3.62, 5.25,
   cle.get("etiquette") or traduire("À retenir"),
   cle["valeur"], cle["libelle"], [cle["note"]] if cle.get("note") else [],
  )


def deposer_radar(slide, c, ctx):
 axes = c["axes"]
 series_in = c["series"]
 chart_data = CategoryChartData()
 chart_data.categories = [G.typo(a) for a in axes]
 for s in series_in:
  chart_data.add_series(G.typo(s["nom"]), tuple(float(v) for v in s["valeurs"]))

 constat = c.get("constat")
 larg_g = 8.45 if constat else 12.20
 gf = slide.shapes.add_chart(
  XL_CHART_TYPE.RADAR_MARKERS,
  Inches(0.45), Inches(1.48), Inches(larg_g), Inches(5.00),
  chart_data,
 )
 chart = gf.chart
 chart.has_title = False
 chart.has_legend = len(series_in) > 1
 if chart.has_legend:
  chart.legend.position = XL_LEGEND_POSITION.BOTTOM
  chart.legend.include_in_layout = False
  chart.legend.font.size = Pt(11)
  chart.legend.font.color.rgb = NUIT

 palette = [MARQUE_MOYEN, ACCENT_FONCE, MARQUE, OPPOSE_FONCE]
 for idx, ser in enumerate(chart.series):
  ser.format.line.color.rgb = palette[idx % len(palette)]
  ser.format.line.width = Pt(2.5 if idx else 2.2)

 for ser_el in chart._chartSpace.findall(".//" + qn("c:ser")):
  for inv in ser_el.findall(qn("c:invertIfNegative")):
   ser_el.remove(inv)

 val_ax = chart.value_axis
 val_ax.minimum_scale = 0.0
 val_ax.maximum_scale = float(c.get("max") or 5)
 if c.get("pas"):
  val_ax.major_unit = float(c["pas"])
 val_ax.has_major_gridlines = True
 val_ax.major_gridlines.format.line.color.rgb = FILET
 val_ax.tick_labels.font.size = Pt(9.5)
 val_ax.tick_labels.font.color.rgb = TEXTE

 cat_ax = chart.category_axis
 cat_ax.tick_labels.font.size = Pt(11)
 cat_ax.tick_labels.font.bold = True
 cat_ax.tick_labels.font.color.rgb = NUIT

 _source(slide, c.get("source"), y_in=6.52, w_in=larg_g)

 if constat:
  _panneau_violet(
   slide, 9.22, 1.52, 3.62, 5.25,
   constat.get("etiquette") or "Le constat",
   constat["valeur"], constat["legende"], constat.get("texte"),
  )


POLICE_STATUT = "Segoe UI Symbol"
STATUTS_NATIFS = {
 "couvert": ("\u2713", ACCENT_FONCE, "Couvert"),
 "partiel": ("\u25D0", MARQUE, "Partiel"),
 "a_qualifier": ("\u25B2", OPPOSE_VIF, "À qualifier"),
 "absent": ("\u2715", GRIS_STATUT, "Absent"),
}


def _statut(paragraphe, statut, taille):
 sym, couleur, _ = STATUTS_NATIFS[statut]
 r = paragraphe.add_run()
 r.text = sym
 r.font.name = POLICE_STATUT
 r.font.bold = True
 r.font.size = Pt(taille)
 r.font.color.rgb = couleur
 esp = paragraphe.add_run()
 esp.text = "\u00A0\u00A0"
 esp.font.size = Pt(taille - 4)


SANS_STYLE_NI_GRILLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


def _sans_style(tbl):
 tblPr = tbl._tbl.tblPr
 for attribut in ("bandRow", "firstRow", "bandCol", "firstCol", "lastRow", "lastCol"):
  tblPr.set(attribut, "0")
 for style in tblPr.findall(qn("a:tableStyleId")):
  tblPr.remove(style)
 etree.SubElement(tblPr, qn("a:tableStyleId")).text = SANS_STYLE_NI_GRILLE


def _bordures_cellule(cell, bottom=None):
 tcPr = cell._tc.get_or_add_tcPr()
 for side in ("lnL", "lnR", "lnT", "lnB"):
  for old in tcPr.findall(qn(f"a:{side}")):
   tcPr.remove(old)
 for rang, side in enumerate(("lnL", "lnR", "lnT", "lnB")):
  if side == "lnB" and bottom is not None:
   col_hex, w_pt = bottom
   xml = (f'<a:lnB {NS_A} w="{int(w_pt * 12700)}" cap="flat" cmpd="sng" algn="ctr">'
    f'<a:solidFill><a:srgbClr val="{col_hex}"/></a:solidFill><a:prstDash val="solid"/></a:lnB>')
  else:
   xml = f'<a:{side} {NS_A} w="12700" cap="flat" cmpd="sng" algn="ctr"><a:noFill/></a:{side}>'
  tcPr.insert(rang, etree.fromstring(xml))


def _chemin_logo(ctx, slug):
 if not slug:
  return None
 if os.path.isfile(str(slug)):
  return os.path.abspath(str(slug))
 entree = ctx.manifeste.get(str(slug).lower()) if getattr(ctx, "manifeste", None) else None
 if not entree:
  if hasattr(ctx, "avis"):
   ctx.avis.append(f"logo `{slug}` absent de la banque : la slide garde le nom en texte")
  return None
 if entree.get("diffusion") != "client" and hasattr(ctx, "avis"):
  ctx.avis.append(f"logo `{slug}` : diffusion « {entree.get('diffusion')} » dans la banque, à vérifier avant un envoi en clientèle")
 chemin = os.path.join(ctx.banque, "logos", entree["fichier"])
 return chemin if os.path.isfile(chemin) else None


def capacite_matrice_statuts(c):
 cols, lignes = c["colonnes"], c["lignes"]
 h_tot = 4.38 if c.get("a_retenir") else 4.92
 h_ligne = (h_tot - 0.62) / len(lignes)
 petit = len(lignes) > 5
 corps, gras = (10, 10.5) if petit else (11, 11.5)
 w_opt = (12.40 - 2.48) / len(cols)

 def lignes_de(texte, largeur_po, corps_pt, chasse):
  par_ligne = max(8, int(largeur_po * 72 / (corps_pt * chasse)))
  return -(-len(texte) // par_ligne), par_ligne

 def possibles(corps_pt):
  return max(1, int((h_ligne - 0.10) * 72 / (corps_pt * 1.2)))
 problemes = []
 for i, lig in enumerate(lignes):
  n, par = lignes_de(str(lig.get("libelle") or ""), 2.48 - 0.22, gras, 0.56)
  if n > possibles(gras):
   problemes.append(f"matrice-statuts.lignes[{i}].libelle : environ {n} lignes pour {possibles(gras)} possibles ; "
       f"le ramener à {par * possibles(gras)} caractères, ou retirer une ligne du tableau")
  for j, cel in enumerate(lig.get("cellules") or []):
   cel = cel if isinstance(cel, dict) else {"texte": cel}
   texte = str(cel.get("texte") or "")
   n, par = lignes_de(texte + ("xxx" if cel.get("statut") else ""), w_opt - 0.22, corps, 0.52)
   if n > possibles(corps):
    problemes.append(f"matrice-statuts.lignes[{i}].cellules[{j}].texte : {len(texte)} caractères, environ {n} lignes pour "
        f"{possibles(corps)} possibles ; le ramener à {par * possibles(corps) - 3} caractères, ou retirer une ligne du tableau")
 return problemes


def deposer_matrice_statuts(slide, c, ctx):
 cols = [x if isinstance(x, dict) else {"nom": x} for x in c["colonnes"]]
 lignes = c["lignes"]
 nb_cols = 1 + len(cols)
 nb_rows = 1 + len(lignes)

 a_retenir = c.get("a_retenir")
 h_tot = 4.38 if a_retenir else 4.92
 x0, y0, w_tot = 0.46, 1.54, 12.40

 tbl_sh = slide.shapes.add_table(nb_rows, nb_cols, Inches(x0), Inches(y0), Inches(w_tot), Inches(h_tot))
 tbl = tbl_sh.table
 _sans_style(tbl)

 w_crit = 2.48
 w_opt = (w_tot - w_crit) / len(cols)
 widths = [w_crit] + [w_opt] * len(cols)
 for idx, w in enumerate(widths):
  tbl.columns[idx].width = Inches(w)

 h_hdr = 0.62
 h_row = (h_tot - h_hdr) / len(lignes)
 tbl.rows[0].height = Inches(h_hdr)

 c_crit = tbl.cell(0, 0)
 c_crit.vertical_anchor = MSO_ANCHOR.MIDDLE
 c_crit.margin_left = Inches(0.14)
 c_crit.fill.solid()
 c_crit.fill.fore_color.rgb = BLANC
 _bordures_cellule(c_crit, bottom=(teintes.teinte("marque", False), 2.25))
 rc = c_crit.text_frame.paragraphs[0].add_run()
 rc.text = G.typo(c.get("critere") or "Critère")
 rc.font.bold = True
 rc.font.size = Pt(11)
 rc.font.color.rgb = MARQUE

 col_x = x0 + w_crit
 for j, col in enumerate(cols, start=1):
  cell = tbl.cell(0, j)
  cell.vertical_anchor = MSO_ANCHOR.MIDDLE
  logo_path = _chemin_logo(ctx, col.get("logo"))
  cell.margin_left = Inches(0.64 if logo_path else 0.14)
  cell.margin_right = Inches(0.08)
  cell.fill.solid()
  cell.fill.fore_color.rgb = teintes.rvb("marque+91") if col.get("recommande") else BLANC
  _bordures_cellule(cell, bottom=(teintes.teinte("marque", False), 2.25))
  r = cell.text_frame.paragraphs[0].add_run()
  r.text = G.typo(col["nom"])
  r.font.bold = True
  r.font.size = Pt(12)
  r.font.color.rgb = MARQUE if col.get("recommande") else NUIT
  if logo_path:
   with PILImage.open(logo_path) as im:
    iw, ih = im.size
   max_h, max_w = 0.30, 0.42
   ratio = min(max_h / ih, max_w / iw)
   w_in, h_in = iw * ratio, ih * ratio
   lx = col_x + 0.14 + (max_w - w_in) / 2
   ly = y0 + (h_hdr - h_in) / 2
   pic = slide.shapes.add_picture(logo_path, Inches(lx), Inches(ly), Inches(w_in), Inches(h_in))
   _decrire(pic, col["nom"])
  col_x += w_opt

 vus = []
 for i, lig in enumerate(lignes, start=1):
  tbl.rows[i].height = Inches(h_row)
  hl = bool(lig.get("accent"))
  bg_row = teintes.rvb("oppose+92") if hl else BLANC
  b_hex = teintes.teinte("oppose+70", False) if hl else teintes.teinte("filet", False)

  c0 = tbl.cell(i, 0)
  c0.vertical_anchor = MSO_ANCHOR.MIDDLE
  c0.margin_left = Inches(0.14)
  c0.fill.solid()
  c0.fill.fore_color.rgb = bg_row
  _bordures_cellule(c0, bottom=(b_hex, 0.75))
  r0 = c0.text_frame.paragraphs[0].add_run()
  r0.text = G.typo(lig["libelle"])
  r0.font.bold = True
  r0.font.size = Pt(11.5 if len(lignes) <= 5 else 10.5)
  r0.font.color.rgb = NUIT

  for j, cel in enumerate(lig["cellules"], start=1):
   cel = cel if isinstance(cel, dict) else {"texte": cel}
   st = cel.get("statut")
   if st and st not in vus:
    vus.append(st)
   cell = tbl.cell(i, j)
   cell.vertical_anchor = MSO_ANCHOR.MIDDLE
   cell.margin_left = Inches(0.14)
   cell.margin_right = Inches(0.08)
   cell.fill.solid()
   if hl:
    cell.fill.fore_color.rgb = bg_row
   elif cols[j - 1].get("recommande"):
    cell.fill.fore_color.rgb = teintes.rvb("marque+96")
   else:
    cell.fill.fore_color.rgb = BLANC
   _bordures_cellule(cell, bottom=(b_hex, 0.75))
   p = cell.text_frame.paragraphs[0]
   if st in STATUTS_NATIFS:
    _statut(p, st, 14.5 if len(lignes) <= 5 else 13)
   txt_cel = G.typo(cel.get("texte") or "")
   for part in re.split(r"(\*\*.*?\*\*)", txt_cel):
    if not part:
     continue
    rt = p.add_run()
    if part.startswith("**") and part.endswith("**"):
     rt.text = part[2:-2]
     rt.font.bold = True
    else:
     rt.text = part
    rt.font.size = Pt(11 if len(lignes) <= 5 else 10)
    rt.font.color.rgb = NUIT if cols[j - 1].get("recommande") else TEXTE

 if vus:
  libelles = {k: v[2] for k, v in STATUTS_NATIFS.items()}
  libelles.update(c.get("legende") or {})
  leg = slide.shapes.add_textbox(Inches(x0), Inches(y0 + h_tot + 0.10), Inches(7.5), Inches(0.32))
  leg.text_frame.word_wrap = True
  leg.text_frame.auto_size = MSO_AUTO_SIZE.NONE
  leg.text_frame.margin_left = Inches(0.14)
  leg.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
  lp = leg.text_frame.paragraphs[0]
  lp.alignment = PP_ALIGN.LEFT
  for st in STATUTS_NATIFS:
   if st not in vus:
    continue
   _statut(lp, st, 12)
   r2 = lp.add_run()
   r2.text = G.typo(libelles[st]) + "    "
   r2.font.size = Pt(9.5)
   r2.font.color.rgb = TEXTE

 if a_retenir:
  _bandeau_retenir(slide, a_retenir, x_in=x0, y_in=6.42, w_in=w_tot)


def _geometrie_tableau(c):
 colonnes, lignes = c["colonnes"], c["lignes"]
 largeur = 8.50 if c.get("constat") else 12.40
 hauteur = 4.92 - (0.56 if c.get("a_retenir") else 0) - (0.34 if c.get("legende_accent") or c.get("source") else 0)
 poids = [float(col.get("largeur", 1)) if isinstance(col, dict) else 1.0 for col in colonnes]
 if all(p == 1.0 for p in poids):
  poids[0] = 1.6
 largeurs = [largeur * p / sum(poids) for p in poids]
 return 0.46, 1.54, largeur, hauteur, largeurs, (10 if len(lignes) > 6 else 11)


CORPS_TABLEAU = (14, 13, 12, 11, 10)


def _entete_tableau(corps):
 return 0.50 + (corps - 11) * 0.03


def _ligne_max_tableau(corps):
 return 0.86 + (corps - 11) * 0.09


def _corps_tableau(c):
 _, _, _, hauteur, _, plancher = _geometrie_tableau(c)
 for corps in CORPS_TABLEAU:
  if corps < plancher:
   break
  if _entete_tableau(corps) + sum(_hauteurs_tableau(c, corps)[0]) <= hauteur:
   return corps
 return plancher


def _hauteurs_tableau(c, corps=None):
 _, _, _, _, largeurs, plancher = _geometrie_tableau(c)
 corps = corps or plancher
 besoins, pires = [], []
 for lig in c["lignes"]:
  cellules = lig.get("cellules") if isinstance(lig, dict) else lig
  nb, pire = 1, 0
  for j, cel in enumerate(cellules):
   chasse = 0.56 if j == 0 else 0.52
   par_ligne = max(6, int((largeurs[j] - 0.24) * 72 / (corps * chasse)))
   n = -(-len(str(cel)) // par_ligne)
   if n > nb:
    nb, pire = n, j
  besoins.append(nb * corps * 1.22 / 72 + 0.20 + (corps - 11) * 0.02)
  pires.append(pire)
 return besoins, pires


def capacite_tableau_donnees(c):
 _, _, _, hauteur, _, _ = _geometrie_tableau(c)
 besoins, pires = _hauteurs_tableau(c)
 total = _entete_tableau(_geometrie_tableau(c)[5]) + sum(besoins)
 if total <= hauteur:
  return []
 i = max(range(len(besoins)), key=lambda k: besoins[k])
 cellules = c["lignes"][i].get("cellules") if isinstance(c["lignes"][i], dict) else c["lignes"][i]
 return [f"tableau-donnees : le tableau demande environ {total:.1f} po de haut pour {hauteur:.1f} disponibles. Raccourcir d'abord "
   f"lignes[{i}], colonne {pires[i] + 1} ({len(str(cellules[pires[i]]))} caractères), élargir cette colonne avec `largeur`, "
   "ou retirer une ligne"]


def deposer_tableau_donnees(slide, c, ctx):
 colonnes = [x if isinstance(x, dict) else {"nom": x} for x in c["colonnes"]]
 lignes = [x if isinstance(x, dict) else {"cellules": x} for x in c["lignes"]]
 x0, y0, largeur, hauteur, largeurs, _ = _geometrie_tableau(c)
 corps = _corps_tableau(c)
 entete = _entete_tableau(corps)
 besoins, _ = _hauteurs_tableau(c, corps)
 libre = hauteur - entete - sum(besoins)
 hauteurs = [min(_ligne_max_tableau(corps), b + max(0.0, libre) / len(lignes)) for b in besoins]
 h_tableau = entete + sum(hauteurs)

 forme = slide.shapes.add_table(1 + len(lignes), len(colonnes), Inches(x0), Inches(y0), Inches(largeur), Inches(h_tableau))
 tbl = forme.table
 _sans_style(tbl)
 for j, w in enumerate(largeurs):
  tbl.columns[j].width = Inches(w)
 tbl.rows[0].height = Inches(entete)
 alignements = {"gauche": PP_ALIGN.LEFT, "centre": PP_ALIGN.CENTER, "droite": PP_ALIGN.RIGHT}

 def cellule(i, j, fond, filet):
  cell = tbl.cell(i, j)
  cell.vertical_anchor = MSO_ANCHOR.MIDDLE
  cell.margin_left, cell.margin_right = Inches(0.14), Inches(0.10)
  cell.margin_top = cell.margin_bottom = Inches(0.04)
  cell.fill.solid()
  cell.fill.fore_color.rgb = fond
  _bordures_cellule(cell, bottom=filet)
  p = cell.text_frame.paragraphs[0]
  p.alignment = alignements[colonnes[j].get("alignement", "gauche")]
  return p

 for j, col in enumerate(colonnes):
  r = cellule(0, j, BLANC, (teintes.teinte("marque", False), 2.25)).add_run()
  r.text = G.typo(col["nom"])
  r.font.bold = True
  r.font.size = Pt(max(11, corps))
  r.font.color.rgb = MARQUE
 for i, lig in enumerate(lignes, start=1):
  tbl.rows[i].height = Inches(hauteurs[i - 1])
  accent = bool(lig.get("accent"))
  fond, filet = (teintes.rvb("marque+92"), (teintes.teinte("marque+71", False), 0.75)) if accent else (BLANC, (teintes.teinte("filet", False), 0.75))
  for j, cel in enumerate(lig["cellules"]):
   p = cellule(i, j, fond, filet)
   fort = j == 0 or bool(colonnes[j].get("fort"))
   for part in re.split(r"(\*\*.*?\*\*)", G.typo(cel)):
    if not part:
     continue
    r = p.add_run()
    gras = part.startswith("**") and part.endswith("**")
    r.text = part[2:-2] if gras else part
    r.font.bold = fort or gras
    r.font.size = Pt(corps + (0.5 if j == 0 else 0))
    r.font.color.rgb = MARQUE if colonnes[j].get("fort") else NUIT if (j == 0 or gras) else TEXTE

 y_bas = y0 + h_tableau + 0.10
 if c.get("legende_accent"):
  puce = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x0 + 0.14), Inches(y_bas + 0.08), Inches(0.16), Inches(0.16))
  puce.fill.solid()
  puce.fill.fore_color.rgb = teintes.rvb("marque+92")
  puce.line.color.rgb = teintes.rvb("marque+71")
  puce.line.width = Pt(0.75)
  puce.shadow.inherit = False
  leg = slide.shapes.add_textbox(Inches(x0 + 0.38), Inches(y_bas), Inches(5.6), Inches(0.32))
  leg.text_frame.word_wrap = True
  leg.text_frame.auto_size = MSO_AUTO_SIZE.NONE
  leg.text_frame.margin_left = leg.text_frame.margin_top = leg.text_frame.margin_bottom = 0
  leg.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
  r = leg.text_frame.paragraphs[0].add_run()
  r.text = G.typo(c["legende_accent"])
  r.font.size = Pt(10 if corps >= 12 else 9.5)
  r.font.color.rgb = TEXTE
 if c.get("source"):
  decale = 6.2 if c.get("legende_accent") else 0.14
  _source(slide, c["source"], x_in=x0 + decale, y_in=y_bas + 0.07, w_in=largeur - decale)
 if c.get("a_retenir"):
  _bandeau_retenir(slide, c["a_retenir"], x_in=x0, y_in=6.42, w_in=largeur)
 constat = c.get("constat")
 if constat:
  _panneau_violet(slide, 9.22, 1.52, 3.62, 5.25, constat.get("etiquette") or "Le constat",
      constat["valeur"], constat["legende"], constat.get("texte"))


NATIFS = {
 "tableau-donnees": deposer_tableau_donnees,
 "barres-annotees": deposer_barres_annotees,
 "barres-classees": deposer_barres_classees,
 "radar": deposer_radar,
 "matrice-statuts": deposer_matrice_statuts,
}
PAR_DEFAUT = ("barres-classees", "radar", "matrice-statuts", "tableau-donnees")
SEULEMENT_NATIF = ("radar", "tableau-donnees")
ANNOTATION_NATIVE_MAX = 90


def demande(slide):
 nom, voulu = slide.get("gabarit"), slide.get("natif")
 if voulu is not None and not isinstance(voulu, bool):
  return False, "`natif` vaut true ou false"
 if nom not in NATIFS:
  return False, (f"`natif` n'existe pas pour `{nom}` : seuls {', '.join('`' + n + '`' for n in NATIFS)} ont un rendu natif"
     if voulu else None)
 if voulu is False and nom in SEULEMENT_NATIF:
  return False, f"`{nom}` n'existe qu'en graphique natif : retirer `\"natif\": false`"
 if slide.get("bandeau"):
  if voulu or nom in SEULEMENT_NATIF:
   return False, f"`bandeau` n'est pas compatible avec le rendu natif de `{nom}` : retirer l'un des deux"
  return False, None
 return (voulu if voulu is not None else nom in PAR_DEFAUT), None


ZONE_REFERENCE = {"x": 0.46, "y": 1.49, "largeur": 12.41, "hauteur": 5.39}


def recaler(formes, zone):
 from pptx.util import Emu
 r = ZONE_REFERENCE
 sx, sy = zone["largeur"] / r["largeur"], zone["hauteur"] / r["hauteur"]
 emu = lambda pouces: int(round(pouces * 914400))
 for f in formes:
  if f.left is None or f.top is None:
   continue
  x, y, w, h = (v / 914400 for v in (f.left, f.top, f.width, f.height))
  est_image = f.shape_type is not None and "PICTURE" in str(f.shape_type)
  if est_image:
   k = min(sx, sy)
   cx, cy = zone["x"] + (x + w / 2 - r["x"]) * sx, zone["y"] + (y + h / 2 - r["y"]) * sy
   f.left, f.top, f.width, f.height = emu(cx - w * k / 2), emu(cy - h * k / 2), emu(w * k), emu(h * k)
   continue
  f.left, f.top = emu(zone["x"] + (x - r["x"]) * sx), emu(zone["y"] + (y - r["y"]) * sy)
  if getattr(f, "has_table", False) and f.has_table:
   for colonne in f.table.columns:
    colonne.width = Emu(int(colonne.width * sx))
   for ligne in f.table.rows:
    ligne.height = Emu(int(ligne.height * sy))
   f.width, f.height = sum(c.width for c in f.table.columns), sum(l.height for l in f.table.rows)
  else:
   f.width, f.height = emu(w * sx), emu(h * sy)
