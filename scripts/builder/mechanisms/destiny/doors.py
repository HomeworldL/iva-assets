"""Hinged door cases, service door layouts and independent T-tab catches."""

import numpy as np
from builder.common.mjcf import COLLISION, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import box, solid
from builder.mechanisms.common import cuboid, moving, panel_body, point
from builder.mechanisms.destiny.config import (
    BOLT_RADIUS,
    BOLT_Y,
    MSRR,
    MSRR_STANDOFF,
    MSRR_STROKE,
    catches,
)


def hinged_door(body, rect, *, side=None, offset=0):
    """Fit the case and pivot. Side doors hinge at the spine, lockers at the bottom."""
    name = body.get("name")
    center, width, height = panel_body(body, rect, offset)
    size = [width - 0.009, 0.018, height - 0.009]
    mass = max(0.5, width * height * 4.5)
    com = [0, 0.018 / 2 + 0.001, 0]
    locker = side is None
    if locker:
        # SSP 57000 Rev R, Fig. F.3.1.2.4-1. The hinge is 0.34 in
        # forward of the closed face. Stop at horizontal for access.
        axis, pivot = ([1, 0, 0], [0, -0.34 * 0.0254, -height / 2])
    else:
        axis, pivot = ([0, 0, side], [side * width / 2, 0, 0])
    limit = 90 if locker else 80
    if name in MSRR:
        # ESA 2202_024 at 01:44 shows the right leaf folded onto the left.
        pivot[1] = -MSRR_STANDOFF
        limit = 180
    moving(
        body,
        "hinge",
        axis,
        np.deg2rad(limit),
        mass,
        com,
        cuboid(mass, size),
        pivot=pivot,
        joint_class="iva_locker" if locker else "iva_msrr_door",
    )
    contact = "iva_cevis_panel" if name in MSRR else COLLISION
    box(body, "case", com, size, "alloy", contact)
    return center


def panel_catches(door, center, side):
    """Attach the moving T-tabs to the original lock marks."""
    name = door.get("name")

    def convert(v):
        x, y, z = v
        return np.array([side * x, y, z])

    for index, latch, pos in catches(name):
        start = np.array(pos)
        short = f"latch_{index}"
        origin = start - center
        box(
            door,
            short + "_plate",
            origin + convert([0.011, -0.0015, 0]),
            [0.047, 0.002, 0.061],
            "steel",
            COLLISION,
        )
        box(
            door,
            short + "_slot",
            origin + convert([0.010, -0.003, 0]),
            [0.032, 0.001, 0.021],
            "grip",
        )
        for i, sign in enumerate((-1, 1)):
            box(
                door,
                f"{short}_rib_{i}",
                origin + convert([0.010, -0.0035, sign * 0.015]),
                [0.035, 0.002, 0.003],
                "alloy",
                COLLISION,
            )
        tab = ADD(door, "body", name=latch, pos=fmt(origin))
        dims = [0.006, 0.010, 0.021]
        com = convert([0.005, -0.0085, 0])
        moving(
            tab,
            "slide",
            [side, 0, 0],
            MSRR_STROKE,
            0.025,
            com,
            cuboid(0.025, dims),
            joint_class="iva_msrr_latch",
        )
        box(
            tab,
            "tongue",
            convert([-0.004, -0.0045, 0]),
            [0.012, 0.002, 0.018],
            "latch",
        )
        box(tab, "thumb", com, dims, "alloy", COLLISION)
        box(
            tab,
            "stem",
            convert([0.013, -0.0045, 0]),
            [0.010, 0.002, 0.007],
            "steel",
        )
        point(tab, "grasp", com)
        prefix = f"iva_catch_{index}"
        solid(
            tab, "bolt", "sphere", [0, BOLT_Y, 0], BOLT_RADIUS, None, prefix + "_bolt"
        )


def access_doors(mounts):
    for child, side, cuts in mounts:
        center = hinged_door(child, cuts["default"], side=side)
        panel_catches(child, center, side)
        yield child, center, cuts
