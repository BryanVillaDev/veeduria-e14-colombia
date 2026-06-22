#!/usr/bin/env python3
"""
Prueba de sesgo sistemático (Cepeda): selecciona municipios con 100% de cobertura
(actas E-14 == mesas boletín), pequeños, repartidos en muchos departamentos.
Renderiza la página 1 de sus mesas y arma manifest + lotes.
Uso: $env:CH_KEY="..."; python skew_select.py [maxPorDepto] [tamMax]
"""
import json, os, sys, fitz
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
ACTAS = os.path.join(ROOT, "actas")
INDEX = os.path.join(ACTAS, "allTransmissionCodes.json")
XW = os.path.join(ROOT, "data", "crosswalk.json")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
OUT = os.path.join(ROOT, "skew"); IMG = os.path.join(OUT, "img")
MAXDEP = int(sys.argv[1]) if len(sys.argv) > 1 else 1     # municipios por depto
SIZEMIN, SIZEMAX = 8, 22
DPI = 250


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT JSON").encode(),
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return json.loads(urlopen(req, timeout=60).read())["data"]


def pad(s, n): return str(s).zfill(n)


def main():
    os.makedirs(IMG, exist_ok=True)
    xw = json.load(open(XW, encoding="utf-8"))
    data = json.load(open(INDEX, encoding="utf-8"))["data"]
    # contar actas por (e14dep,e14muni)
    cnt = {}
    nodes_by = {}
    for b, v in data.items():
        for n in (v.get("nodes") or []):
            k = (n["idDepartmentCode"], pad(n["municipalityCode"], 3))
            cnt[k] = cnt.get(k, 0) + 1
            nodes_by.setdefault(k, []).append(n)
    # boletin por co
    bol = {r["co"]: r for r in chq("SELECT co,name,dept,metota,cand_1 FROM escrutinio.boletin WHERE level=3")}

    # candidatos 100% cobertura
    elig = []
    for r in xw:
        if r["boletin_co"].startswith("88"):
            continue
        k = (r["e14dep"], pad(r["e14muni"], 3))
        c = cnt.get(k, 0); b = bol.get(r["boletin_co"])
        if not b: continue
        if c == b["metota"] and SIZEMIN <= c <= SIZEMAX:
            elig.append((r, k, c, b))

    # repartir por departamento
    elig.sort(key=lambda x: x[2])  # por tamaño asc
    perdep = {}
    sel = []
    for (r, k, c, b) in elig:
        d = r["dep"]
        if perdep.get(d, 0) >= MAXDEP:
            continue
        perdep[d] = perdep.get(d, 0) + 1
        sel.append((r, k, c, b))

    # render pagina 1
    manifest = []
    total = 0
    for (r, k, c, b) in sel:
        rec = {"boletin_co": r["boletin_co"], "dep": r["dep"], "muni": r["muni"],
               "metota": c, "cepeda_bol": b["cand_1"], "mesas": []}
        for n in nodes_by[k]:
            pdf = os.path.join(ACTAS, n["idDepartmentCode"], pad(n["municipalityCode"], 3), pad(n["idZoneCode"], 3),
                               pad(n["standCode"], 2), pad(n["numberStand"], 3), n["expectedName"])
            mid = n["idTransmissionCode"]
            if os.path.exists(pdf):
                doc = fitz.open(pdf)
                doc.load_page(0).get_pixmap(dpi=DPI, colorspace=fitz.csGRAY).save(os.path.join(IMG, f"{mid}_p1.png"))
                doc.close()
                rec["mesas"].append(mid); total += 1
        manifest.append(rec)

    json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Municipios seleccionados: {len(sel)} en {len(perdep)} departamentos | mesas (pág1): {total}")
    ids = [m for rec in manifest for m in rec["mesas"]]
    print("\n=== LOTES (18) ===")
    for i in range(0, len(ids), 18):
        print(" ".join(ids[i:i+18]))


if __name__ == "__main__":
    main()
