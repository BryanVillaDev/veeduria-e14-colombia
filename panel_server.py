#!/usr/bin/env python3
"""
Panel de auditoria - servidor local.
- Sirve panel.html en http://127.0.0.1:8077/
- Proxy SOLO-LECTURA a ClickHouse en /q (las credenciales quedan del lado servidor,
  nunca en el HTML). Solo se permiten consultas SELECT/WITH.

Uso (PowerShell):
    $env:CH_KEY="<password>"; python panel_server.py
    luego abre http://127.0.0.1:8077/
"""
import os, json, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
CH = os.environ.get("CH_HOST", "http://localhost:8123/")
USER = os.environ.get("CH_USER", "default")
KEY = os.environ.get("CH_KEY")
PORT = int(os.environ.get("PANEL_PORT", "8077"))
if not KEY:
    raise SystemExit("Define CH_KEY con la password de ClickHouse antes de iniciar.")

SAFE = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
FORBID = re.compile(r"\b(INSERT|ALTER|DROP|CREATE|DELETE|TRUNCATE|RENAME|ATTACH|DETACH|OPTIMIZE|GRANT|SYSTEM)\b", re.IGNORECASE)


def ch_query(sql):
    sql = sql.strip().rstrip(";")
    if not SAFE.match(sql) or FORBID.search(sql):
        raise ValueError("Solo se permiten consultas SELECT/WITH de lectura.")
    sql_fmt = sql + " FORMAT JSON"
    req = Request(CH, data=sql_fmt.encode("utf-8"),
                  headers={"X-ClickHouse-User": USER, "X-ClickHouse-Key": KEY})
    with urlopen(req, timeout=60) as r:
        return r.read()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/q":
            return self._send(404, '{"error":"not found"}')
        n = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(n) or b"{}")
            data = ch_query(payload.get("sql", ""))
            return self._send(200, data)
        except Exception as e:
            return self._send(400, json.dumps({"error": str(e)}))

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
        if path in ("/", "/index.html", "/panel.html"):
            try:
                with open(os.path.join(ROOT, "panel.html"), "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                return self._send(404, "panel.html no encontrado", "text/plain")
        if path == "/img":
            # servir solo PNG dentro de demo/ o dept/ (sin traversal)
            rel = parse_qs(u.query).get("path", [""])[0]
            allowed = [os.path.realpath(os.path.join(ROOT, d)) for d in ("demo", "dept")]
            full = os.path.realpath(os.path.join(ROOT, rel))
            if not any(full.startswith(a + os.sep) for a in allowed) or not full.lower().endswith(".png"):
                return self._send(403, "ruta no permitida", "text/plain")
            try:
                with open(full, "rb") as f:
                    return self._send(200, f.read(), "image/png")
            except FileNotFoundError:
                return self._send(404, "imagen no encontrada", "text/plain")
        return self._send(404, "not found", "text/plain")


if __name__ == "__main__":
    print(f"Panel en http://127.0.0.1:{PORT}/  (Ctrl+C para parar)")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
