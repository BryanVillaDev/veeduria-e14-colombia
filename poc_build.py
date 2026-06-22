#!/usr/bin/env python3
"""
PoC Fase 2 - Paso A: selecciona ~50 actas estratificadas y renderiza
las paginas 1 y 2 a PNG para el motor lector.

Salida:
    veeduria/poc/manifest.json   (metadatos + rutas)
    veeduria/poc/img/<id>_p1.png, _p2.png

Uso: python poc_build.py [N]
"""
import json, os, sys, fitz

ROOT = os.path.dirname(os.path.abspath(__file__))
ACTAS = os.path.join(ROOT, "actas")
INDEX = os.path.join(ACTAS, "allTransmissionCodes.json")
OUT = os.path.join(ROOT, "poc")
IMG = os.path.join(OUT, "img")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 50
DPI = 200

os.makedirs(IMG, exist_ok=True)


def pad(s, n):
    return str(s).zfill(n)


def local_pdf(n):
    return os.path.join(ACTAS, n["idDepartmentCode"], pad(n["municipalityCode"], 3),
                        pad(n["idZoneCode"], 3), pad(n["standCode"], 2),
                        pad(n["numberStand"], 3), n["expectedName"])


def main():
    with open(INDEX, "r", encoding="utf-8") as f:
        data = json.load(f)["data"]

    # aplanar con bucket de estado
    nodes = []
    for bucket, v in data.items():
        for nd in (v.get("nodes") or []):
            nd["_status"] = bucket
            nodes.append(nd)
    print(f"Nodos en indice: {len(nodes)}")

    # agrupar por departamento usando SOLO actas completas (status11, el 99.8%)
    by_dep = {}
    for nd in nodes:
        if nd["_status"] == "status11":
            by_dep.setdefault(nd["idDepartmentCode"], []).append(nd)
    deps = sorted(by_dep.keys())

    selected = []
    seen = set()
    # 1) un par de parciales (status3) para probar el manejo del caso "no digitalizada"
    for nd in [n for n in nodes if n["_status"] != "status11"][:2]:
        selected.append(nd); seen.add(nd["idTransmissionCode"])

    # 2) repartir el resto entre departamentos (round-robin) sobre status11
    per = max(1, (N - len(selected)) // max(1, len(deps)))
    for dep in deps:
        for nd in by_dep[dep][:per]:
            if len(selected) >= N:
                break
            if nd["idTransmissionCode"] in seen:
                continue
            selected.append(nd); seen.add(nd["idTransmissionCode"])
        if len(selected) >= N:
            break

    # render
    manifest = []
    ok = 0
    for nd in selected:
        pdf = local_pdf(nd)
        rec = {
            "id": nd["idTransmissionCode"],
            "dep": nd["idDepartmentCode"], "mun": pad(nd["municipalityCode"], 3),
            "zona": pad(nd["idZoneCode"], 3), "puesto": pad(nd["standCode"], 2),
            "mesa": pad(nd["numberStand"], 3), "status": nd["_status"],
            "pdf": os.path.relpath(pdf, ROOT), "imgs": [], "pages": 0,
        }
        if not os.path.exists(pdf):
            rec["error"] = "PDF no encontrado (posible fallo de descarga)"
            manifest.append(rec)
            continue
        try:
            doc = fitz.open(pdf)
            rec["pages"] = doc.page_count
            for pi in range(min(2, doc.page_count)):  # paginas 1 y 2
                page = doc.load_page(pi)
                pm = page.get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
                out_png = os.path.join(IMG, f"{rec['id']}_p{pi+1}.png")
                pm.save(out_png)
                rec["imgs"].append(os.path.relpath(out_png, ROOT))
            doc.close()
            ok += 1
        except Exception as e:
            rec["error"] = f"render: {e}"
        manifest.append(rec)

    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Seleccionadas: {len(selected)} | renderizadas OK: {ok}")
    print(f"Departamentos cubiertos: {sorted(set(r['dep'] for r in manifest))}")
    print(f"Manifest: {os.path.join(OUT, 'manifest.json')}")
    print(f"Imagenes: {IMG}")


if __name__ == "__main__":
    main()
