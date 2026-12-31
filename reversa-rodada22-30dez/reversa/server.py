"""Servidor local dos painéis/API reversa (stdlib wsgiref).

Uso: python3 -m reversa.server [porta]   (padrão 8765, só localhost)
Nada publicado: escuta em 127.0.0.1 para prova local.
"""
import sys
from wsgiref.simple_server import make_server
from .api import wsgi_app

def serve(port=8765):
    with make_server("127.0.0.1", port, wsgi_app) as httpd:
        print(f"reversa em http://127.0.0.1:{port}/ (Ctrl+C encerra)")
        httpd.serve_forever()

if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
