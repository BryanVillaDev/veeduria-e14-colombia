#!/usr/bin/env python3
"""
Track A - Paso 2: carga data/boletin.jsonl a ClickHouse (escrutinio.boletin).
La password se lee de la variable de entorno CH_KEY (no se guarda en el archivo).

Uso (PowerShell):
    $env:CH_KEY="<password>"; python boletin_load.py
"""
import json, os, sys
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "data", "boletin.jsonl")
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default")
KEY = os.environ.get("CH_KEY")
if not KEY:
    print("ERROR: define la variable de entorno CH_KEY con la password de ClickHouse.")
    sys.exit(1)


def ch(sql_or_body, query=None):
    url = CH + ("?query=" + query if query else "")
    req = Request(url, data=sql_or_body.encode("utf-8") if isinstance(sql_or_body, str) else sql_or_body,
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    with urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8", "replace")


def main():
    rows = []
    with open(SRC, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            cand = r.get("cand", {})
            out = {
                "co": r["co"], "level": r["level"], "name": r["name"], "dept": r["dept"],
                "metota": r.get("metota") or 0, "mesesc": r.get("mesesc") or 0,
                "centota": r.get("centota") or 0, "votant": r.get("votant") or 0,
                "absten": r.get("absten") or 0, "votnul": r.get("votnul") or 0,
                "votnma": r.get("votnma") or 0, "votblan": r.get("votblan") or 0,
                "votval": r.get("votval") or 0, "mdhm": r.get("mdhm") or "",
            }
            for i in range(1, 14):
                out[f"cand_{i}"] = (cand.get(str(i)) or cand.get(i) or 0)
            rows.append(json.dumps(out, ensure_ascii=False))

    # limpiar e insertar
    ch("TRUNCATE TABLE IF EXISTS escrutinio.boletin")
    body = "\n".join(rows).encode("utf-8")
    ch(body, query="INSERT%20INTO%20escrutinio.boletin%20FORMAT%20JSONEachRow")
    cnt = ch("SELECT count() FROM escrutinio.boletin").strip()
    print(f"Filas cargadas: {cnt}")
    print(ch("SELECT level, count() FROM escrutinio.boletin GROUP BY level ORDER BY level FORMAT TSV"))


if __name__ == "__main__":
    main()
