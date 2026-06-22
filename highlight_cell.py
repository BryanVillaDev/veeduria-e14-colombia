#!/usr/bin/env python3
"""
Resalta una celda de votacion dudosa en un acta E-14 y genera un zoom legible.

Uso:
    python highlight_cell.py <png_pagina> <num_candidato 1-13> [etiqueta]

- Candidatos 1-7 estan en la pagina 1; 8-13 en la pagina 2.
- Genera <png>_hl.png (pagina completa con recuadro rojo) y <png>_zoom.png (acercamiento).
Las coordenadas son aproximadas al formato fijo del E-14 (suficiente para ubicar la celda).
"""
import sys, os
from PIL import Image, ImageDraw

png = sys.argv[1]
cand = int(sys.argv[2])
label = sys.argv[3] if len(sys.argv) > 3 else f"cand {cand}"

im = Image.open(png).convert("RGB")
W, H = im.size

# Fracciones verticales aproximadas de cada fila de candidato
# Pagina 1: candidatos 1..7 ; Pagina 2: candidatos 8..13
if cand <= 7:
    i = cand - 1
    top0, rowh = 0.375, 0.088          # inicio filas y alto por fila (pag 1)
else:
    i = cand - 8
    top0, rowh = 0.205, 0.083          # inicio filas (pag 2)
y0 = (top0 + i * rowh) * H
y1 = (top0 + (i + 1) * rowh) * H
# Columna VOTACION (derecha)
x0, x1 = 0.66 * W, 0.97 * W

# pagina completa con recuadro
full = im.copy()
d = ImageDraw.Draw(full)
for w in range(4):
    d.rectangle([x0 - w, y0 - w, x1 + w, y1 + w], outline=(230, 30, 30))
d.text((x0, max(0, y0 - 18)), label, fill=(230, 30, 30))
out_full = png.replace(".png", "_hl.png")
full.save(out_full)

# zoom de la celda (con margen) y escalado
mx, my = 0.04 * W, 0.02 * H
crop = im.crop((int(x0 - mx), int(max(0, y0 - my)), int(min(W, x1 + mx)), int(min(H, y1 + my))))
scale = max(1, int(900 / crop.width))
crop = crop.resize((crop.width * scale, crop.height * scale), Image.LANCZOS)
out_zoom = png.replace(".png", "_zoom.png")
crop.save(out_zoom)

print("pagina:", out_full)
print("zoom  :", out_zoom)
