#!/usr/bin/env python3
"""Montaje de celdas de Cepeda (cand 1) de varias mesas con su valor OCR, para verificacion humana."""
import json, os, glob
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(ROOT, "dept", "SAN ANDRES")
p1 = {}
for f in glob.glob(os.path.join(DD, "reads", "*.json")):
    for r in json.load(open(f, encoding="utf-8")):
        p1[r["id"]] = int(r["candidatos"].get("1") or 0)
p2 = {}
for f in glob.glob(os.path.join(DD, "reads2", "*.json")):
    for r in json.load(open(f, encoding="utf-8")):
        p2[r["id"]] = int(r.get("c1") or 0)

ids = sorted(p2.keys(), key=lambda i: -p1.get(i, 0))[:14]  # 14 con mayor Cepeda

cells = []
for i in ids:
    png = os.path.join(DD, "img", f"{i}_p1.png")
    if not os.path.exists(png): continue
    im = Image.open(png).convert("RGB"); W, H = im.size
    y0, y1 = int(0.378*H), int(0.452*H); x0, x1 = int(0.66*W), int(0.99*W)
    c = im.crop((x0, y0, x1, y1))
    tw = 560; sc = tw / c.width
    c = c.resize((tw, int(c.height*sc)), Image.LANCZOS)
    cells.append((i, c))

pad = 8; lblw = 230
rowh = max(c.height for _, c in cells) + pad
mont = Image.new("RGB", (lblw + 560 + pad*3, rowh*len(cells)+pad), (255,255,255))
d = ImageDraw.Draw(mont)
for idx, (i, c) in enumerate(cells):
    y = idx*rowh + pad
    d.text((6, y+10), f"{i}", fill=(0,0,0))
    d.text((6, y+30), f"OCR1={p1.get(i)}", fill=(200,0,0))
    d.text((6, y+48), f"OCR2={p2.get(i)}", fill=(0,0,200))
    mont.paste(c, (lblw, y))
    d.line([(0,y+rowh-4),(mont.width,y+rowh-4)], fill=(200,200,200))
out = os.path.join(DD, "img", "_montage_cepeda.png")
mont.save(out)
print(out)
