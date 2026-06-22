#!/usr/bin/env python3
"""
Analiza sesgo direccional actas vs boletin para Cepeda (con candidatos 2-7 como control).
Solo municipios 100% cobertura (ya garantizado en la seleccion).
Uso: $env:CH_KEY="..."; python skew_analyze.py
"""
import json, os, glob
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(ROOT, "skew")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
CN = {1:"Cepeda",2:"C.Lopez",3:"Botero",4:"DeLaEspriella",5:"Lizcano",6:"UribeL.",7:"S.Macollins"}


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT JSON").encode(), headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return json.loads(urlopen(req, timeout=60).read())["data"]


def main():
    man = json.load(open(os.path.join(SK, "manifest.json"), encoding="utf-8"))
    reads = {}
    for f in glob.glob(os.path.join(SK, "reads", "*.json")):
        for r in json.load(open(f, encoding="utf-8")):
            reads[r["id"]] = r
    cos = [m["boletin_co"] for m in man]
    bol = {r["co"]: r for r in chq(f"SELECT co,{','.join('cand_'+str(i) for i in range(1,8))} FROM escrutinio.boletin WHERE co IN ({','.join(repr(c) for c in cos)})")}

    # por municipio
    rows = []
    nat_actas = {i: 0 for i in range(1, 8)}; nat_bol = {i: 0 for i in range(1, 8)}
    for m in man:
        co = m["boletin_co"]
        a = {i: 0 for i in range(1, 8)}
        for mid in m["mesas"]:
            r = reads.get(mid)
            if not r: continue
            for i in range(1, 8):
                a[i] += int(r.get(f"c{i}") or 0)
        b = bol[co]
        for i in range(1, 8):
            nat_actas[i] += a[i]; nat_bol[i] += int(b[f"cand_{i}"])
        rows.append({"muni": m["muni"], "dep": m["dep"], "actas_c1": a[1], "bol_c1": int(b["cand_1"]),
                     "d1": a[1] - int(b["cand_1"]), "deltas": {i: a[i] - int(b[f"cand_{i}"]) for i in range(1, 8)}})

    print(f"=== SESGO actas vs boletin · {len(rows)} municipios (100% cobertura), {sum(len(m['mesas']) for m in man)} mesas ===\n")
    print(f"{'Candidato':<14}{'Actas':>8}{'Boletin':>8}{'Δ':>7}{'Δ%':>7}  signo por municipio (a>b / a=b / a<b)")
    for i in range(1, 8):
        pos = sum(1 for r in rows if r['deltas'][i] > 0)
        eq = sum(1 for r in rows if r['deltas'][i] == 0)
        neg = sum(1 for r in rows if r['deltas'][i] < 0)
        d = nat_actas[i] - nat_bol[i]
        dp = 100 * d / nat_bol[i] if nat_bol[i] else 0
        star = "  <<< CEPEDA" if i == 1 else ""
        print(f"{CN[i]:<14}{nat_actas[i]:>8}{nat_bol[i]:>8}{d:>+7}{dp:>+6.1f}%   {pos:>3} / {eq:>2} / {neg:>3}{star}")

    print("\n=== Cepeda: delta por municipio (actas - boletin) ===")
    rows.sort(key=lambda r: r["d1"])
    for r in rows:
        bar = ("+" * r["d1"]) if r["d1"] > 0 else ("-" * (-r["d1"]))
        print(f"  {r['dep']:<16}{r['muni']:<20} actas {r['actas_c1']:>4}  bol {r['bol_c1']:>4}  Δ {r['d1']:>+4}  {bar}")

    # interpretacion
    p = sum(1 for r in rows if r['d1'] > 0); n = sum(1 for r in rows if r['d1'] < 0); e = len(rows) - p - n
    print(f"\nCepeda: actas>boletin en {p} municipios, igual en {e}, actas<boletin en {n}.")
    print("Si Cepeda se comporta como los controles (2-7), el desbalance es ruido de OCR/corte, no señal.")


if __name__ == "__main__":
    main()
