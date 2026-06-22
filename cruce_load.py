#!/usr/bin/env python3
"""
Track B - carga el cruce E-14<->boletin y las celdas dudosas a ClickHouse,
y genera los zoom de cada celda dudosa para el visor del panel.

Tablas:
  escrutinio.cruce    (por municipio/candidato: ocr vs boletin, delta, status)
  escrutinio.dudosas  (celdas en duda: lecturaA/B, sugerido por reconciliacion, img)

Uso: $env:CH_KEY="..."; python cruce_load.py 27115
"""
import json, os, sys
from urllib.request import Request, urlopen
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
co = sys.argv[1] if len(sys.argv) > 1 else "27115"
D = os.path.join(ROOT, "demo", co)
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
if not KEY: sys.exit("Define CH_KEY")
CN = {1:"Cepeda",2:"C.Lopez",3:"Botero",4:"De la Espriella",5:"Lizcano",6:"Uribe Londono",
      7:"S.Macollins",8:"Barreras",9:"Caicedo",10:"Matamoros",11:"Valencia",12:"Fajardo",13:"Murillo"}


def ch(body, query=None):
    url = CH + ("?query=" + query if query else "")
    req = Request(url, data=body.encode() if isinstance(body, str) else body,
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return urlopen(req, timeout=60).read().decode("utf-8", "replace")


def make_zoom(mesa_id, cand):
    page = 1 if cand <= 7 else 2
    png = os.path.join(D, "img", f"{mesa_id}_p{page}.png")
    if not os.path.exists(png):
        return ""
    im = Image.open(png).convert("RGB"); W, H = im.size
    if cand <= 7:
        i = cand - 1; top0, rowh = 0.375, 0.088
    else:
        i = cand - 8; top0, rowh = 0.205, 0.083
    y0 = (top0 + i * rowh) * H; y1 = (top0 + (i + 1) * rowh) * H
    x0, x1 = 0.66 * W, 0.97 * W
    mx, my = 0.04 * W, 0.02 * H
    crop = im.crop((int(x0 - mx), int(max(0, y0 - my)), int(min(W, x1 + mx)), int(min(H, y1 + my))))
    scale = max(1, int(900 / crop.width))
    crop = crop.resize((crop.width * scale, crop.height * scale), Image.LANCZOS)
    out = os.path.join(D, "img", f"{mesa_id}_c{cand}_zoom.png")
    crop.save(out)
    return os.path.relpath(out, ROOT).replace("\\", "/")


def main():
    man = json.load(open(os.path.join(D, "manifest.json"), encoding="utf-8"))
    off = man["official"]
    A = {r["id"]: r for r in json.load(open(os.path.join(D, "readA.json"), encoding="utf-8"))}
    B = {r["id"]: r for r in json.load(open(os.path.join(D, "readB.json"), encoding="utf-8"))}
    meta = {m["id"]: m for m in man["mesas"]}
    dep, muni = man["dep"], man["muni"]

    # agregados (base A) y celdas dudosas por candidato
    agg = {i: 0 for i in range(1, 14)}
    dudosas_cand = {i: [] for i in range(1, 14)}  # mesas con A!=B
    agreed = {i: 0 for i in range(1, 14)}          # suma de mesas donde A==B
    for mid in A:
        for i in range(1, 14):
            va = A[mid]["candidatos"][str(i)]; vb = B[mid]["candidatos"][str(i)]
            agg[i] += va
            if va == vb:
                agreed[i] += va
            else:
                dudosas_cand[i].append((mid, va, vb))
    agg_nulos = sum((A[m].get("nulos") or 0) for m in A)
    agg_blanco = sum((A[m].get("blanco") or 0) for m in A)

    # filas cruce
    cruce_rows = []
    for i in range(1, 14):
        d = agg[i] - off["cand"][str(i)]
        st = "cuadra" if d == 0 else ("dudosa" if dudosas_cand[i] else "brecha")
        cruce_rows.append({"boletin_co": co, "dep": dep, "muni": muni, "kind": "cand",
                           "candidato": i, "nombre": CN[i], "ocr": agg[i],
                           "boletin": off["cand"][str(i)], "delta": d, "status": st})
    for nm, ov, bv in [("Nulos", agg_nulos, off["votnul"]), ("Blancos", agg_blanco, off["votblan"])]:
        d = ov - bv
        cruce_rows.append({"boletin_co": co, "dep": dep, "muni": muni, "kind": nm.lower(),
                           "candidato": 0, "nombre": nm, "ocr": ov, "boletin": bv, "delta": d,
                           "status": "cuadra" if d == 0 else "brecha"})

    # filas dudosas + zoom + sugerido (reconciliado con boletin si hay 1 sola dudosa)
    dud_rows = []
    for i in range(1, 14):
        ds = dudosas_cand[i]
        sugerido = (off["cand"][str(i)] - agreed[i]) if len(ds) == 1 else -1
        for (mid, va, vb) in ds:
            mm = meta.get(mid, {})
            img = make_zoom(mid, i)
            dud_rows.append({"boletin_co": co, "dep": dep, "muni": muni, "mesa_id": mid,
                             "zona": mm.get("zona", ""), "puesto": mm.get("puesto", ""), "mesa": mm.get("mesa", ""),
                             "campo": "candidato", "candidato": i, "nombre": CN[i],
                             "lecturaA": va, "lecturaB": vb, "sugerido": sugerido, "img": img})

    # DDL
    ch("CREATE DATABASE IF NOT EXISTS escrutinio")
    ch("""CREATE TABLE IF NOT EXISTS escrutinio.cruce (boletin_co String, dep String, muni String,
          kind String, candidato Int8, nombre String, ocr Int64, boletin Int64, delta Int64, status String)
          ENGINE=MergeTree ORDER BY (boletin_co, candidato)""")
    ch("""CREATE TABLE IF NOT EXISTS escrutinio.dudosas (boletin_co String, dep String, muni String,
          mesa_id String, zona String, puesto String, mesa String, campo String, candidato Int8, nombre String,
          lecturaA Int64, lecturaB Int64, sugerido Int64, img String) ENGINE=MergeTree ORDER BY (boletin_co, mesa_id, candidato)""")
    # limpiar este municipio e insertar
    ch(f"ALTER TABLE escrutinio.cruce DELETE WHERE boletin_co='{co}'")
    ch(f"ALTER TABLE escrutinio.dudosas DELETE WHERE boletin_co='{co}'")
    if cruce_rows:
        ch("\n".join(json.dumps(r, ensure_ascii=False) for r in cruce_rows),
           query="INSERT%20INTO%20escrutinio.cruce%20FORMAT%20JSONEachRow")
    if dud_rows:
        ch("\n".join(json.dumps(r, ensure_ascii=False) for r in dud_rows),
           query="INSERT%20INTO%20escrutinio.dudosas%20FORMAT%20JSONEachRow")

    print(f"Municipio {dep}/{muni} ({co}) cargado.")
    print(f"  cruce: {len(cruce_rows)} filas | dudosas: {len(dud_rows)} celdas")
    for r in dud_rows:
        print(f"   mesa {r['mesa_id']} {r['nombre']}: A={r['lecturaA']} B={r['lecturaB']} -> sugerido {r['sugerido']}  img={r['img']}")


if __name__ == "__main__":
    main()
