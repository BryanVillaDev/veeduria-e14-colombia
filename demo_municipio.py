#!/usr/bin/env python3
"""
Track B - slice vertical: prepara un municipio para el cruce OCR<->boletin.
- Elige un municipio (auto: menor nº de mesas >=6, no exterior) o por --co BOLETINCO
- Lista sus mesas E-14 desde allTransmissionCodes.json
- Renderiza p1+p2 de cada mesa
- Trae los numeros oficiales del boletin (ClickHouse)
- Escribe demo/<co>/manifest.json con todo

Uso: $env:CH_KEY="..."; python demo_municipio.py [BOLETIN_CO]
"""
import json, os, sys, fitz
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
ACTAS = os.path.join(ROOT, "actas")
INDEX = os.path.join(ACTAS, "allTransmissionCodes.json")
XW = os.path.join(ROOT, "data", "crosswalk.json")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default"); KEY = os.environ.get("CH_KEY")
DPI = 300


def chq(sql):
    req = Request(CH, data=(sql + " FORMAT JSON").encode(),
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    return json.loads(urlopen(req, timeout=60).read())["data"]


def pad(s, n): return str(s).zfill(n)


def main():
    xw = json.load(open(XW, encoding="utf-8"))
    target_co = sys.argv[1] if len(sys.argv) > 1 else None
    if target_co:
        row = next(r for r in xw if r["boletin_co"] == target_co)
    else:
        cand = [r for r in xw if r["mesas_e14"] >= 6 and not r["boletin_co"].startswith("88")]
        row = sorted(cand, key=lambda r: r["mesas_e14"])[0]
    co = row["boletin_co"]
    print(f"Municipio: {row['dep']} / {row['muni']}  (boletin {co}, E-14 {row['e14dep']}/{row['e14muni']}, mesas {row['mesas_e14']})")

    # mesas E-14 de este municipio
    data = json.load(open(INDEX, encoding="utf-8"))["data"]
    mesas = []
    for bucket, v in data.items():
        for n in (v.get("nodes") or []):
            if n["idDepartmentCode"] == row["e14dep"] and pad(n["municipalityCode"], 3) == pad(row["e14muni"], 3):
                mesas.append(n)
    print(f"Mesas E-14 encontradas: {len(mesas)}")

    outdir = os.path.join(ROOT, "demo", co)
    img = os.path.join(outdir, "img")
    os.makedirs(img, exist_ok=True)
    man = []
    for n in mesas:
        pdf = os.path.join(ACTAS, n["idDepartmentCode"], pad(n["municipalityCode"], 3), pad(n["idZoneCode"], 3),
                           pad(n["standCode"], 2), pad(n["numberStand"], 3), n["expectedName"])
        rec = {"id": n["idTransmissionCode"], "zona": pad(n["idZoneCode"], 3), "puesto": pad(n["standCode"], 2),
               "mesa": pad(n["numberStand"], 3), "imgs": []}
        if os.path.exists(pdf):
            doc = fitz.open(pdf)
            for pi in range(min(2, doc.page_count)):
                p = os.path.join(img, f"{rec['id']}_p{pi+1}.png")
                doc.load_page(pi).get_pixmap(dpi=DPI, colorspace=fitz.csGRAY).save(p)
                rec["imgs"].append(os.path.relpath(p, ROOT))
            doc.close()
        else:
            rec["error"] = "pdf faltante"
        man.append(rec)

    # numeros oficiales del boletin
    b = chq(f"SELECT * FROM escrutinio.boletin WHERE co='{co}'")[0]
    official = {"votant": b["votant"], "votnul": b["votnul"], "votblan": b["votblan"],
                "votnma": b["votnma"], "metota": b["metota"],
                "cand": {str(i): b[f"cand_{i}"] for i in range(1, 14)}}

    out = {"boletin_co": co, "dep": row["dep"], "muni": row["muni"],
           "mesas_count": len(mesas), "official": official, "mesas": man}
    json.dump(out, open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Render OK. Manifest: {os.path.join(outdir, 'manifest.json')}")
    print(f"Oficial boletin: votantes={official['votant']} nulos={official['votnul']} blancos={official['votblan']}")
    print(f"  candidatos: {official['cand']}")


if __name__ == "__main__":
    main()
