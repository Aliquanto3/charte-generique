import base64
import io, re, xml.etree.ElementTree as ET
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from copy import deepcopy

EMU_IN = 914400
import charte as _ch_pol
POLICE_PPT = _ch_pol.POLICE_CORPS

NOMMEES = {"white": "FFFFFF", "black": "000000", "red": "FF0000", "green": "008000",
  "blue": "0000FF", "gray": "808080", "grey": "808080", "transparent": None}


def _c(v):
 v = (v or "").strip().lower()
 if v in ("", "none", "transparent"):
  return None
 if v in NOMMEES:
  return RGBColor.from_string(NOMMEES[v])
 m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", v)
 if m:
  return RGBColor(*(int(x) for x in m.groups()))
 h = v.lstrip("#")
 if len(h) == 3:
  h = "".join(c * 2 for c in h)
 if not re.fullmatch(r"[0-9a-f]{6}", h):
  raise ValueError(f"couleur SVG non reconnue : {v!r}")
 return RGBColor.from_string(h.upper())

def _f(e, k, d=0.0):
 try: return float(e.get(k, d))
 except (TypeError, ValueError): return d

def _apostrophes(texte):
 return re.sub(r"(?<=\w)'", "\u2019", texte or "")


def _sans_ns(t): return t.split("}")[-1] if isinstance(t, str) else ""

def _fleche(ligne):
 ln = ligne._get_or_add_ln()
 for tag in ("a:tailEnd",):
  for old in ln.findall(qn(tag)): ln.remove(old)
 el = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
 ln.append(el)

def _pointilles(ligne, motif):
 if not motif: return
 from pptx.enum.dml import MSO_LINE
 premier = motif.replace(",", " ").split()[0]
 ligne.dash_style = MSO_LINE.DASH if float(premier) > 4 else MSO_LINE.ROUND_DOT

from .commun import MARGE_HAUTE
from . import commun as _commun

_NOMBRE = r"-?\d*\.?\d+(?:e-?\d+)?"


def _segments(trace):
 jetons = re.findall(r"[MmLlHhVvCcSsQqTtZzAa]|" + _NOMBRE, trace)
 chemins, courant, segs = [], None, []
 x = y = 0.0; depart = (0.0, 0.0); prec_ctrl = None; cmd = None; i = 0

 def nombres(n):
  nonlocal i
  vals = [float(jetons[i + j]) for j in range(n)]; i += n
  return vals

 while i < len(jetons):
  j = jetons[i]
  if re.fullmatch(r"[A-Za-z]", j):
   cmd = j; i += 1
   if cmd in "Zz":
    if courant is not None:
     chemins.append((courant, segs, True)); courant, segs = None, []
     x, y = depart
    continue
  if cmd is None:
   i += 1; continue
  rel = cmd.islower(); c = cmd.upper()
  if c == "M":
   nx, ny = nombres(2)
   if rel: nx += x; ny += y
   if courant is not None: chemins.append((courant, segs, False))
   courant, segs = (nx, ny), []; depart = (nx, ny); x, y = nx, ny; prec_ctrl = None
   cmd = "l" if rel else "L"
  elif c == "L":
   nx, ny = nombres(2)
   if rel: nx += x; ny += y
   segs.append(("L", (nx, ny))); x, y = nx, ny; prec_ctrl = None
  elif c == "H":
   nx, = nombres(1); nx = nx + x if rel else nx
   segs.append(("L", (nx, y))); x = nx; prec_ctrl = None
  elif c == "V":
   ny, = nombres(1); ny = ny + y if rel else ny
   segs.append(("L", (x, ny))); y = ny; prec_ctrl = None
  elif c in "CS":
   if c == "C":
    x1, y1, x2, y2, nx, ny = nombres(6)
    if rel: x1 += x; y1 += y; x2 += x; y2 += y; nx += x; ny += y
   else:
    x2, y2, nx, ny = nombres(4)
    if rel: x2 += x; y2 += y; nx += x; ny += y
    x1, y1 = (2 * x - prec_ctrl[0], 2 * y - prec_ctrl[1]) if prec_ctrl else (x, y)
   segs.append(("C", (x1, y1, x2, y2, nx, ny))); prec_ctrl = (x2, y2); x, y = nx, ny
  elif c in "QT":
   if c == "Q":
    qx, qy, nx, ny = nombres(4)
    if rel: qx += x; qy += y; nx += x; ny += y
   else:
    nx, ny = nombres(2)
    if rel: nx += x; ny += y
    qx, qy = (2 * x - prec_ctrl[0], 2 * y - prec_ctrl[1]) if prec_ctrl else (x, y)
   x1, y1 = x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y)
   x2, y2 = nx + 2 / 3 * (qx - nx), ny + 2 / 3 * (qy - ny)
   segs.append(("C", (x1, y1, x2, y2, nx, ny))); prec_ctrl = (qx, qy); x, y = nx, ny
  else:
   i += 1
 if courant is not None:
  chemins.append((courant, segs, False))
 return chemins


def _absolu(trace):
 parties = []
 for depart, segs, ferme in _segments(trace):
  parties.append(f"M {depart[0]:.2f} {depart[1]:.2f}")
  for _, pt in segs:
   parties.append(f"L {pt[0]:.2f} {pt[1]:.2f}")
  if ferme:
   parties.append("Z")
 return " ".join(parties)


def _sans_hv(trace):
 return _absolu(trace) if re.search(r"[HhVv]", trace) else trace


def _points_courbe(trace):
 pts = []
 for depart, segs, _ in _segments(trace):
  pts.append(depart)
  for kind, v in segs:
   pts += [(v[0], v[1])] if kind == "L" else [(v[0], v[1]), (v[2], v[3]), (v[4], v[5])]
 return pts


def _freeform_bezier(slide, trace, X, Y):
 pts = _points_courbe(trace)
 x0 = min(p[0] for p in pts); y0 = min(p[1] for p in pts)
 x1 = max(p[0] for p in pts); y1 = max(p[1] for p in pts)
 largeur = max(x1 - x0, 1.0); hauteur = max(y1 - y0, 1.0)
 constructeur = slide.shapes.build_freeform(X(x0), Y(y0))
 constructeur.add_line_segments([(X(x1), Y(y1))], close=False)
 s = constructeur.convert_to_shape()
 s.left, s.top = X(x0), Y(y0)
 s.width, s.height = Emu(int(X(x1) - X(x0))), Emu(int(Y(y1) - Y(y0)))
 ECH = 100000
 def L(v, o, d): return str(int((v - o) / d * ECH))
 path_lst = s._element.spPr.find(qn("a:custGeom")).find(qn("a:pathLst"))
 for old in list(path_lst): path_lst.remove(old)
 for depart, segs, ferme in _segments(trace):
  path = path_lst.makeelement(qn("a:path"), {"w": str(ECH), "h": str(ECH)})
  path_lst.append(path)
  mv = path.makeelement(qn("a:moveTo"), {}); path.append(mv)
  mv.append(mv.makeelement(qn("a:pt"), {"x": L(depart[0], x0, largeur), "y": L(depart[1], y0, hauteur)}))
  for kind, v in segs:
   if kind == "L":
    ln = path.makeelement(qn("a:lnTo"), {}); path.append(ln)
    ln.append(ln.makeelement(qn("a:pt"), {"x": L(v[0], x0, largeur), "y": L(v[1], y0, hauteur)}))
   else:
    cb = path.makeelement(qn("a:cubicBezTo"), {}); path.append(cb)
    for px, py in ((v[0], v[1]), (v[2], v[3]), (v[4], v[5])):
     cb.append(cb.makeelement(qn("a:pt"), {"x": L(px, x0, largeur), "y": L(py, y0, hauteur)}))
  if ferme:
   path.append(path.makeelement(qn("a:close"), {}))
 return s



def elements(chemin):
 racine = ET.parse(chemin, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))).getroot()
 W = _f(racine, "width"); H = _f(racine, "height"); items = []; src = None
 vb = (racine.get("viewBox") or "").split()
 if len(vb) == 4:
  W, H = float(vb[2]), float(vb[3])
 elements.canevas = (W, H)
 elements.cadre_canevas = False
 ignores = []
 for noeud in racine.iter():
  if noeud.tag is ET.Comment and str(noeud.text).strip().startswith("avertissement"):
   ignores.append(str(noeud.text).strip())
 noeuds = [n for enfant in racine if _sans_ns(enfant.tag) != "defs" for n in enfant.iter()]
 for e in noeuds:
  t = _sans_ns(e.tag)
  if e.get("data-apercu"):
   continue
  if t == "rect":
   if e.get("data-cadre") == "canevas":
    elements.cadre_canevas = True
   elif _f(e, "width") >= W - 1 and _f(e, "height") >= H - 1:
    continue
   items.append(("rect", e))
  elif t == "text":
   if _f(e, "y") < MARGE_HAUTE:
    ignores.append("".join(e.itertext()).strip())
    continue
   if e.get("data-source"):
    src = "".join(e.itertext()); continue
   items.append(("text", e))
  elif t == "path":
   trace = e.get("d", "")
   if any(c in trace for c in "Aa"):
    ignores.append(f"<path> arc ignore (A non supporte) : {trace[:40]}")
    continue
   if any(c in trace for c in "CcSsQqTt"):
    items.append(("courbe", e))
    continue
   if re.search(r"[lmhv]", trace):
    trace = _absolu(trace); e.set("d", trace)
   if trace.count("L") >= 1 or "H" in trace or "V" in trace:
    e.set("d", _sans_hv(trace))
    items.append(("path", e))
  elif t == "circle":
   items.append(("circle", e))
  elif t == "polygon":
   items.append(("polygon", e))
  elif t == "image":
   href = e.get("href") or e.get("{http://www.w3.org/1999/xlink}href") or ""
   if not href.startswith("data:"):
    ignores.append(f"<image> href externe ignore ({href[:40]}) : seul data: est rejoue")
    continue
   items.append(("image", e))
 xs, ys = [], []
 for kind, e in items:
  if kind == "rect" or kind == "image":
   xs += [_f(e, "x"), _f(e, "x") + _f(e, "width")]
   ys += [_f(e, "y"), _f(e, "y") + _f(e, "height")]
  elif kind == "circle":
   xs += [_f(e, "cx") - _f(e, "r"), _f(e, "cx") + _f(e, "r")]
   ys += [_f(e, "cy") - _f(e, "r"), _f(e, "cy") + _f(e, "r")]
  elif kind == "path":
   pts = [float(v) for v in re.findall(r"-?\d+\.?\d*", e.get("d"))]
   xs += pts[0::2]; ys += pts[1::2]
  elif kind == "polygon":
   pts = [float(v) for v in re.findall(r"-?\d+\.?\d*", e.get("points", ""))]
   xs += pts[0::2]; ys += pts[1::2]
  elif kind == "courbe":
   pts = _points_courbe(e.get("d", ""))
   xs += [p[0] for p in pts]; ys += [p[1] for p in pts]
  else:
   t_size = _f(e, "font-size", 13)
   g = e.get("font-weight") == "700" or any(x.get("font-weight") == "700" for x in e)
   larg = len("".join(e.itertext())) * t_size * (0.60 if g else 0.53) + 6
   try:
    larg = min(larg, _commun.largeur_texte("".join(e.itertext()), t_size, g) + 6)
   except Exception:
    pass
   cadre = _f(e, "data-largeur")
   if cadre:
    larg = cadre
   a = e.get("text-anchor", "start")
   gx = _f(e, "x") - (larg / 2 if a == "middle" else (larg if a == "end" else 0))
   xs += [gx, gx + larg]
   ys += [_f(e, "y") - t_size, _f(e, "y") + 4]
 if not xs:
  raise ValueError(f"{chemin} : aucun element dessinable (rect, text, path, circle, "
      "polygon, image) hors fond de page et marge de titre")
 x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
 if x1 - x0 < 1: x0, x1 = x0 - 1, x1 + 1
 if y1 - y0 < 1: y0, y1 = y0 - 1, y1 + 1
 return items, src, (x0, y0, x1, y1), ignores

def _degrade_natif(forme, noeud):
 arrets = (noeud.get("data-degrade") or "").split(",")
 arrets = [a.strip().lstrip("#") for a in arrets if a.strip()]
 if len(arrets) < 2:
  return False
 remplissage = forme.fill
 remplissage.gradient()
 remplissage.gradient_angle = float(noeud.get("data-angle") or 0)
 for arret, teinte in zip(remplissage.gradient_stops, (arrets[0], arrets[-1])):
  arret.color.rgb = RGBColor.from_string(teinte)
 if len(arrets) > 2:
  gsLst = forme.fill._xPr.find(qn("a:gradFill")).find(qn("a:gsLst"))
  for rang, teinte in enumerate(arrets[1:-1], start=1):
   gs = deepcopy(gsLst[0])
   gs.set("pos", str(int(100000 * rang / (len(arrets) - 1))))
   gs.find(qn("a:srgbClr")).set("val", teinte)
   gsLst.insert(rang, gs)
 return True


def _rotation(forme, noeud):
 angle = noeud.get("data-rotation")
 if angle:
  forme.rotation = float(angle)


def dessiner(slide, chemin, zone_in=None, ancrage="centre",
   fond_perdu=False):
 if zone_in is None:
  import charte as _charte_zone
  zone_in = _charte_zone.ZONE_CONTENU
 items, src, (x0, y0, x1, y1), ignores = elements(chemin)
 zx, zy, zw, zh = zone_in
 k_nominal = 1 / _commun.PX_PAR_POUCE
 plancher_pt = _commun.PLANCHERS_PT[_commun.DESTINATION]
 sous_plancher = set()
 if fond_perdu or elements.cadre_canevas:
  W, H = elements.canevas
  k = zw / W
  if abs(H * k - zh) > 0.05:
   ignores.append(f"avertissement : fond perdu : canevas {W:.0f}x{H:.0f} px au rapport "
      f"{W / H:.2f} pour une zone au rapport {zw / zh:.2f} ({zw:.2f}x{zh:.2f} po) : "
      f"prendre un canevas de {W:.0f}x{W * zh / zw:.0f} px "
      f"(recettes.canevas_fond_perdu) sinon le schema deborde en bas")
  x0, y0 = 0.0, 0.0
  ox, oy = zx, zy
 else:
  k = min(zw / (x1 - x0), zh / (y1 - y0))
  if k > k_nominal:
   k = k_nominal
  ox = zx + (zw - (x1 - x0) * k) / 2
  oy = zy + ((zh - (y1 - y0) * k) / 2 if ancrage == "centre" else 0)
 if k < k_nominal * 0.95:
  en_largeur = zw / (x1 - x0) <= zh / (y1 - y0)
  ignores.append(f"avertissement : schema reduit au facteur {k / k_nominal:.2f} pour tenir dans la zone "
     f"{zw:.2f}x{zh:.2f} po : les textes au plancher passent dessous. Son contenu occupe "
     f"{x1 - x0:.0f}x{y1 - y0:.0f} px pour {zw / k_nominal:.0f}x{zh / k_nominal:.0f} admis sans reduction : "
     + ("le resserrer en largeur (un texte ancre a gauche pres du bord droit compte pour toute sa longueur)"
      if en_largeur else
      f"le resserrer en hauteur (canevas de {1280}x{1280 * zh / zw:.0f} px au plus, "
      "commun.CANEVAS_AVEC_MESSAGE si la slide porte un message)"))
 X = lambda v: Emu(int((ox + (v - x0) * k) * EMU_IN))
 Y = lambda v: Emu(int((oy + (v - y0) * k) * EMU_IN))
 D = lambda v: Emu(int(v * k * EMU_IN))
 def PT(v, glyphe=False):
  pt = round(v * k * 72, 1)
  if pt < plancher_pt - 0.5 and not glyphe:
   sous_plancher.add(pt)
  return Pt(pt)

 def _rang(entree):
  _, noeud = entree
  gx, gy = _f(noeud, "x"), _f(noeud, "y")
  if _sans_ns(noeud.tag) == "circle":
   gx, gy = _f(noeud, "cx"), _f(noeud, "cy")
  elif _sans_ns(noeud.tag) == "path":
   nombres = [float(v) for v in re.findall(_NOMBRE, noeud.get("d"))]
   gx, gy = (nombres[0], nombres[1]) if len(nombres) >= 2 else (0, 0)
  return (round(gy / 40), gx)

 def _ordre(indexe):
  i, (kind, e) = indexe
  return (1, *_rang((kind, e))) if kind == "text" else (0, i, 0)
 for kind, e in [it for _, it in sorted(enumerate(items), key=_ordre)]:
  if kind == "rect":
   forme = MSO_SHAPE.ROUNDED_RECTANGLE if _f(e, "rx") > 0 else MSO_SHAPE.RECTANGLE
   s = slide.shapes.add_shape(forme, X(_f(e, "x")), Y(_f(e, "y")),
         D(_f(e, "width")), D(_f(e, "height")))
   if forme == MSO_SHAPE.ROUNDED_RECTANGLE:
    s.adjustments[0] = min(0.5, _f(e, "rx") / max(_f(e, "width"), _f(e, "height")))
   if not _degrade_natif(s, e):
    rf = _c(e.get("fill"))
    if rf is None: s.fill.background()
    else: s.fill.solid(); s.fill.fore_color.rgb = rf
   st = _c(e.get("stroke"))
   if st is None: s.line.fill.background()
   else:
    s.line.color.rgb = st; s.line.width = Pt(max(0.75, _f(e, "stroke-width", 1) * 0.75))
    _pointilles(s.line, e.get("stroke-dasharray"))
   _rotation(s, e)
   s.shadow.inherit = False
   s.text_frame.word_wrap = False
  elif kind == "circle":
   r = _f(e, "r")
   s = slide.shapes.add_shape(MSO_SHAPE.OVAL, X(_f(e, "cx") - r), Y(_f(e, "cy") - r), D(2*r), D(2*r))
   rf = _c(e.get("fill"))
   if rf is None: s.fill.background()
   else: s.fill.solid(); s.fill.fore_color.rgb = rf
   st = _c(e.get("stroke"))
   if st is None: s.line.fill.background()
   else: s.line.color.rgb = st; s.line.width = Pt(max(0.75, _f(e, "stroke-width", 1) * 0.75))
   s.shadow.inherit = False
  elif kind == "path":
   pts = [float(v) for v in re.findall(r"-?\d+\.?\d*", e.get("d"))]
   paires = list(zip(pts[0::2], pts[1::2]))
   coul = _c(e.get("stroke")) or RGBColor(0, 0, 0)
   for i in range(len(paires) - 1):
    (ax, ay), (bx, by) = paires[i], paires[i+1]
    cn = slide.shapes.add_connector(1, X(ax), Y(ay), X(bx), Y(by))
    cn.line.color.rgb = coul
    cn.line.width = Pt(max(0.75, _f(e, "stroke-width", 1) * 0.75))
    _pointilles(cn.line, e.get("stroke-dasharray"))
    if i == len(paires) - 2 and e.get("marker-end"): _fleche(cn.line)
  elif kind == "polygon":
   pts = [float(v) for v in re.findall(r"-?\d+\.?\d*", e.get("points", ""))]
   sommets = list(zip(pts[0::2], pts[1::2]))
   constructeur = slide.shapes.build_freeform(X(sommets[0][0]), Y(sommets[0][1]))
   constructeur.add_line_segments([(X(px), Y(py)) for px, py in sommets[1:]],
          close=True)
   s = constructeur.convert_to_shape()
   if not _degrade_natif(s, e):
    rf = _c(e.get("fill"))
    if rf is None: s.fill.background()
    else: s.fill.solid(); s.fill.fore_color.rgb = rf
   st = _c(e.get("stroke"))
   if st is None: s.line.fill.background()
   else:
    s.line.color.rgb = st
    s.line.width = Pt(max(0.75, _f(e, "stroke-width", 1) * 0.75))
   s.shadow.inherit = False
  elif kind == "courbe":
   s = _freeform_bezier(slide, e.get("d", ""), X, Y)
   rf = _c(e.get("fill"))
   if rf is None: s.fill.background()
   else: s.fill.solid(); s.fill.fore_color.rgb = rf
   st = _c(e.get("stroke"))
   if st is None: s.line.fill.background()
   else:
    s.line.color.rgb = st
    s.line.width = Pt(max(0.75, _f(e, "stroke-width", 1) * 0.75))
    _pointilles(s.line, e.get("stroke-dasharray"))
   s.shadow.inherit = False
  elif kind == "image":
   href = e.get("{http://www.w3.org/1999/xlink}href") or e.get("href")
   data = base64.b64decode(href.split(",", 1)[1])
   pic = slide.shapes.add_picture(io.BytesIO(data), X(_f(e, "x")), Y(_f(e, "y")),
          D(_f(e, "width")), D(_f(e, "height")))
   alt = e.get("data-alt") or ""
   pic._element.find(qn("p:nvPicPr")).find(qn("p:cNvPr")).set("descr", alt)
  elif kind == "text":
   taille = _f(e, "font-size", 13)
   ancre = e.get("text-anchor", "start")
   contenu = "".join(e.itertext())
   gras_global = e.get("font-weight") == "700" or any(
    x.get("font-weight") == "700" for x in e)
   largeur_donnee = e.get("data-largeur")
   if largeur_donnee:
    largeur = float(largeur_donnee)
   else:
    largeur = len(contenu) * taille * (0.68 if gras_global else 0.62) + 26
    if _ch_pol.MESURE.get("exacte"):
     from composition import commun as _cm
     largeur = _cm.largeur_texte(contenu, taille, gras_global) * 1.12 + 14
   gx = {"start": _f(e, "x"),
    "middle": _f(e, "x") - largeur / 2,
    "end": _f(e, "x") - largeur}[ancre]
   bord = (13.333 - ox) / k + x0 - 0.02
   bord_gauche = x0 - ox / k + 0.02
   if gx < bord_gauche:
    largeur = max(largeur - (bord_gauche - gx), 20)
    gx = bord_gauche
    ignores.append(f"avertissement : texte {contenu[:30]!r} ramene au bord gauche de la slide")
   if gx + largeur > bord:
    largeur_avant = largeur
    if gx >= bord - 5:
     gx = bord - largeur
    else:
     largeur = bord - gx
    try:
     tient = _commun.largeur_texte(contenu, taille, gras_global) * 1.06 <= largeur
    except Exception:
     tient = False
    if largeur < largeur_avant * 0.92 and not tient:
     ignores.append(f"avertissement : texte {contenu[:30]!r} ramene au bord droit de la slide "
        f"(boite reduite de {1 - largeur / largeur_avant:.0%}, risque de repli)")
   paras = None
   puces = e.get("data-puces")
   espace = _f(e, "data-espace", 0)
   if largeur_donnee:
    tspans = [t for t in e if _sans_ns(t.tag) == "tspan"]
    interligne = _f(e, "data-interligne", taille * 1.35)
    if any(t.get("data-para") for t in tspans):
     groupes = []
     for t in tspans:
      if t.get("data-para") or not groupes:
       groupes.append([t])
      else:
       groupes[-1].append(t)
     paras = [(" ".join((t.text or "") for t in g).strip(), g[0].get("font-weight") == "700")
       for g in groupes]
     nb = len(tspans)
     hauteur_boite = nb * interligne + espace * (len(paras) - 1) + taille * 0.5
    else:
     paras = [(t.text or "", t.get("font-weight") == "700") for t in tspans]
     if e.get("data-flux") and paras:
      paras = [(" ".join(t for t, _ in paras), paras[0][1])]
     nb = max(len(paras), 1)
     if e.get("data-flux"):
      nb = max(nb, len(tspans))
     hauteur_boite = nb * interligne + taille * 0.5
     espace = 0
   else:
    hauteur_boite = taille * 1.5
   tb = slide.shapes.add_textbox(X(gx), Y(_f(e, "y") - taille * 1.02),
          D(largeur), D(hauteur_boite))
   tf = tb.text_frame; tf.word_wrap = True
   tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
   tf.vertical_anchor = MSO_ANCHOR.MIDDLE if e.get("data-vertical") == "milieu" else MSO_ANCHOR.TOP
   p = tf.paragraphs[0]
   p.alignment = {"start": PP_ALIGN.LEFT, "middle": PP_ALIGN.CENTER, "end": PP_ALIGN.RIGHT}[ancre]
   if paras is not None:
    col = _c(e.get("fill"))
    retrait = int(_f(e, "data-retrait", taille * 1.1) * k * EMU_IN) if puces else 0
    for rang, (txt, gras) in enumerate(paras):
     pa = p if rang == 0 else tf.add_paragraph()
     pa.alignment = p.alignment
     pa.line_spacing = Pt(interligne * k * 72)
     if espace and rang:
      pa.space_before = Pt(espace * k * 72)
     if puces:
      ppr = pa._p.get_or_add_pPr()
      ppr.set("marL", str(retrait)); ppr.set("indent", str(-retrait))
      for balise in ("a:buClr", "a:buSzPct", "a:buFont", "a:buChar"):
       for ancien in ppr.findall(qn(balise)):
        ppr.remove(ancien)
      buclr = ppr.makeelement(qn("a:buClr"), {})
      buclr.append(buclr.makeelement(qn("a:srgbClr"), {"val": puces.lstrip("#").upper()}))
      ppr.append(buclr)
      ratio = int(_f(e, "data-taille-puce", 1.2) * 100000)
      ppr.append(ppr.makeelement(qn("a:buSzPct"), {"val": str(ratio)}))
      ppr.append(ppr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
      ppr.append(ppr.makeelement(qn("a:buChar"), {"char": "\u2022"}))
     r = pa.add_run(); r.text = _apostrophes(txt)
     r.font.size = PT(taille, glyphe=not any(c.isalnum() for c in txt))
     r.font.bold = gras or e.get("font-weight") == "700"
     r.font.name = POLICE_PPT
     if col is not None: r.font.color.rgb = col
    continue
   morceaux = []
   if e.text and e.text.strip(): morceaux.append((e.text, e.get("font-weight") == "700"))
   for enfant in e:
    if _sans_ns(enfant.tag) == "tspan":
     morceaux.append((enfant.text or "", enfant.get("font-weight") == "700"))
     if enfant.tail and enfant.tail.strip(): morceaux.append((enfant.tail, e.get("font-weight") == "700"))
   col = _c(e.get("fill"))
   for txt, gras in morceaux:
    r = p.add_run(); r.text = _apostrophes(txt)
    r.font.size = PT(taille, glyphe=not any(c.isalnum() for c in txt)); r.font.bold = gras; r.font.name = POLICE_PPT
    if col is not None: r.font.color.rgb = col
 if sous_plancher:
  ignores.append(f"avertissement : police(s) a {', '.join(f'{p:g}' for p in sorted(sous_plancher))} pt "
     f"sous le plancher {plancher_pt} pt ({_commun.DESTINATION}) apres mise a l'echelle "
     f"(facteur {k * _commun.PX_PAR_POUCE:.2f}) : alleger le schema")
 return src, ignores
