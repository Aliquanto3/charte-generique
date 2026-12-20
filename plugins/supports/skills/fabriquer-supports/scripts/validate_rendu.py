#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LARGEUR_PNG = 1280
SEUIL_CHEVAUCHEMENT = 0.50
SEUIL_OCCLUSION = 0.50
TOLERANCE_IN = 0.06
LAYOUTS_STRUCTURE = ("cover", "chapter", "agenda", "end page", "contacts", "identity")
import charte
import teintes
ZONE_CONTENU = charte.ZONE_CONTENU
SEUILS_COUVERTURE = {"projection": 0.20, "lecture": 0.35}
SEUIL_VIDE_INFO = 0.65


def _cadre(forme):
 if forme.left is None or forme.width is None:
  return None
 return (Emu(forme.left).inches, Emu(forme.top).inches,
   Emu(forme.left + forme.width).inches, Emu(forme.top + forme.height).inches)


def _formes(shapes):
 for f in shapes:
  if f.shape_type is not None and "GROUP" in str(f.shape_type):
   yield from _formes(f.shapes)
  else:
   yield f


def _formes_texte(shapes):
 for f in _formes(shapes):
  if f.has_text_frame and any(c.isalnum() for c in f.text_frame.text):
   yield f
  elif getattr(f, "has_table", False) and f.has_table:
   yield f


def _recouvrement(a, b):
 ix0, iy0, ix1, iy1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
 if ix1 <= ix0 or iy1 <= iy0:
  return 0.0
 inter = (ix1 - ix0) * (iy1 - iy0)
 sa, sb = (a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])
 petite = min(sa, sb) or 1e-9
 taux = inter / petite
 if taux >= 0.90 and max(sa, sb) > 1.5 * petite:
  return 0.0
 return taux


def _intersection(a, b):
 ix0, iy0, ix1, iy1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
 if ix1 <= ix0 or iy1 <= iy0:
  return 0.0
 return (ix1 - ix0) * (iy1 - iy0)


def _pleine(forme):
 try:
  t = forme.fill.type
 except (AttributeError, NotImplementedError):
  return False
 return t is not None and "BACKGROUND" not in str(t) and "NONE" not in str(t)


def _rectangle(forme):
 try:
  if "RECTANGLE" not in str(forme.auto_shape_type):
   return False
 except (AttributeError, ValueError):
  return False
 if forme.has_text_frame and forme.text_frame.text.strip():
  return False
 try:
  trace = forme.line.fill.type is not None and "NONE" not in str(forme.line.fill.type) \
   and "BACKGROUND" not in str(forme.line.fill.type)
 except (AttributeError, NotImplementedError, TypeError):
  trace = False
 return trace or _pleine(forme)


def _etendue_du_texte(forme, cadre):
 x0, y0, x1, y1 = cadre
 try:
  paragraphes = [p for p in forme.text_frame.paragraphs if p.text.strip()]
  if len(paragraphes) != 1 or "TEXT_BOX" not in str(forme.shape_type):
   return cadre
  p = paragraphes[0]
  tailles = [r.font.size.pt for r in p.runs if r.font.size is not None]
  if not tailles:
   return cadre
  gras = any(r.font.bold for r in p.runs)
  try:
   from composition.commun import largeur_texte
   largeur = largeur_texte(p.text, max(tailles), gras) / 72
  except Exception:
   largeur = len(p.text) * max(tailles) * (0.56 if gras else 0.52) / 72
  tf = forme.text_frame
  x0 += Emu(tf.margin_left or 0).inches
  x1 -= Emu(tf.margin_right or 0).inches
  if largeur >= x1 - x0:
   return cadre
  alignement = str(p.alignment or "")
  if "CENTER" in alignement:
   milieu = (x0 + x1) / 2
   return (milieu - largeur / 2, y0, milieu + largeur / 2, y1)
  if "RIGHT" in alignement:
   return (x1 - largeur, y0, x1, y1)
  return (x0, y0, x0 + largeur, y1)
 except (AttributeError, TypeError, ValueError):
  return cadre


def textes_a_cheval(slide, part=0.25):
 toutes = [(f, _cadre(f)) for f in _formes(slide.shapes)]
 toutes = [(f, c) for f, c in toutes if c]
 cadres = [c for f, c in toutes if _rectangle(f) and c[2] - c[0] > 0.6 and c[3] - c[1] > 0.4]
 trouves = []
 for f, (x0, y0, x1, y1) in toutes:
  if not (f.has_text_frame and any(ch.isalnum() for ch in f.text_frame.text)):
   continue
  if f.is_placeholder or _pleine(f):
   continue
  mesure = _etendue_du_texte(f, (x0, y0, x1, y1))
  exact = mesure != (x0, y0, x1, y1)
  x0, y0, x1, y1 = mesure
  w, h = x1 - x0, y1 - y0
  if w <= 0 or h <= 0:
   continue
  marge_x = min(part * w, 0.15) if exact else part * w
  for a0, b0, a1, b1 in cadres:
   dans_x = min(x1, a1) - max(x0, a0) >= 0.8 * w
   dans_y = min(y1, b1) - max(y0, b0) >= 0.8 * h
   if (dans_x and any(y0 + part * h < bord < y1 - part * h for bord in (b0, b1))) or \
   (dans_y and any(x0 + marge_x < bord < x1 - marge_x for bord in (a0, a1))):
    trouves.append(" ".join(f.text_frame.text.split())[:40])
    break
 return trouves


def _coupe(segment, cadre):
 x0, y0, x1, y1 = segment
 a0, b0, a1, b1 = cadre
 t0, t1 = 0.0, 1.0
 for p_, q in ((x0 - x1, x0 - a0), (x1 - x0, a1 - x0), (y0 - y1, y0 - b0), (y1 - y0, b1 - y0)):
  if abs(p_) < 1e-9:
   if q < 0:
    return False
   continue
  t = q / p_
  if p_ < 0:
   t0 = max(t0, t)
  else:
   t1 = min(t1, t)
  if t0 > t1:
   return False
 return True


def textes_barres(slide):
 formes = [f for f in _formes(slide.shapes)]
 traits = []
 for f in formes:
  try:
   segment = (Emu(f.begin_x).inches, Emu(f.begin_y).inches, Emu(f.end_x).inches, Emu(f.end_y).inches)
  except (AttributeError, TypeError, ValueError):
   continue
  try:
   rvb = f.line.color.rgb
   if (0.2126 * rvb[0] + 0.7152 * rvb[1] + 0.0722 * rvb[2]) / 255 > 0.75:
    continue
  except (AttributeError, TypeError, ValueError):
   pass
  traits.append(segment)
 trouves = []
 for f in formes:
  cadre = _cadre(f)
  if not cadre or not traits or not (f.has_text_frame and any(ch.isalnum() for ch in f.text_frame.text)):
   continue
  if f.is_placeholder or _pleine(f):
   continue
  mesure = _etendue_du_texte(f, cadre)
  if mesure == cadre:
   continue
  x0, y0, x1, y1 = mesure
  w, h = x1 - x0, y1 - y0
  coeur = (x0 + 0.12 * w, y0 + 0.28 * h, x1 - 0.12 * w, y1 - 0.28 * h)
  if any(_coupe(t, coeur) for t in traits):
   trouves.append(" ".join(f.text_frame.text.split())[:40])
 return trouves


def _dispositions_de_structure():
 index = set()
 for entree in charte.OSSATURE.values():
  if not isinstance(entree, dict):
   continue
  index |= {entree.get(c) for c in ("layout", "sans_image")}
  index |= {v.get("layout") for v in entree.get("variantes", [])}
 return {i for i in index if i is not None}


def _structure(slide):
 if any(k in slide.slide_layout.name.lower() for k in LAYOUTS_STRUCTURE):
  return True
 dispositions = list(slide.slide_layout.slide_master.slide_layouts)
 rang = next((i for i, d in enumerate(dispositions) if d.part is slide.slide_layout.part), None)
 return rang in _dispositions_de_structure()


def _masquee(slide):
 return slide._element.get("show") == "0"


def destination_du_deck(prs):
 mots = (prs.core_properties.keywords or "")
 m = re.search(r"destination=(\w+)", mots)
 return m.group(1) if m else "lecture"


def occlusions(slide):
 out = []
 formes = list(_formes(slide.shapes))
 for i, f in enumerate(formes):
  if f.shape_type is None or "PICTURE" not in str(f.shape_type):
   continue
  ci = _cadre(f)
  if not ci:
   continue
  aire = (ci[2] - ci[0]) * (ci[3] - ci[1]) or 1e-9
  for g in formes[i + 1:]:
   cg = _cadre(g)
   if not cg or not _pleine(g) or getattr(g, "is_placeholder", False):
    continue
   taux = _intersection(ci, cg) / aire
   if taux > SEUIL_OCCLUSION:
    out.append((f.name, g.name, taux))
 return out


def densite(slide):
 zx, zy, zw, zh = ZONE_CONTENU
 nx, ny = 160, 72
 grille = bytearray(nx * ny)
 formes = caracteres = 0
 def _remplie(f):
  genre = str(f.placeholder_format.type)
  if any(mot in genre for mot in ("TITLE", "FOOTER", "SLIDE_NUMBER", "DATE")):
   return False
  return (f.has_text_frame and bool(f.text_frame.text.strip())) or f._element.tag.endswith("}pic")
 zones_pleines = [f._element for f in _formes(slide.shapes) if getattr(f, "is_placeholder", False) and _remplie(f)]
 for f in _formes(slide.shapes):
  if getattr(f, "is_placeholder", False):
   if f.has_text_frame:
    caracteres += len(f.text_frame.text.strip())
   if len(zones_pleines) < 4 or not any(f._element is z for z in zones_pleines):
    continue
  c = _cadre(f)
  if not c:
   continue
  formes += not getattr(f, "is_placeholder", False)
  if getattr(f, "is_placeholder", False):
   pass
  elif f.has_text_frame:
   caracteres += len(f.text_frame.text.strip())
  elif getattr(f, "has_table", False) and f.has_table:
   caracteres += sum(len(cell.text) for r in f.table.rows for cell in r.cells)
  x0 = max(0, int((c[0] - zx) / zw * nx)); x1 = min(nx, int((c[2] - zx) / zw * nx) + 1)
  y0 = max(0, int((c[1] - zy) / zh * ny)); y1 = min(ny, int((c[3] - zy) / zh * ny) + 1)
  for yy in range(y0, y1):
   for xx in range(x0, x1):
    grille[yy * nx + xx] = 1
 return formes, caracteres, sum(grille) / (nx * ny)


def mesures_geometriques(chemin):
 prs = Presentation(chemin)
 largeur, hauteur = Emu(prs.slide_width).inches, Emu(prs.slide_height).inches
 fails, warns, infos = [], [], []
 dest = destination_du_deck(prs)
 seuil = SEUILS_COUVERTURE.get(dest, 0.35)
 from mesures import bas_estime_tableau
 for numero, slide in enumerate(prs.slides, 1):
  structure = _structure(slide)
  masquee = _masquee(slide)
  formes = [(f, _cadre(f)) for f in _formes_texte(slide.shapes)]
  formes = [(f, c) for f, c in formes if c]
  for f, (x0, y0, x1, y1) in formes:
   if structure and f.is_placeholder:
    continue
   if x0 < -0.05 or y0 < -0.05 or x1 > largeur + 0.05 or y1 > hauteur + 0.05:
    fails.append(f"slide {numero} : hors de la slide - {f.text_frame.text[:40]!r}"
       if f.has_text_frame else f"slide {numero} : tableau hors de la slide")
  for i in range(len(formes)):
   for j in range(i + 1, len(formes)):
    fi, ci = formes[i]; fj, cj = formes[j]
    if fi.is_placeholder and fj.is_placeholder:
     continue
    taux = _recouvrement(ci, cj)
    if taux > SEUIL_CHEVAUCHEMENT:
     ti = fi.text_frame.text[:25] if fi.has_text_frame else "tableau"
     tj = fj.text_frame.text[:25] if fj.has_text_frame else "tableau"
     fails.append(f"slide {numero} : chevauchement {taux:.0%} entre {ti!r} et {tj!r}")
  for f in slide.shapes:
   if getattr(f, "has_table", False) and f.has_table:
    bas = bas_estime_tableau(f)
    if bas > hauteur - 0.62:
     fails.append(f"slide {numero} : tableau estime a {bas:.2f} po de haut sur {hauteur:.2f}, "
        "il passe sous la source et le pied - moins de lignes, ou moins de texte par cellule")
  if not structure:
   for texte in textes_a_cheval(slide):
    warns.append(f"slide {numero} : texte {texte!r} a cheval sur le bord d'un cadre - le rentrer "
       "dans le cadre ou l'en sortir (boite(), carte() et texte_en_boite() placent seuls)")
  if not structure:
   for texte in textes_barres(slide):
    warns.append(f"slide {numero} : libelle {texte!r} traverse par un trait - le decaler (`dx`, `dy` de "
       "fleche() et polyligne()) ou le raccourcir")
  for image, forme, taux in occlusions(slide):
   fails.append(f"slide {numero} : image {image!r} recouverte a {taux:.0%} par {forme!r} posee apres elle")
  if not structure:
   nf, nc, couv = densite(slide)
   infos.append(f"slide {numero} : {nf} formes, {nc} caracteres, zone couverte a {couv:.0%}"
      + (" (masquee)" if masquee else ""))
   if not masquee and couv < seuil:
    warns.append(f"slide {numero} : zone de contenu couverte a {couv:.0%} seulement "
       f"(seuil {seuil:.0%} en {dest}) - slide maigre : densifier, fusionner, "
       "ou assumer une slide d'impact")
 return prs, fails, warns, infos


def _fonts_conf():
 import charte
 lignes = ['<?xml version="1.0"?>', '<!DOCTYPE fontconfig SYSTEM "fonts.dtd">', "<fontconfig>",
   f"  <!-- Ecrit par {charte.NOM}/validate_rendu.py -->"]
 # Configuration du système (et, par elle, celle de l'utilisateur) d'abord : ce fichier s'y ajoute sans la remplacer.
 for systeme in ("/etc/fonts/fonts.conf", "/opt/homebrew/etc/fonts/fonts.conf", "/usr/local/etc/fonts/fonts.conf"):
  lignes.append(f'  <include ignore_missing="yes">{systeme}</include>')
 if charte.DOSSIER_POLICES and os.path.isdir(charte.DOSSIER_POLICES):
  lignes.append(f"  <dir>{charte.DOSSIER_POLICES}</dir>")
 for police, substitut in charte.ALIAS_RENDU.items():
  lignes.append(f'  <alias binding="same"><family>{police}</family>'
     f"<prefer><family>{substitut}</family></prefer></alias>")
 lignes.append("</fontconfig>")
 return "\n".join(lignes) + "\n"


def _couleur_marque():
 import charte
 return charte.couleur("marque")


def preparer_polices():
 import charte
 if not shutil.which("fc-list"):  # pas de fontconfig (Windows) : repli sans erreur, rendu avec les polices du système
  return "inconnue"
 # Fichier propre au skill, passé par FONTCONFIG_FILE aux enfants (fc-list, LibreOffice) : la configuration
 # de l'utilisateur (~/.config/fontconfig/fonts.conf) n'est jamais réécrite.
 # Dossier de cache de l'utilisateur, pas le /tmp partagé : un autre compte ne peut ni y poser un lien
 # symbolique ni s'approprier le dossier.
 cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
 conf = os.path.join(cache, re.sub(r"[^\w.-]+", "-", charte.NOM) + "-fontconfig", "fonts.conf")
 attendu = _fonts_conf()
 try:
  if not os.path.exists(conf) or open(conf, encoding="utf-8").read() != attendu:
   os.makedirs(os.path.dirname(conf), exist_ok=True)
   with open(conf, "w", encoding="utf-8") as flux:
    flux.write(attendu)
   os.environ["FONTCONFIG_FILE"] = conf
   try:
    subprocess.run(["fc-cache", "-f"], capture_output=True, timeout=120)
   except (OSError, subprocess.TimeoutExpired):
    pass
  os.environ["FONTCONFIG_FILE"] = conf
 except OSError:  # cache non inscriptible : configuration en place, sans les polices de la charte
  pass
 try:
  sortie = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout
 except (OSError, subprocess.TimeoutExpired):
  return "inconnue"
 manquantes = [p for p in {charte.POLICE_TITRES.split(" SemiBold")[0], charte.POLICE_CORPS}
    if not re.search(re.escape(p), sortie, re.I)]
 if not manquantes:
  return None
 return ", ".join(f"{p} -> {charte.ALIAS_RENDU.get(p, 'DejaVu Sans')}" for p in manquantes)


def demasquer(chemin, sortie):
 masquees = []
 with zipfile.ZipFile(chemin) as src, zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as dst:
  for item in src.infolist():
   data = src.read(item.filename)
   if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
    texte = data.decode("utf-8")
    if re.search(r'<p:sld\b[^>]*\bshow="0"', texte):
     masquees.append(item.filename)
     texte = re.sub(r'(<p:sld\b[^>]*?)\s+show="0"', r"\1", texte, count=1)
     data = texte.encode("utf-8")
   dst.writestr(item, data)
 return masquees


def trouver_soffice():
 """LibreOffice dans le PATH, sinon dans son dossier d'installation habituel (Windows, macOS)."""
 trouve = shutil.which("soffice") or shutil.which("libreoffice")
 if trouve:
  return trouve
 candidats = [os.path.join(os.environ.get(v, ""), "LibreOffice", "program", "soffice.exe")
     for v in ("ProgramFiles", "ProgramFiles(x86)") if os.environ.get(v)]
 candidats.append("/Applications/LibreOffice.app/Contents/MacOS/soffice")
 return next((c for c in candidats if os.path.isfile(c)), None)


def pdf_en_png(pdf, prefixe):
 """Une image PNG par page, de largeur LARGEUR_PNG : pdftoppm s'il est là, sinon pypdfium2
 (installé avec pdfplumber). Rend False si aucun des deux n'est disponible ou si le PDF est illisible."""
 pdftoppm = shutil.which("pdftoppm")
 if pdftoppm:
  subprocess.run([pdftoppm, "-png", "-scale-to-x", str(LARGEUR_PNG), "-scale-to-y", "-1", pdf, prefixe],
     capture_output=True, timeout=300)
  return True
 try:
  import pypdfium2
 except ImportError:
  return False
 try:
  doc = pypdfium2.PdfDocument(pdf)
 except Exception:  # PDF illisible (PdfiumError) : rendu non exécuté, pas d'arrêt du contrôle
  return False
 try:
  for rang, page in enumerate(doc, 1):
   image = page.render(scale=LARGEUR_PNG / page.get_width()).to_pil()
   image.save(f"{prefixe}-{rang}.png")
 finally:
  doc.close()
 return True


def outils_rendu():
 """Vrai si le rendu PNG peut tourner sur ce poste."""
 if not trouver_soffice():
  return False
 if shutil.which("pdftoppm"):
  return True
 try:
  import pypdfium2  # noqa: F401
 except ImportError:
  return False
 return True


def rendre(chemin, dossier):
 soffice = trouver_soffice()
 if not outils_rendu():
  return [], None
 os.makedirs(dossier, exist_ok=True)
 for ancien in os.listdir(dossier):
  if ancien.startswith(("slide-", "page")) and ancien.endswith(".png"):
   os.remove(os.path.join(dossier, ancien))
 from positions import positions
 table = positions(chemin)
 masquees_pos = set()
 with tempfile.TemporaryDirectory() as tmp:
  copie = os.path.join(tmp, "deck.pptx")
  for part in demasquer(chemin, copie):
   masquees_pos.add(table.get(os.path.basename(part), (0, ""))[0])
  subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, copie],
     capture_output=True, timeout=300)
  pdf_tmp = os.path.join(tmp, "deck.pdf")
  if not os.path.exists(pdf_tmp):
   return [], None
  pdf = os.path.join(dossier, "deck.pdf")
  shutil.copy(pdf_tmp, pdf)
  if not pdf_en_png(pdf, os.path.join(dossier, "page")):
   return [], None
 pages = sorted((f for f in os.listdir(dossier) if f.startswith("page") and f.endswith(".png")),
    key=lambda f: int(re.findall(r"\d+", f)[-1]))
 sortie = []
 for rang, page in enumerate(pages, 1):
  masquee = rang in masquees_pos
  nom = f"slide-{rang:02d}{'-masquee' if masquee else ''}.png"
  os.replace(os.path.join(dossier, page), os.path.join(dossier, nom))
  sortie.append((rang, os.path.join(dossier, nom), masquee))
 return sortie, pdf


def surface_vide(png):
 from PIL import Image
 im = Image.open(png).convert("L").resize((160, 90))
 px = list(im.getdata())
 return sum(1 for v in px if v >= 245) / len(px)


def deborde_en_bas(png):
 from PIL import Image
 im = Image.open(png).convert("L")
 w, h = im.size
 y0, y1 = int(h * 0.975), int(h * 0.995)
 haut = int(h * 0.90)
 natifs = charte.CONTRAT.get("rendu", {}).get("bas_natif", [[0.85, 1.0]])
 colonnes = [x for x in range(0, w)
    if not any(a * w <= x <= b * w for a, b in natifs) and not (im.getpixel((x, haut)) < 180 and im.getpixel((x, (y0 + y1) // 2)) < 180)]
 if not colonnes:
  return False
 total = sombres = 0
 for y in range(y0, y1, 2):
  for x in colonnes[::2]:
   total += 1
   if im.getpixel((x, y)) < 120:
    sombres += 1
 return total and sombres / total > 0.003


def textes_hors_cadre(prs, pdf):
 try:
  import pdfplumber
 except ImportError:
  return None
 largeur_in = prs.slide_width / 914400
 out = []
 marge_descente = charte.CONTRAT.get("rendu", {}).get("marge_descente", 0)
 with pdfplumber.open(pdf) as doc:
  for numero, (slide, page) in enumerate(zip(prs.slides, doc.pages), 1):
   echelle = largeur_in / page.width
   mots = [(m["text"], m["x0"] * echelle, m["top"] * echelle, m["x1"] * echelle, m["bottom"] * echelle)
     for m in page.extract_words()]
   for f in _formes(slide.shapes):
    if not f.has_text_frame or getattr(f, "is_placeholder", False):
     continue
    if not any(c.isalnum() for c in f.text_frame.text):
     continue
    c = _cadre(f)
    if not c:
     continue
    x0, y0, x1, y1 = c
    propres = set(f.text_frame.text.split())
    dedans = [m for m in mots
      if m[0] in propres and x0 - TOLERANCE_IN <= (m[1] + m[3]) / 2 <= x1 + TOLERANCE_IN
      and y0 - TOLERANCE_IN <= (m[2] + m[4]) / 2 <= y1 + TOLERANCE_IN]
    if not dedans:
     continue
    bas = max(m[4] for m in dedans)
    droite = max(m[3] for m in dedans)
    details = []
    descente = 0
    if marge_descente:
     corps = [r.font.size.pt for p in f.text_frame.paragraphs for r in p.runs if r.font.size]
     descente = marge_descente * max(corps, default=18) / 72
    if bas > y1 + TOLERANCE_IN + descente:
     details.append(f"bas a {bas:.2f} po pour un cadre qui finit a {y1:.2f}")
    if droite > x1 + TOLERANCE_IN and f.text_frame.word_wrap is not False:
     details.append(f"droite a {droite:.2f} po pour un cadre qui finit a {x1:.2f}")
    if details:
     out.append((numero, f.text_frame.text[:40].replace("\n", " "), ", ".join(details)))
 return out


def planche(rendus, chemin_sortie, colonnes=3):
 from PIL import Image, ImageDraw, ImageFont
 if not rendus:
  return None
 vignette = 420
 ims = []
 for pos, png, masquee in rendus:
  im = Image.open(png).convert("RGB")
  im = im.resize((vignette, int(im.height * vignette / im.width)))
  ims.append((pos, im, masquee))
 h = ims[0][1].height
 marge, bandeau = 12, 26
 rangees = -(-len(ims) // colonnes)
 out = Image.new("RGB", (colonnes * (vignette + marge) + marge, rangees * (h + bandeau + marge) + marge), teintes.teinte("profond+91"))
 dessin = ImageDraw.Draw(out)
 police = None
 for candidat in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"):
  if os.path.exists(candidat):
   police = ImageFont.truetype(candidat, 15)
   break
 for i, (pos, im, masquee) in enumerate(ims):
  x = marge + (i % colonnes) * (vignette + marge)
  y = marge + (i // colonnes) * (h + bandeau + marge)
  dessin.text((x, y), f"{pos}" + ("  ·  masquée" if masquee else ""), fill=_couleur_marque(), font=police)
  out.paste(im, (x, y + bandeau))
  if masquee:
   dessin.rectangle((x, y + bandeau, x + vignette - 1, y + bandeau + im.height - 1), outline=teintes.teinte("oppose"), width=3)
 out.save(chemin_sortie)
 return chemin_sortie


def controler(chemin, dossier=None, faire_planche=False, externes=()):
 prs, fails, warns, infos = mesures_geometriques(chemin)
 dossier = dossier or os.path.splitext(chemin)[0] + "_rendu"
 substitut = preparer_polices()
 print(f"== Rendu et mise en page : {os.path.basename(chemin)} ==")
 if substitut:
  print(f"INFO - police de charte absente : rendu avec {substitut} ; les retours a la ligne "
   "peuvent differer legerement de PowerPoint (ecart de chasse de quelques pour cent)")
 avis = []
 rendus, pdf = rendre(chemin, dossier)
 if rendus:
  for pos, png, masquee in rendus:
   slide = prs.slides[pos - 1]
   if _structure(slide):
    continue
   if deborde_en_bas(png):
    fails.append(f"slide {pos} : du contenu atteint le bord bas de la slide "
       "(tableau ou bloc plus haut que prevu) - reduire ou scinder")
   vide = surface_vide(png)
   if vide > SEUIL_VIDE_INFO:
    infos.append(f"slide {pos} : {vide:.0%} de pixels blancs (indicatif)")
  hors = textes_hors_cadre(prs, pdf)
  if hors is None:
   avis.append("textes hors cadre (pdfplumber absent)")
  else:
   for pos, extrait, detail in hors:
    message = f"slide {pos} : texte hors de son cadre - {extrait!r} : {detail}"
    if pos in externes and substitut:
     warns.append(message + " (slide externe rendue avec une police substituee : a verifier dans PowerPoint)")
    else:
     fails.append(message)
  print(f"{len(rendus)} slide(s) rendue(s) dans {dossier} (masquees comprises) : les regarder avant livraison.")
  if faire_planche:
   sortie = planche(rendus, os.path.splitext(chemin)[0] + "_planche.png")
   print(f"planche : {sortie}")
 else:
  avis.append("rendu PNG et textes hors cadre (LibreOffice, ou pdftoppm et pypdfium2, absents) : controle visuel a faire ailleurs")
 for i in infos:
  print(f"INFO - {i}")
 for w in warns:
  print(f"WARN - {w}")
 for a in avis:
  print(f"AVIS - non exécuté : {a}")
 if not fails:
  print(("PASS - aucune forme hors slide, aucun chevauchement, aucune image masquee (textes hors cadre non mesures)" if avis else
   "PASS - aucune forme hors slide, aucun chevauchement ni texte hors cadre, aucune image masquee")
   + (f", {len(warns)} avertissement(s)" if warns else ""))
  return 0
 for f in fails:
  print(f"FAIL - {f}")
 print("Reduire le contenu de la slide ou scinder.")
 return 1


if __name__ == "__main__":
 args = [a for a in sys.argv[1:] if not a.startswith("--")]
 if not args:
  print("usage : validate_rendu.py <fichier.pptx> [dossier_png] [--planche]")
  sys.exit(2)
 sys.exit(controler(args[0], args[1] if len(args) > 1 else None, "--planche" in sys.argv))
