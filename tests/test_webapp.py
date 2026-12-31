import http.client
import json
import re
import threading
import time
import unittest
from pathlib import Path

from webapp.server import HOST, PAGES, create_server
from webapp.simulation import CavityCase


class TestCavityCase(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        for bad in ({"reynolds": 0}, {"reynolds": "100"}, {"reynolds": float("nan")},
                    {"cells": 32.5}, {"cells": True}, {"top": 2}, {"top": 0},
                    {"other": 1}, [], {"cells": 128, "width": 2}):
            with self.assertRaises(ValueError):
                CavityCase.from_request(bad)

    def test_benchmark_only_for_the_standard_cavity(self):
        self.assertTrue(CavityCase(reynolds=400).has_benchmark())
        self.assertFalse(CavityCase(reynolds=300).has_benchmark())
        self.assertFalse(CavityCase(bottom=1).has_benchmark())
        self.assertFalse(CavityCase(width=2).has_benchmark())


class TestDocsPage(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]

    def setUp(self):
        self.page = (self.ROOT / "webapp/static/docs.html").read_text(encoding="utf-8")

    def test_accuracy_table_matches_the_benchmark_results(self):
        results = (self.ROOT / "docs/benchmark_results.md").read_text(encoding="utf-8")
        table = self.page.split('id="accuracy-table"')[1].split("</table>")[0]
        shown = re.findall(r"<tr><td>(\d+)</td><td>([\d.]+)</td><td>([\d.]+)</td></tr>", table)
        self.assertEqual([row[0] for row in shown], ["100", "400", "1000"])
        for reynolds, *largest in shown:
            for component, value in zip("uv", largest):
                row = rf"\| {reynolds} \| 128 × 128 \| {component} \| [\d.]+ \| ([\d.]+) \|"
                self.assertEqual(re.search(row, results).group(1), value)

    def test_links_lead_somewhere(self):
        for target in re.findall(r'href="#([\w-]+)"', self.page):
            self.assertIn(f'<section id="{target}">', self.page)
        script = (self.ROOT / "webapp/static/app.js").read_text(encoding="utf-8")
        for case in re.findall(r'href="/\?case=(\w+)"', self.page):
            self.assertRegex(script, rf"\n  {case}: {{ name:")


class TestServer(unittest.TestCase):
    def setUp(self):
        self.server = create_server(0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.simulation.stop()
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

    def wait_until_finished(self):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            report = json.loads(self.call("GET", "/api/state")[1])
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
        self.assertEqual((replay["nx"], replay["ny"]), (32, 16))
        self.assertEqual(frames[0]["time"], 0)
        self.assertEqual(max(map(max, frames[0]["u"])), 0)
        self.assertEqual(frames[-1]["time"], report["time"])
        self.assertLessEqual(len(frames), 62)
        times = [frame["time"] for frame in frames]
        self.assertEqual(times, sorted(set(times)))
        fine = report["flow"]["u"]
        corner = (fine[0][0] + fine[0][1] + fine[1][0] + fine[1][1]) / 4
        self.assertAlmostEqual(frames[-1]["u"][0][0], corner, places=3)

    def test_run_can_be_stopped(self):
        self.call("POST", "/api/start", {"reynolds": 1000, "cells": 64})
        self.call("POST", "/api/stop", {})
        self.assertEqual(self.wait_until_finished()["status"], "stopped")

    def test_unsafe_requests_are_refused(self):
        self.assertEqual(self.call("POST", "/api/start", {"top": 5})[0], 400)
        self.assertEqual(self.call("POST", "/api/start", {}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("GET", "/api/state", headers={"Host": "example.com"})[0], 403)


if __name__ == "__main__":
    unittest.main()
