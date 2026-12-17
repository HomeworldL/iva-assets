"""Closed collision surfaces for the two rigid builds, in local equipment frames."""

from builder.collisions.destiny.source import locker_front
from builder.common.mjcf import COLLISION
from builder.common.parts import solid
from builder.mechanisms.destiny.config import (
    BRIC_RECT,
    BRIC_TRAYS,
    DEWARS,
    DRAWERS,
    MSG_FRONTS,
)


def closed_fronts(module, bays, frames, ref):
    """Record only the temporary geoms. Fixed tracks, strikes and openings stay put."""

    owners = {body.get("name"): body for body in module.iter("body")}

    def cover(body, tag, pos, size, shape="box"):
        solid(body, tag + "_closed_proxy", shape, pos, size, None, COLLISION)
        return body, body[-1]

    def panel(body, tag, rect, front=0.001, thickness=0.018, gap=0.009):
        a, b, c, d = rect
        return cover(
            body,
            tag,
            [(a + b) / 2, front + thickness / 2, (c + d) / 2],
            [(b - a - gap) / 2, thickness / 2, (d - c - gap) / 2],
        )

    for name in DRAWERS:
        yield cover(owners[name], "faceplate", [0, 0.0012, 0], [0.239, 0.001, 0.1075])
    for name in BRIC_TRAYS:
        yield panel(
            owners[name.removesuffix("_tray")],
            "tray_front",
            BRIC_RECT,
            front=0.0001,
            thickness=0.0058,
            gap=0.003,
        )
    for bay in bays.values():
        for leaf, _, cuts in bay.doors:
            yield panel(leaf, "case", cuts["default"])
    for i, rect in enumerate(MSG_FRONTS, 1):
        yield panel(bays["LAB1S2"].body, f"bin_{i:02d}_case", rect, thickness=0.36)
    for i in range(1, 9):
        name = f"destiny_express_11b_generic_locker_{i:02d}"
        body = owners[name]
        src = body.find("geom").get("mesh")
        _, rect, offset = locker_front(ref[src], frames[name])
        yield panel(body, "door_case", rect, front=offset + 0.001)
    for suffix in DEWARS:
        yield cover(
            owners[f"destiny_melfi_{suffix}"],
            "door_lining",
            [0, 0, -0.017],
            [0.208, 0.0105],
            "cylinder",
        )
