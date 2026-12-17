"""EXPRESS drawer cases, slides, paired handles and passive linked releases."""

import numpy as np
from builder.common.mjcf import COLLISION, export_obj, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import box, solid
from builder.mechanisms.common import cuboid, moving, point
from builder.mechanisms.destiny.config import DRAWERS, ER, EXPRESS_PINS, express_rack


def drawer_cases(root):
    # Frames coincide with the existing FBX panel centres. Local -Y faces the cabin.
    for name, stroke in DRAWERS.items():
        body = root.find(f".//body[@name='{name}']")
        mass = 26 * 0.45359237
        moving(
            body,
            "slide",
            [0, -1, 0],
            stroke,
            mass,
            [0, 0.284, 0],
            cuboid(mass, [0.424, 0.608, 0.171]),
            joint_class="iva_drawer",
        )
        # Keep the original textured front as the only visible front surface.
        box(
            body,
            "faceplate",
            [0, 0.0012, 0],
            [0.478, 0.002, 0.215],
            "enamel",
            COLLISION,
        )
        box(body, "enclosure", [0, 0.307, 0], [0.422, 0.606, 0.165], contact=COLLISION)
        box(body, "lid", [0, 0.304, 0.0838], [0.41, 0.589, 0.002], "enamel")
        for row in range(4):
            for col in range(3):
                box(
                    body,
                    f"lid_inset_{row}_{col}",
                    [(col - 1) * 0.132, 0.087 + row * 0.144, 0.085],
                    [0.122, 0.131, 0.0006],
                    "panel",
                )
        for side, sign in [("left", -1), ("right", 1)]:
            box(
                body,
                side + "_slide",
                [sign * 0.217, 0.302, 0],
                [0.012, 0.589, 0.022],
                "steel",
            )
            box(
                body,
                side + "_track",
                [sign * 0.224, 0.307, 0],
                [0.003, 0.574, 0.009],
                "alloy",
            )
        for j in range(6):
            box(
                body,
                f"vent_{j}",
                [-0.093, 0.611, (j - 2.5) * 0.013],
                [0.134, 0.002, 0.006],
                "grip",
            )
        for j, x in enumerate([0.052, 0.132]):
            box(body, f"socket_{j}", [x, 0.614, 0], [0.062, 0.008, 0.038], "steel")
            box(body, f"insert_{j}", [x, 0.619, 0], [0.048, 0.004, 0.021], "grip")


STROKE = 0.009


def panel(drawer, meshes):
    """Preserve the source panel perimeter, remapping only baked handle patches."""
    name = drawer.get("name")
    key = drawer.find("geom[@type='mesh']").get("mesh")
    frame = meshes.frames[name]
    raw = meshes.ref[key]
    assert raw.shape == (2, 3, 8)
    a, b, c = raw[0]
    np.testing.assert_allclose(raw[1, :2], [a, c], atol=1e-7)
    d = raw[1, 2]
    width, height = np.linalg.norm(b[:3] - a[:3]), np.linalg.norm(d[:3] - a[:3])
    np.testing.assert_allclose([width, height], [0.481658, 0.217598], atol=1e-5)
    # Even when the colour tile is plain, the normal map can contain grips.
    equipment = name.endswith(("_sams", "_maritime_awareness", "_muses_mdcs"))
    xs = [-width / 2, -0.234, -0.162, 0.162, 0.235, width / 2]
    zs = [-height / 2, -0.093, 0.060, height / 2]
    if equipment:
        # The crossbars meet the inset equipment bezel. Preserve the vertical seam.
        xs = [-width / 2, -0.234, -0.188, -0.164, 0.164, 0.188, 0.235, width / 2]
        zs = [-height / 2, -0.093, 0.024, 0.057, height / 2]
    faces = []
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            corners = []
            for dx, dz in ((0, 0), (1, 0), (1, 1), (0, 1)):
                x, z = xs[i + dx], zs[j + dz]
                v = z / height + 0.5
                left, right = (1 - v) * a + v * d, (1 - v) * b + v * c
                p = left + (right - left) * (x / width + 0.5)
                if equipment and j in (1, 2) and i in (1, 5):
                    # Map to the unmarked strip immediately above the handle.
                    p[6:] += (0.073 - 0.9 * z) / height * (d[6:] - a[6:])
                elif equipment and j == 2 and i in (2, 4):
                    p[6:] -= 0.05 / height * (d[6:] - a[6:])
                elif not equipment and j == 1 and i in (1, 3):
                    # Sample plain enamel nearer the centre of this same atlas tile.
                    p[6:] = left[6:] + (right[6:] - left[6:]) * (0.53 * x / width + 0.5)
                corners.append(p)
            faces.extend([corners[:3], [corners[0], corners[2], corners[3]]])
    export_obj(key, np.asarray(faces), frame, meshes.directory)


def handle(drawer, release, side, x):
    """Match the closed handle to the original ISS E atlas centre lines."""
    inward = -np.sign(x)
    for k, z in enumerate((-0.062, 0.040)):
        box(
            drawer,
            f"{side}_latch_{k}",
            [x, -0.004, z],
            [0.042, 0.008, 0.040],
            "steel",
            COLLISION,
        )
        box(
            drawer,
            f"{side}_post_{k}",
            [x, -0.024, z],
            [0.020, 0.034, 0.020],
            "enamel",
            COLLISION,
        )
        for i, sign in enumerate((-1, 1)):
            box(
                drawer,
                f"{side}_fork_{k}_{i}",
                [x + sign * 0.013, -0.038 if k else -0.044, z],
                [0.006, 0.016 if k else 0.028, 0.020],
                "alloy",
                COLLISION,
            )
        box(
            release,
            f"{side}_shank_{k}",
            [x, -0.041, z],
            [0.016, 0.026, 0.014],
            "steel",
            COLLISION,
        )
    box(
        release,
        side + "_handle",
        [x, -0.054, -0.011],
        [0.016, 0.014, 0.106],
        "latch",
        COLLISION,
    )
    box(
        release,
        side + "_head",
        [x + inward * 0.016, -0.054, 0.040],
        [0.048, 0.015, 0.024],
        "latch",
        COLLISION,
    )
    box(
        release,
        side + "_index",
        [x + inward * 0.018, -0.0617, 0.040],
        [0.022, 0.0007, 0.0054],
        "index",
    )
    axis = "0.70710678118655 0 0.70710678118655 0"
    solid(
        release,
        side + "_hub",
        "cylinder",
        [x, -0.054, -0.062],
        [0.011, 0.019],
        "steel",
        COLLISION,
        quat=axis,
    )
    for i, offset in enumerate((-0.019, 0.019)):
        solid(
            release,
            f"{side}_bolt_{i}",
            "cylinder",
            [x + offset, -0.054, -0.062],
            [0.005, 0.002],
            "latch",
            quat=axis,
        )
    point(release, side + "_grasp", [x, -0.054, -0.011])


def linked_drawers(meshes):
    root = meshes.root
    drawer_cases(root)
    equality = ADD(root, "equality")
    for name in DRAWERS:
        rack_name = express_rack(name)
        rack = root.find(f".//body[@name='{rack_name}']")
        drawer = rack.find(f"body[@name='{name}']")
        panel(drawer, meshes)
        release = ADD(drawer, "body", name=name + "_release")
        pins = ADD(drawer, "body", name=name + "_bolts")
        grip = moving(
            release,
            "slide",
            [0, -1, 0],
            STROKE,
            0.22,
            [0, -0.054, 0],
            [0.0006, 0.0105, 0.010],
            joint_class="iva_express_release",
        )
        lift = moving(
            pins,
            "slide",
            [0, 0, 1],
            STROKE,
            0.04,
            [0, 0.014, -0.06],
            [0.00002, 0.00183, 0.00183],
            joint_class="iva_express_follower",
        )
        ADD(
            equality,
            "joint",
            name=name + "_link",
            joint1=lift.get("name"),
            joint2=grip.get("name"),
            polycoef="0 1 0 0 0",
            solref=".004 1",
            solimp=".99 .999 .001",
        )
        for side, x in EXPRESS_PINS:
            handle(drawer, release, side, x)
            tag = f"{name}_{side}"
            mask = "iva_" + tag.removeprefix("destiny_")
            ADD(
                pins,
                "geom",
                {"class": mask + "_pin"},
                name=tag + "_pin",
                type="sphere",
                pos=fmt([x, 0.014, -0.062]),
                size=".003",
            )
        # Keep the public grasp and geom names when reparenting to the release.
        for child in release:
            if child.tag in ("geom", "site"):
                child.set(
                    "name", child.get("name").replace(name + "_release_", name + "_")
                )

        # The nominal rail allows full extension. Only real contact with the
        # adjacent ergometer limits the left drawer in this installation.
        if name == ER + "_drawer_01":
            for geom in drawer.iter("geom"):
                if geom.get("class") == COLLISION:
                    geom.set("class", "iva_cevis_drawer")
