#!/usr/bin/env python3
"""
Track B escala - agrega OCR (1 pasada) por municipio, cruza vs boletin y carga a ClickHouse.
Tambien hace chequeo interno de sumas por mesa (sin 2a lectura) para marcar dudosas.
Uso: $env:CH_KEY="..."; python dept_aggregate.py "SAN ANDRES"
"""
import json, os, sys, unicodedata
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
if not KEY: sys.exit("Define CH_KEY")
CN = {1:"Cepeda",2:"C.Lopez",3:"Botero",4:"De la Espriella",5:"Lizcano",6:"Uribe Londono",
      7:"S.Macollins",8:"Barreras",9:"Caicedo",10:"Matamoros",11:"Valencia",12:"Fajardo",13:"Murillo"}


def nrm(s): return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().strip()
def ch(body, query=None):
    url = CH + ("?query=" + query if query else "")
    req = Request(url, data=body.encode() if isinstance(body, str) else body,
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return urlopen(req, timeout=60).read().decode("utf-8", "replace")
def i0(x): return int(x) if x not in (None, "") else 0


def main():
    dept = sys.argv[1] if len(sys.argv) > 1 else "SAN ANDRES"
    DD = os.path.join(ROOT, "dept", nrm(dept))
    man = json.load(open(os.path.join(DD, "manifest.json"), encoding="utf-8"))
    # cargar todas las lecturas
    reads = {}
    rdir = os.path.join(DD, "reads")
    for fn in os.listdir(rdir):
        if fn.endswith(".json"):
            for r in json.load(open(os.path.join(rdir, fn), encoding="utf-8")):
                reads[r["id"]] = r

    cruce_rows, dud_rows = [], []
    summary = []
    for mu in man["municipios"]:
        co = mu["boletin_co"]; off = mu["official"]
        agg = {i: 0 for i in range(1, 14)}; an = ab = 0
        nread = 0
        for mes in mu["mesas"]:
            r = reads.get(mes["id"])
            if not r:
                continue
            nread += 1
            for i in range(1, 14):
                agg[i] += i0(r["candidatos"].get(str(i)))
            an += i0(r.get("nulos")); ab += i0(r.get("blanco"))
            # chequeo interno de suma
            scal = sum(i0(r["candidatos"].get(str(i))) for i in range(1, 14)) + i0(r.get("blanco")) + i0(r.get("nulos")) + i0(r.get("no_marcados"))
            se = r.get("suma_total_escrita"); tv = r.get("total_votantes_e11")
            bad = (se is not None and scal != se) or (tv is not None and scal != tv)
            if bad:
                page = "p1"
                img = f"dept/{nrm(dept)}/img/{mes['id']}_p1.png"
                dud_rows.append({"boletin_co": co, "dep": dept, "muni": mu["muni"], "mesa_id": mes["id"],
                                 "zona": mes["zona"], "puesto": mes["puesto"], "mesa": mes["mesa"],
                                 "campo": "sumatoria", "candidato": 0, "nombre": "SUMA",
                                 "lecturaA": scal, "lecturaB": (se if se is not None else (tv or 0)),
                                 "sugerido": (tv or se or 0), "img": img})
        # filas cruce por candidato
        absd = 0
        for i in range(1, 14):
            d = agg[i] - i0(off["cand"].get(str(i))); absd += abs(d)
            cruce_rows.append({"boletin_co": co, "dep": dept, "muni": mu["muni"], "kind": "cand",
                               "candidato": i, "nombre": CN[i], "ocr": agg[i],
                               "boletin": i0(off["cand"].get(str(i))), "delta": d,
                               "status": "cuadra" if d == 0 else "brecha"})
        for nm, ov, bv in [("Nulos", an, i0(off.get("votnul"))), ("Blancos", ab, i0(off.get("votblan")))]:
            cruce_rows.append({"boletin_co": co, "dep": dept, "muni": mu["muni"], "kind": nm.lower(),
                               "candidato": 0, "nombre": nm, "ocr": ov, "boletin": bv, "delta": ov - bv,
                               "status": "cuadra" if ov == bv else "brecha"})
        summary.append((mu["muni"], nread, len(mu["mesas"]), absd, len([d for d in dud_rows if d["boletin_co"] == co])))

    # cargar (reemplazar estos municipios)
    cos = [mu["boletin_co"] for mu in man["municipios"]]
    inlist = ",".join(repr(c) for c in cos)
    ch(f"ALTER TABLE escrutinio.cruce DELETE WHERE boletin_co IN ({inlist})")
    ch(f"ALTER TABLE escrutinio.dudosas DELETE WHERE boletin_co IN ({inlist})")
    if cruce_rows:
        ch("\n".join(json.dumps(r, ensure_ascii=False) for r in cruce_rows), query="INSERT%20INTO%20escrutinio.cruce%20FORMAT%20JSONEachRow")
    if dud_rows:
        ch("\n".join(json.dumps(r, ensure_ascii=False) for r in dud_rows), query="INSERT%20INTO%20escrutinio.dudosas%20FORMAT%20JSONEachRow")

    print(f"=== {dept} cargado ===")
    print(f"{'Municipio':<16}{'leidas':>7}{'mesas':>7}{'sum|Δ|':>8}{'dudosas':>9}")
    for s in summary:
        print(f"  {s[0]:<14}{s[1]:>7}{s[2]:>7}{s[3]:>8}{s[4]:>9}")
    print(f"cruce: {len(cruce_rows)} filas | dudosas(sum-check): {len(dud_rows)} mesas")


if __name__ == "__main__":
    main()
