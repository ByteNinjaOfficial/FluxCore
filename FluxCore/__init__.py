"""FluxCore: a developing educational 2D incompressible-flow solver."""
from .grid import Grid2D
from .operators import divergence, pressure_gradient, laplacian_interior

__version__ = "0.1.0"
