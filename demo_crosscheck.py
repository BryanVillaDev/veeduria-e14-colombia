#!/usr/bin/env python3
"""
Track B - cruce: consenso de 2 lecturas OCR -> agregado por municipio -> vs boletin.
Uso: python demo_crosscheck.py 27115
"""
import json, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
co = sys.argv[1] if len(sys.argv) > 1 else "27115"
D = os.path.join(ROOT, "demo", co)
CN = {1:"Cepeda",2:"C.Lopez",3:"Botero",4:"DeLaEspriella",5:"Lizcano",6:"UribeL.",7:"S.Macollins",
      8:"Barreras",9:"Caicedo",10:"Matamoros",11:"Valencia",12:"Fajardo",13:"Murillo"}

A = {r["id"]: r for r in json.load(open(os.path.join(D, "readA.json"), encoding="utf-8"))}
B = {r["id"]: r for r in json.load(open(os.path.join(D, "readB.json"), encoding="utf-8"))}
man = json.load(open(os.path.join(D, "manifest.json"), encoding="utf-8"))
off = man["official"]

# consenso por campo
disagree = []
agg = {i: 0 for i in range(1, 14)}
agg_nulos = agg_blanco = 0
for mid in A:
    a, b = A[mid], B[mid]
    for i in range(1, 14):
        va, vb = a["candidatos"][str(i)], b["candidatos"][str(i)]
        if va != vb:
            disagree.append((mid, CN[i], va, vb))
        agg[i] += va  # usamos pasada A como base; los desacuerdos quedan marcados
    if a.get("nulos") != b.get("nulos"):
        disagree.append((mid, "NULOS", a.get("nulos"), b.get("nulos")))
    if a.get("no_marcados") != b.get("no_marcados"):
        disagree.append((mid, "NO_MARCADOS", a.get("no_marcados"), b.get("no_marcados")))
    agg_nulos += a.get("nulos") or 0
    agg_blanco += a.get("blanco") or 0

print(f"=== CRUCE OCR vs BOLETIN — {man['dep']} / {man['muni']} ({man['mesas_count']} mesas) ===\n")
print(f"{'Candidato':<14}{'OCR':>7}{'Boletin':>9}{'Dif':>6}")
tot_ocr = tot_off = 0
for i in range(1, 14):
    o = off["cand"][str(i)]
    d = agg[i] - o
    tot_ocr += agg[i]; tot_off += o
    flag = "" if d == 0 else ("  <<<" if abs(d) > 3 else "  ~")
    print(f"{CN[i]:<14}{agg[i]:>7}{o:>9}{d:>+6}{flag}")
print(f"{'-'*36}")
print(f"{'TOTAL cand':<14}{tot_ocr:>7}{tot_off:>9}{tot_ocr-tot_off:>+6}")
print(f"{'Nulos':<14}{agg_nulos:>7}{off['votnul']:>9}{agg_nulos-off['votnul']:>+6}")
print(f"{'Blancos':<14}{agg_blanco:>7}{off['votblan']:>9}{agg_blanco-off['votblan']:>+6}")

print(f"\n=== Desacuerdos entre las 2 lecturas (a 3a lectura/humano): {len(disagree)} ===")
for d in disagree:
    print(f"  mesa {d[0]} · {d[1]}: A={d[2]} vs B={d[3]}")

exact = sum(1 for i in range(1, 14) if agg[i] == off["cand"][str(i)])
print(f"\nCandidatos que cuadran EXACTO con boletin: {exact}/13")
