#!/usr/bin/env python3
"""
PoC Fase 2 - Paso C: verificador de sumatorias.
Lee poc/extractions.json (salida del lector de vision) + poc/manifest.json
y aplica los chequeos de auditoria. Genera poc/reporte.csv y resumen por consola.

Chequeos:
  A. suma_calculada (13 cand + blanco + nulos + no_marcados) == suma_total_escrita
  B. suma_total_escrita == total_votos_urna
  C. total_votos_urna == total_votantes_e11
"""
import json, os, csv

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "poc")

CAND = [str(i) for i in range(1, 14)]


def num(x):
    """convierte a int; *, -, vacio, None => 0 ; devuelve (valor, era_nulo)"""
    if x is None:
        return 0, True
    if isinstance(x, (int, float)):
        return int(x), False
    s = str(x).strip()
    if s == "" or s in {"*", "-", "**", "--", "***", "---"}:
        return 0, True
    s2 = s.replace("*", "").replace("-", "").replace(" ", "")
    if s2 == "":
        return 0, True
    try:
        return int(s2), False
    except ValueError:
        return 0, True


def main():
    ext = {e["id"]: e for e in json.load(open(os.path.join(OUT, "extractions.json"), encoding="utf-8"))}
    man = {m["id"]: m for m in json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))}

    rows = []
    anomalias = []
    no_audit = []
    ok = 0
    for mid, m in man.items():
        e = ext.get(mid)
        r = {"id": mid, "dep": m["dep"], "mun": m["mun"], "zona": m["zona"],
             "puesto": m["puesto"], "mesa": m["mesa"], "status": m["status"]}
        if not e:
            r["resultado"] = "SIN_LECTURA"
            no_audit.append(r); rows.append(r); continue

        cand_vals = [num(e.get("candidatos", {}).get(c))[0] for c in CAND]
        blanco = num(e.get("blanco"))[0]
        nulos = num(e.get("nulos"))[0]
        no_marc = num(e.get("no_marcados"))[0]
        suma_calc = sum(cand_vals) + blanco + nulos + no_marc
        suma_escrita = e.get("suma_total_escrita")
        urna = e.get("total_votos_urna")
        e11 = e.get("total_votantes_e11")

        r["suma_calc"] = suma_calc
        r["suma_escrita"] = suma_escrita
        r["urna"] = urna
        r["e11"] = e11
        r["legibilidad"] = e.get("legibilidad", "?")
        enm = e.get("enmendaduras") or []
        r["enmendaduras"] = "; ".join(f"{x.get('campo','')}:{x.get('desc','')}" for x in enm) if enm else ""

        # acta parcial / pagina 2 no digitalizada => no auditable a fondo
        pages_seen = e.get("pages_seen")
        if m["status"] != "status11" or suma_escrita is None:
            r["resultado"] = "NO_AUDITABLE (parcial / sin totales)"
            no_audit.append(r); rows.append(r); continue

        flags = []
        A = (suma_calc == suma_escrita)
        B = (suma_escrita == urna) if urna is not None else None
        C = (urna == e11) if (urna is not None and e11 is not None) else None
        if not A:
            flags.append(f"A:suma_calc({suma_calc})!=escrita({suma_escrita})")
        if B is False:
            flags.append(f"B:escrita({suma_escrita})!=urna({urna})")
        if C is False:
            flags.append(f"C:urna({urna})!=E11({e11})")
        r["checks"] = "OK" if not flags else " | ".join(flags)
        if flags or enm:
            r["resultado"] = "ANOMALIA"
            anomalias.append(r)
        else:
            r["resultado"] = "OK"
            ok += 1
        rows.append(r)

    # CSV
    cols = ["id", "dep", "mun", "zona", "puesto", "mesa", "status", "resultado",
            "suma_calc", "suma_escrita", "urna", "e11", "checks", "legibilidad", "enmendaduras"]
    with open(os.path.join(OUT, "reporte.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(f"\n===== RESUMEN PoC ({len(rows)} actas) =====")
    print(f"  OK (cuadran):        {ok}")
    print(f"  ANOMALIAS:           {len(anomalias)}")
    print(f"  No auditables:       {len(no_audit)}")
    if anomalias:
        print("\n--- COLA DE ANOMALIAS (a revision) ---")
        for r in anomalias:
            print(f"  [{r['dep']}-{r['mun']}-{r['zona']}-{r['puesto']}-{r['mesa']}] {r.get('checks','')} {('ENM:'+r['enmendaduras']) if r['enmendaduras'] else ''}")
    print(f"\nReporte completo: {os.path.join(OUT, 'reporte.csv')}")


if __name__ == "__main__":
    main()
