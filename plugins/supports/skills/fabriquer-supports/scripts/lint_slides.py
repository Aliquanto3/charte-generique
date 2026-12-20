#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import os
import re
import statistics
import sys
import zipfile
from collections import defaultdict

try:
 from pptx import Presentation
 from pptx.util import Emu
 from pptx.enum.shapes import MSO_SHAPE_TYPE
except ImportError:
 sys.exit("python-pptx is required:  pip install python-pptx")



CREAM = {"F5F5DC", "FAF0E6", "FAEBD7", "FFF8E1", "FFF8E7", "FDF6E3", "FFF5E6",
  "FAF3E0", "F5EFE6", "FBF7F0", "F7F3E9", "EFE9DD"}

SERIF = {"times new roman", "times", "georgia", "cambria", "garamond", "palatino",
  "palatino linotype", "book antiqua", "bookman", "bookman old style",
  "century schoolbook", "playfair display", "merriweather", "pt serif",
  "noto serif", "source serif pro", "source serif 4", "eb garamond",
  "libre baskerville", "lora", "cormorant"}

EMOJI = re.compile(
 "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\uFE0F]")

TYPOGRAPHIE = set("\u2713\u2714\u2717\u2718\u2705\u274C\u2605\u2606"
    "\u2794\u279C\u27A1\u2022\u2023\u25AA\u2691\u2690")

EMDASH = "\u2014"

PLACEHOLDER = [
 (re.compile(r"\bX{2,}\s*(%|€|\$|k€|M€)", re.I), "XX placeholder"),
 (re.compile(r"\bTBD\b|\bTBC\b|\bA COMPLETER\b|\bA DEFINIR\b", re.I), "TBD marker"),
 (re.compile(r"\blorem ipsum\b", re.I), "lorem ipsum"),
 (re.compile(r"\bitem\s+[A-D]\b", re.I), "Item A/B/C placeholder"),
 (re.compile(r"\b(exemple|example|sample)\s*\d+\b", re.I), "sample label"),
 (re.compile(r"\[[^\]]{2,24}\]"), "bracketed placeholder"),
]

HOOKS = [
 "in today's", "in todays", "fast-paced world", "fast paced world",
 "unprecedented change", "in the era of", "digital transformation era",
 "dans un monde en constante", "dans un monde en perpetuelle",
 "a l'ere de", "a l'heure ou", "plus que jamais", "au coeur des enjeux",
]

BUZZWORDS = [
 "leverage", "holistic", "seamless", "best-in-class", "best in class",
 "robust", "synerg", "game-changer", "cutting-edge", "unlock value",
 "levier de croissance", "createur de valeur", "au coeur de", "cle de voute",
 "incontournable", "revolutionne", "disruptif", "ecosysteme innovant",
]

GENERIC_HEADERS = {
 "key takeaways", "takeaways", "overview", "introduction", "agenda",
 "ce qu'il faut retenir", "points cles", "en resume", "conclusion",
}
TITRES_ETIQUETTES = {
 "contexte", "enjeux", "contexte et enjeux", "recommandations", "recommandation",
 "prochaines etapes", "next steps", "synthese", "analyse", "constats",
 "objectifs", "methodologie", "resultats", "situation actuelle", "etat des lieux",
}

HEADERS_IMPOSES = {"agenda", "conclusion", "introduction"}

TOOL_TRACES = ["gamma", "beautiful.ai", "beautifulai", "tome.app", "tome ",
   "slidesgo", "chatgpt", "openai", "claude", "copilot", "midjourney",
   "canva", "presentations.ai", "chatslide", "autoppt", "presenti"]

FILIGRANE = re.compile(
 r"\b(generated?|genere[e]?s?|created?|cree[e]?s?|made|realise[e]?s?|built|"
 r"powered|produced|designed|slides?)\s+(by|with|par|avec|via|using)\s+"
 r"[\w .\-]{0,20}(" + "|".join(re.escape(t.strip()) for t in TOOL_TRACES) + r")",
 re.I)

TOOL_TRACES_NUS = {t.strip() for t in TOOL_TRACES}

HASHY_MEDIA = re.compile(r"[0-9a-f]{12,}|_[a-z0-9]{8,}_|[A-Za-z0-9_-]{22,}\.")

AESTHETIC_ONLY = {
 "Cream / warm-default background",
 "Coloured edge / accent stripe",
 "Palette sprawl (>4 accent colours)",
 "All-caps 'eyebrow' label",
 "Serif title font (flourish risk)",
 "Italicised title fragment (flourish)",
 "Serif+sans mixed in one block (flourish)",
 "Inconsistent title typeface",
}



def deaccent(s: str) -> str:
 table = str.maketrans("àâäéèêëîïôöùûüçÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ’",
      "aaaeeeeiioouuucAAAEEEEIIOOUUUC'")
 return s.translate(table)


def in_(emu):
 try:
  return Emu(emu).inches
 except Exception:
  return 0.0


def solid_rgb(shape):
 try:
  f = shape.fill
  if f.type is not None and int(f.type) == 1:
   return str(f.fore_color.rgb)
 except Exception:
  pass
 return None


def is_neutral(hexstr):
 try:
  r, g, b = int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16)
 except Exception:
  return True
 return (max(r, g, b) - min(r, g, b)) <= 24


def is_cream(hexstr):
 if hexstr and hexstr.upper() in CREAM:
  return True
 try:
  r, g, b = int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16)
 except Exception:
  return False
 return r >= 238 and g >= 230 and 195 <= b <= 236 and r >= g >= b and (r - b) >= 8


def slide_bg_rgb(slide):
 try:
  f = slide.background.fill
  if f.type is not None and int(f.type) == 1:
   return str(f.fore_color.rgb)
 except Exception:
  pass
 return None


def iter_text_frames(shapes):
 for sh in shapes:
  try:
   if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
    for pair in iter_text_frames(sh.shapes):
     yield pair
    continue
  except Exception:
   pass
  if getattr(sh, "has_table", False):
   try:
    for row in sh.table.rows:
     for cell in row.cells:
      yield sh, cell.text_frame
   except Exception:
    pass
   continue
  if getattr(sh, "has_text_frame", False):
   yield sh, sh.text_frame


def iter_fill_shapes(shapes):
 for sh in shapes:
  try:
   if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
    for s in iter_fill_shapes(sh.shapes):
     yield s
    continue
  except Exception:
   pass
  yield sh


def iter_runs(tf):
 for p in tf.paragraphs:
  for r in p.runs:
   yield r


def cv(values):
 vals = [v for v in values if v is not None]
 if len(vals) < 2:
  return 1.0
 m = statistics.mean(vals)
 if m == 0:
  return 1.0
 return statistics.pstdev(vals) / m



def check_package(path, prs, findings):
 cp = prs.core_properties
 for field, val in (("author", cp.author), ("last_modified_by", cp.last_modified_by), ("title", cp.title)):
  val = val or ""
  low = deaccent(str(val)).lower()
  if any(t in low for t in TOOL_TRACES):
   findings["Generator trace in document properties"].append(
    (0, f"{field} = {val!r}"))

 try:
  with zipfile.ZipFile(path) as z:
   names = z.namelist()
   try:
    app = z.read("docProps/app.xml").decode("utf-8", "ignore")
    m = re.search(r"<Application>([^<]*)</Application>", app)
    if m:
     application = m.group(1)
     if "powerpoint" not in application.lower():
      findings["Non-PowerPoint producer in app.xml"].append(
       (0, f"Application = {application!r}"))
    m = re.search(r"<Company>([^<]*)</Company>", app)
    if m and any(t in deaccent(m.group(1)).lower() for t in TOOL_TRACES):
     findings["Generator trace in document properties"].append(
      (0, f"Company = {m.group(1)!r}"))
   except KeyError:
    pass

   media = [n for n in names if n.startswith("ppt/media/")]
   hashy = [os.path.basename(n) for n in media
     if HASHY_MEDIA.search(os.path.basename(n))]
   if hashy:
    findings["Hash-like media filenames"].append(
     (0, ", ".join(sorted(hashy)[:6])))

   masters = [n for n in names if n.startswith("ppt/slideMasters/slideMaster")]
   layouts = [n for n in names if n.startswith("ppt/slideLayouts/slideLayout")]
   if len(masters) > 4:
    findings["Excessive slide masters (export artefact)"].append(
     (0, f"{len(masters)} masters, {len(layouts)} layouts"))
 except zipfile.BadZipFile:
  pass



def scan(path, profile):
 prs = Presentation(path)
 findings = defaultdict(list)

 all_saturated_colors = set()
 title_fonts = set()
 title_lengths = []
 bullet_counts = []
 slide_chars = []
 buzz_hits = []

 check_package(path, prs, findings)

 for idx, slide in enumerate(prs.slides, start=1):
  try:
   title = slide.shapes.title
  except Exception:
   title = None
  title_id = getattr(title, "shape_id", None)
  title_txt = (title.text_frame.text if title is not None and
     getattr(title, "has_text_frame", False) else "")
  if title_txt.strip():
   title_lengths.append(len(title_txt.strip()))

  bg = slide_bg_rgb(slide)
  if bg and is_cream(bg):
   findings["Cream / warm-default background"].append((idx, f"background #{bg}"))

  for sh in iter_fill_shapes(slide.shapes):
   rgb = solid_rgb(sh)
   if not rgb or is_neutral(rgb):
    continue
   all_saturated_colors.add(rgb.upper())
   try:
    w, h = in_(sh.width), in_(sh.height)
    if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and (
      (h < 0.18 and w > 3.0) or (w < 0.18 and h > 3.0)):
     findings["Coloured edge / accent stripe"].append(
      (idx, f"thin coloured bar {w:.1f}x{h:.2f} in, #{rgb}"))
   except Exception:
    pass

  n_body_paras = 0
  n_chars = 0
  for sh, tf in iter_text_frames(slide.shapes):
   txt = tf.text or ""
   n_chars += len(txt)
   is_title_shape = getattr(sh, "shape_id", None) == title_id
   flat = deaccent(txt).lower()

   n_em = txt.count(EMDASH)
   if n_em:
    findings["Em dashes"].append((idx, f"{n_em} occurrence(s)"))

   if any(EMOJI.match(c) and c not in TYPOGRAPHIE for c in txt):
    if profile == "blank" or is_title_shape:
     findings["Emoji in text"].append((idx, repr(txt[:30])))

   for rx, label in PLACEHOLDER:
    m = rx.search(txt)
    if m:
     findings["Placeholder / unsourced figure"].append(
      (idx, f"{label}: {m.group(0)!r}"))
     break

   if idx <= 2:
    for h in HOOKS:
     if h in flat:
      findings["Generic opening hook"].append((idx, repr(h)))
      break

   for b in BUZZWORDS:
    if b in flat:
     buzz_hits.append((idx, b))

   marque = FILIGRANE.search(deaccent(txt))
   if marque:
    findings["Generator watermark on a slide"].append(
     (idx, repr(marque.group(0)[:48])))

   paras = [p.text.strip() for p in tf.paragraphs if p.text.strip()]

   for p in paras:
    entetes = (GENERIC_HEADERS - HEADERS_IMPOSES
      if profile == "branded" else GENERIC_HEADERS)
    cle = deaccent(p).lower().strip(" :.-")
    if cle in entetes or (is_title_shape and cle in TITRES_ETIQUETTES):
     findings["Generic section header"].append((idx, repr(p[:30])))
     break

   for p in paras:
    letters = [c for c in p if c.isalpha()]
    if (len(p) <= 40 and len(letters) >= 3 and p == p.upper()
      and any(c.islower() for c in p.lower())
      and not is_title_shape):
     findings["All-caps 'eyebrow' label"].append((idx, repr(p[:34])))
     break

   if not is_title_shape and len(paras) >= 4:
    n_body_paras += len(paras)
    lens = [len(x) for x in paras]
    mean = statistics.mean(lens)
    if mean > 0 and (max(lens) - min(lens)) / mean < 0.25 and max(lens) > 20:
     findings["Uniform bullet rhythm"].append(
      (idx, f"{len(paras)} lines, lengths {lens}"))
   elif not is_title_shape:
    n_body_paras += len(paras)

   max_pt = 0.0
   fam_serif = fam_sans = False
   for r in iter_runs(tf):
    fn = (r.font.name or "").strip().lower()
    if fn:
     if fn in SERIF:
      fam_serif = True
     else:
      fam_sans = True
    try:
     if r.font.size is not None:
      max_pt = max(max_pt, r.font.size.pt)
    except Exception:
     pass

   if fam_serif and fam_sans:
    findings["Serif+sans mixed in one block (flourish)"].append(
     (idx, repr(txt[:40])))

   if is_title_shape or max_pt >= 20:
    for r in iter_runs(tf):
     fn = (r.font.name or "").strip().lower()
     if fn:
      title_fonts.add(fn)
      if fn in SERIF:
       findings["Serif title font (flourish risk)"].append(
        (idx, f"'{r.font.name}'"))
     if r.font.italic:
      findings["Italicised title fragment (flourish)"].append(
       (idx, repr((r.text or "")[:30])))

  t = title_txt.strip()
  if len(t) > 30 and ":" in t:
   head, _, tail = t.partition(":")
   if "," in tail and len(head.split()) <= 6:
    findings["Colon-formula title"].append((idx, repr(t[:52])))

  if n_body_paras:
   bullet_counts.append(n_body_paras)
  slide_chars.append(n_chars)

 if len(all_saturated_colors) > 4:
  findings["Palette sprawl (>4 accent colours)"].append(
   (0, f"{len(all_saturated_colors)} distinct: "
    + ", ".join('#' + c for c in sorted(all_saturated_colors))))

 if len(title_fonts) > 1:
  findings["Inconsistent title typeface"].append(
   (0, "fonts: " + ", ".join(sorted(title_fonts))))

 if len(title_lengths) >= 5 and cv(title_lengths) < 0.15:
  findings["Flat deck rhythm (title length)"].append(
   (0, f"{len(title_lengths)} titles, CV={cv(title_lengths):.2f}, "
    f"lengths {title_lengths[:10]}"))

 if len(slide_chars) >= 5 and cv(slide_chars) < 0.20:
  findings["Flat deck rhythm (text density)"].append(
   (0, f"CV={cv(slide_chars):.2f}, chars/slide {slide_chars[:10]}"))

 if len(bullet_counts) >= 5:
  mode_n = statistics.mode(bullet_counts)
  share = bullet_counts.count(mode_n) / len(bullet_counts)
  if share >= 0.7 and mode_n >= 3:
   findings["Flat deck rhythm (bullet count)"].append(
    (0, f"{share:.0%} of slides have {mode_n} body lines"))

 if len(buzz_hits) >= 4:
  uniq = sorted({b for _, b in buzz_hits})
  findings["Buzzword density"].append(
   (0, f"{len(buzz_hits)} occurrences: " + ", ".join(uniq[:8])))

 if profile == "branded":
  for k in list(findings):
   if k in AESTHETIC_ONLY:
    del findings[k]

 return prs, findings



FIXES = {
 "Uniform bullet rhythm": "Vary bullet length/structure; drop to two bullets or one sentence sometimes.",
 "Flat deck rhythm (title length)": "Let titles vary: some short and blunt, some a full sentence.",
 "Flat deck rhythm (text density)": "Make the argument slides denser and the transitions nearly empty.",
 "Flat deck rhythm (bullet count)": "Break the 3-or-4-bullets habit on at least a third of the deck.",
 "Placeholder / unsourced figure": "Replace with a real, sourced number, or state the gap explicitly.",
 "Generic opening hook": "Rewrite the opening in your own voice: the actual situation and decision.",
 "Colon-formula title": "Keep the message, drop the label+colon+balanced-clauses scaffolding.",
 "Em dashes": "Replace with commas, a sparing colon, parentheses, or two sentences.",
 "Buzzword density": "Cut to the claim; name the concrete thing.",
 "Generic section header": "Drop the header or make it carry the message.",
 "Emoji in text": "Remove emoji from professional decks unless the brand voice uses them.",
 "Generator watermark on a slide": "Remove the generator watermark before delivery.",
 "Generator trace in document properties": "Clear author/company/title fields before the deck leaves.",
 "Non-PowerPoint producer in app.xml": "Expected for a scripted build; clear it if the deck goes to a client.",
 "Hash-like media filenames": "Rename media files; hash names advertise a generated asset.",
 "Excessive slide masters (export artefact)": "Flatten unused masters/layouts left by the export.",
 "All-caps 'eyebrow' label": "Drop the ALL-CAPS mini-label; use whitespace and the heading itself.",
 "Coloured edge / accent stripe": "Remove edge stripes/bars; separate with whitespace or a subtle tint.",
 "Cream / warm-default background": "Choose a deliberate background, not the AI cream default.",
 "Palette sprawl (>4 accent colours)": "Cut to one dominant + 1-2 supports + one accent, used functionally.",
 "Serif+sans mixed in one block (flourish)": "Use one font family per text block; drop the italic-serif fragment.",
 "Serif title font (flourish risk)": "Use one consistent title treatment.",
 "Italicised title fragment (flourish)": "Remove the italic serif phrase tacked onto the title.",
 "Inconsistent title typeface": "Use a single title typeface across every slide.",
}

ORDER = [
 "Placeholder / unsourced figure",
 "Flat deck rhythm (title length)",
 "Flat deck rhythm (text density)",
 "Flat deck rhythm (bullet count)",
 "Uniform bullet rhythm",
 "Generic opening hook",
 "Colon-formula title",
 "Buzzword density",
 "Generic section header",
 "Em dashes",
 "Emoji in text",
 "Generator watermark on a slide",
 "Generator trace in document properties",
 "Hash-like media filenames",
 "Excessive slide masters (export artefact)",
 "Non-PowerPoint producer in app.xml",
 "All-caps 'eyebrow' label",
 "Coloured edge / accent stripe",
 "Cream / warm-default background",
 "Serif+sans mixed in one block (flourish)",
 "Serif title font (flourish risk)",
 "Italicised title fragment (flourish)",
 "Palette sprawl (>4 accent colours)",
 "Inconsistent title typeface",
]

MANUAL = """Not detectable by script - check these yourself:
  - Storyline: read the titles alone, in order. Do they make one argument?
  - Redundancy: any two slides making the same point?
  - Sourcing: does every figure have a traceable origin?
  - Icons and images: does each one carry meaning, or is it decoration?
  - Voice: do the first and last slides sound like the author?"""


def main():
 ap = argparse.ArgumentParser(description="Lint a .pptx for AI-slop tells.")
 ap.add_argument("deck")
 ap.add_argument("--profile", choices=["blank", "branded"], default="blank",
     help="branded = a house template applies; skip aesthetic checks")
 ap.add_argument("--verbose", action="store_true", help="show every occurrence")
 args = ap.parse_args()

 prs, findings = scan(args.deck, args.profile)
 limit = 10**6 if args.verbose else 12

 print("=" * 72)
 print(f"Anti-AI-slop lint - {args.deck}")
 print(f"{len(prs.slides)} slides scanned - profile: {args.profile}")
 if args.profile == "branded":
  print("aesthetic checks skipped (palette, typography, decoration): "
   "the charter owns those")
 print("=" * 72)

 total = 0
 for check in ORDER + [k for k in findings if k not in ORDER]:
  hits = findings.get(check)
  if not hits:
   continue
  total += len(hits)
  print(f"\n!  {check}  ({len(hits)})")
  print(f"   fix: {FIXES.get(check, '')}")
  for slide_no, detail in hits[:limit]:
   where = "deck" if slide_no == 0 else f"slide {slide_no}"
   print(f"     - {where}: {detail}")
  if len(hits) > limit:
   print(f"     ... and {len(hits) - limit} more")

 print("\n" + "-" * 72)
 if total == 0:
  print("No machine-detectable tells found.")
 else:
  n_slides = len({s for hs in findings.values() for s, _ in hs if s})
  print(f"{total} finding(s) across {n_slides} slide(s) "
   f"(plus deck-level items). Fix in the generator, then re-run.")
 print("-" * 72)
 print(MANUAL)


if __name__ == "__main__":
 main()
