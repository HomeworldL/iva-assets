"""Cupola fixed contacts."""

import numpy as np
from builder.collisions.common import facets
from builder.common.shapes import Z, block


def build(cabin):
    m = cabin.body
    facets(m, "entry", Z, -0.39, 0, 0.72, 8, thick=0.35)
    facets(m, "cabin", Z, -0.68, -0.39, 0.889, 6, phase=np.pi / 6)
    facets(m, "windows", Z, -1.25, -0.68, (0.416, 0.889), 6, phase=np.pi / 6)
    block(m, "central_window", (-0.54, 0.54), (-0.54, 0.54), (-1.32, -1.25))
    block(m, "workstation", (0.35, 0.55), (-0.46, 0.44), (-0.85, -0.42))
