"""Run settings in non-dimensional form, and the time-step limits."""
from dataclasses import dataclass

from .grid import Grid2D


@dataclass(frozen=True)
class SolverSettings:
    """Numerical settings for one run. Velocity scale and length scale are 1.

    reynolds: Reynolds number, so the viscous coefficient is 1/reynolds.
    time_step: fixed time step, or None to choose it from the stability limits.
    safety: fraction of the smallest stability limit used when choosing it.
    reference_speed: largest speed expected in the flow, used by the limits.
    tolerance: steady when the velocity changes by less than this per unit time.
    check_interval: number of steps between convergence checks.
    required_checks: consecutive passed checks needed to call the flow steady.
    max_steps: stop here and report "not converged" if still unsteady.
    body_force: constant (x, y) force per unit mass, used to drive channel flow.
    """

    reynolds: float
    time_step: float | None = None
    safety: float = 0.8
    reference_speed: float = 1.0
    tolerance: float = 1e-6
    check_interval: int = 50
    required_checks: int = 3
    max_steps: int = 200_000
    body_force: tuple[float, float] = (0.0, 0.0)

    def __post_init__(self):
        for name in ("reynolds", "safety", "reference_speed", "tolerance",
                     "check_interval", "required_checks", "max_steps"):
            if not getattr(self, name) > 0:
                raise ValueError(f"{name} must be positive")
        if self.time_step is not None and not self.time_step > 0:
            raise ValueError("time_step must be positive")


def time_step_limits(grid: Grid2D, reynolds, speed=1.0):
    """Return the estimated stability limits of the explicit scheme.

    diffusion:  viscous limit on this grid.
    convection: forward Euler with central convection, 2 / (Re * speed^2).
    cfl:        the fluid may cross at most one cell per step.
    The last two are estimates for a nonlinear flow, not guarantees.
    """
    return {
        "diffusion": reynolds / (2 * (1 / grid.dx**2 + 1 / grid.dy**2)),
        "convection": 2 / (reynolds * speed**2),
        "cfl": min(grid.dx, grid.dy) / speed,
    }


def choose_time_step(grid: Grid2D, settings: SolverSettings):
    """Return the requested time step, or a safe one from the limits."""
    if settings.time_step is not None:
        return settings.time_step
    limits = time_step_limits(grid, settings.reynolds, settings.reference_speed)
    return settings.safety * min(limits.values())
