"""FluxCore: an educational 2D incompressible-flow solver."""
from .boundary_conditions import CavityWalls, PeriodicChannel
from .grid import Grid2D
from .operators import divergence, pressure_gradient, laplacian_interior
from .settings import SolverSettings
from .solver import ProjectionSolver

__version__ = "1.1.0"
