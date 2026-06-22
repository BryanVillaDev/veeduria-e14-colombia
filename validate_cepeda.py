#!/usr/bin/env python3
"""
Valida Cepeda en San Andres ciudad (56001) por CONSENSO de 2 lecturas independientes.
- pass1: dept/SAN ANDRES/reads/*.json  (lectura completa, candidatos['1'])
- pass2: dept/SAN ANDRES/reads2/*.json (2a lectura pagina 1, c1)
Genera zoom de cada celda en disputa para confirmacion humana.
"""
import json, os, glob
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(ROOT, "dept", "SAN ANDRES")
OFICIAL_CEPEDA = 7346  # boletin 56001

p1 = {}
for f in glob.glob(os.path.join(DD, "reads", "*.json")):
    for r in json.load(open(f, encoding="utf-8")):
        p1[r["id"]] = int(r["candidatos"].get("1") or 0)
p2 = {}
for f in glob.glob(os.path.join(DD, "reads2", "*.json")):
    for r in json.load(open(f, encoding="utf-8")):
        p2[r["id"]] = int(r.get("c1") or 0)

ids = sorted(p2.keys())  # 142 ciudad
agree_sum = 0
disputes = []
for i in ids:
    a, b = p1.get(i), p2.get(i)
    if a == b:
        agree_sum += a
    else:
        disputes.append((i, a, b))

lo = agree_sum + sum(min(a, b) for _, a, b in disputes)
hi = agree_sum + sum(max(a, b) for _, a, b in disputes)
print(f"Mesas: {len(ids)} | coinciden: {len(ids)-len(disputes)} | en disputa: {len(disputes)}")
print(f"Cepeda suma de celdas que SÍ coinciden: {agree_sum}")
print(f"Rango posible del total Cepeda (segun disputas): [{lo} .. {hi}]")
print(f"Oficial boletin Cepeda 56001: {OFICIAL_CEPEDA}")
inside = lo <= OFICIAL_CEPEDA <= hi
print(f">>> El oficial {OFICIAL_CEPEDA} {'CAE DENTRO' if inside else 'QUEDA FUERA'} del rango -> {'consistente con error de OCR' if inside else 'POSIBLE discrepancia real, revisar'}")

# generar zoom de disputas
def zoom(mesa_id):
    png = os.path.join(DD, "img", f"{mesa_id}_p1.png")
    if not os.path.exists(png): return ""
    im = Image.open(png).convert("RGB"); W, H = im.size
    y0, y1 = 0.375 * H, 0.463 * H; x0, x1 = 0.66 * W, 0.97 * W
    mx, my = 0.04 * W, 0.02 * H
    c = im.crop((int(x0-mx), int(max(0, y0-my)), int(min(W, x1+mx)), int(min(H, y1+my))))
    s = max(1, int(900 / c.width)); c = c.resize((c.width*s, c.height*s), Image.LANCZOS)
    out = os.path.join(DD, "img", f"{mesa_id}_cepeda_zoom.png")
    c.save(out); return out

print("\n=== CELDAS DE CEPEDA EN DISPUTA (a confirmar a ojo) ===")
disputes.sort(key=lambda d: -abs(d[1]-d[2]))
for i, a, b in disputes:
    z = zoom(i)
    print(f"  mesa {i}: lectura1={a}  lectura2={b}  (dif {abs(a-b)})  -> {os.path.relpath(z,ROOT)}")
