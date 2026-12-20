#!/usr/bin/env python3
import argparse
import json
import os

from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("source")
p.add_argument("--sortie")
p.add_argument("--cote-max", type=int, default=1920)
p.add_argument("--qualite", type=int, default=85)
a = p.parse_args()

image = Image.open(a.source)
if image.mode in ("RGBA", "LA", "P"):
 image = image.convert("RGBA")
 fond = Image.new("RGB", image.size, (255, 255, 255))
 fond.paste(image, mask=image.split()[-1])
 image = fond
else:
 image = image.convert("RGB")
image.thumbnail((a.cote_max, a.cote_max))
base = os.path.splitext(os.path.basename(a.source))[0]
sortie = os.path.expanduser(a.sortie) if a.sortie else os.path.join(os.getcwd(), base + ".jpg")
os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
image.save(sortie, "JPEG", quality=a.qualite, optimize=True)
print(json.dumps({"image": os.path.abspath(sortie), "dimensions": list(image.size),
    "octets_avant": os.path.getsize(a.source), "octets_apres": os.path.getsize(sortie)},
    ensure_ascii=False))
