"""MELFI bores, hinged lids, bayonet latches and four trays per dewar."""

from itertools import product

import numpy as np
from builder.collisions.destiny.source import AXES, DEWAR_RADIUS, PART
from builder.common.geometry import spans, unpack
from builder.common.mjcf import VISUAL, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import box, frame, solid
from builder.mechanisms.common import bar, cuboid, moving, point
from builder.mechanisms.destiny.config import DEWARS

PIVOT = np.array([-0.004, 0.194, 0.002])

# Tray-local positions and full dimensions shared by visuals and contact hull.
INSULATION_POS = (0, 0, -0.102)
BED = ([0.08, 0.012, -0.342], [0.148, 0.009, 0.456])
RIB = ([0.012, 0.08, -0.342], [0.009, 0.148, 0.456])
COMPARTMENTS = [
    ([0.065, 0.065, -0.161 - j * 0.089], [0.096, 0.096, 0.082]) for j in range(5)
]


def opening(a, center):
    """Subtract a convex 40-sided opening, interpolating UVs/normals on both skins."""
    result = []
    poly = list(a)
    for theta in np.arange(40) * (2 * np.pi / 40):
        normal = np.array([np.cos(theta), 0, np.sin(theta)])
        outer, inner = [], []
        for i, x in enumerate(poly):
            y = poly[i - 1]
            u = (x[:3] - center) @ normal - DEWAR_RADIUS
            v = (y[:3] - center) @ normal - DEWAR_RADIUS
            if (u >= 0) != (v >= 0):
                p = x + (y - x) * u / (u - v)
                inner.append(p)
                outer.append(p)
            (outer if u >= 0 else inner).append(x)
        if len(outer) >= 3:
            for i in range(2, len(outer)):
                p, q, r = outer[0], outer[i - 1], outer[i]
                if np.linalg.norm(np.cross(q[:3] - p[:3], r[:3] - p[:3])) > 1e-10:
                    result.append([p, q, r])
        poly = inner
        if len(poly) < 3:
            break
    return result


def split_s1(raw, origin, groups, slot):
    """Cut the fixed skin only when the original lids move independently."""
    t = raw[:, :, :3] - origin
    used = np.zeros(len(raw), int)
    for _, door, handle in groups:
        used[door] += 1
        used[handle] += 1
    # The two backing sheets, one full-rack and four individual front plates.
    fixed = t.max(1) - t.min(1)
    backing = (fixed[:, 1] < 1e-5) & (fixed[:, 0] > 0.40) & (fixed[:, 2] > 0.40)
    backing &= (t[:, 0, 1] < -1.109) & (t[:, 0, 1] > -1.117)
    sheets = []
    for i in np.flatnonzero(backing):
        pts = t[i][:, [0, 2]]
        if any(
            np.all(pts.max(0) > c[[0, 2]] - 0.18)
            and np.all(pts.min(0) < c[[0, 2]] + 0.18)
            for c, _, _ in groups
        ):
            sheets.append(i)
    assert len(sheets) == 14, sheets
    used[sheets] += 1
    assert used.max() == 1
    keep = np.intersect1d(np.flatnonzero(used == 0), unpack(slot["source_faces"][PART]))
    # Bound intermediate tessellation by limiting cuts to nearby triangles.
    pending = list(raw[sheets])
    for c, _, _ in groups:
        newer = []
        for poly in pending:
            q = np.array(poly)[:, [0, 2]] - (c + origin)[[0, 2]]
            if (q.max(0) < -0.185).any() or (q.min(0) > 0.185).any():
                newer.append(poly)
            else:
                newer.extend(opening(poly, c + origin))
        pending = newer
    cut = np.array(pending)
    cut[:, :, 3:6] /= np.linalg.norm(cut[:, :, 3:6], axis=2, keepdims=True)
    return keep, np.array(sheets), cut


def tray_meshes(asset):
    # Convex quarter-circle insulation block. The two flat sides clear the guides.
    from scipy.spatial import ConvexHull

    a = np.linspace(0.04, np.pi / 2 - 0.04, 19)
    points = [[0.006, 0.006], *np.column_stack([0.169 * np.cos(a), 0.169 * np.sin(a)])]
    v = np.array([[x, y, z] for z in [-0.012, 0.012] for x, y in points])
    faces = ConvexHull(v).simplices.copy()
    for tri in faces:
        p, q, r = v[tri]
        if np.cross(q - p, r - p) @ (p - v.mean(0)) < 0:
            tri[1], tri[2] = tri[2], tri[1]
    ADD(
        asset,
        "mesh",
        name="destiny_melfi_insulation",
        vertex=fmt(v.ravel()),
        face=" ".join(map(str, faces.ravel())),
    )
    # MuJoCo builds the convex hull from these vertices once for all 16 trays.
    # Excluding the strap and tabs leaves the finger opening unobstructed.
    corners = np.array(list(product((-0.5, 0.5), repeat=3)))
    points = [v + INSULATION_POS]
    for center, dims in (BED, RIB, *COMPARTMENTS):
        points.append(center + corners * dims)
    ADD(
        asset,
        "mesh",
        name="destiny_melfi_tray_hull",
        vertex=fmt(np.vstack(points).ravel()),
    )


def tray(parent, label, angle, prefix):
    contact = prefix + "tray"
    name = parent.get("name") + "_tray_" + label
    b = ADD(parent, "body", name=name, euler=f"0 0 {angle}")
    moving(
        b,
        "slide",
        [0, 0, 1],
        0.28,
        1.25,
        [0.071, 0.071, -0.308],
        cuboid(1.25, [0.14, 0.14, 0.48]),
        joint_class="iva_melfi_tray",
    )
    ADD(
        b,
        "geom",
        {"class": VISUAL},
        name=name + "_insulation",
        type="mesh",
        mesh="destiny_melfi_insulation",
        pos=fmt(INSULATION_POS),
        material="destiny_ops_enamel",
    )
    box(b, "bed", *BED, "alloy")
    box(b, "rib", *RIB, "steel")
    for j, (center, dims) in enumerate(COMPARTMENTS):
        box(
            b,
            f"compartment_{j}",
            center,
            dims,
            "panel" if j % 2 else "enamel",
        )
        box(
            b,
            f"band_{j}",
            [0.066, 0.114, -0.161 - j * 0.089],
            [0.098, 0.003, 0.01],
            "strap",
        )
    box(b, "pull", [0.068, 0.068, -0.038], [0.091, 0.016, 0.009], "strap", contact)
    for k, x in enumerate([0.026, 0.110]):
        box(b, f"tab_{k}", [x, 0.068, -0.065], [0.007, 0.016, 0.054], "strap", contact)
        box(b, f"bracket_{k}", [x, 0.068, -0.087], [0.019, 0.034, 0.006], "steel")
    ADD(
        b,
        "geom",
        {"class": contact},
        name=name + "_hull",
        type="mesh",
        mesh="destiny_melfi_tray_hull",
    )
    point(b, "grasp", [0.068, 0.068, -0.038])


def dewar(base, suffix):
    name = "destiny_melfi_" + suffix
    prefix = f"iva_melfi_{suffix}_"
    door_contact = prefix + "door"
    door = base.find(f"body[@name='{name}_door']")
    moving(
        door,
        "hinge",
        [1, 0, 0],
        np.pi / 2,
        3,
        [0, 0, -0.013],
        [0.036, 0.036, 0.071],
        pivot=[0, -0.215, 0.012],
        joint_class="iva_melfi_door",
    )
    solid(
        door,
        "lining",
        "cylinder",
        [0, 0, -0.017],
        [0.208, 0.0105],
        "enamel",
        door_contact,
    )
    solid(door, "seal", "cylinder", [0, 0, -0.0277], [0.194, 0.001], "grip")
    solid(door, "pad", "cylinder", [0, 0, -0.029], [0.178, 0.001], "panel")
    bar(
        door,
        "pin",
        [-0.191, -0.215, 0.012],
        [0.191, -0.215, 0.012],
        0.006,
        "alloy",
    )
    point(door, "edge", [0, 0.209, 0])

    latch = ADD(door, "body", name=name + "_latch", pos=fmt(PIVOT))
    moving(
        latch,
        "hinge",
        [0, 0, -1],
        2 * np.pi / 3,
        0.16,
        [0.056, -0.032, 0.017],
        [0.00015, 0.00035, 0.0004],
        joint_class="iva_melfi_latch",
    )
    solid(
        latch, "hub", "cylinder", [0, 0, 0.012], [0.014, 0.018], "steel", door_contact
    )
    bar(
        latch, "grip", [0, 0, 0.03], [0.12, -0.06928, 0.03], 0.008, "grip", door_contact
    )
    bar(
        latch,
        "post",
        [0.12, -0.06928, 0],
        [0.12, -0.06928, 0.03],
        0.006,
        "alloy",
        door_contact,
    )
    point(latch, "grasp", [0.07, -0.0404, 0.03])
    # One small contact pair emulates the bayonet interlock. It has its own
    # mask, isolated from the visible hardware and from robot contacts.
    solid(
        latch,
        "cam",
        "sphere",
        [0.118, -0.068, -0.023],
        0.004,
        None,
        contact=prefix + "cam",
    )
    for label, quarter_turns in [("tl", 1), ("tr", 0), ("bl", 2), ("br", 3)]:
        tray(base, label, quarter_turns * np.pi / 2, prefix)
    return door, latch


def fit_dewars(meshes, origin, groups):
    geom = meshes.original[PART]
    moved = {}
    for suffix, (center, door_ids, latch_ids) in zip(DEWARS, groups, strict=True):
        base = meshes.root.find(f".//body[@name='destiny_melfi_{suffix}']")
        door, latch = dewar(base, suffix)
        for owner, ids, off in [
            (door, door_ids, np.zeros(3)),
            (latch, latch_ids, PIVOT),
        ]:
            part = owner.get("name") + "_source"
            tf = frame(center + origin + AXES @ off, AXES)
            ADD(
                owner,
                "geom",
                {"class": VISUAL},
                name=part + "_visual",
                type="mesh",
                mesh=meshes.mesh(part, meshes.ref[PART][ids], tf),
                material=geom.get("material"),
            )
            moved[part] = spans(ids)
    return moved
