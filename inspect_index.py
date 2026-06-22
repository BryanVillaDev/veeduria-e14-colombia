#!/usr/bin/env python3
"""
Paso 1 de la veeduria: descarga el indice maestro de actas E-14 y muestra su
estructura, para poder construir el descargador masivo con los nombres de campo
correctos.

Uso:
    python inspect_index.py

Requisitos: solo libreria estandar (urllib). No instala nada.
Debe ejecutarse desde una conexion en Colombia (el portal geo-bloquea fuera del pais).
"""
import json
import gzip
import ssl
import sys
import os
from urllib.request import Request, urlopen

BASE = "https://divulgacione14presidentet.registraduria.gov.co"
INDEX_PATH = "/assets/temis/divipol_json/allTransmissionCodes.json"
OUT = os.path.join(os.path.dirname(__file__), "data", "allTransmissionCodes.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Referer": BASE + "/",
    "Accept": "application/json,*/*",
    "Accept-Encoding": "gzip, deflate",
}


def fetch(url):
    req = Request(url, headers=HEADERS)
    ctx = ssl.create_default_context()
    with urlopen(req, context=ctx, timeout=120) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return raw


def describe(obj, depth=0, max_depth=3):
    pad = "  " * depth
    if isinstance(obj, dict):
        print(f"{pad}dict con {len(obj)} claves: {list(obj.keys())[:20]}")
        if depth < max_depth:
            for k in list(obj.keys())[:5]:
                print(f"{pad}- '{k}':")
                describe(obj[k], depth + 2, max_depth)
    elif isinstance(obj, list):
        print(f"{pad}list de {len(obj)} elementos")
        if obj and depth < max_depth:
            print(f"{pad}primer elemento:")
            describe(obj[0], depth + 2, max_depth)
    else:
        v = repr(obj)
        print(f"{pad}{type(obj).__name__} = {v[:80]}")


def main():
    print(f"Descargando indice: {BASE}{INDEX_PATH}")
    try:
        raw = fetch(BASE + INDEX_PATH)
    except Exception as e:
        print(f"\nERROR al descargar: {e}")
        print("Si ves un error de conexion/timeout/403, confirma que estas en una "
              "conexion de Colombia y que el portal sigue arriba en tu navegador.")
        sys.exit(1)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(raw)
    print(f"Guardado: {OUT}  ({len(raw)/1_000_000:.1f} MB)\n")

    data = json.loads(raw)
    print("=== ESTRUCTURA DEL INDICE ===")
    describe(data)

    # Mostrar 2 registros completos de muestra
    sample = None
    if isinstance(data, list):
        sample = data[:2]
    elif isinstance(data, dict):
        # primer valor que sea lista, o las primeras entradas
        for v in data.values():
            if isinstance(v, list) and v:
                sample = v[:2]
                break
        if sample is None:
            sample = dict(list(data.items())[:2])
    print("\n=== 2 REGISTROS DE MUESTRA (JSON completo) ===")
    print(json.dumps(sample, ensure_ascii=False, indent=2)[:3000])


if __name__ == "__main__":
    main()
