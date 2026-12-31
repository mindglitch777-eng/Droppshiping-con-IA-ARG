"""Servidor local de solo lectura, sin dependencias. Escucha únicamente en esta máquina."""
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import db, export


def make_handler(db_path, data_dir):
    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body, ctype, **headers):
            body = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in headers.items():
                self.send_header(k.replace("_", "-"), v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            if path == "/data.json":
                con = db.connect(db_path)
                try:
                    body = export.payload(con, export.load_config(), data_dir)
                finally:
                    con.close()
                body["local"] = True
                return self.send(200, json.dumps(body, ensure_ascii=False), "application/json; charset=utf-8")
            if path.startswith("/csv/") and path.endswith(".csv") and path[5:-4] in export.CSV_KINDS:
                con = db.connect(db_path)
                try:
                    body = "\ufeff" + export.to_csv(export.table(con, path[5:-4]))
                finally:
                    con.close()
                return self.send(200, body, "text/csv; charset=utf-8",
                                 Content_Disposition=f'attachment; filename="{path[5:]}"')
            name = "index.html" if path == "/" else path[1:]
            files = {f.name: f for f in export.DASH.iterdir() if f.is_file()}
            if name in files:
                ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
                return self.send(200, files[name].read_bytes(), ctype + "; charset=utf-8")
            self.send(404, "No encontrado", "text/plain; charset=utf-8")

        def log_message(self, *a):
            pass
    return Handler


def serve(port=8000, db_path=None, data_dir=None):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(db_path, data_dir or db.ROOT / "data"))
    print(f"Dashboard en http://localhost:{srv.server_port}  (Ctrl+C para salir)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
