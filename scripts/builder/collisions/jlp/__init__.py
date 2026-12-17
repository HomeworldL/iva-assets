"""Jlp fixed contacts."""

from builder.collisions.common import passage
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    passage(m, "entry", Z, 0, 0.75, 0.702)
    for j, sign in enumerate((-1, 1)):
        block(
            m,
            f"entry_lip_{j}",
            (sign * 0.700, sign * 0.775),
            (-0.32, 0.32),
            (0.75, 0.79),
        )
    passage(m, "rack_bank", Z, 0.75, 2.99, 1.10)
    block(m, "end", (-1.2, 1.2), (-1.2, 1.2), (2.99, 3.06))
    for axis in (X, Y):
        for sign in (-1, 1):
            cabin.guides.run(
                axis,
                sign * 1081,
                sign * 1100,
                Z,
                (806, 1822, 1890, 2906),
                (-879, 879),
            )
