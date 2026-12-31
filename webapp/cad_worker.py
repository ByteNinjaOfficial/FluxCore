"""Reads CAD files in a separate process.

A damaged file can make the CAD library hang or crash. In its own process that
only loses the file, not the app or a running simulation. The process keeps the
last file open, so moving the cut does not read it again.
"""
import multiprocessing
import threading

from fluxcore.cad_import import load_shape_from_bytes, section

SECONDS_ALLOWED = 90


def _serve(pipe):
    """Answer requests until the pipe closes. Runs in the separate process."""
    shape = None
    while True:
        try:
            data, kind, axis, position = pipe.recv()
        except EOFError:
            return
        try:
            if data is not None:
                shape = None
                shape = load_shape_from_bytes(data, kind)
            if shape is None:
                raise ValueError("load a file first")
            found = section(shape, axis, position)
            pipe.send(("ok", {"points": found.points.round(6).tolist(), "axis": found.axis,
                              "position": found.position, "flat": found.flat,
                              "notes": list(found.notes)}))
        except ValueError as error:
            pipe.send(("refused", str(error)))
        except Exception as error:  # the library raises many kinds of its own
            pipe.send(("refused", f"the geometry could not be read ({type(error).__name__})"))


class CadWorker:
    """Hands files to the separate process, one at a time."""

    def __init__(self):
        self._lock = threading.Lock()
        self._process = self._pipe = None

    def _start(self):
        context = multiprocessing.get_context("spawn")
        self._pipe, far_end = context.Pipe()
        self._process = context.Process(target=_serve, args=(far_end,), daemon=True)
        self._process.start()
        far_end.close()

    def read(self, data, kind, axis=None, position=0.5):
        """Return the outline as plain values, or raise ValueError.

        data: contents of a new file, or None to cut the last one again.
        """
        with self._lock:
            if self._process is None or not self._process.is_alive():
                self._stop()
                self._start()
            try:
                self._pipe.send((data, kind, axis, position))
                if not self._pipe.poll(SECONDS_ALLOWED):
                    self._stop()
                    raise ValueError(f"the file took more than {SECONDS_ALLOWED} seconds to read; "
                                     "try a simpler model")
                status, answer = self._pipe.recv()
            except (EOFError, OSError):
                self._stop()
                raise ValueError("the CAD library could not handle this file") from None
        if status != "ok":
            raise ValueError(answer)
        return answer

    def _stop(self):
        if self._process is not None:
            self._process.kill()
            self._process.join()
            self._pipe.close()
        self._process = self._pipe = None

    def stop(self):
        """End the separate process."""
        with self._lock:
            self._stop()
