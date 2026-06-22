#!/usr/bin/env python3
"""
Track B - Paso 1: construye el crosswalk E-14 <-> boletin por NOMBRE
(los codigos de depto/municipio difieren entre los dos sistemas).

Entrada: actas/xwalk_e14.json  (e14dep, depname, e14muni, muniname, mesas)
         ClickHouse escrutinio.boletin (niveles 2 y 3, con nombres)
Salida:  data/crosswalk.json   [{e14dep,e14muni,boletin_co,dep,muni,mesas_e14,mesas_bol}]

Uso: $env:CH_KEY="..."; python crosswalk_build.py
"""
import json, os, sys, unicodedata, re
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
E14 = os.path.join(ROOT, "actas", "xwalk_e14.json")
OUT = os.path.join(ROOT, "data", "crosswalk.json")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
if not KEY:
    sys.exit("Define CH_KEY")


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT TSV").encode(),
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return urlopen(req, timeout=60).read().decode("utf-8")


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.upper()
    s = re.sub(r"\(.*?\)", " ", s)          # quitar parentesis
    s = s.replace(".", " ").replace(",", " ").replace("-", " ")
    s = re.sub(r"\b(D|DE|DEL|LA|EL|LOS|LAS)\b", " ", s)  # palabras de enlace
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def main():
    e14 = json.load(open(E14, encoding="utf-8"))
    # boletin
    bol_dep = {}  # normname -> co
    for line in chq("SELECT co,name FROM escrutinio.boletin WHERE level=2").splitlines():
        co, name = line.split("\t")
        bol_dep[norm(name)] = co
    bol_muni = {}  # (depco, normmuni) -> (co, mesas)
    for line in chq("SELECT co,name,dept,metota FROM escrutinio.boletin WHERE level=3").splitlines():
        co, name, dept, metota = line.split("\t")
        bol_muni[(dept, norm(name))] = (co, int(metota))

    out, miss_dep, miss_muni = [], set(), []
    for e in e14:
        e14dep, depname, e14muni, muniname, mesas = e
        bdep = bol_dep.get(norm(depname))
        if not bdep:
            miss_dep.add(depname); continue
        key = (bdep, norm(muniname))
        bm = bol_muni.get(key)
        if not bm:
            miss_muni.append((depname, muniname)); continue
        out.append({"e14dep": e14dep, "e14muni": e14muni, "boletin_co": bm[0],
                    "dep": depname, "muni": muniname, "mesas_e14": mesas, "mesas_bol": bm[1]})

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"E-14 munis: {len(e14)} | emparejados: {len(out)} | sin match: {len(miss_muni)}")
    if miss_dep:
        print("Deptos sin match:", sorted(miss_dep))
    if miss_muni[:15]:
        print("Munis sin match (muestra):", miss_muni[:15])
    # discrepancias de conteo de mesas (E-14 vs boletin) - util por si solo
    diffs = [r for r in out if r["mesas_e14"] != r["mesas_bol"]]
    print(f"Municipios con #mesas E-14 != boletin: {len(diffs)} (muestra: {[(d['muni'],d['mesas_e14'],d['mesas_bol']) for d in diffs[:8]]})")
    print(f"Salida: {OUT}")


if __name__ == "__main__":
    main()
