"""P4 ER11B bottom-hinged lockers with released corner knobs."""

import numpy as np
from builder.collisions.destiny.source import locker_front
from builder.common.mjcf import COLLISION, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import frame, solid
from builder.mechanisms.common import point
from builder.mechanisms.destiny.doors import hinged_door


def knobs(body, rect):
    width, height = rect[1] - rect[0], rect[3] - rect[2]
    # SSP 57000 Rev R, Fig F.3.1.2.4-2: two upper corner latches.
    # Approximate the exposed knobs in the released state. The twelve
    # quarter-turn fasteners attach the front panels, not the door.
    for label, sign in (("left", -1), ("right", 1)):
        x, z = sign * (width / 2 - 0.016), height / 2 - 0.016
        for part, y, r, length, color in (
            ("stud", -0.004, 0.005, 0.005, "steel"),
            ("knob", -0.014, 0.009, 0.006, "alloy"),
        ):
            solid(
                body,
                f"{label}_{part}",
                "cylinder",
                [x, y, z],
                [r, length],
                color,
                COLLISION,
                euler=fmt([np.pi / 2, 0, 0]),
            )
        point(body, label + "_grasp", [x, -0.014, z])


def locker_doors(meshes):
    # ER11B locker bodies already have four walls. Only the two aisle-facing
    # source triangles move. Keep the original material on both pieces.
    for i in range(1, 9):
        name = f"destiny_express_11b_generic_locker_{i:02d}"
        parent = meshes.root.find(f".//body[@name='{name}']")
        g = parent.find("geom")
        src = meshes.detach(parent, g)
        t = meshes.ref[src]
        tf = meshes.frames[name]
        front, rect, depth = locker_front(t, tf)
        child = ADD(parent, "body", name=name + "_door")
        offset = hinged_door(child, rect, offset=depth)
        knobs(child, rect)
        meshes.visual(parent, src, t[~front], tf)
        meshes.visual(child, src, t[front], tf @ frame(offset, np.eye(3)))
        yield child.get("name")
