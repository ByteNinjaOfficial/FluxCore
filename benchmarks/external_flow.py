"""Published results for flow past bodies, used to check the wind tunnel.

Ranges cover the computed values gathered in the table named in each source.
They were copied from the comparison tables of later papers, not from the
original papers.
"""

LIU = "Liu, Zheng and Sung (1998), quoted by Kolahdouz et al., arXiv:1812.06840, table 2"
STEADY = "four computations gathered by Kolahdouz et al., arXiv:1812.06840, table 1"
DI_ILIO = "Di Ilio et al. (2018) and XFOIL, arXiv:2006.10487, table 1"
DIMPLES = "five computations gathered in arXiv:2507.23564, table 3"

# (shape, Reynolds number, angle): {quantity: (low, high)} and the source.
PUBLISHED = {
    ("circle", 20): ({"drag": (2.05, 2.23)}, STEADY),
    ("circle", 40): ({"drag": (1.52, 1.66)}, STEADY),
    ("circle", 100): ({"drag": (1.35, 1.35), "swing": (0.339, 0.339),
                       "strouhal": (0.164, 0.164)}, LIU),
    ("naca0012", 1000, 0): ({"drag": (0.119, 0.119)}, DI_ILIO),
    ("naca0012", 2000, 0): ({"drag": (0.084, 0.084)}, DI_ILIO),
    ("naca0012", 5000, 0): ({"drag": (0.052, 0.054)}, DI_ILIO),
    ("naca0012", 10000, 0): ({"drag": (0.037, 0.040)}, DI_ILIO),
    ("naca0012", 1000, 10): ({"drag": (0.165, 0.1694), "lift": (0.4152, 0.4367),
                              "strouhal": (0.861, 0.875)}, DIMPLES),
}


def published(shape, naca, reynolds, angle):
    """Return {"values", "source"} for this case, or None if there is no data."""
    key = ("circle", reynolds) if shape == "circle" else (shape + naca, reynolds, angle)
    if key not in PUBLISHED:
        return None
    values, source = PUBLISHED[key]
    return {"values": values, "source": source}
