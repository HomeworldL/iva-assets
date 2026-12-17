"""Airlock fixed contacts."""

import numpy as np
from builder.collisions.common import facets, passage
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    passage(m, "entry", Y, -0.31, 0, 0.736, 1.74)
    passage(m, "equipment", Y, -2.07, -0.31, 1.09, 1.74, skip=((Z, -1), (Z, 1)))
    for j, s in enumerate((-1, 1)):
        block(m, f"stowage_{j}", (-1.16, 1.16), (-2.07, -0.31), (1.63 * s, 1.74 * s))
    passage(m, "transfer", Y, -2.62, -2.07, 0.74, 1.74)
    facets(m, "crew_lock", Y, -5.03, -2.62, 0.78, 12, thick=0.32)
    block(m, "eva_hatch", (-0.52, 0.52), (-4.66, -3.64), (-0.83, -0.747))
    block(m, "end", (-0.87, 0.87), (-5.13, -5.03), (-0.87, 0.87))
    for depth in (-1082.8, 1080.4):
        cabin.guides.run(X, depth, np.sign(depth) * 1090, Y, (-1696, -678), (-892, 751))
