"""Harmony fixed contacts."""

import numpy as np
from builder.collisions.common import hub
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    hub(m, X, -3.78, 1.365, -4.30, 1.80, branches={(Z, -1): 1.88})
    # Four projecting crew quarters, not a continuous narrow tunnel.
    for side in (Y, Z):
        for sign in (-1, 1):
            limits = [(-3.37, -2.51), (-0.53, 0.53), (-0.53, 0.53)]
            limits[side] = (0.79 * sign, 1.07 * sign)
            block(m, f"quarters_{side}_{int(sign > 0)}", *limits)
    for axis, depth in ((Y, -1068.5), (Y, 1067.7), (Z, -1068), (Z, 1068.3)):
        cabin.guides.run(
            axis,
            depth,
            np.sign(depth) * 1070,
            X,
            (-3489, -2485, -2420, -1416),
            (-864, 864),
            28,
            7.7,
        )
