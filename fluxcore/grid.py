"""Uniform rectangular staggered (MAC) grid."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Grid2D:
    """A domain [0, lx] × [0, ly], with arrays ordered [y, x]."""

    nx: int = 40
    ny: int = 40
    lx: float = 1.0
    ly: float = 1.0

    def __post_init__(self):
        for name in ("nx", "ny"):
            n = getattr(self, name)
            if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 3:
                raise ValueError(f"{name} must be an integer >= 3")
        for name in ("lx", "ly"):
            length = getattr(self, name)
            if not np.isfinite(length) or length <= 0:
                raise ValueError(f"{name} must be positive and finite")

    @property
    def dx(self):
        return self.lx / self.nx

    @property
    def dy(self):
        return self.ly / self.ny

    @property
    def x_faces(self):
        return np.linspace(0, self.lx, self.nx + 1)

    @property
    def y_faces(self):
        return np.linspace(0, self.ly, self.ny + 1)

    @property
    def x_centers(self):
        return (self.x_faces[:-1] + self.x_faces[1:]) / 2

    @property
    def y_centers(self):
        return (self.y_faces[:-1] + self.y_faces[1:]) / 2

    def pressure_coordinates(self):
        """Pressure cell centers; shape (ny, nx)."""
        return np.meshgrid(self.x_centers, self.y_centers)

    def u_coordinates(self):
        """Horizontal velocity on vertical faces; shape (ny, nx+1)."""
        return np.meshgrid(self.x_faces, self.y_centers)

    def v_coordinates(self):
        """Vertical velocity on horizontal faces; shape (ny+1, nx)."""
        return np.meshgrid(self.x_centers, self.y_faces)

    def zero_fields(self):
        """Return p, u and v initialized to zero (non-dimensional)."""
        return (np.zeros((self.ny, self.nx)),
                np.zeros((self.ny, self.nx + 1)),
                np.zeros((self.ny + 1, self.nx)))
