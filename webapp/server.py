"""Small web server for the FluxCore page. It only accepts this computer."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .simulation import CavityCase, Simulation

HOST = "127.0.0.1"
STATIC = Path(__file__).resolve().parent / "static"
FIGURES = STATIC.parents[1] / "docs" / "figures"
# Only the files listed here can be read through the server.
PAGES = {"/": (STATIC / "index.html", "text/html"),
         "/docs": (STATIC / "docs.html", "text/html"),
         "/style.css": (STATIC / "style.css", "text/css"),
         "/docs.css": (STATIC / "docs.css", "text/css"),
         **{f"/{name}.js": (STATIC / f"{name}.js", "text/javascript")
            for name in ("stage", "charts", "replay", "app", "docs")},
         **{f"/fonts/barlow-{weight}-latin.woff2":
            (STATIC / "fonts" / f"barlow-{weight}-latin.woff2", "font/woff2")
            for weight in (400, 500, 600)},
         **{f"/figures/{name}.png": (FIGURES / f"{name}.png", "image/png")
            for name in ("streamlines", "centreline_profiles")}}
TEXT_KINDS = {"text/html", "text/css", "text/javascript", "application/json"}
MAX_REQUEST_BYTES = 2000


class Handler(BaseHTTPRequestHandler):
    """Serves the pages and the calls /api/state, /api/replay, /api/start and /api/stop."""

    @property
    def simulation(self):
        return self.server.simulation

    def _reply(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8" if kind in TEXT_KINDS else kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:")
        self.end_headers()
        self.wfile.write(body)

    def _reply_json(self, code, value):
        self._reply(code, json.dumps(value).encode())

    def _is_local(self):
        """Refuse other host names, so other websites cannot reach the solver."""
        port = self.server.server_port
        if self.headers.get("Host") in (f"{HOST}:{port}", f"localhost:{port}"):
            return True
        self._reply_json(403, {"error": "This page only works on this computer."})
        return False

    def do_GET(self):
        if not self._is_local():
            return
        address = urlsplit(self.path)
        if address.path == "/api/state":
            report = self.simulation.report()
            # The page says which version it has, so nothing is sent twice.
            if parse_qs(address.query).get("seen") == [str(report["version"])]:
                report = {"version": report["version"], "unchanged": True}
            self._reply_json(200, report)
        elif address.path == "/api/replay":
            self._reply_json(200, self.simulation.recording())
        elif address.path in PAGES:
            file, kind = PAGES[address.path]
            self._reply(200, file.read_bytes(), kind)
        else:
            self._reply_json(404, {"error": "Not found."})

    def do_POST(self):
        if not self._is_local():
            return
        # Browsers do not let other websites send JSON here without permission.
        if self.headers.get("Content-Type") != "application/json":
            self._reply_json(415, {"error": "Send JSON."})
            return
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or int(length) > MAX_REQUEST_BYTES:
            self.close_connection = True
            self._reply_json(413, {"error": "The request is too large."})
            return
        body = self.rfile.read(int(length))
        if self.path == "/api/stop":
            self.simulation.stop()
            self._reply_json(200, {"ok": True})
        elif self.path == "/api/start":
            try:
                case = CavityCase.from_request(json.loads(body))
            except ValueError as error:
                self._reply_json(400, {"error": str(error)})
                return
            self.simulation.start(case)
            self._reply_json(200, {"ok": True})
        else:
            self._reply_json(404, {"error": "Not found."})

    def log_message(self, *args):
        """Keep the terminal quiet; the page polls several times a second."""


def create_server(port):
    """Return a server on this computer only. Port 0 picks a free one."""
    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    server.simulation = Simulation()
    return server
