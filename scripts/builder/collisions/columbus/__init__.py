"""Columbus fixed contacts."""

from builder.collisions.common import passage
from builder.common.shapes import X, Y, Z, block


def build(cabin):
    m = cabin.body
    passage(m, "entry", Y, -0.995, 0, 0.738)
    passage(
        m,
        "rack_bank",
        Y,
        -5.56,
        -0.995,
        1.116,
        panels={(X, 1): 1.135, (Z, 1): 1.130},
    )
    block(m, "overhead_unit", (-0.82, 0.82), (-5.27, -4.39), (0.85, 1.12))
    block(m, "end", (-1.2, 1.2), (-5.69, -5.56), (-1.2, 1.2))
    # Raised end panel carrying the four handles around the centre.
    block(m, "end_panel", (-0.54, 0.54), (-5.56, -5.495), (-0.54, 0.54))
    cabin.guides.run(
        X,
        -1078.4,
        -1116,
        Y,
        (-5333, -4316, -4253, -3236, -3139, -2122, -2056, -1039),
        (-891, 856),
    )
    cabin.guides.run(X, 1079.5, 1135, Y, (-5334, -4254, -2061), (-899, 847))
    cabin.guides.run(X, 1123.6, 1135, Y, (-3145, -2130), (-909, 940), 38, 10.6, 11.2)
    cabin.guides.run(X, 1123.6, 1135, Z, (960,), (-3126, -2149), 38, 12.7, 11.2)
    cabin.guides.run(
        Z,
        -1083.8,
        -1116,
        Y,
        (-5334, -4317, -4254, -3236, -3147, -2129, -2060, -1043),
        (-872, 874),
    )
    for start, end, offset in (
        (-5330, -4315, 948),
        (-4249, -3234, 948),
        (-3172, -2158, 945),
        (-2046, -1031, 945),
    ):
        cabin.guides.run(Z, 1118.3, 1130, Y, (start, end), (-921, 925), 38, 10.6, 11.2)
        cabin.guides.run(
            Z, 1118.3, 1130, X, (offset,), (start + 19, end - 19), 38, 12.7, 11.2
        )
