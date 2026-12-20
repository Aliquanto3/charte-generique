#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import asyncio
import glob
import io
import os
import pathlib
import re
import urllib.parse
import urllib.request

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

import teintes

PX = 9525
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'

OMBRE = (f'<a:outerShdw {NS} blurRad="101600" dist="31750" dir="5400000" algn="ctr" rotWithShape="0">'
  '<a:srgbClr val="' + teintes.teinte("profond", False) + '"><a:alpha val="12000"/></a:srgbClr></a:outerShdw>')

EXTRACTION = r"""
(sel) => {
  const racine = document.querySelector(sel); if (!racine) return [];
  const cadre = racine.closest('.slide').getBoundingClientRect();
  const out = []; const R = r => ({x: r.left - cadre.left, y: r.top - cadre.top, w: r.width, h: r.height});
  const visible = c => c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent';
  const enLigne = e => getComputedStyle(e).display === 'inline' && !['IMG', 'svg'].includes(e.tagName);
  const blancs = t => t.replace(/[ \t\r\n]+/g, ' ');
  const style = (e, cs) => ({px: parseFloat(cs.fontSize), gras: parseInt(cs.fontWeight) >= 600, couleur: cs.color,
                             italique: cs.fontStyle === 'italic', souligne: cs.textDecorationLine.includes('underline'), esp: parseFloat(cs.letterSpacing) || 0});
  const calage = (e, sens) => { const p = getComputedStyle(e.parentElement); return ['flex', 'grid'].includes(p.display) && p.alignItems === sens; };
  const centre = e => calage(e, 'center');
  function runs(e) { const rs = [];
    e.childNodes.forEach(n => { if (n.nodeType === 3) { const t = blancs(n.textContent); if (t.trim() || rs.length) rs.push({t, ...style(e, getComputedStyle(e))}); }
      else if (n.nodeType === 1 && n.tagName === 'BR') { rs.push({t: '\n', ...style(e, getComputedStyle(e))}); }
      else if (n.nodeType === 1 && enLigne(n)) { const sous = runs(n); if (sous.length && parseFloat(getComputedStyle(n).marginRight) > 0) sous[sous.length - 1].t += '  '; sous.forEach(r => rs.push(r)); } });
    if (rs.length) { rs[0].t = rs[0].t.replace(/^ +/, ''); rs[rs.length - 1].t = rs[rs.length - 1].t.replace(/ +$/, ''); }
    return rs.filter(r => r.t); }
  function poly(cs, r) { const m = /polygon\((.*)\)/.exec(cs.clipPath); if (!m) return null;
    return m[1].split(',').map(pt => { const [a, b] = pt.trim().match(/calc\([^)]*\)|\S+/g);
      const ev = (v, d) => { let total = 0, signe = 1;
        (v.replace(/calc\(|\)/g, ' ').match(/[+-](?=\s)|-?[\d.]+(?:%|px)?/g) || []).forEach(t => {
          if (t === '+') signe = 1; else if (t === '-') signe = -1;
          else { const n = parseFloat(t); total += signe * (t.endsWith('%') ? n * d / 100 : n); signe = 1; } });
        return total; };
      return [ev(a, r.w), ev(b, r.h)]; }); }
  let numero = 0;
  function parcourir(e, grp) {
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = R(e.getBoundingClientRect()); if (r.w < 0.5 || r.h < 0.5) return;
    const g = e.getAttribute('data-groupe') || grp || null;
    const rogne = () => { for (let a = e.parentElement; a && a !== racine.parentElement; a = a.parentElement) if (getComputedStyle(a).overflow === 'hidden') return R(a.getBoundingClientRect()); return null; };
    const alt = e.getAttribute('alt') || e.getAttribute('aria-label') || '';
    if (e.tagName === 'IMG') { out.push({k: 'image', g, ...r, src: e.src, alt}); return; }
    if (e.tagName.toLowerCase() === 'svg' && e.hasAttribute('data-natif')) { out.push({k: 'natif', g, ...r, svg: e.outerHTML}); return; }
    if (e.tagName.toLowerCase() === 'svg') { const id = sel + '/' + (numero++); e.setAttribute('data-capture', id);
      out.push({k: 'svg', g, ...r, id, cle: e.innerHTML + '|' + Math.round(r.w * 4) + 'x' + Math.round(r.h * 4) + '|' + cs.opacity, alt, rogne: rogne()}); return; }
    const grad = cs.backgroundImage.startsWith('linear-gradient') ? cs.backgroundImage : null;
    const cotes = ['Top', 'Right', 'Bottom', 'Left'].map(c => ({ep: cs['border' + c + 'Style'] === 'none' ? 0 : parseFloat(cs['border' + c + 'Width']), couleur: cs['border' + c + 'Color']}));
    const contour = cotes.every(c => c.ep > 0 && c.ep === cotes[0].ep && c.couleur === cotes[0].couleur && visible(c.couleur)) ? cotes[0] : null;
    let rayon = cs.borderTopLeftRadius.endsWith('%') ? parseFloat(cs.borderTopLeftRadius) * Math.min(r.w, r.h) / 100 : parseFloat(cs.borderTopLeftRadius) || 0;
    const noeuds = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    const enfants = [...e.children];
    const hasShape = Boolean(grad || visible(cs.backgroundColor) || contour);
    const isLeafText = noeuds.length > 0 && enfants.every(enLigne);
    if (hasShape && isLeafText && !poly(cs, r)) {
      const pl = parseFloat(cs.paddingLeft), pt = parseFloat(cs.paddingTop), pr = parseFloat(cs.paddingRight), pb = parseFloat(cs.paddingBottom);
      out.push({k: 'forme_texte', g, ...r, fond: visible(cs.backgroundColor) ? cs.backgroundColor : null, degrade: grad,
                rayon, rayonBas: parseFloat(cs.borderBottomLeftRadius) || 0, contour, ombre: cs.boxShadow !== 'none',
                pad: [pl, pt, pr, pb], runs: runs(e), interligne: parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2, align: cs.textAlign,
                centreV: (cs.display === 'flex' && cs.alignItems === 'center') || centre(e) || e.hasAttribute('data-centrev'),
                nowrap: cs.whiteSpace === 'nowrap' || e.hasAttribute('data-nowrap')});
      if (!contour) for (const [cote, x1, y1, x2, y2] of [['Top', 0, 0, 1, 0], ['Bottom', 0, 1, 1, 1], ['Left', 0, 0, 0, 1], ['Right', 1, 0, 1, 1]]) {
        const w = parseFloat(cs['border' + cote + 'Width']); if (w > 0 && cs['border' + cote + 'Style'] !== 'none' && visible(cs['border' + cote + 'Color'])) {
          const dy = cote === 'Bottom' ? -w / 2 : cote === 'Top' ? w / 2 : 0, dx = cote === 'Right' ? -w / 2 : cote === 'Left' ? w / 2 : 0;
          out.push({k: 'trait', g, x1: r.x + x1 * r.w + dx, y1: r.y + y1 * r.h + dy, x2: r.x + x2 * r.w + dx, y2: r.y + y2 * r.h + dy, ep: w, couleur: cs['border' + cote + 'Color']}); } }
      return;
    }
    if (hasShape) out.push({k: 'forme', g, ...r, fond: visible(cs.backgroundColor) ? cs.backgroundColor : null, degrade: grad, rayon, rayonBas: parseFloat(cs.borderBottomLeftRadius) || 0, poly: poly(cs, r), contour, ombre: cs.boxShadow !== 'none'});
    if (!contour) for (const [cote, x1, y1, x2, y2] of [['Top', 0, 0, 1, 0], ['Bottom', 0, 1, 1, 1], ['Left', 0, 0, 0, 1], ['Right', 1, 0, 1, 1]]) {
      const w = parseFloat(cs['border' + cote + 'Width']); if (w > 0 && cs['border' + cote + 'Style'] !== 'none' && visible(cs['border' + cote + 'Color'])) {
        const dy = cote === 'Bottom' ? -w / 2 : cote === 'Top' ? w / 2 : 0, dx = cote === 'Right' ? -w / 2 : cote === 'Left' ? w / 2 : 0;
        out.push({k: 'trait', g, x1: r.x + x1 * r.w + dx, y1: r.y + y1 * r.h + dy, x2: r.x + x2 * r.w + dx, y2: r.y + y2 * r.h + dy, ep: w, couleur: cs['border' + cote + 'Color']}); } }
    if (e.tagName === 'UL' && e.children.length && [...e.children].every(li => getComputedStyle(li, '::before').content !== 'none' && [...li.childNodes].every(n => n.nodeType === 3 || enLigne(n)))) {
      const li0 = getComputedStyle(e.children[0]);
      out.push({k: 'puces', g, ...r, items: [...e.children].map(li => runs(li)), interligne: parseFloat(li0.lineHeight) || parseFloat(li0.fontSize) * 1.2, ecart: parseFloat(cs.rowGap) || 0,
                puce: getComputedStyle(e.children[0], '::before').backgroundColor, retrait: parseFloat(li0.paddingLeft), centreV: cs.alignContent === 'center'}); return; }
    if (isLeafText) {
      const pl = parseFloat(cs.paddingLeft), pt = parseFloat(cs.paddingTop), pr = parseFloat(cs.paddingRight), pb = parseFloat(cs.paddingBottom);
      let larg = r.w - pl - pr; const par = e.parentElement, pcs = getComputedStyle(par);
      if (cs.textAlign !== 'center' && pcs.display === 'flex' && pcs.flexDirection === 'row' && e === par.lastElementChild && !(e.nextSibling && e.nextSibling.textContent.trim())) {
        const pr2 = R(par.getBoundingClientRect()); larg = Math.max(larg, pr2.x + pr2.w - parseFloat(pcs.paddingRight) - (r.x + pl)); }
      out.push({k: 'texte', g, x: r.x + pl, y: r.y + pt, w: larg, h: r.h - pt - pb, runs: runs(e), interligne: parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2, align: cs.textAlign,
                centreV: (cs.display === 'flex' && cs.alignItems === 'center') || centre(e), bas: calage(e, 'end')}); return; }
    noeuds.forEach(n => { const gRng = document.createRange(); gRng.selectNodeContents(n); const rr = R(gRng.getBoundingClientRect());
      let suivant = n.nextElementSibling, droite = r.x + r.w - parseFloat(cs.paddingRight);
      if (suivant) droite = Math.min(droite, R(suivant.getBoundingClientRect()).x);
      rr.w = Math.max(rr.w, droite - rr.x);
      out.push({k: 'texte', g, ...rr, runs: [{t: blancs(n.textContent).trim(), ...style(e, cs)}], interligne: parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2, align: 'left', centreV: true}); });
    enfants.forEach(ch => parcourir(ch, g));
  }
  [...racine.children].forEach(ch => parcourir(ch, null)); return out;
}"""

CONTROLE = r"""
(sel) => {
  const z = document.querySelector(sel), zr = z.getBoundingClientRect(), pb = new Set();
  const deco = [...z.querySelectorAll('[data-deco]')]; deco.forEach(d => d.style.display = 'none');
  const nom = e => { const c = e.closest('[data-champ]'); return c ? '`' + c.dataset.champ + '`' : 'le contenu'; };
  if (z.scrollHeight > z.clientHeight + 1) pb.add(`le contenu dépasse la zone de ${z.scrollHeight - z.clientHeight} px en hauteur : raccourcir les textes ou retirer une ligne`);
  if (z.scrollWidth > z.clientWidth + 1) pb.add(`le contenu dépasse la zone de ${z.scrollWidth - z.clientWidth} px en largeur`);
  z.querySelectorAll('*').forEach(e => { if (e.closest('svg') || !e.clientWidth) return;
    const r = e.getBoundingClientRect(), texte = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (e.closest('[data-champ]') && (r.bottom > zr.bottom + 1 || r.right > zr.right + 1)) pb.add(nom(e) + ' sort de la zone de contenu : raccourcir');
    if (texte && e.scrollWidth > e.clientWidth + 1) pb.add(nom(e) + ' : « ' + e.textContent.trim().slice(0, 40) + ' » est trop long pour sa place (' + (e.scrollWidth - e.clientWidth) + ' px de trop)');
    if (e.dataset.champ && e.scrollHeight > e.clientHeight + 1) pb.add(nom(e) + ' : le texte dépasse son cadre de ' + (e.scrollHeight - e.clientHeight) + ' px en hauteur : raccourcir'); });
  deco.forEach(d => d.style.display = '');
  return [...pb];
}
"""

CAPTURE_CSS = ("html,body,.slide{background:transparent!important}.slide *{visibility:hidden!important}"
   "[data-capture-on],[data-capture-on] *{visibility:visible!important}")


def rgb(c):
 m = re.findall(r"[\d.]+", c)
 return RGBColor(int(float(m[0])), int(float(m[1])), int(float(m[2])))


def hexa(c):
 return "%02X%02X%02X" % tuple(rgb(c))


def alpha(c):
 m = re.findall(r"[\d.]+", c)
 return float(m[3]) if len(m) > 3 else 1.0


def remplir(forme, p):
 spPr = forme._element.spPr
 for tag in ("a:solidFill", "a:gradFill", "a:noFill"):
  for n in spPr.findall(qn(tag)):
   spPr.remove(n)
 if p.get("degrade"):
  m = re.match(r"linear-gradient\(([\d.]+)deg,\s*(.*)\)$", p["degrade"])
  angle = (float(m.group(1)) - 90) % 360 if m else 90
  arrets = re.findall(r"(rgba?\([^)]*\))\s*([\d.]+%)?", m.group(2) if m else p["degrade"])
  xml = f'<a:gradFill {NS} rotWithShape="1"><a:gsLst>'
  for i, (coul, pos) in enumerate(arrets):
   pc = float(pos[:-1]) if pos else 100 * i / max(len(arrets) - 1, 1)
   xml += f'<a:gs pos="{int(pc * 1000)}"><a:srgbClr val="{hexa(coul)}"/></a:gs>'
  xml += f'</a:gsLst><a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>'
 elif p.get("fond"):
  xml = f'<a:solidFill {NS}><a:srgbClr val="{hexa(p["fond"])}"/></a:solidFill>'
 else:
  xml = f'<a:noFill {NS}/>'
 geo = spPr.find(qn("a:prstGeom"))
 if geo is None:
  geo = spPr.find(qn("a:custGeom"))
 geo.addnext(etree.fromstring(xml))
 if p.get("contour"):
  forme.line.color.rgb = rgb(p["contour"]["couleur"])
  forme.line.width = Pt(max(0.5, p["contour"]["ep"] * 0.75))
 else:
  forme.line.fill.background()
 forme.shadow.inherit = False
 if p.get("ombre"):
  effets = spPr.find(qn("a:effectLst"))
  effets.append(etree.fromstring(OMBRE))


def ecrire(tf, paragraphes, interligne, align="left", puce=None, retrait=0, ecart=0):
 tf.word_wrap = True
 tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
 for i, rs in enumerate(paragraphes):
  par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
  par.alignment = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}.get(align, PP_ALIGN.LEFT)
  par.line_spacing = Pt(round(interligne * 0.75, 1))
  if i and ecart:
   par.space_before = Pt(round(ecart * 0.75, 1))
  for r in rs:
   run = par.add_run()
   run.text = r["t"]
   run.font.size = Pt(round(r["px"] * 0.75, 1))
   run.font.bold = r["gras"]
   run.font.color.rgb = rgb(r["couleur"])
   run.font.italic = r.get("italique") or None
   run.font.underline = r.get("souligne") or None
   if r.get("esp"):
    run.font._element.set("spc", str(int(round(r["esp"] * 75))))
  if puce:
   pPr = par._p.get_or_add_pPr()
   pPr.set("marL", str(int(retrait * PX)))
   pPr.set("indent", str(-int(retrait * PX)))
   for xml in (f'<a:buClr {NS}><a:srgbClr val="{hexa(puce)}"/></a:buClr>', f'<a:buSzPct {NS} val="120000"/>',
      f'<a:buFont {NS} typeface="Arial"/>', f'<a:buChar {NS} char="&#8226;"/>'):
    pPr.append(etree.fromstring(xml))


def decrire(pic, alt):
 pic._element.nvPicPr.cNvPr.set("descr", alt or "Élément décoratif")


NATIF = None


def deposer_natif(slide, p):
 import tempfile
 if NATIF is None:
  raise RuntimeError("convertisseur de schémas du skill de supports non branché")
 svg = p["svg"] if "xmlns=" in p["svg"].split(">", 1)[0] else p["svg"].replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
 with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as flux:
  flux.write(svg)
 try:
  _, ecartes = NATIF(slide, flux.name, zone_in=(p["x"] / 96, p["y"] / 96, p["w"] / 96, p["h"] / 96), fond_perdu=True)
 finally:
  os.unlink(flux.name)
 return [m for m in ecartes or [] if "ignore" in m]


def _split_runs(runs_list):
 paras, cur = [], []
 for r in runs_list:
  if r["t"] == "\n":
   paras.append(cur)
   cur = []
  else:
   cur.append(r)
 if cur or not paras:
  paras.append(cur)
 return [p for p in paras if p] or [[]]


def _bbox(p):
 if p["k"] == "trait":
  x0, y0 = min(p["x1"], p["x2"]), min(p["y1"], p["y2"])
  x1, y1 = max(p["x1"], p["x2"]), max(p["y1"], p["y2"])
  return x0, y0, max(x1, x0 + 1), max(y1, y0 + 1)
 return p["x"], p["y"], p["x"] + p["w"], p["y"] + p["h"]


def _poser_une(S, slide, p):
 k = p["k"]
 if k == "natif":
  return deposer_natif(slide, p)
 if k in ("forme", "forme_texte"):
  x, y, w, h = (int(p[c] * PX) for c in "xywh")
  if p.get("poly"):
   pts = [(int((p["x"] + a) * PX), int((p["y"] + b) * PX)) for a, b in p["poly"]]
   fb = S.build_freeform(pts[0][0], pts[0][1], scale=1.0)
   fb.add_line_segments(pts[1:], close=True)
   f = fb.convert_to_shape()
  elif p["rayon"] >= min(p["w"], p["h"]) / 2 - 0.5 and abs(p["w"] - p["h"]) < 1:
   f = S.add_shape(MSO_SHAPE.OVAL, x, y, w, h)
  elif p["rayon"] > 0.5 and p.get("rayonBas", p["rayon"]) < 0.5:
   f = S.add_shape(MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x, y, w, h)
   f.adjustments[0] = min(0.5, p["rayon"] / min(p["w"], p["h"]))
   f.adjustments[1] = 0
  elif p["rayon"] > 0.5:
   f = S.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
   f.adjustments[0] = min(0.5, p["rayon"] / min(p["w"], p["h"]))
  else:
   f = S.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
  remplir(f, p)
  if k == "forme_texte":
   tf = f.text_frame
   ecrire(tf, _split_runs(p["runs"]), p["interligne"], p["align"])
   pl, pt, pr, pb = p["pad"]
   if p.get("nowrap"):
    tf.word_wrap = False
    tf.margin_left = Emu(int(min(pl, 4) * PX))
    tf.margin_right = Emu(int(min(pr, 4) * PX))
   else:
    tf.margin_left = Emu(int(max(0, pl - 2) * PX))
    tf.margin_right = Emu(int(max(0, pr - 2) * PX))
   tf.margin_top = Emu(int(pt * PX))
   tf.margin_bottom = Emu(int(pb * PX))
   tf.vertical_anchor = MSO_ANCHOR.MIDDLE if p.get("centreV") else MSO_ANCHOR.TOP
 elif k == "trait":
  c = S.add_connector(MSO_CONNECTOR.STRAIGHT, int(p["x1"] * PX), int(p["y1"] * PX), int(p["x2"] * PX), int(p["y2"] * PX))
  c.line.color.rgb = rgb(p["couleur"])
  c.line.width = Pt(max(0.5, p["ep"] * 0.75))
  if alpha(p["couleur"]) < 1:
   clr = c.line._ln.find(qn("a:solidFill")).find(qn("a:srgbClr"))
   clr.append(etree.fromstring(f'<a:alpha {NS} val="{int(alpha(p["couleur"]) * 100000)}"/>'))
 elif k in ("image", "svg"):
  if k == "image":
   source = urllib.request.url2pathname(urllib.parse.urlparse(p["src"]).path)
   if os.name == "nt" and source.startswith("/") and len(source) > 2 and source[2] == ":":
    source = source[1:]
  else:
   if not p.get("png"):
    return []
   source = io.BytesIO(p["png"])
  pic = S.add_picture(source, int(p["x"] * PX), int(p["y"] * PX), int(p["w"] * PX), int(p["h"] * PX))
  decrire(pic, p.get("alt"))
 elif k in ("texte", "puces"):
  marge = 6
  gauche = p["x"] - (marge / 2 if p.get("align") == "center" else marge if p.get("align") == "right" else 0)
  tb = S.add_textbox(int(gauche * PX), int(p["y"] * PX), int((p["w"] + marge) * PX), int(p["h"] * PX))
  if k == "puces":
   ecrire(tb.text_frame, p["items"], p["interligne"], puce=p["puce"], retrait=p["retrait"], ecart=p["ecart"])
  else:
   ecrire(tb.text_frame, _split_runs(p["runs"]), p["interligne"], p["align"])
  tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE if p.get("centreV") else MSO_ANCHOR.BOTTOM if p.get("bas") else MSO_ANCHOR.TOP
 return []


def _finaliser_groupe(grp, b):
 x0, y0, x1, y1 = b
 ox, oy = int(x0 * PX), int(y0 * PX)
 ex, ey = max(1, int((x1 - x0) * PX)), max(1, int((y1 - y0) * PX))
 xfrm = grp._element.grpSpPr.xfrm
 xfrm.off.x, xfrm.off.y = ox, oy
 xfrm.ext.cx, xfrm.ext.cy = ex, ey
 xfrm.chOff.x, xfrm.chOff.y = ox, oy
 xfrm.chExt.cx, xfrm.chExt.cy = ex, ey


def deposer(slide, primitives):
 ecartes = []
 i, n = 0, len(primitives)
 while i < n:
  g = primitives[i].get("g")
  if not g or primitives[i]["k"] == "natif":
   ecartes += _poser_une(slide.shapes, slide, primitives[i])
   i += 1
   continue
  j = i
  while j < n and primitives[j].get("g") == g and primitives[j]["k"] != "natif":
   j += 1
  chunk = primitives[i:j]
  if len(chunk) == 1:
   ecartes += _poser_une(slide.shapes, slide, chunk[0])
  else:
   grp = slide.shapes.add_group_shape()
   xs0, ys0, xs1, ys1 = [], [], [], []
   for p in chunk:
    ecartes += _poser_une(grp.shapes, slide, p)
    bx0, by0, bx1, by1 = _bbox(p)
    xs0.append(bx0); ys0.append(by0); xs1.append(bx1); ys1.append(by1)
   _finaliser_groupe(grp, (min(xs0), min(ys0), max(xs1), max(ys1)))
  i = j
 return ecartes

def _chromium():
 for motif in ("/opt/pw-browsers/chromium-*/chrome-linux*/chrome", os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome"),
    "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"):
  trouves = sorted(glob.glob(motif))
  if trouves:
   return trouves[-1]
 return None


async def _extraire(html, ids, apercus):
 from playwright.async_api import async_playwright
 async with async_playwright() as pw:
  nav = None
  # Navigateur déjà installé seulement : Chromium de Playwright, puis Edge ou Chrome du poste. Jamais de téléchargement.
  for options in ({}, {"channel": "msedge"}, {"channel": "chrome"}):
   try:
    nav = await pw.chromium.launch(**options)
    break
   except Exception as err:
    erreur = err
  if nav is None:
   chemin = _chromium()
   if not chemin:
    raise erreur
   nav = await pw.chromium.launch(executable_path=chemin)
  page = await nav.new_page(viewport={"width": 1280, "height": 760}, device_scale_factor=2)
  await page.goto(pathlib.Path(html).resolve().as_uri())
  await page.evaluate("() => document.fonts.ready")
  await page.wait_for_timeout(200)
  if not await page.evaluate("() => document.fonts.check('700 16px AptosMesure') && document.fonts.check('16px AptosMesure')"):
   raise RuntimeError("police de mesure non chargée : la mise en page serait calculée avec de mauvaises largeurs")
  problemes = {i: await page.evaluate(CONTROLE, f"#{i} .zone") for i in ids}
  primitives = {i: await page.evaluate(EXTRACTION, f"#{i} .zone") + await page.evaluate(EXTRACTION, f"#{i} .extra") for i in ids}
  if apercus:
   for i in ids:
    try:
     await page.locator(f"#{i}").screenshot(path=os.path.join(apercus, f"{i}.png"))
    except Exception:
     pass
  if any(problemes.values()):
   await nav.close()
   return primitives, problemes
  await page.add_style_tag(content=CAPTURE_CSS)
  cache = {}
  for i in ids:
   for p in primitives[i]:
    if p["k"] != "svg":
     continue
    c = p.get("rogne")
    if c:
     x0, y0 = max(p["x"], c["x"]), max(p["y"], c["y"])
     x1, y1 = min(p["x"] + p["w"], c["x"] + c["w"]), min(p["y"] + p["h"], c["y"] + c["h"])
     if x1 - x0 < 1 or y1 - y0 < 1:
      continue
     p["x"], p["y"], p["w"], p["h"] = x0, y0, x1 - x0, y1 - y0
    elif p["cle"] in cache:
     p["png"] = cache[p["cle"]]
     continue
    origine = await page.evaluate("""(id) => { document.querySelectorAll('[data-capture-on]').forEach(e => e.removeAttribute('data-capture-on'));
                    const e = document.querySelector(`[data-capture="${id}"]`); e.setAttribute('data-capture-on', '');
                    const r = e.closest('.slide').getBoundingClientRect(); return [r.left + scrollX, r.top + scrollY]; }""", p["id"])
    p["png"] = await page.screenshot(full_page=True, omit_background=True,
            clip={"x": origine[0] + p["x"], "y": origine[1] + p["y"], "width": p["w"], "height": p["h"]})
    if not c:
     cache[p["cle"]] = p["png"]
  await nav.close()
  return primitives, problemes


def extraire(html, ids, apercus=None):
 return asyncio.run(_extraire(os.path.abspath(html), ids, apercus))
