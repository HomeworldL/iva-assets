"""Tranquility fixed contacts."""

from builder.collisions.common import hub
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    hub(
        m,
        Y,
        -3.78,
        1.365,
        -4.30,
        1.80,
        panels={(X, -1): 1.090, (Z, -1): 1.090, (Z, 1): 1.090},
        branches={(X, -1): 1.77, (Z, -1): 1.83},
    )
    block(m, "colbert_deck", (-0.10, 1.07), (-2.71, -2.47), (-0.88, 0.9))
    block(m, "colbert_console", (-0.91, 0.14), (-3.45, -2.76), (-1.07, -0.81))
    block(m, "whc", (0.10, 1.07), (-1.15, -0.75), (-0.98, 0.95))
    block(m, "whc_partition", (0.34, 1.07), (-1.92, -1.76), (-0.95, 0.95))
    cabin.guides.run(X, -1080, -1090, Y, (-3505, -2501, -2423, -1407), (-878, 846))
    cabin.guides.run(Z, -1081, -1090, Y, (-3505, -2490, -2425, -1409), (-841, 916))
    cabin.guides.run(Z, 1081, 1090, Y, (-3516, -2501, -2423, -1407), (-914, 843))
