"""Outlines of bodies placed in the flow, as (points, 2) arrays of x and y.

Every outline is scaled so that its reference length is 1: the diameter of a
cylinder, the side of a square, the chord of an aerofoil. Positive angles turn
the nose up, which is the angle of attack.
"""
import numpy as np

SMOOTH_POINTS = 400
MAX_OUTLINE_POINTS = 2000


def circle():
    """Circle of diameter 1 centred on the origin."""
    angle = np.linspace(0, 2 * np.pi, SMOOTH_POINTS, endpoint=False)
    return 0.5 * np.column_stack((np.cos(angle), np.sin(angle)))


def square():
    """Square of side 1 centred on the origin."""
    return np.array([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)])


def ellipse(thickness=0.25):
    """Ellipse of length 1 and the given thickness."""
    return circle() * (1.0, thickness)


def naca4(code="0012"):
    """NACA four-digit aerofoil of chord 1 with a closed trailing edge."""
    if len(code) != 4 or not (code.isascii() and code.isdigit()) or int(code[2:]) == 0:
        raise ValueError("a NACA code has four digits, such as 0012 or 4412")
    camber, position, thickness = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    if (camber == 0) != (position == 0):
        raise ValueError("the first two NACA digits must both be zero or both be non-zero")
    x = (1 - np.cos(np.linspace(0, np.pi, SMOOTH_POINTS // 2 + 1))) / 2
    half = 5 * thickness * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2
                            + 0.2843 * x**3 - 0.1036 * x**4)
    line, slope = np.zeros_like(x), np.zeros_like(x)
    if camber:
        front = x < position
        scale = np.where(front, position, 1 - position)**2
        line = camber / scale * np.where(front, 2 * position * x - x**2,
                                         1 - 2 * position + 2 * position * x - x**2)
        slope = 2 * camber / scale * (position - x)
    tilt = np.arctan(slope)
    upper = np.column_stack((x - half * np.sin(tilt), line + half * np.cos(tilt)))
    lower = np.column_stack((x + half * np.sin(tilt), line - half * np.cos(tilt)))
    return np.vstack((upper[::-1], lower[1:-1])) - (0.5, 0.0)


def _crosses_itself(points):
    """True when two sides that are not neighbours cross."""
    a, b = points, np.roll(points, -1, axis=0)

    def side(p, q, r):
        return np.sign((q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1])
                       - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0]))

    a1, b1, a2, b2 = a[:, None], b[:, None], a[None], b[None]
    return bool(np.any((side(a1, b1, a2) * side(a1, b1, b2) < 0)
                       & (side(a2, b2, a1) * side(a2, b2, b1) < 0)))


def custom(points):
    """Check an outline drawn by the user, centre it and scale its longest side to 1."""
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or not np.all(np.isfinite(points)):
        raise ValueError("the outline must be a list of x, y points")
    if len(points) > MAX_OUTLINE_POINTS:
        raise ValueError(f"the outline has more than {MAX_OUTLINE_POINTS} points")
    points = points[np.any(points != np.roll(points, 1, axis=0), axis=1)]
    if len(points) < 3:
        raise ValueError("the outline needs at least three different points")
    low, high = points.min(axis=0), points.max(axis=0)
    points = (points - (low + high) / 2) / (high - low).max()
    if _crosses_itself(points):
        raise ValueError("the outline crosses itself; list the points in order around the edge")
    if area(points) < 1e-4:
        raise ValueError("the outline has no area")
    return points


def rotate(points, degrees):
    """Turn an outline nose up by `degrees` about the origin."""
    angle = np.radians(degrees)
    x, y = points.T
    return np.column_stack((x * np.cos(angle) + y * np.sin(angle),
                            y * np.cos(angle) - x * np.sin(angle)))


def area(points):
    """Area inside a closed outline."""
    x, y = points.T
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def perimeter(points):
    """Length around a closed outline."""
    return np.hypot(*(np.roll(points, -1, axis=0) - points).T).sum()


def typical_thickness(points):
    """Area divided by half the perimeter: about the mean thickness of a slim body."""
    return 2 * area(points) / perimeter(points)


def evenly_spaced(points, spacing):
    """Return points at equal distances around a closed outline."""
    closed = np.vstack((points, points[:1]))
    along = np.r_[0.0, np.cumsum(np.hypot(*np.diff(closed, axis=0).T))]
    count = max(8, int(round(along[-1] / spacing)))
    places = np.linspace(0, along[-1], count, endpoint=False)
    return np.column_stack([np.interp(places, along, closed[:, k]) for k in (0, 1)])
