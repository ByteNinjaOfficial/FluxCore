"""Small web server for the FluxCore page. It only accepts this computer."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .cad_worker import CadWorker
from .simulation import CavityCase, Simulation
from .tunnel import TunnelCase, TunnelSimulation

HOST = "127.0.0.1"
STATIC = Path(__file__).resolve().parent / "static"
FIGURES = STATIC.parents[1] / "docs" / "figures"
# Only the files listed here can be read through the server.
PAGES = {"/": (STATIC / "index.html", "text/html"),
         "/tunnel": (STATIC / "tunnel.html", "text/html"),
         "/docs": (STATIC / "docs.html", "text/html"),
         "/style.css": (STATIC / "style.css", "text/css"),
         "/tunnel.css": (STATIC / "tunnel.css", "text/css"),
         "/docs.css": (STATIC / "docs.css", "text/css"),
         **{f"/{name}.js": (STATIC / f"{name}.js", "text/javascript")
            for name in ("stage", "charts", "replay", "inputs", "units", "walls", "cad", "tips", "app", "shapes", "tunnel", "docs")},
         **{f"/fonts/barlow-{weight}-latin.woff2":
            (STATIC / "fonts" / f"barlow-{weight}-latin.woff2", "font/woff2")
            for weight in (400, 500, 600)},
         **{f"/figures/{name}.png": (FIGURES / f"{name}.png", "image/png")
            for name in ("streamlines", "centreline_profiles")}}
TEXT_KINDS = {"text/html", "text/css", "text/javascript", "application/json"}
MAX_REQUEST_BYTES = 120_000  # room for an outline of 2000 points
CAD_ADDRESS = "/api/tunnel/cad"
MAX_CAD_BYTES = 60_000_000
CAD_KIND = "application/octet-stream"  # like JSON, other websites cannot send this


class Handler(BaseHTTPRequestHandler):
    """Serves the pages and four calls for each simulator: state, replay, start, stop.

    The cavity answers at /api/... and the wind tunnel at /api/tunnel/...
    """

    def _simulator(self, path):
        """Return the simulator, its case class and the call name, or None."""
        for prefix, simulator in self.server.simulators.items():
            name = path.removeprefix(prefix)
            if name != path and "/" not in name:
                return (*simulator, name)
        return None, None, None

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
        simulation, _, call = self._simulator(address.path)
        if call == "state":
            report = simulation.report()
            # The page says which version it has, so nothing is sent twice.
            if parse_qs(address.query).get("seen") == [str(report["version"])]:
                report = {"version": report["version"], "unchanged": True}
            self._reply_json(200, report)
        elif call == "replay":
            self._reply_json(200, simulation.recording())
        elif address.path in PAGES:
            file, kind = PAGES[address.path]
            self._reply(200, file.read_bytes(), kind)
        else:
            self._reply_json(404, {"error": "Not found."})

    def do_POST(self):
        address = urlsplit(self.path)
        is_cad = address.path == CAD_ADDRESS
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or int(length) > (MAX_CAD_BYTES if is_cad else MAX_REQUEST_BYTES):
            self.close_connection = True
            self._reply_json(413, {"error": "The request is too large."})
            return
        # Read it before any refusal: Windows can cut the connection, and lose
        # the reply, when something sent is left unread.
        body = self.rfile.read(int(length))
        if not self._is_local():
            return
        # Browsers do not let other websites send JSON here without permission.
        if self.headers.get("Content-Type") != (CAD_KIND if is_cad else "application/json"):
            self._reply_json(415, {"error": "The request has the wrong type."})
            return
        if is_cad:
            self._read_cad(body, parse_qs(address.query))
            return
        simulation, case_type, call = self._simulator(self.path)
        if call == "stop":
            simulation.stop()
            self._reply_json(200, {"ok": True})
        elif call == "start":
            try:
                case = case_type.from_request(json.loads(body))
            except ValueError as error:
                self._reply_json(400, {"error": str(error)})
                return
            simulation.start(case)
            self._reply_json(200, {"ok": True})
        else:
            self._reply_json(404, {"error": "Not found."})

    def _read_cad(self, data, options):
        """Reply with the outline in a CAD file. An empty body cuts the last file again."""
        def option(name, default=None):
            return options.get(name, [default])[0]

        try:
            position = float(option("position", "0.5"))
            outline = self.server.cad.read(data or None, option("kind", ""),
                                           option("axis"), position)
        except ValueError as error:
            message = str(error)
            self._reply_json(400, {"error": f"{message[:1].upper()}{message[1:]}."})
            return
        self._reply_json(200, outline)

    def log_message(self, *args):
        """Keep the terminal quiet; the page polls several times a second."""


def create_server(port):
    """Return a server on this computer only. Port 0 picks a free one."""
    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    server.cad = CadWorker()
    # The longer address comes first, because both start with /api/.
    server.simulators = {"/api/tunnel/": (TunnelSimulation(), TunnelCase),
                         "/api/": (Simulation(), CavityCase)}
    return server
