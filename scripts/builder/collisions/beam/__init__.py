"""Beam fixed contacts."""

from builder.collisions.common import facets
from builder.common.shapes import X, block


def build(cabin):
    m = cabin.body
    facets(m, "entry", X, -0.62, 0, 0.65, 8, thick=0.35)
    facets(m, "liner", X, -3.65, -0.62, 0.76, 12)
    block(m, "stowage", (-2.49, -0.62), (0.51, 0.76), (-0.27, 0.27))
    block(m, "end", (-3.77, -3.65), (-0.86, 0.86), (-0.86, 0.86))
