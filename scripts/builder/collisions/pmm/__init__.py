"""Pmm fixed contacts."""

from itertools import product

from builder.collisions.common import facets, passage
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    passage(m, "entry", X, 0, 1.14, 0.742, outer=2.16)
    # Missing racks leave full-depth recesses on three sides. Keep these open.
    for j, (a, b) in enumerate(((1.14, 1.23), (2.25, 3.35), (4.39, 5.51))):
        passage(
            m,
            f"bank_{j}",
            X,
            a,
            b,
            1.135,
            2.16,
            panels={(Y, -1): 1.150, (Z, -1): 1.146},
        )
    for j, (a, b) in enumerate(((1.23, 2.25), (3.35, 4.39))):
        facets(m, f"bay_{j}", X, a, b, 2.09, 12)
        if j == 0:
            block(m, "nadir", (a, b), (-1.16, 1.16), (-2.16, -1.135))
        for i, (y, z) in enumerate(product((-1, 1), repeat=2)):
            block(m, f"jamb_{j}_{i}", (a, b), (y, 2.16 * y), (z, 2.16 * z))
    facets(m, "aft", X, 5.50, 6, (1.86, 1.0), 12)
    block(m, "end", (6, 6.1), (-1.23, 1.23), (-1.23, 1.23))
    # Narrow perimeter members span the empty bays. No slab across the opening.
    for axis, top, back, span, edge in (
        (Y, -1138, -1150, (-936, 936), 935),
        (Y, 1108.2, 1135, (-936, 936), 935),
        (Z, -1134.2, -1146, (-962, 910), -961),
        (Z, 1111.8, 1135, (-962, 910), -961),
    ):
        for start, end in ((1206, 2221), (2287, 3302), (3364, 4378), (4445, 5460)):
            cabin.guides.run(axis, top, back, X, (start, end), span, 38, 10.6, 11.2)
            cabin.guides.run(
                axis,
                top,
                back,
                3 - axis,
                (edge,),
                (start + 19, end - 19),
                38,
                12.7,
                11.2,
            )
