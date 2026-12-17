"""Exposed handrail tracks measured on the pinned ISS E rack meshes."""

from typing import NamedTuple

import numpy as np
from builder.common.shapes import block


class Guide(NamedTuple):
    # Signed module coordinates in metres. The remaining axis runs along the slot.
    normal: int
    depth: float
    across: int
    center: float
    span: tuple

    def matches(self, point, direction):
        along = 3 - self.normal - self.across
        return (
            direction[self.normal] * np.sign(self.depth) > 0.99
            and abs(point[self.normal] - self.depth) < 0.025
            and abs(point[self.across] - self.center) < 0.013
            and self.span[0] <= point[along] <= self.span[1]
        )


class Guides(list):
    """Track runs in millimetres. Retain their seating planes for rail supports."""

    def __init__(self, module):
        super().__init__()
        self.module = module

    def run(
        self, normal, top, back, across, centers, span, width=26, slot=12, recess=7.8
    ):
        along = 3 - normal - across
        assert abs(back) > abs(top) and width > slot
        floor = np.sign(top) * min(abs(back), abs(top) + recess)
        for center in centers:
            tag = f"guide_{len(self):02d}"
            self.append(
                Guide(
                    normal,
                    top / 1000,
                    across,
                    center / 1000,
                    tuple(v / 1000 for v in span),
                )
            )

            def piece(suffix, left, right, front, rear, center=center, tag=tag):
                limits = np.empty((3, 2))
                limits[normal] = front, rear
                limits[across] = center + left, center + right
                limits[along] = span
                block(self.module, tag + suffix, *(limits / 1000))

            if not slot:
                piece("_rib", -width / 2, width / 2, top, back)
                continue
            piece("_lip_0", -width / 2, -slot / 2, top, floor)
            piece("_lip_1", slot / 2, width / 2, top, floor)
            if floor != back:
                piece("_base", -width / 2, width / 2, floor, back)
