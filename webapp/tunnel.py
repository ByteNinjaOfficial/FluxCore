"""Run one wind-tunnel case at a time in the background for the web page."""
import time
from collections import deque
from dataclasses import dataclass

import numpy as np

from benchmarks.external_flow import published
from fluxcore import shapes
from fluxcore.immersed_body import ImmersedBody
from fluxcore.tunnel import TunnelSettings, TunnelSolver
from fluxcore.tunnel_diagnostics import (coefficients, force_summary, stream_function,
                                         vorticity)
from fluxcore.tunnel_grid import TunnelGrid

from .runner import Runner
from .sampling import even_grid, read_at

LIMITS = {"reynolds": (10, 10_000), "angle": (-90, 90), "cells": (8, 200), "duration": (5, 100)}
NAMES = {"reynolds": "Reynolds number", "angle": "Angle", "cells": "Cells per body length",
         "duration": "Flow time"}
SHAPES = {"circle": shapes.circle, "square": shapes.square, "ellipse": shapes.ellipse}
DISTURBANCE = 0.5  # sideways push that lets a symmetric wake start to swing
START_UP = 2.0  # flow time left out of the force plots: the sudden start is not physical
SECONDS_BETWEEN_SNAPSHOTS = 0.6
STEPS_BETWEEN_LOOKS = 10
MOST_FORCE_POINTS = 500
# Part of the tunnel sent to the page: distances from the body centre.
VIEW = (-1.75, 5.75, -1.6, 1.6)
PIXELS_PER_LENGTH = 32
REPLAY_PIXELS_PER_LENGTH = 16
REPLAY_FRAMES = 60
REPLAY_FRAME_GAP = 0.2  # flow time between replay frames
THIN_CELLS = 3  # a body thinner than this is blurred by the spread-out forces
CHECKED_REYNOLDS = 1000  # above this, only the drag of a level aerofoil was checked
NOISE_CELLS = 0.7  # with fewer, grid-sized speckles appear in the flow
LAYER_CELLS = 1.2  # cells wanted across the estimated boundary-layer scale


@dataclass(frozen=True)
class TunnelCase:
    """One case from the page. The body length and oncoming speed are 1.

    shape: "circle", "square", "ellipse", "naca" or "custom".
    naca: four digits. outline: tuple of (x, y) points for a custom shape.
    angle: degrees nose up. cells: cells per body length. duration: flow time.
    """

    shape: str = "circle"
    reynolds: float = 100
    angle: float = 0
    cells: int = 24
    duration: float = 60
    naca: str = "0012"
    outline: tuple = ()

    @classmethod
    def from_request(cls, values):
        """Check the values sent by the page. Raise ValueError if any is wrong."""
        if not isinstance(values, dict) or set(values) - set(cls.__dataclass_fields__):
            raise ValueError("The request has unknown settings.")
        for name, (low, high) in LIMITS.items():
            value = values.get(name, low)
            number = isinstance(value, (int, float)) and not isinstance(value, bool)
            if not number or not low <= value <= high:
                raise ValueError(f"{NAMES[name]} must be from {low} to {high}.")
        if values.get("cells", 24) != int(values.get("cells", 24)):
            raise ValueError(f"{NAMES['cells']} must be a whole number.")
        if values.get("shape", "circle") not in (*SHAPES, "naca", "custom"):
            raise ValueError("Unknown shape.")
        if not isinstance(values.get("naca", ""), str):
            raise ValueError("The NACA code must be text.")
        case = cls(**{**values, "outline": _points(values.get("outline", ()))})
        try:
            case.body_outline()
        except ValueError as error:
            raise ValueError(f"{str(error)[0].upper()}{str(error)[1:]}.") from None
        return case

    def body_outline(self):
        """Return the outline as placed in the tunnel."""
        if self.shape == "naca":
            outline = shapes.naca4(self.naca)
        elif self.shape == "custom":
            outline = shapes.custom(self.outline)
        else:
            outline = SHAPES[self.shape]()
        return shapes.rotate(outline, self.angle)

    def grid(self):
        outline = self.body_outline()
        (x_low, y_low), (x_high, y_high) = outline.min(axis=0), outline.max(axis=0)
        return TunnelGrid.around((x_low, x_high, y_low, y_high), self.cells)

    def warnings(self):
        """Return plain-language notes about a grid too coarse for this case."""
        notes = []
        thickness = shapes.typical_thickness(self.body_outline()) * self.cells
        if thickness < THIN_CELLS:
            notes.append(f"The body is only about {thickness:.1f} cells thick, so its "
                         "forces are rough. Use more cells.")
        across_layer = self.cells / np.sqrt(self.reynolds)
        if across_layer < LAYER_CELLS:
            wanted = int(np.ceil(LAYER_CELLS * np.sqrt(self.reynolds)))
            advice = f"Use at least {wanted} cells."
            if across_layer < NOISE_CELLS:
                notes.append("The grid is far too coarse for this Reynolds number. Speckles in "
                             "the picture are numerical noise, not vortices, and the forces "
                             f"are not reliable. {advice}")
            else:
                notes.append("The grid is coarse for this Reynolds number. The forces are "
                             f"rough, and the wake may stay steady when it should swing. {advice}")
        if self.reynolds > CHECKED_REYNOLDS:
            notes.append("Above Re 1000 a real wake swirls in three dimensions and turns "
                         "turbulent. This two-dimensional result is a sketch of it.")
        return notes


def _points(outline):
    """Return the outline as a tuple of number pairs, or raise ValueError."""
    if not isinstance(outline, (list, tuple)) or len(outline) > shapes.MAX_OUTLINE_POINTS:
        raise ValueError(f"An outline is a list of at most {shapes.MAX_OUTLINE_POINTS} points.")
    for point in outline:
        if (not isinstance(point, (list, tuple)) or len(point) != 2
                or not all(isinstance(c, (int, float)) and abs(c) < 1e6 for c in point)):
            raise ValueError("Each outline point needs two numbers, x and y.")
    return tuple(map(tuple, outline))


class Sampler:
    """Reads fields of the stretched grid on an even grid that the page can draw."""

    def __init__(self, grid, per_length):
        x0, x1, y0, y1 = VIEW
        self.nx, self.ny = round((x1 - x0) * per_length), round((y1 - y0) * per_length)
        self.grid = grid
        self.x_edges, self.x = even_grid(x0, x1, self.nx)
        self.y_edges, self.y = even_grid(y0, y1, self.ny)

    @staticmethod
    def _read(field, x_known, y_known, x, y, digits):
        return np.round(read_at(field, x_known, y_known, x, y), digits).tolist()

    def flow(self, state, digits=3):
        """Return u, v, pressure, vorticity and stream function as plain lists."""
        g = self.grid
        return {
            "u": self._read(state.u, g.x_faces, g.y_centers, self.x, self.y, digits),
            "v": self._read(state.v, g.x_centers, g.y_faces, self.x, self.y, digits),
            "p": self._read(state.p, g.x_centers, g.y_centers, self.x, self.y, digits),
            "w": self._read(vorticity(state.u, state.v, g), g.x_faces[1:-1], g.y_faces[1:-1],
                            self.x, self.y, 2),
            "psi": self._read(stream_function(state.u, g), g.x_faces, g.y_faces,
                              self.x_edges, self.y_edges, digits + 1)}

    def shape(self):
        x0, x1, y0, y1 = VIEW
        return {"nx": self.nx, "ny": self.ny, "width": x1 - x0, "height": y1 - y0,
                "x0": x0, "y0": y0}


class TunnelSimulation(Runner):
    """Runs wind-tunnel cases."""

    def _solve(self, case, stop):
        grid, outline = case.grid(), case.body_outline()
        solver = TunnelSolver(grid, TunnelSettings(case.reynolds), ImmersedBody(outline, grid))
        state = solver.initial_state(DISTURBANCE)
        sampler, small = Sampler(grid, PIXELS_PER_LENGTH), Sampler(grid, REPLAY_PIXELS_PER_LENGTH)
        body = np.round(outline, 4).tolist()
        frames, forces = deque(maxlen=REPLAY_FRAMES), []
        self._publish(warnings=case.warnings(), outline=body, grid=[grid.nx, grid.ny],
                      published=published(case.shape, case.naca, case.reynolds, case.angle))
        began = last_shown = time.monotonic()

        def snapshot():
            spent = time.monotonic() - began
            late = [row for row in forces if row[0] >= START_UP]
            self._publish(
                step=state.step, time=state.time,
                divergence=float(np.abs(solver.divergence(state.u, state.v)).max()),
                seconds_left=spent * (case.duration / state.time - 1),
                forces=late[::max(1, len(late) // MOST_FORCE_POINTS)],
                summary=force_summary(*zip(*late)) if len(late) > 5 else None,
                flow={**sampler.shape(), **sampler.flow(state), "outline": body})

        status = "finished"
        while state.time < case.duration:
            solver.advance(state)
            if state.step % STEPS_BETWEEN_LOOKS:
                continue
            forces.append((state.time, *coefficients(state.force)))
            if not np.isfinite(forces[-1]).all():
                return "unstable"
            if not frames or state.time - frames[-1]["time"] >= REPLAY_FRAME_GAP:
                frames.append({"time": state.time, **small.flow(state)})
            if stop.is_set():
                status = "stopped"
                break
            if time.monotonic() - last_shown > SECONDS_BETWEEN_SNAPSHOTS:
                snapshot()
                last_shown = time.monotonic()
        snapshot()
        if len(frames) > 1:
            self._keep_recording({**small.shape(), "outline": body, "frames": list(frames)})
        return status
