#!/usr/bin/env python3
"""
Analisis zonas de conflicto (municipios PDET, dato oficial datos.gov.co) vs resto.
Quien se beneficia (sobre-rendimiento) y donde sobre-rinde De la Espriella.
Uso: $env:CH_KEY="..."; python pdet_analyze.py
"""
import json, os, unicodedata
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
CN = {1:"Cepeda",2:"C.Lopez",3:"Botero",4:"De la Espriella",5:"Lizcano",6:"Uribe Londono",
      7:"S.Macollins",8:"Barreras",9:"Caicedo",10:"Matamoros",11:"Valencia",12:"Fajardo",13:"Murillo"}


def nrm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper()
    for a, b in [("(", " "), (")", " "), (".", " "), (",", " "), ("-", " ")]:
        s = s.replace(a, b)
    return " ".join(s.split())


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT JSON").encode(), headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return json.loads(urlopen(req, timeout=60).read())["data"]


def main():
    pdet = json.load(open(os.path.join(ROOT, "data", "pdet.json"), encoding="utf-8"))
    pdet_key = {}   # (deptnorm, muninorm) -> subregion
    for r in pdet:
        pdet_key[(nrm(r["nom_depto"]), nrm(r["nom_muni"]))] = r["nom_subreg"]

    # dept code -> name
    depname = {r["co"]: r["name"] for r in chq("SELECT co,name FROM escrutinio.boletin WHERE level=2")}
    cols = ",".join(f"cand_{i}" for i in range(1, 14))
    munis = chq(f"SELECT co,name,dept,{cols},votval FROM escrutinio.boletin WHERE level=3")

    pdet_agg = {i: 0 for i in range(1, 14)}; nat_agg = {i: 0 for i in range(1, 14)}
    pdet_sub = {}   # subregion -> {cand sums, total}
    matched = 0
    for m in munis:
        dn = nrm(depname.get(m["dept"], ""))
        k = (dn, nrm(m["name"]))
        for i in range(1, 14):
            nat_agg[i] += int(m[f"cand_{i}"])
        if k in pdet_key:
            matched += 1
            sub = pdet_key[k]
            s = pdet_sub.setdefault(sub, {i: 0 for i in range(1, 14)})
            for i in range(1, 14):
                pdet_agg[i] += int(m[f"cand_{i}"]); s[i] += int(m[f"cand_{i}"])

    tot_pdet = sum(pdet_agg.values()); tot_nat = sum(nat_agg.values())
    print(f"Municipios PDET emparejados: {matched}/170 | votos a candidatos en PDET: {tot_pdet:,}")
    print(f"\n{'Candidato':<16}{'%PDET':>8}{'%Nac':>8}{'ratio':>7}  (ratio>1 = se beneficia en conflicto)")
    rows = []
    for i in range(1, 14):
        sp = 100 * pdet_agg[i] / tot_pdet; sn = 100 * nat_agg[i] / tot_nat
        ratio = sp / sn if sn else 0
        rows.append((i, sp, sn, ratio))
    for i, sp, sn, ratio in sorted(rows, key=lambda x: -x[3]):
        flag = "  <<<" if ratio > 1.15 else ("  (-)" if ratio < 0.85 else "")
        print(f"{CN[i]:<16}{sp:>7.1f}%{sn:>7.1f}%{ratio:>7.2f}{flag}")

    print(f"\nGanador agregado en zonas PDET: {CN[max(pdet_agg, key=pdet_agg.get)]} ({pdet_agg[max(pdet_agg,key=pdet_agg.get)]:,} votos)")

    # De la Espriella por subregion
    print(f"\n=== De la Espriella (cand 4) por subregión PDET ===")
    print(f"{'Subregión':<38}{'%Espriella':>11}{'%Cepeda':>10}{'ganador':>16}")
    subrows = []
    for sub, s in pdet_sub.items():
        t = sum(s.values())
        if not t: continue
        pe = 100 * s[4] / t; pc = 100 * s[1] / t
        win = CN[max(s, key=s.get)]
        subrows.append((sub, pe, pc, win, t))
    for sub, pe, pc, win, t in sorted(subrows, key=lambda x: -x[1]):
        print(f"  {sub:<36}{pe:>9.1f}%{pc:>9.1f}%   {win:<14}")


if __name__ == "__main__":
    main()
