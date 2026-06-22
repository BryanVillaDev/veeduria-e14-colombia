#!/usr/bin/env python3
"""
Track A - Paso 1: descarga el boletin oficial (resultados.registraduria.gov.co)
a nivel pais/departamento/municipio y lo guarda como JSONL para cargar a ClickHouse.

Granularidad publica del boletin = MUNICIPIO (1189). Se baja headless (IP Colombia).

Salida: veeduria/data/boletin.jsonl
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen

BASE = "https://resultados.registraduria.gov.co"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(ROOT, "data")
OUT = os.path.join(OUTDIR, "boletin.jsonl")
os.makedirs(OUTDIR, exist_ok=True)

HDRS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36",
        "Referer": BASE + "/", "Accept": "application/json,*/*"}

CAND_NAMES = {1:"Ivan Cepeda",2:"Claudia Lopez",3:"Raul Botero",4:"Abelardo de la Espriella",
              5:"Oscar Lizcano",6:"Miguel Uribe Londono",7:"Sondra Macollins",8:"Roy Barreras",
              9:"Carlos Caicedo",10:"Gustavo Matamoros",11:"Paloma Valencia",12:"Sergio Fajardo",
              13:"Luis G. Murillo"}


def fetch(path, tries=3):
    for a in range(tries):
        try:
            req = Request(BASE + path, headers=HDRS)
            with urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            if a == tries - 1:
                raise
            time.sleep(0.5 * (a + 1))


def to_int(x):
    try:
        return int(str(x).replace(".", "").replace(",", "").strip())
    except Exception:
        return None


def parse_territory(co, level, name, dept):
    raw = fetch(f"/json/ACT/PR/{co}.json")
    d = json.loads(raw)
    t = (d.get("totales", {}) or {}).get("act", {}) or {}
    rec = {
        "co": co, "level": level, "name": name, "dept": dept,
        "metota": to_int(t.get("metota")), "mesesc": to_int(t.get("mesesc")),
        "centota": to_int(t.get("centota")), "votant": to_int(t.get("votant")),
        "absten": to_int(t.get("absten")), "votnul": to_int(t.get("votnul")),
        "votnma": to_int(t.get("votnma")), "votblan": to_int(t.get("votblan")),
        "votval": to_int(t.get("votval")), "mdhm": d.get("mdhm"),
        "cand": {},
    }
    cam = (d.get("camaras") or [{}])[0]
    for p in (cam.get("partotabla") or []):
        a = p.get("act") or {}
        for c in (a.get("cantotabla") or []):
            cod = to_int(c.get("codcan"))
            if cod:
                rec["cand"][cod] = to_int(c.get("vot"))
    return rec


def main():
    print("Cargando nomenclator...")
    nom = json.loads(fetch("/json/nomenclator.json"))
    amb = nom["amb"][0]["ambitos"]
    byI = {n["i"]: n for n in amb}

    # construir lista de territorios: pais(00) + deptos(l2) + municipios(l3)
    targets = []  # (co, level, name, dept)
    targets.append(("00", 1, "COLOMBIA", ""))
    for n in amb:
        if n["l"] == 2:
            targets.append((n["co"], 2, n["n"], n["co"]))
        elif n["l"] == 3:
            # dept = primeros 2 digitos del co de municipio
            targets.append((n["co"], 3, n["n"], n["co"][:2]))
    print(f"Territorios a descargar: {len(targets)} (1 pais + deptos + municipios)")

    results = []
    errs = []
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(parse_territory, co, lv, nm, dp): co for (co, lv, nm, dp) in targets}
        done = 0
        for f in as_completed(futs):
            co = futs[f]
            try:
                results.append(f.result())
            except Exception as e:
                errs.append((co, str(e)))
            done += 1
            if done % 100 == 0:
                print(f"  {done}/{len(targets)}")

    with open(OUT, "w", encoding="utf-8") as fo:
        for r in results:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")

    bylvl = {}
    for r in results:
        bylvl[r["level"]] = bylvl.get(r["level"], 0) + 1
    print(f"\nOK: {len(results)} | errores: {len(errs)}")
    print(f"Por nivel: {bylvl}")
    if errs[:5]:
        print("Primeros errores:", errs[:5])
    print(f"Salida: {OUT}")


if __name__ == "__main__":
    main()
