"""Servidor local de la web (docs/) sin caché, para probar mientras se edita.

Uso: python servir.py [puerto]   (por defecto 8790)  ->  http://127.0.0.1:8790
Solo biblioteca estándar.
"""
import functools
import http.server
import os
import sys

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs"))


class SinCache(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, formato, *args):
        pass


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    manejador = functools.partial(SinCache, directory=RAIZ)
    with http.server.ThreadingHTTPServer(("127.0.0.1", puerto), manejador) as s:
        print(f"Bullwhip en http://127.0.0.1:{puerto} (carpeta {RAIZ})", flush=True)
        s.serve_forever()


if __name__ == "__main__":
    main()
