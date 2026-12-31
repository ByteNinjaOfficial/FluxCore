import http.client
import json
import threading
import time
import unittest

from webapp.server import HOST, create_server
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
        for path in ("/", "/style.css", "/plots.js", "/app.js"):
            self.assertEqual(self.call("GET", path)[0], 200)
        self.assertEqual(self.call("GET", "/../README.md")[0], 404)

    def test_run_matches_the_benchmark(self):
        self.assertEqual(self.call("POST", "/api/start", {"reynolds": 100, "cells": 32})[0], 200)
        report = self.wait_until_finished()
        self.assertEqual(report["status"], "converged")
        self.assertLess(report["divergence"], 1e-10)
        self.assertLess(report["flow"]["benchmark"]["errors"]["u"]["max"], 0.01)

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
