import http.client
import json
import re
import threading
import time
import unittest
from pathlib import Path

import numpy as np

from benchmarks.external_flow import published
from webapp.sampling import even_grid, read_at
from webapp.server import HOST, PAGES, create_server
from webapp.simulation import CavityCase
from webapp.tunnel import TunnelCase


class TestCavityCase(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        for bad in ({"reynolds": 0}, {"reynolds": "100"}, {"reynolds": float("nan")},
                    {"cells": 32.5}, {"cells": True}, {"top": 2}, {"top": 0},
                    {"other": 1}, [], {"cells": 257}, {"cells": 7}, {"cells": 256, "width": 2}):
            with self.assertRaises(ValueError):
                CavityCase.from_request(bad)

    def test_any_reynolds_number_in_the_range_is_accepted(self):
        for value in (10, 57.3, 257.5, 1500, 4321, 10_000):
            self.assertEqual(CavityCase.from_request({"reynolds": value}).reynolds, value)
            self.assertEqual(TunnelCase.from_request({"reynolds": value}).reynolds, value)
        for value in (9.9, 10_001):
            for case_type in (CavityCase, TunnelCase):
                with self.assertRaises(ValueError):
                    case_type.from_request({"reynolds": value})

    def test_limits_of_high_reynolds_numbers_are_pointed_out(self):
        self.assertEqual(CavityCase().warnings(), [])
        self.assertEqual(len(CavityCase(reynolds=5000, cells=64).warnings()), 1)
        self.assertEqual(len(CavityCase(reynolds=10_000, cells=128).warnings()), 2)

    def test_benchmark_only_for_the_standard_cavity(self):
        self.assertTrue(CavityCase(reynolds=400).has_benchmark())
        self.assertFalse(CavityCase(reynolds=300).has_benchmark())
        self.assertFalse(CavityCase(bottom=1).has_benchmark())
        self.assertFalse(CavityCase(width=2).has_benchmark())


class TestSampling(unittest.TestCase):
    def test_a_linear_field_is_read_exactly(self):
        x, y = np.array([0, 1, 3, 4.0]), np.array([0, 2, 5.0])
        field = 2 * x + 3 * y[:, None]
        edges, centres = even_grid(0, 4, 5)
        np.testing.assert_allclose(read_at(field, x, y, centres, edges), 2 * centres + 3 * edges[:, None])


class TestTunnelCase(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        bow_tie = [[0, 0], [1, 1], [1, 0], [0, 1]]
        for bad in ({"shape": "cube"}, {"shape": ["circle"]}, {"angle": 91}, {"angle": True},
                    {"reynolds": 1e6}, {"cells": 20.5}, {"duration": None}, {"other": 1}, [],
                    {"shape": "naca", "naca": "12"}, {"shape": "naca", "naca": 12},
                    {"shape": "custom"}, {"shape": "custom", "outline": bow_tie},
                    {"shape": "custom", "outline": [[0, 0], [1, "a"], [1, 1]]},
                    {"shape": "custom", "outline": [[0, 0]] * 2001}):
            with self.assertRaises(ValueError, msg=str(bad)[:80]):
                TunnelCase.from_request(bad)

    def test_thin_body_and_coarse_grid_are_pointed_out(self):
        self.assertEqual(TunnelCase().warnings(), [])
        thin = TunnelCase(shape="naca", naca="0006", cells=16, reynolds=1000)
        self.assertEqual(len(thin.warnings()), 2)
        self.assertEqual(len(TunnelCase(reynolds=2000, cells=64).warnings()), 1)
        self.assertIn("numerical noise", TunnelCase(reynolds=10_000, cells=48).warnings()[0])
        self.assertIn("at least 38 cells", TunnelCase(reynolds=1000, cells=32).warnings()[0])

    def test_published_values_are_found(self):
        self.assertIsNotNone(published("circle", "0012", 100, 30))
        self.assertIsNotNone(published("naca", "0012", 1000, 10))
        self.assertIsNone(published("naca", "4412", 1000, 10))


class TestDocsPage(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]

    def setUp(self):
        self.page = (self.ROOT / "webapp/static/docs.html").read_text(encoding="utf-8")

    def test_every_solver_and_app_file_is_explained(self):
        page = (self.ROOT / "webapp/static/docs.html").read_text(encoding="utf-8")
        for folder in ("fluxcore", "webapp"):
            for path in (self.ROOT / folder).glob("*.py"):
                if not path.name.startswith("__"):
                    self.assertIn(f"<td><code>{path.name}</code></td>", page)

    def test_accuracy_table_matches_the_benchmark_results(self):
        results = "".join((self.ROOT / "docs" / name).read_text(encoding="utf-8")
                          for name in ("benchmark_results.md", "high_reynolds_results.md"))
        table = self.page.split('id="accuracy-table"')[1].split("</table>")[0]
        shown = re.findall(r"<tr><td>(\d+)</td><td>([\d.]+)</td><td>([\d.]+)</td></tr>", table)
        self.assertEqual([row[0] for row in shown], ["100", "400", "1000", "3200", "5000"])
        for reynolds, *largest in shown:
            for component, value in zip("uv", largest):
                row = (rf"\| {reynolds} \| 128 × 128 \| (?:converged \| \d+ \| )?{component} "
                       r"\| [\d.]+ \| ([\d.]+) ")
                self.assertEqual(re.search(row, results).group(1), value)

    def test_tunnel_table_matches_the_results(self):
        results = (self.ROOT / "docs/wind_tunnel_results.md").read_text(encoding="utf-8")
        runs = [[cell.strip() for cell in row.split("|")[1:-1]]
                for row in results.splitlines() if row.startswith(("| Cyl", "| NACA"))]
        columns = {"Drag": 5, "Lift": 6, "Lift swing": 7, "Strouhal": 8}
        table = self.page.split('id="tunnel-table"')[1].split("</table>")[0]
        shown = re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>", table)
        self.assertEqual(len(shown), 12)
        for case, quantity, ours, theirs in shown:
            body, *rest = case.split(", ")
            angle = rest[0] if rest[0].endswith("°") else "0°"
            reynolds, cells = rest[-2].removeprefix("Re "), rest[-1].removesuffix(" cells")
            run = next(r for r in runs if r[:4] == [body, reynolds, angle, cells])
            self.assertEqual(run[columns[quantity]], f"{ours} ({theirs})")

    def test_links_lead_somewhere(self):
        for target in re.findall(r'href="#([\w-]+)"', self.page):
            self.assertIn(f'<section id="{target}">', self.page)
        for address, name in ((r"/\?case=", "app.js"), (r"/tunnel\?case=", "tunnel.js")):
            script = (self.ROOT / "webapp/static" / name).read_text(encoding="utf-8")
            for case in re.findall(rf'href="{address}(\w+)"', self.page):
                self.assertRegex(script, rf"\n  {case}: {{ name:")


class TestServer(unittest.TestCase):
    def setUp(self):
        self.server = create_server(0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        for simulation, _ in self.server.simulators.values():
            simulation.stop()
        self.server.cad.stop()
        self.server.shutdown()
        self.server.server_close()

    def call(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(HOST, self.server.server_port, timeout=10)
        connection.request(method, path, None if body is None else json.dumps(body),
                           headers or {"Content-Type": "application/json"})
        reply = connection.getresponse()
        content = reply.read()
        connection.close()
        return reply.status, content

    def wait_until_finished(self, state="/api/state"):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            report = json.loads(self.call("GET", state)[1])
            if report["status"] != "running":
                return report
            time.sleep(0.05)
        self.fail("the run did not finish")

    def test_page_files_are_served(self):
        for path in PAGES:
            self.assertEqual(self.call("GET", path)[0], 200, path)
        self.assertEqual(self.call("GET", "/?case=standard")[0], 200)
        self.assertEqual(self.call("GET", "/../README.md")[0], 404)

    def test_run_matches_the_benchmark(self):
        self.assertEqual(self.call("POST", "/api/start", {"reynolds": 100, "cells": 32})[0], 200)
        report = self.wait_until_finished()
        self.assertEqual(report["status"], "converged")
        self.assertLess(report["divergence"], 1e-10)
        self.assertLess(report["flow"]["benchmark"]["errors"]["u"]["max"], 0.01)

    def test_unchanged_state_is_not_sent_again(self):
        first = json.loads(self.call("GET", "/api/state")[1])
        again = json.loads(self.call("GET", f"/api/state?seen={first['version']}")[1])
        self.assertTrue(again["unchanged"])

    def test_replay_runs_from_rest_to_the_final_flow(self):
        self.call("POST", "/api/start", {"reynolds": 100, "cells": 64, "height": 0.5})
        report = self.wait_until_finished()
        replay = json.loads(self.call("GET", "/api/replay")[1])
        frames = replay["frames"]
        self.assertEqual((replay["nx"], replay["ny"]), (40, 20))
        self.assertEqual(frames[0]["time"], 0)
        self.assertEqual(max(map(max, frames[0]["u"])), 0)
        self.assertEqual(frames[-1]["time"], report["time"])
        self.assertLessEqual(len(frames), 62)
        times = [frame["time"] for frame in frames]
        self.assertEqual(times, sorted(set(times)))
        fastest = max(map(max, report["flow"]["u"]))
        self.assertAlmostEqual(max(map(max, frames[-1]["u"])), fastest, delta=0.1)

    def test_slow_run_jumps_to_the_steady_flow(self):
        """Time steps alone need about 76,000 steps and several minutes here."""
        self.call("POST", "/api/start", {"reynolds": 3200, "cells": 64})
        report = self.wait_until_finished()
        self.assertEqual(report["status"], "converged")
        self.assertLess(report["step"], 40_000)
        self.assertLess(report["change"], 1e-6)
        # Time steps alone gave these errors (docs/high_reynolds_results.md), and stopped
        # just before the flow was fully steady.
        errors = report["flow"]["benchmark"]["errors"]
        self.assertAlmostEqual(errors["u"]["max"], 0.0658, delta=2e-4)
        self.assertAlmostEqual(errors["v"]["max"], 0.0644, delta=2e-4)

    def test_any_number_of_cells_works(self):
        self.call("POST", "/api/start", {"reynolds": 100, "cells": 45, "height": 0.7})
        report = self.wait_until_finished()
        self.assertEqual(report["status"], "converged")
        self.assertEqual((report["flow"]["nx"], report["flow"]["ny"]), (45, 31))
        frame = json.loads(self.call("GET", "/api/replay")[1])["frames"][-1]
        self.assertEqual((len(frame["u"]), len(frame["u"][0])), (28, 40))
        self.assertEqual((len(frame["psi"]), len(frame["psi"][0])), (29, 41))

    def test_run_can_be_stopped(self):
        self.call("POST", "/api/start", {"reynolds": 1000, "cells": 64})
        self.call("POST", "/api/stop", {})
        self.assertEqual(self.wait_until_finished()["status"], "stopped")

    def test_tunnel_solves_a_shape_from_the_user(self):
        triangle = {"shape": "custom", "outline": [[0, 0], [3, 1], [3, -1]],
                    "reynolds": 100, "cells": 17, "duration": 5}
        self.assertEqual(self.call("POST", "/api/tunnel/start", triangle)[0], 200)
        report = self.wait_until_finished("/api/tunnel/state")
        self.assertEqual(report["status"], "finished")
        self.assertLess(report["divergence"], 1e-10)
        self.assertGreater(report["summary"]["drag"], 0.3)
        self.assertEqual(len(report["outline"]), 3)
        flow = report["flow"]
        for name in ("u", "v", "p", "w"):
            self.assertEqual((len(flow[name]), len(flow[name][0])), (flow["ny"], flow["nx"]))
        frames = json.loads(self.call("GET", "/api/tunnel/replay")[1])["frames"]
        self.assertGreater(len(frames), 15)  # at least three for each unit of flow time
        # The cavity simulator is separate and has not been started.
        self.assertEqual(json.loads(self.call("GET", "/api/state")[1])["status"], "idle")

    def send_cad(self, data, query, kind="application/octet-stream"):
        connection = http.client.HTTPConnection(HOST, self.server.server_port, timeout=60)
        connection.request("POST", f"/api/tunnel/cad?{query}", data, {"Content-Type": kind})
        reply = connection.getresponse()
        answer = reply.status, json.loads(reply.read())
        connection.close()
        return answer

    def test_cad_file_is_read_and_cut_again(self):
        wing = (Path(__file__).parent / "data" / "tapered_wing.step").read_bytes()
        status, found = self.send_cad(wing, "kind=.step")
        self.assertEqual((status, found["axis"], found["flat"]), (200, "z", False))
        middle = np.ptp(found["points"], axis=0)[0]
        status, tip = self.send_cad(b"", "axis=z&position=1")
        self.assertEqual(status, 200)
        self.assertLess(np.ptp(tip["points"], axis=0)[0], 0.75 * middle)

    def test_bad_cad_files_are_refused(self):
        for data, query in ((b"hello", "kind=.stp"), (b"hello", "kind=.igs"), (b"x", "kind=.exe"),
                            (b"x", "kind=.stp&position=abc"), (b"", "axis=z")):
            status, answer = self.send_cad(data, query)
            self.assertEqual(status, 400, query)
            self.assertTrue(answer["error"])
        self.assertEqual(self.send_cad(b"{}", "kind=.stp", "text/plain")[0], 415)

    def test_app_survives_a_crash_while_reading(self):
        self.send_cad(b"hello", "kind=.stp")
        self.server.cad._process.kill()
        self.server.cad._process.join()
        self.assertEqual(self.send_cad(b"hello", "kind=.stp")[0], 400)
        self.assertEqual(self.call("GET", "/tunnel")[0], 200)

    def test_unsafe_requests_are_refused(self):
        self.assertEqual(self.call("POST", "/api/start", {"top": 5})[0], 400)
        self.assertEqual(self.call("POST", "/api/start", {}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("POST", "/api/tunnel/start", {"shape": "custom"})[0], 400)
        self.assertEqual(self.call("POST", "/api/tunnel/other", {})[0], 404)
        self.assertEqual(self.call("GET", "/api/state", headers={"Host": "example.com"})[0], 403)


if __name__ == "__main__":
    unittest.main()
