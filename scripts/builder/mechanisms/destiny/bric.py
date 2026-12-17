"""BRIC-LED housing cuts and full-width sliding trays."""

import numpy as np
from builder.common.mjcf import COLLISION, VISUAL, export_obj
from builder.common.mjcf import add as ADD
from builder.common.parts import box
from builder.mechanisms.common import bar, cuboid, moving, point
from builder.mechanisms.destiny.config import BRIC_RECT, BRIC_TRAYS


def bric_trays(meshes):
    """Full-width drawer per the NASA storage tray photo (20210024205, p. 8)."""
    for name in BRIC_TRAYS:
        parent = name.removesuffix("_tray")
        housing = meshes.root.find(f".//body[@name='{parent}']")
        geom = housing.find("geom[@type='mesh']")
        key = geom.get("mesh")
        frame = meshes.frames[parent]
        raw = meshes.ref[key]
        origin, rotation = frame[:3, 3], frame[:3, :3]
        local = (raw[:, :, :3] - origin) @ rotation
        front = np.max(abs(local[:, :, 1]), axis=1) < 0.00001
        assert front.sum() == 2 and len(raw) == 10
        face = local[front][:, :, [0, 2]]
        np.testing.assert_allclose(
            [face[:, :, i].min() for i in range(2)], BRIC_RECT[::2], atol=1e-5
        )
        np.testing.assert_allclose(
            [face[:, :, i].max() for i in range(2)], BRIC_RECT[1::2], atol=1e-5
        )
        export_obj(key, raw[~front], frame, meshes.directory)
        tray = ADD(housing, "body", name=name)
        ADD(
            tray,
            "geom",
            {"class": VISUAL},
            type="mesh",
            name=name + "_fascia_visual",
            mesh=meshes.mesh(name + "_front", raw[front], frame),
            material=geom.get("material"),
        )
        a, b, c, d = BRIC_RECT
        w, h = b - a - 0.003, d - c - 0.003
        moving(
            tray,
            "slide",
            [0, -1, 0],
            0.28,
            4,
            [0, 0.175, -0.025],
            cuboid(4, [w, 0.38, h]),
            joint_class="iva_bin",
        )
        box(tray, "front", [0, 0.003, 0], [w, 0.0058, h], "enamel", COLLISION)
        # The open pan and its central spine translate with the connector panel.
        # Wall heights, clearances and extension are approximations.
        box(
            tray, "floor", [0, 0.193, -0.110], [0.452, 0.374, 0.008], "steel", COLLISION
        )
        box(tray, "back", [0, 0.377, -0.01], [0.452, 0.006, 0.192], "alloy", COLLISION)
        box(
            tray,
            "divider",
            [0, 0.190, -0.022],
            [0.006, 0.368, 0.168],
            "steel",
            COLLISION,
        )
        for i in range(3):
            box(
                tray,
                f"strip_{i}",
                [0, 0.098 + 0.092 * i, -0.102],
                [0.44, 0.012, 0.008],
                "grip",
                COLLISION,
            )
        # Centre of the black handle line in the atlas. The stand-off gives
        # the simulated gripper clearance in lieu of carving a physical pocket.
        x, z = -0.012, -0.020
        for i, sign in enumerate((-1, 1)):
            box(
                tray,
                f"side_{i}",
                [sign * 0.223, 0.19, -0.010],
                [0.006, 0.368, 0.192],
                "alloy",
                COLLISION,
            )
            u = x + sign * 0.059
            bar(tray, f"post_{i}", [u, 0, z], [u, -0.047, z], 0.008, "steel", COLLISION)
        bar(
            tray,
            "grip",
            [x - 0.059, -0.047, z],
            [x + 0.059, -0.047, z],
            0.009,
            "grip",
            COLLISION,
        )
        point(tray, "grasp", [x, -0.047, z])
