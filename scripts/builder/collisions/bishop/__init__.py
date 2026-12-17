"""Bishop fixed contacts."""

from builder.collisions.common import facets
from builder.common.shapes import Y, block


def build(cabin):
    m = cabin.body
    facets(m, "entry", Y, 0, 0.32, 0.66, 8, thick=0.35)
    facets(m, "liner", Y, 0.32, 1.51, 0.75, 12)
    block(m, "end", (-0.85, 0.85), (1.51, 1.61), (-0.85, 0.85))
