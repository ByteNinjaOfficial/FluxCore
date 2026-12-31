"""Read a 2D outline from a STEP or IGES file, using the OpenCascade library.

A flat drawing gives its outer edge. A solid or surface model is cut by a plane,
and the edge of the cut is used. Lengths come back in millimetres, whatever unit
the file was written in.
"""
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

STEP_KINDS, IGES_KINDS = (".stp", ".step"), (".igs", ".iges")
AXES = "xyz"
# The two directions seen when looking along each axis: across the page, then up.
SEEN = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}
FLAT = 1e-6  # thinner than this fraction of its size, a model counts as a flat drawing
JOIN = 1e-4  # edges this close together are joined, as a fraction of the size
LARGEST_GAP = 0.05  # an open outline is closed by a straight line up to this fraction
CURVE_ERROR = 2e-4  # largest distance from a curve to its straight pieces, as a fraction
CURVE_ANGLE = 0.1  # largest turn between straight pieces, in radians
MOST_POINTS = 1000
SAME_SECTION = 0.01  # sections whose areas differ by less count as equal


@dataclass(frozen=True)
class Section:
    """points: (n, 2) outline in mm. axis: "x", "y" or "z", the direction looked along.
    position: where the cut was made, from 0 to 1. flat: True for a 2D drawing.
    notes: plain-language remarks about what was left out or repaired.
    """

    points: np.ndarray
    axis: str
    position: float
    flat: bool
    notes: tuple


def load_shape(path):
    """Return the OpenCascade shape in a STEP or IGES file."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.IGESControl import IGESControl_Reader
    from OCP.STEPControl import STEPControl_Reader

    kind = Path(path).suffix.lower()
    if kind not in STEP_KINDS + IGES_KINDS:
        raise ValueError("the file must be .stp, .step, .igs or .iges")
    reader = STEPControl_Reader() if kind in STEP_KINDS else IGESControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError("the file could not be read as STEP or IGES")
    reader.TransferRoots()
    shape = reader.OneShape()
    if shape is None or shape.IsNull():
        raise ValueError("the file has no geometry in it")
    return shape


def load_shape_from_bytes(data, kind):
    """Return the shape in the contents of a file. kind: its ending, such as ".stp"."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"model{kind}"
        path.write_bytes(data)
        return load_shape(path)


def _limits(shape):
    """Return the lowest and highest corner of the model, in mm."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    if box.IsVoid():
        raise ValueError("the file has no geometry in it")
    return tuple(np.array([corner.X(), corner.Y(), corner.Z()])
                 for corner in (box.CornerMin(), box.CornerMax()))


def _edges(shape):
    """Return each edge of a shape once, with the number of faces that use it."""
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS
    from OCP.collections import (
        IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeMap)

    users = EdgeMap()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, users)
    return [(TopoDS.Edge(users.FindKey(k)), users.FindFromIndex(k).Size())
            for k in range(1, users.Extent() + 1)]


def _flat_edges(shape, tolerance):
    """Return the outer and hole edges of a flat drawing."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing

    edges = _edges(shape)
    if any(count for _, count in edges):
        # Join neighbouring faces first, so that the edges between them drop out.
        sewing = BRepBuilderAPI_Sewing(tolerance)
        sewing.Add(shape)
        sewing.Perform()
        edges = [(edge, count) for edge, count in _edges(sewing.SewedShape()) if count == 1]
    return [edge for edge, _ in edges]


def _cut_edges(shape, axis, place):
    """Return the edges where the plane axis = place meets the model."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

    direction = [0.0, 0.0, 0.0]
    direction[AXES.index(axis)] = 1.0
    plane = gp_Pln(gp_Pnt(*(place * d for d in direction)), gp_Dir(*direction))
    cut = BRepAlgoAPI_Section(shape, plane, False)
    cut.Approximation(True)
    cut.Build()
    return [edge for edge, _ in _edges(cut.Shape())] if cut.IsDone() else []


def _edge_points(edge, seen, size):
    """Return points along one edge, close enough together to follow its curve."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_TangentialDeflection

    curve = BRepAdaptor_Curve(edge)
    places = GCPnts_TangentialDeflection(curve, CURVE_ANGLE, CURVE_ERROR * size)
    found = [places.Value(k) for k in range(1, places.NbPoints() + 1)]
    return np.array([(p.X(), p.Y(), p.Z()) for p in found])[:, list(seen)]


def _chains(pieces, tolerance):
    """Join pieces of line end to end. Return each chain with the gap left in it."""
    pieces, chains = list(pieces), []
    while pieces:
        chain = pieces.pop()
        while pieces and np.hypot(*(chain[0] - chain[-1])) > tolerance:
            ends = np.array([(p[0], p[-1]) for p in pieces])
            distance = np.hypot(*np.moveaxis(ends - chain[-1], -1, 0))
            index, end = np.unravel_index(distance.argmin(), distance.shape)
            if distance[index, end] > tolerance:
                # Nothing continues this end, so try to grow from the other one.
                start = np.hypot(*np.moveaxis(ends - chain[0], -1, 0))
                if start.min() > tolerance:
                    break
                chain = chain[::-1]
                continue
            piece = pieces.pop(index)
            chain = np.vstack((chain, (piece[::-1] if end else piece)[1:]))
        chains.append((chain, float(np.hypot(*(chain[0] - chain[-1])))))
    return chains


def _area(points):
    x, y = (points - points[0]).T
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def _inside(point, outline):
    """True when a point lies inside a closed outline."""
    (x, y), a, b = point, outline, np.roll(outline, -1, axis=0)
    crossing = (a[:, 1] > y) != (b[:, 1] > y)
    a, b = a[crossing], b[crossing]
    return bool(np.sum(x < a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])) % 2)


def _outline(edges, seen):
    """Return the largest closed outline made by the edges, and notes about the rest."""
    from OCP.BRep import BRep_Tool

    edges = [edge for edge in edges if not BRep_Tool.Degenerated_s(edge)]
    if not edges:
        raise ValueError("the cut does not meet the model")
    rough = np.vstack([_edge_points(edge, seen, 1e3) for edge in edges])
    size = np.ptp(rough, axis=0).max()
    pieces = [_edge_points(edge, seen, size) for edge in edges]
    pieces = [p for p in pieces if np.ptp(p, axis=0).max() > JOIN * size]
    loops = [(points, gap) for points, gap in _chains(pieces, JOIN * size)
             if len(points) > 3 and gap <= LARGEST_GAP * size]
    loops = [(points, gap) for points, gap in loops if _area(points) > 1e-6 * size**2]
    if not loops:
        raise ValueError("no closed outline was found; the edges do not join up")
    loops.sort(key=lambda loop: _area(loop[0]), reverse=True)
    (points, gap), others = loops[0], loops[1:]
    notes = []
    if gap > JOIN * size:
        notes.append(f"The outline had a gap of {gap:.3g} mm, closed with a straight line.")
    holes = sum(_inside(other[0], points) for other, _ in others)
    if holes:
        notes.append("Inner outlines were left out, since the outside flow does not reach them.")
    if len(others) > holes:
        notes.append(f"The file has {len(others) - holes + 1} separate shapes here. "
                     "Only the largest is used.")
    if np.hypot(*(points[0] - points[-1])) <= JOIN * size:
        points = points[:-1]
    step = int(np.ceil(len(points) / MOST_POINTS))
    return points[::step], notes


def _best_axis(shape, low, high):
    """Return the axis to look along, such as the span of a wing.

    An axis along which the section stays the same is best. Otherwise it is the one
    with the smallest section, since a tapered wing is thinnest across its profile.
    """
    changes, sizes = {}, {}
    for k, axis in enumerate(AXES):
        areas = []
        for position in (0.3, 0.5, 0.7):
            try:
                edges = _cut_edges(shape, axis, low[k] + position * (high[k] - low[k]))
                areas.append(_area(_outline(edges, SEEN[axis])[0]))
            except ValueError:
                break
        if len(areas) == 3:
            changes[axis], sizes[axis] = np.ptp(areas) / max(areas), areas[1]
    if not sizes:
        raise ValueError("no closed outline was found in any direction")
    constant = [axis for axis, change in changes.items() if change < SAME_SECTION]
    return min(constant or sizes, key=sizes.get)


def section(shape, axis=None, position=0.5):
    """Return the outline of a flat drawing, or of a cut through a 3D model.

    axis: "x", "y" or "z", the direction to look along, or None to choose it.
    position: where to cut, from 0 to 1 across the model along that axis.
    """
    if axis is not None and axis not in SEEN:
        raise ValueError("the axis must be x, y or z")
    if not 0 <= position <= 1:
        raise ValueError("the position must be from 0 to 1")
    low, high = _limits(shape)
    extent = high - low
    if extent.max() <= 0:
        raise ValueError("the file has no geometry in it")
    if extent.min() <= FLAT * extent.max():
        axis = AXES[int(extent.argmin())]
        points, notes = _outline(_flat_edges(shape, JOIN * extent.max()), SEEN[axis])
        return Section(points, axis, 0.5, True, tuple(notes))
    axis = axis or _best_axis(shape, low, high)
    k = AXES.index(axis)
    # Stay just inside, since a cut exactly on an end face is not well defined.
    place = low[k] + np.clip(position, 0.001, 0.999) * extent[k]
    points, notes = _outline(_cut_edges(shape, axis, place), SEEN[axis])
    return Section(points, axis, position, False, tuple(notes))
