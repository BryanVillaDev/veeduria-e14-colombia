#!/usr/bin/env python3
"""
Track B escala - prepara un DEPARTAMENTO completo para OCR + cruce.
Uso: $env:CH_KEY="..."; python dept_build.py VAUPES
Salida: dept/<DEPTO>/manifest.json + dept/<DEPTO>/img/<id>_p1.png,_p2.png
        e imprime los lotes de IDs para los lectores.
"""
import json, os, sys, unicodedata, fitz
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
ACTAS = os.path.join(ROOT, "actas")
INDEX = os.path.join(ACTAS, "allTransmissionCodes.json")
XW = os.path.join(ROOT, "data", "crosswalk.json")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
DPI = 300


def norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().strip()


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT JSON").encode(),
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return json.loads(urlopen(req, timeout=60).read())["data"]


def pad(s, n): return str(s).zfill(n)


def main():
    dept_name = sys.argv[1] if len(sys.argv) > 1 else "VAUPES"
    xw = json.load(open(XW, encoding="utf-8"))
    munis = [r for r in xw if norm(r["dep"]) == norm(dept_name)]
    if not munis:
        sys.exit(f"No encontré municipios para depto '{dept_name}'")
    e14dep = munis[0]["e14dep"]
    cos = [m["boletin_co"] for m in munis]
    print(f"Depto {dept_name} (E-14 {e14dep}): {len(munis)} municipios")

    # indice de mesas
    data = json.load(open(INDEX, encoding="utf-8"))["data"]
    by_muni = {}
    for bucket, v in data.items():
        for n in (v.get("nodes") or []):
            if n["idDepartmentCode"] == e14dep:
                by_muni.setdefault(pad(n["municipalityCode"], 3), []).append(n)

    # oficiales boletin
    off_rows = {r["co"]: r for r in chq(f"SELECT * FROM escrutinio.boletin WHERE co IN ({','.join(repr(c) for c in cos)})")}

    outdir = os.path.join(ROOT, "dept", norm(dept_name)); img = os.path.join(outdir, "img")
    os.makedirs(img, exist_ok=True)
    manifest = {"dept": dept_name, "e14dep": e14dep, "municipios": []}
    all_ids = []
    total_mesas = 0
    for m in munis:
        emuni = pad(m["e14muni"], 3); co = m["boletin_co"]
        nodes = by_muni.get(emuni, [])
        b = off_rows.get(co, {})
        mrec = {"boletin_co": co, "muni": m["muni"], "mesas_e14": len(nodes),
                "official": {"votant": b.get("votant"), "votnul": b.get("votnul"), "votblan": b.get("votblan"),
                             "votnma": b.get("votnma"), "metota": b.get("metota"),
                             "cand": {str(i): b.get(f"cand_{i}") for i in range(1, 14)}}, "mesas": []}
        for n in nodes:
            pdf = os.path.join(ACTAS, n["idDepartmentCode"], pad(n["municipalityCode"], 3), pad(n["idZoneCode"], 3),
                               pad(n["standCode"], 2), pad(n["numberStand"], 3), n["expectedName"])
            rec = {"id": n["idTransmissionCode"], "zona": pad(n["idZoneCode"], 3),
                   "puesto": pad(n["standCode"], 2), "mesa": pad(n["numberStand"], 3), "imgs": []}
            if os.path.exists(pdf):
                doc = fitz.open(pdf)
                for pi in range(min(2, doc.page_count)):
                    p = os.path.join(img, f"{rec['id']}_p{pi+1}.png")
                    doc.load_page(pi).get_pixmap(dpi=DPI, colorspace=fitz.csGRAY).save(p)
                    rec["imgs"].append(os.path.relpath(p, ROOT).replace("\\", "/"))
                doc.close()
                all_ids.append(rec["id"]); total_mesas += 1
            else:
                rec["error"] = "pdf faltante"
            mrec["mesas"].append(rec)
        manifest["municipios"].append(mrec)

    json.dump(manifest, open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Mesas renderizadas: {total_mesas} | municipios: {len(munis)}")
    print(f"Manifest: {os.path.join(outdir,'manifest.json')}")
    # lotes de 8
    print("\n=== LOTES (8 mesas c/u) ===")
    for i in range(0, len(all_ids), 8):
        print(" ".join(all_ids[i:i+8]))


if __name__ == "__main__":
    main()
