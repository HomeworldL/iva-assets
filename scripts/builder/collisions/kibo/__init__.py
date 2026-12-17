"""Kibo fixed contacts."""

import numpy as np
from builder.collisions.common import passage
from builder.common.shapes import BASIS, X, Y, Z, block, primitive


def build(cabin):
    m = cabin.body
    passage(m, "entry", Y, 0, 1.05, 0.686)
    passage(m, "rack_bank", Y, 1.05, 7.54, 1.091, 1.55, skip=((Z, 1),))
    block(m, "overhead", (-1.2, 1.2), (1.05, 6.94), (1.09, 1.23))
    passage(m, "transfer", Y, 7.54, 9.76, 1.16, 1.55, skip=((Z, 1), (X, 1), (X, -1)))
    for j, s in enumerate((-1, 1)):
        block(m, f"side_{j}", (1.43 * s, 1.55 * s), (7.54, 9.76), (-1.24, 1.45))
        block(m, f"shoulder_{j}", (0.69 * s, 1.55 * s), (6.94, 8.31), (1.10, 1.22))
    # This branch is offset from the module origin by the JLP ring position.
    for j, s in enumerate((-1, 1)):
        block(m, f"jlp_edge_{j}", (0.69 * s, 0.78 * s), (6.94, 8.31), (1.10, 1.87))
        y = 7.624 + s * 0.69
        block(m, f"jlp_lip_{j}", (-0.78, 0.78), (y, y + 0.09 * s), (1.09, 1.87))
    block(m, "port_roof", (-1.55, 1.55), (8.31, 9.76), (1.30, 1.45))
    block(m, "stowed_hatch", (-1.55, 1.55), (8.31, 8.41), (1.10, 1.30))
    block(m, "end", (-1.55, 1.55), (9.75, 9.85), (-1.24, 1.45))
    # The upper handles are on the two bevels outside the JLP throat.
    for j, sign in enumerate((-1, 1)):
        normal = np.array([sign, 0.0, 1.0]) / np.sqrt(2)
        tangent = np.cross(BASIS[Y], normal)
        primitive(
            m,
            f"shoulder_bevel_{j}",
            [sign * 0.907, 7.63, 1.343 if sign < 0 else 1.3215],
            [0.06, 0.56, 0.33],
            np.column_stack((normal, BASIS[Y], -tangent)),
        )
    # Fixed science airlock projecting into the transfer bay.
    primitive(
        m,
        "science_airlock",
        [0, 9.08, -0.45],
        [1.38, 1.45],
        np.column_stack((BASIS[Z], BASIS[X], BASIS[Y])),
        "cylinder",
    )

    # Tangent mounting strip on the curved science airlock.
    normal = np.array([0.52, 0.0, np.sqrt(1 - 0.52**2)])
    primitive(
        m,
        "science_airlock_mount",
        [0, 8.89, -0.45] + 0.702 * normal,
        [0.0364, 1.07, 0.28],
        np.column_stack((normal, BASIS[Y], np.cross(normal, BASIS[Y]))),
    )
    # The Japanese rack faces have solid 25.6 mm strips, not slotted rails.
    rows = (1073, 2089, 2144, 3161, 3214, 4231, 4281, 5297, 5345, 6362, 6414, 7431)
    for sign in (-1, 1):
        cabin.guides.run(X, sign * 1079, sign * 1091, Y, rows, (-862, 890), 25.6, 0)
    cabin.guides.run(Z, -1075.2, -1091, Y, rows, (-880, 872), 25.6, 0)
    cabin.guides.run(Z, 1076.7, 1090, Y, rows[:-2], (-882, 871), 25.6, 0)
