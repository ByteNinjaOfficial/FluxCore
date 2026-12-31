"""Runs one case at a time in the background and keeps its latest report."""
import threading
from dataclasses import asdict


class Runner:
    """Holds the current run. Safe to use from several request threads.

    A subclass supplies `_solve(case, stop)`, which runs the case, calls
    `_publish` with results, checks `stop` regularly and returns the final status.
    """

    def __init__(self):
        self._lock = threading.Lock()  # guards the report
        self._control = threading.RLock()  # one start or stop at a time
        self._stop = threading.Event()
        self._thread = None
        self._report = {"version": 0, "status": "idle"}
        self._recording = None

    def start(self, case):
        """Stop any current run and start this one."""
        with self._control:
            self.stop()
            self._stop = threading.Event()
            with self._lock:
                self._report = {"version": self._report["version"] + 1, "status": "running",
                                "case": asdict(case), "history": []}
                self._recording = None
            self._thread = threading.Thread(target=self._work, args=(case, self._stop),
                                            daemon=True)
            self._thread.start()

    def stop(self):
        """Ask the current run to stop, and wait for it."""
        with self._control:
            self._stop.set()
            if self._thread is not None:
                self._thread.join()

    def report(self):
        """Return the latest snapshot. "version" rises with every change."""
        with self._lock:
            return dict(self._report)

    def recording(self):
        """Return the replay of the last finished run, or None."""
        with self._lock:
            return self._recording

    def _publish(self, **changes):
        with self._lock:
            self._report = {**self._report, **changes,
                            "version": self._report["version"] + 1}

    def _keep_recording(self, recording):
        with self._lock:
            self._recording = recording

    def _work(self, case, stop):
        try:
            self._publish(status=self._solve(case, stop))
        except Exception as error:
            self._publish(status="failed", message=str(error))
            raise
