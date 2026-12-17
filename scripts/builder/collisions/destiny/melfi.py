"""S1 mounting frames, fixed liners, latch keepers and the four open bores."""

from itertools import pairwise

import numpy as np
from builder.collisions.destiny.racks import compartment
from builder.collisions.destiny.source import AXES, DEWAR_RADIUS, S1
from builder.common.mjcf import COLLISION, fmt, pose
from builder.common.mjcf import add as ADD
from builder.common.parts import box, frame, proxy, solid
from builder.mechanisms.destiny.config import DEWARS


def mount_dewars(root, frames, origin, groups):
    section = root.find(f".//body[@name='{S1}']")
    parent_frame = frames[S1]
    middle = np.mean([center for center, _, _ in groups], axis=0)
    local = np.linalg.inv(parent_frame) @ frame(origin + middle, np.eye(3))
    melfi = ADD(section, "body", name="destiny_melfi", **pose(local))
    for suffix, (center, _, _) in zip(DEWARS, groups, strict=True):
        name = "destiny_melfi_" + suffix
        base = ADD(melfi, "body", name=name, **pose(frame(center - middle, AXES)))
        ADD(base, "body", name=name + "_door")
        lining(base, f"iva_melfi_{suffix}_")


def lining(base, prefix):
    box(
        base,
        "keeper",
        [0.016, 0.095, -0.012],
        [0.26, 0.125, 0.007],
        None,
        contact=prefix + "keeper",
    )

    # Keep the volume behind the cutouts open. The fixed rails support the
    # four trays, which are siblings of the door rather than descendants.
    solid(base, "back", "cylinder", [0, 0, -0.586], [0.182, 0.005], "steel")
    for i in range(24):
        a = i * np.pi / 12
        box(
            base,
            f"liner_{i:02}",
            [0.186 * np.cos(a), 0.186 * np.sin(a), -0.302],
            [0.005, 0.049, 0.566],
            "steel",
            euler=f"0 0 {a}",
        )
    for j, dims in enumerate([[0.36, 0.006, 0.538], [0.006, 0.36, 0.538]]):
        box(base, f"divider_{j}", [0, 0, -0.312], dims, "alloy", COLLISION)


def dewar_corners(asset, body, centers, radius, inset, depth, face, clearance):
    """Tile the four square-to-round transitions without closing the bores.

    Three prisms per quadrant follow the bore. A fourth covers the face. All four dewars
    share the same mesh assets. The largest radial excess is 3.6 mm.
    """
    angles = (np.arange(4) + 0.5) * np.pi / 8
    arc = (
        radius * np.stack([np.cos(angles), np.sin(angles)], axis=1) / np.cos(np.pi / 16)
    )
    # Extend only the outer corners up to the face, beyond the lid sweep.
    edge = np.sqrt(2) * clearance - radius
    strips = [(*pair, inset, depth) for pair in pairwise(arc)]
    strips.append(((radius, edge), (edge, radius), face, inset))
    for i, (a, b, front, back) in enumerate(strips):
        mesh = f"destiny_dewar_corner_{i}"
        v = [[x, y, z] for x, z in (a, b, (radius, radius)) for y in (front, back)]
        ADD(asset, "mesh", name=mesh, vertex=fmt(np.ravel(v)))
        for j, center in enumerate(centers):
            for k in range(4):
                angle = k * np.pi / 4
                ADD(
                    body,
                    "geom",
                    {"class": COLLISION},
                    name=f"{body.get('name')}_rim_{j}_{k}_{i}",
                    type="mesh",
                    mesh=mesh,
                    pos=fmt(center),
                    quat=fmt([np.cos(angle), 0, np.sin(angle), 0]),
                )


def dewar_frame(body, cx, enclosing, groups, asset, transform):
    centers = np.array([v[0] for v in groups]) @ transform
    a, c = centers[:, [0, 2]].min(0) - DEWAR_RADIUS
    b, d = centers[:, [0, 2]].max(0) + DEWAR_RADIUS
    # The door lining projects 27 mm into the rack. Behind the lid,
    # leave room for its sweep. Outside its footprint the fascia lies
    # on the original backing sheet, 9 mm behind the rack plane.
    inset, depth = 0.029, 0.59
    compartment(body, enclosing, (a - cx, b - cx, c, d), depth, inset=inset)
    face, clearance = 0.009, 0.212
    margin = clearance - DEWAR_RADIUS
    x0, x1, z0, z1 = a - cx - margin, b - cx + margin, c - margin, d + margin
    left, right, low, high = enclosing
    for label, l, r, u, v in (
        ("left", left, x0, z0, z1),
        ("right", x1, right, z0, z1),
        ("lower", left, right, low, z0),
        ("upper", left, right, z1, high),
        (
            "spine",
            x0 + 2 * (clearance),
            x1 - 2 * (clearance),
            z0,
            z1,
        ),
        (
            "cross",
            x0,
            x1,
            z0 + 2 * (clearance),
            z1 - 2 * (clearance),
        ),
    ):
        proxy(
            body,
            "bezel_" + label,
            [(l + r) / 2, (inset + face) / 2, (u + v) / 2],
            [r - l, inset - face, v - u],
        )
    centers[:, 0] -= cx
    centers[:, 1] = 0
    dewar_corners(
        asset,
        body,
        centers,
        DEWAR_RADIUS,
        inset,
        depth,
        face,
        clearance,
    )
    proxy(
        body,
        "vertical_web",
        [(a + b) / 2 - cx, (depth + inset) / 2, (c + d) / 2],
        [b - a - 4 * DEWAR_RADIUS, depth - inset, d - c],
    )
    proxy(
        body,
        "horizontal_web",
        [(a + b) / 2 - cx, (depth + inset) / 2, (c + d) / 2],
        [b - a, depth - inset, d - c - 4 * DEWAR_RADIUS],
    )
