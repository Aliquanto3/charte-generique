#!/usr/bin/env python3
import sys, os, re, zipfile, tempfile, shutil
import xml.etree.ElementTree as ET

REL_ID_ATTRS = ("id", "embed", "link", "dm", "lo", "qs", "cs", "pict", "href")

def rels_path_for(part):
 d, b = os.path.dirname(part), os.path.basename(part)
 return os.path.join(d, "_rels", b + ".rels") if d else os.path.join("_rels", b + ".rels")

def _all_files():
 out = []
 for root, _, files in os.walk("."):
  for f in files:
   out.append(os.path.relpath(os.path.join(root, f), ".").replace(os.sep, "/"))
 return out

def _rels_files():
 return [p for p in _all_files() if p.endswith(".rels")]

def main(path):
 if not zipfile.is_zipfile(path):
  print(f"FAIL: {path} is not a valid zip/OOXML container"); return 1
 tmp = tempfile.mkdtemp(); problems, notes = [], []
 try:
  with zipfile.ZipFile(path) as z:
   z.extractall(tmp)
  os.chdir(tmp)
  for f in [p for p in _all_files() if p.endswith((".xml", ".rels"))]:
   try: ET.parse(f)
   except ET.ParseError as e: problems.append(f"[malformed XML] {f}: {e}")
  ct = open("[Content_Types].xml", encoding="utf-8").read()
  defaults = {m.lower() for m in re.findall(r'<Default Extension="([^"]+)"', ct)}
  overrides = set(re.findall(r'<Override PartName="([^"]+)"', ct))
  for p in _all_files():
   if p == "[Content_Types].xml": continue
   ext = p.rsplit(".", 1)[-1].lower() if "." in os.path.basename(p) else ""
   if ("/" + p) in overrides: continue
   if re.match(r"ppt/(slides|slideLayouts|slideMasters|notesSlides|charts)/[^/]+\.xml$", p):
    problems.append(f"[Content_Types] no <Override> for {p} (the xml <Default> is not enough -> repair)")
    continue
   if ext in defaults: continue
   problems.append(f"[Content_Types] part not declared: {p}")
  for relf in _rels_files():
   base = os.path.dirname(os.path.dirname(relf))
   txt = open(relf, encoding="utf-8").read()
   ids = re.findall(r'Id="([^"]+)"', txt)
   for dup in {i for i in ids if ids.count(i) > 1}:
    problems.append(f"[rels] duplicate relationship Id '{dup}' in {relf}")
   for tag in re.findall(r"<Relationship\b[^>]*>", txt):
    t = re.search(r'\bTarget="([^"]*)"', tag)
    if not t: continue
    tgt = t.group(1)
    if 'TargetMode="External"' in tag or tgt.startswith(("http://", "https://", "mailto:")): continue
    if tgt == "NULL":
     notes.append(f"[rels] Target=\"NULL\" in {relf} (lost linked picture, tolerated by PowerPoint)")
     continue
    resolved = tgt.lstrip("/") if tgt.startswith("/") else os.path.join(base, tgt)
    if not os.path.exists(os.path.normpath(resolved)):
     problems.append(f"[rels] MISSING target in {relf} -> {tgt}")
  for part in [p for p in _all_files() if p.endswith(".xml") and "/_rels/" not in p]:
   relf = rels_path_for(part)
   defined = set(re.findall(r'Id="([^"]+)"', open(relf, encoding="utf-8").read())) if os.path.exists(relf) else set()
   body = open(part, encoding="utf-8").read(); used = set()
   for attr in REL_ID_ATTRS:
    used |= set(re.findall(r'r:%s="([^"]+)"' % attr, body))
   missing = used - defined
   if missing:
    problems.append(f"[refs] {part} uses r:id(s) absent from its rels: {sorted(missing)}")
  for chart in [p for p in _all_files() if re.match(r"ppt/charts/chart\d+\.xml$", p)]:
   if not os.path.exists(rels_path_for(chart)):
    problems.append(f"[chart] {chart} has no _rels (likely over-pruned: colors/style/embeddings lost)")
  pres = "ppt/presentation.xml"
  if os.path.exists(pres):
   px = open(pres, encoding="utf-8").read()
   main_ids = re.findall(r'<p:sldId id="(\d+)"', px)
   sect_ids = re.findall(r'<p14:sldId id="(\d+)"', px)
   if sect_ids and main_ids != sect_ids:
    problems.append("[sections] presentation sldIdLst != p14 section list "
        f"(slide 'out of section' -> repair). main={main_ids} section={sect_ids}")
   for sl in [p for p in _all_files() if re.match(r"ppt/slides/slide\d+\.xml$", p)]:
    sx = open(sl, encoding="utf-8").read()
    sx = re.sub(r"<mc:Fallback\b.*?</mc:Fallback>", "", sx, flags=re.S)
    cids = re.findall(r'<p:cNvPr id="(\d+)"', sx)
    for dup in {c for c in cids if cids.count(c) > 1}:
     problems.append(f"[ids] duplicate cNvPr id '{dup}' in {sl}")
 finally:
  os.chdir("/"); shutil.rmtree(tmp, ignore_errors=True)
 print(f"== OOXML integrity report: {os.path.basename(path)} ==")
 for n in notes: print("  ~", n)
 if problems:
  print(f"FAIL — {len(problems)} problem(s):")
  for p in problems: print("  -", p)
  return 1
 print("PASS — no integrity problems found."); return 0

if __name__ == "__main__":
 if len(sys.argv) != 2:
  print("Usage: python validate_ooxml.py file.pptx|.docx|.xlsx"); sys.exit(2)
 sys.exit(main(os.path.abspath(sys.argv[1])))
