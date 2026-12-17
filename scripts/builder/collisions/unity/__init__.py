"""Unity fixed contacts."""

import numpy as np
from builder.collisions.common import hub
from builder.common.shapes import X, Y, Z


def build(cabin):
    m = cabin.body
    hub(m, X, -2.5, 1.475, -3.05, 1.91)
    for axis, depth, span in (
        (Y, -1053.7, (-923, 926)),
        (Y, 1039.7, (-935, 914)),
        (Z, -1050.1, (-897, 859)),
        (Z, 1064, (-935, 914)),
    ):
        cabin.guides.run(
            axis,
            depth,
            np.sign(depth) * 1070,
            X,
            (-2385, -1370),
            span,
            38,
            10.6,
            11.2,
        )
