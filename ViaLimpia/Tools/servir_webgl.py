#!/usr/bin/env python3
"""Servidor local para probar el build WebGL de Vía Limpia.

Sirve ViaLimpia/Build/WebGL con las cabeceras que necesitan los archivos
comprimidos con Brotli (.br). Uso:

    python3 Tools/servir_webgl.py [puerto]

Luego abre http://localhost:8080 en el navegador.
"""
import http.server
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Build", "WebGL")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080

TYPES = {
    ".js": "application/javascript",
    ".wasm": "application/wasm",
    ".data": "application/octet-stream",
    ".symbols.json": "application/octet-stream",
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        path = self.path.split("?")[0]
        if path.endswith(".br"):
            self.send_header("Content-Encoding", "br")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def guess_type(self, path):
        base = path[:-3] if path.endswith(".br") else path
        for ext, mime in TYPES.items():
            if base.endswith(ext):
                return mime
        return super().guess_type(base)


if __name__ == "__main__":
    print(f"Sirviendo {os.path.abspath(ROOT)} en http://localhost:{PORT}")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
