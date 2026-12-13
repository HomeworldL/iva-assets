"""Destiny operation-only rack partitions and simplified cabin contact geometry."""

from itertools import product

import numpy as np
from build_iss import fmt, pose, rigid
from destiny import (
    ADD,
    DRAWERS,
    PART,
    bar,
    bounds,
    box,
    cuboid,
    frame,
    moving,
    point,
)
from handrails import components
from mjcf_defaults import COLLISION, EXTERNAL, VISUAL
from rail_meshes import unpack

# Right-handed rack axes: +X toward Harmony, +Y into the rack, +Z along the face.
NORMAL = {"P": (0, 1, 0), "S": (0, -1, 0), "O": (0, 0, 1), "D": (0, 0, -1)}
# Typical panel depth from the Destiny axis (mm), measured on the pinned export.
DEPTH = {
    "P": (1067, 1092, 1080, 1093, 1091, 1080),
    "S": (1100, 1111, 1125, 1125, 1102, 1090),
    "O": (1074, 1074, 1091, 1080, 1073, 1079),
    "D": (1099, 1099, 1102, 1140, 1099, 1112),
}
# Projected service openings in mm (module X and rack Z). These are inferred
# from seams/hinges, inset to clear jambs and nearby rails, not flight dimensions.
# kind, x0, x1, z0, z1, columns, rows. Side hinges at the outer edges.
PANELS = {
    "P1": ("door", 6431, 7355, -697, 818, 2, 1),
    "P6": ("door", 1102, 2010, -669, 827, 2, 1),
    "S6": ("door", 1110, 2020, -827, 669, 2, 1),
    "O3": ("door", 4312, 5240, -795, 878, 2, 1),
    "D6": ("door", 1108, 1540, -915, 601, 1, 1),
    "O5": ("bin", 2168, 3122, -786, 888, 2, 4),
    # Only the unobstructed lower pair on the high-X side clears the screen arms.
    "S2": ("bin", 5846, 6310, 270, 613, 1, 2),
    "S3": ("hatch", 4315, 5235, -465, 225, 1, 2),
    "S4": ("hatch", 3248, 4168, -383, 265, 1, 2),
}
for slot, left in (("D1", 6440), ("D2", 5372), ("D5", 2171)):
    PANELS[slot] = ("hatch", left, left + 930, -727, 347, 1, 2)


def split_faces(triangles, center, rotation, rect):
    """Clip against one service opening. Preserve both sides and interpolate UVs."""
    xyz = (triangles[:, :, :3] - center) @ rotation
    x0, x1, z0, z1 = rect
    lo, hi = xyz.min(1), xyz.max(1)
    hit = (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)
    if not hit.any():
        return triangles, triangles[:0]
    inside, outside = [], []

    def emit(poly, dest):
        for j in range(2, len(poly)):
            a, b, c = poly[0], poly[j - 1], poly[j]
            if np.linalg.norm(np.cross(b[:3] - a[:3], c[:3] - a[:3])) > 1e-10:
                dest.append([a, b, c])

    for tri in triangles[hit]:
        poly = list(tri)
        for axis, edge, sign in ((0, x0, 1), (0, x1, -1), (2, z0, 1), (2, z1, -1)):
            if not poly:
                break
            remain, off = [], []
            for i, a in enumerate(poly):
                b = poly[i - 1]
                u = sign * ((a[:3] - center) @ rotation[:, axis] - edge)
                v = sign * ((b[:3] - center) @ rotation[:, axis] - edge)
                if (u >= 0) != (v >= 0):
                    p = a + (b - a) * u / (u - v)
                    remain.append(p)
                    off.append(p)
                (remain if u >= 0 else off).append(a)
            emit(off, outside)
            poly = remain
        emit(poly, inside)

    def array(polys):
        out = np.asarray(polys, dtype=float).reshape(-1, 3, 8)
        out[:, :, 3:6] /= np.maximum(
            np.linalg.norm(out[:, :, 3:6], axis=2, keepdims=True), 1e-12
        )
        return out

    return np.concatenate([triangles[~hit], array(outside)]), array(inside)


def proxy(body, tag, pos, dims, **kw):
    assert np.min(dims) > 0, (tag, dims)
    return box(body, tag, pos, dims, None, EXTERNAL, **kw)


def compartment(
    body,
    enclosing,
    opening,
    depth,
    rows=1,
    cols=1,
    visible=False,
    inset=0,
    divider=0.006,
):
    """Tile the fixed fascia around an open recess. Share shelf and divider walls."""
    left, right, low, high = enclosing
    a, b, c, d = opening
    for label, x0, x1, z0, z1 in [
        ("lower", left, right, low, c),
        ("upper", left, right, d, high),
        ("left", left, a, c, d),
        ("right", b, right, c, d),
    ]:
        if x1 - x0 > 0.0001 and z1 - z0 > 0.0001:
            proxy(
                body,
                "frame_" + label,
                [(x0 + x1) / 2, (depth + inset) / 2, (z0 + z1) / 2],
                [x1 - x0, depth - inset, z1 - z0],
            )
    color = "steel" if visible else None
    box(
        body,
        "recess_back",
        [(a + b) / 2, depth + 0.006, (c + d) / 2],
        [b - a, 0.012, d - c],
        color,
        EXTERNAL,
    )
    # Deep fascia boxes already provide the outer walls. Only the internal
    # dividers need separate contact. Keep visible liners in the moving bays.
    for j, x in enumerate(np.linspace(a, b, cols + 1)):
        if not visible and j in (0, cols):
            continue
        box(
            body,
            f"jamb_{j}",
            [x, depth / 2 + 0.008, (c + d) / 2],
            [divider if 0 < j < cols else 0.006, depth, d - c],
            color,
            EXTERNAL if 0 < j < cols else VISUAL,
        )
    for j, z in enumerate(np.linspace(c, d, rows + 1)):
        if not visible and j in (0, rows):
            continue
        box(
            body,
            f"shelf_{j}",
            [(a + b) / 2, depth / 2 + 0.008, z],
            [b - a, depth, 0.006],
            color,
            EXTERNAL if 0 < j < rows else VISUAL,
        )


def panel(parent, name, rect, kind, side, offset=0):
    x0, x1, z0, z1 = rect
    width, height = x1 - x0, z1 - z0
    center = np.array([(x0 + x1) / 2, offset, (z0 + z1) / 2])
    body = ADD(parent, "body", name=name, pos=fmt(center))
    # A single contact box supports each panel or closed storage bin.
    slide = kind == "bin"
    depth = 0.36 if slide else 0.018
    size = [width - 0.009, depth, height - 0.009]
    mass = 2.4 if slide else max(0.5, width * height * 4.5)
    com = [0, depth / 2 + 0.001, 0]
    if slide:
        moving(
            body,
            "slide",
            [0, -1, 0],
            0.23,
            mass,
            com,
            cuboid(mass, size),
            joint_class="iva_bin",
        )
    else:
        axis, pivot = ([0, 0, side], [side * width / 2, 0, 0])
        if kind == "hatch":
            axis, pivot = ([-side, 0, 0], [0, 0, side * height / 2])
        moving(
            body,
            "hinge",
            axis,
            80,
            mass,
            com,
            cuboid(mass, size),
            pivot=pivot,
            joint_class="iva_panel",
        )
    box(body, "case", com, size, "alloy", EXTERNAL)
    # An open U-grip. Its two posts are also contact geometry.
    grip = np.array([0.0, -0.056, 0.0])
    tangent = np.array([0.064, 0, 0])
    if kind == "hatch":
        grip[2] = -side * (height / 2 - 0.065)
    elif not slide:
        grip[0] = -side * (width / 2 - 0.067)
        tangent = np.array([0, 0, 0.064])
    bar(body, "grip", grip - tangent, grip + tangent, 0.009, contact=EXTERNAL)
    for k, p in enumerate((grip - tangent, grip + tangent)):
        bar(body, f"post_{k}", p, p + [0, 0.056, 0], 0.007, "steel", EXTERNAL)
    point(body, "grasp", grip)
    return body, center


def grid(body, key, cx, enclosing):
    kind, x0, x1, z0, z1, cols, rows = PANELS[key]
    x = np.linspace(x0, x1, cols + 1) * 0.001 - cx
    z = np.linspace(z0, z1, rows + 1) * 0.001
    if kind == "hatch" and key.startswith("D"):
        z[1] = -0.042
    opening = (x[0], x[-1], z[0], z[-1])
    # Keep the continuous central spine and its fittings on the fixed rack.
    divider = 0.086 if key in ("O5", "S6", "P6") else 0.006
    compartment(
        body,
        enclosing,
        opening,
        0.39,
        rows if kind == "bin" else 1,
        cols if kind == "bin" or divider > 0.006 else 1,
        True,
        divider=divider,
    )
    for j in range(rows):
        for i in range(cols):
            rect = (x[i] + 0.004, x[i + 1] - 0.004, z[j] + 0.004, z[j + 1] - 0.004)
            if divider > 0.006:
                rect = (
                    rect[0] + i * divider / 2,
                    rect[1] - (1 - i) * divider / 2,
                    *rect[2:],
                )
            if kind == "hatch":
                rect = (
                    *rect[:2],
                    z[j] + (0.015 if j else 0.004),
                    z[j + 1] - (0.015 if not j else 0.004),
                )
            name = f"{body.get('name')}_{kind}_{j * cols + i + 1:02d}"
            side = (1 if j == 0 else -1) if kind == "hatch" else (-1 if i == 0 else 1)
            if kind == "hatch" and key.startswith("S"):
                side = -side
            # The two facing racks mirror each other. One column has a
            # separate short service door, while the other is full height.
            if (key, i) in (("P6", 1), ("S6", 0)):
                seam = -0.333 if key == "P6" else 0.343
                lower = (*rect[:2], rect[2], seam - 0.009)
                upper = (*rect[:2], seam + 0.009, rect[3])
                rect, small = (upper, lower) if key == "P6" else (lower, upper)
                child, center = panel(
                    body, body.get("name") + "_door_03", small, kind, side
                )
                yield child, center, small
            child, center = panel(body, name, rect, kind, side)
            yield child, center, rect


def shell(root, asset, index, ref, origin):
    module = root.find("worldbody/body")
    # Eight convex sectors per end. The open octagonal bore follows each
    # interface site. A solid convex hull of a bulkhead would close that bore.
    for port, sign in (("unity", 1), ("harmony", -1)):
        center = np.fromstring(
            module.find(f"site[@name='destiny_port_{port}']").get("pos"), sep=" "
        )
        length = 1.03 if sign == 1 else 0.94
        for i in range(8):
            name = f"destiny_{port}_rim_{i}"

            def ring(x, r, s, i=i, sign=sign):
                yz = [
                    (r, s),
                    (s, r),
                    (-s, r),
                    (-r, s),
                    (-r, -s),
                    (-s, -r),
                    (s, -r),
                    (r, -s),
                ]
                return [[sign * x, *yz[k % 8]] for k in (i, i + 1)]

            pts = (
                ring(0, 0.635, 0.420)
                + ring(length, 0.720, 0.48)
                + ring(0, 1.23, 1.10)
                + ring(length, 1.23, 1.10)
            )
            ADD(asset, "mesh", name=name, vertex=fmt(np.ravel(pts)))
            ADD(
                module,
                "geom",
                {"class": COLLISION},
                name=name,
                type="mesh",
                mesh=name,
                pos=fmt(center),
            )
    # Four longitudinal corner strips join all four banks of rack fronts.
    for j, (y, z) in enumerate(product((1, -1), repeat=2)):
        proxy(module, f"corner_{j}", [4.24, 1.106 * y, 1.106 * z], [6.52, 0.13, 0.13])
    # A rectangular grip matches the noncircular section. Brackets use the
    # extents of the FBX support faces in the rod's own coordinate system.
    rods = {k: v for k, v in index["handrails"].items() if v["module"] == "destiny"}
    sources = {v["source_mesh"]: ref[v["source_mesh"]][:, :, :3] for v in rods.values()}
    for name, rail in rods.items():
        body = root.find(f".//body[@name='{name}']")
        proxy(body, "bar", [0, 0, 0], rail["dims_m"])
        for j, support in enumerate(rail["supports"]):
            faces = unpack(support["faces"] + support["backing_faces"])
            t = sources[rail["source_mesh"]][faces]
            lo, hi = bounds((t - rail["station_center_m"]) @ np.asarray(rail["axes"]).T)
            proxy(body, f"support_{j}", (lo + hi) / 2, hi - lo)
    # Large protrusions only. Screens use their measured in-plane orientation.
    for key in (
        "destiny_elbow_screens_visual",
        "destiny_elbows_visual",
        "destiny_cevis_bike_visual",
        "destiny_cevis_mount_visual",
        "destiny_mss_av_visual_00",
        "destiny_mss_av_visual_01",
    ):
        t = ref[index["geoms"][key]["mesh"]][:, :, :3] - origin
        tag = key.removeprefix("destiny_").replace("_visual", "")
        for j, ids in enumerate(components(t)):
            part = t[ids]
            lo, hi = bounds(part)
            if np.max(hi - lo) < 0.20:
                continue
            if "elbows" in key:
                v = part.reshape(-1, 3)
                axis = np.linalg.svd(v - v.mean(0), full_matrices=False)[2][0]
                half = axis * (np.ptp(v @ axis) / 2 - 0.0195)
                center = (lo + hi) / 2
                bar(
                    module,
                    f"monitor_arm_{j}",
                    center - half,
                    center + half,
                    0.0195,
                    None,
                    EXTERNAL,
                )
            elif "screens" in key or "visual_01" in key:
                v = part.reshape(-1, 3)
                _, _, axes = np.linalg.svd(v - v.mean(0), full_matrices=False)
                axes[2] = np.cross(axes[0], axes[1])
                lo, hi = bounds(part @ axes.T)
                attrs = pose(frame((lo + hi) / 2 @ axes, axes.T))
                proxy(
                    module,
                    f"{tag}_panel_{j}",
                    (lo + hi) / 2 @ axes,
                    np.maximum(hi - lo, 0.024),
                    quat=attrs["quat"],
                )
            elif "mount" in key and hi[2] - lo[2] > 1.5:
                # CEVIS has an open frame. Do not fill it with one large slab.
                for k, x in enumerate((lo[0] + 0.025, hi[0] - 0.025)):
                    proxy(
                        module,
                        f"cevis_strut_{k}",
                        [x, 0.815, (lo[2] + hi[2]) / 2],
                        [0.05, 0.053, hi[2] - lo[2]],
                    )
            else:
                if "mss_av" in key:
                    # Exclude the narrow mounts behind the workstation. A full
                    # bounding box there buries the top and side handrails.
                    lo[1] = max(lo[1], -0.995)
                    hi[1] = min(hi[1], 0.995)
                    if lo[2] < 0:
                        hi[2] = min(hi[2], 0.223)
                    if hi[1] > 0:
                        hi[0] = min(hi[0], 3.10)
                proxy(
                    module, f"{tag}_part_{j}", (lo + hi) / 2, np.maximum(hi - lo, 0.012)
                )
    return list(rods)


def fixed_front(key, body, cx, enclosing, groups, root, transform):
    # The solid part of each fascia extends to the neighbouring slot boundary.
    # Recesses never have a collision slab across their mouths.
    if key == "S1":
        centers = np.array([v[0] for v in groups]) @ transform
        a, c = centers[:, [0, 2]].min(0) - 0.183
        b, d = centers[:, [0, 2]].max(0) + 0.183
        compartment(body, enclosing, (a - cx, b - cx, c, d), 0.59, inset=0.032)
        proxy(
            body,
            "vertical_web",
            [(a + b) / 2 - cx, 0.31, (c + d) / 2],
            [b - a - 0.732, 0.55, d - c],
        )
        proxy(
            body,
            "horizontal_web",
            [(a + b) / 2 - cx, 0.31, (c + d) / 2],
            [b - a, 0.55, d - c - 0.732],
        )
    elif key == "P4":
        rack = root.find(".//body[@name='destiny_express_11b']")
        x, _, z = np.fromstring(rack.get("pos"), sep=" ")
        compartment(
            body,
            enclosing,
            (x - cx - 0.482, x - cx + 0.482, z - 0.470, z + 0.608),
            0.421,
            4,
            2,
        )
    elif key in ("O1", "O2", "O4", "P2"):
        names = {"O1": "02", "O2": "01", "O4": "06", "P2": "07"}
        prefix = "destiny_express_" + names[key]
        rack = root.find(f".//body[@name='{prefix}']")
        x, _, z = np.fromstring(rack.get("pos"), sep=" ") @ transform
        x -= cx
        a = x + (-0.482 if key in ("P2", "O4") else 0)
        b = x + (0 if key == "O4" else 0.482)
        c, d = z - 0.845, z - 0.627
        if key == "O2":
            # Two explicitly doorless lockers on the overhead rack.
            left, right, low, high = enclosing
            split = z
            compartment(body, (left, right, low, split), (a, b, c, d), 0.642)
            sub = ADD(body, "body", name=body.get("name") + "_open_lockers")
            compartment(
                sub,
                (left, right, split, high),
                (a, b, z + 0.068, z + 0.608),
                0.352,
                2,
            )
        else:
            compartment(body, enclosing, (a, b, c, d), 0.642)
    elif key == "D3":
        compartment(body, enclosing, (4.36 - cx, 5.19 - cx, -0.57, 0.41), 0.86)
        proxy(body, "camera", [4.502 - cx, 0.476, -0.097], [0.398, 0.20, 0.20])
    else:
        left, right, lo, hi = enclosing
        proxy(
            body,
            "front",
            [(left + right) / 2, 0.035, (lo + hi) / 2],
            [right - left, 0.07, hi - lo],
        )


def build_cabin(root, slots, index, scene, ref, origin, mesh, keep, cut, groups):
    asset = root.find("asset")
    objects = scene["groups"]["destiny"]["objects"]
    old = {}
    parts = {}
    for i in range(1, 7):
        section = root.find(f".//body[@name='destiny_racks_{i:03d}']")
        for g in section.findall("geom"):
            key = g.get("mesh")
            old[key] = g
            parts[key] = ref[key]
            section.remove(g)
            asset.remove(asset.find(f"mesh[@name='{key}']"))
    data = {
        "replaced": [g.get("name") for g in old.values()],
        "source_visuals": {},
        "moving_visuals": [],
        "mechanisms": [],
        "rail_bodies": shell(root, asset, index, ref, origin),
    }

    def visual(parent, src, tri, tf, moves=False, original=None):
        if not len(tri):
            return
        name = parent.get("name") + "_skin_" + src.split("__")[-1]
        label = original or name + "_visual"
        ADD(
            parent,
            "geom",
            {"class": VISUAL},
            name=label,
            type="mesh",
            mesh=mesh(name, tri, tf),
            material=old[src].get("material"),
        )
        data["source_visuals"][label] = src
        if moves:
            data["moving_visuals"].append(label)

    for label, slot in slots.items():
        key = label[-2:]
        face, n = key[0], int(key[1])
        y = np.array(NORMAL[face])
        x = np.array([1, 0, 0])
        rot = np.column_stack((x, y, np.cross(x, y)))
        cx = 6.9 - (n - 1) * 1.066
        center = origin + np.array([cx, 0, 0]) + y * (DEPTH[face][n - 1] * 0.001)
        base = slot["section"]
        parent = root.find(f".//body[@name='{base}']")
        tf = rigid(objects[index["nodes"][base]["source"]]["world"])
        local = frame(center, rot)
        name = "destiny_" + label.lower()
        body = ADD(parent, "body", name=name, **pose(np.linalg.inv(tf) @ local))
        slot["body"] = name
        slot["front_depth_m"] = DEPTH[face][n - 1] * 0.001
        slot["mechanism_basis"] = (
            "inferred_panel"
            if key in PANELS
            else "inferred_locker_hinge"
            if key == "P4"
            else "inferred_dewar_mechanics"
            if key == "S1"
            else "source_drawer_inferred_slide"
            if key in ("O1", "O2", "O4", "P2")
            else "fixed"
        )
        slot["mechanisms"] = [
            d for d in DRAWERS if d.split("_drawer")[0] in slot["equipment"]
        ]
        if key == "S1":
            slot["mechanisms"] = [
                "destiny_melfi_" + q + "_door" for q in ("tl", "tr", "bl", "br")
            ]
        enclosing = (
            0.96 - cx if n == 6 else -0.533,
            7.51 - cx if n == 1 else 0.533,
            -1.11,
            1.11,
        )
        sources = {m: parts[m][unpack(ids)] for m, ids in slot["source_faces"].items()}
        if key == "S1":
            data["s1_indices"] = unpack(slot["source_faces"][PART])
            sources[PART] = np.concatenate(
                (parts[PART][np.intersect1d(keep, data["s1_indices"])], cut)
            )
        if key in PANELS:
            for child, offset, rect in grid(body, key, cx, enclosing):
                slot["mechanisms"].append(child.get("name"))
                data["mechanisms"].append(child.get("name"))
                for src, t in sources.items():
                    sources[src], moved = split_faces(t, center, rot, rect)
                    visual(child, src, moved, frame(center + rot @ offset, rot), True)
                assert child.find("geom[@type='mesh']") is not None, child.get("name")
        else:
            fixed_front(key, body, cx, enclosing, groups, root, rot)
        for src, t in sources.items():
            visual(
                body,
                src,
                t,
                local,
                original=old[src].get("name") if key == "S1" else None,
            )

    # ER11B locker bodies already have four walls. Only the two aisle-facing
    # source triangles move. Keep the original material on both pieces.
    for i in range(1, 9):
        name = f"destiny_express_11b_generic_locker_{i:02d}"
        parent = root.find(f".//body[@name='{name}']")
        g = parent.find("geom")
        src = g.get("mesh")
        old[src] = g
        data["replaced"].append(g.get("name"))
        parent.remove(g)
        asset.remove(asset.find(f"mesh[@name='{src}']"))
        t = ref[src]
        tf = rigid(objects[index["nodes"][name]["source"]]["world"])
        xyz = (t[:, :, :3] - tf[:3, 3]) @ tf[:3, :3]
        front = xyz[:, :, 1].max(1) < xyz[:, :, 1].min() + 0.001
        assert front.sum() == 2
        lo, hi = bounds(xyz[front])
        rect = (lo[0], hi[0], lo[2], hi[2])
        side = np.sign(np.fromstring(parent.get("pos"), sep=" ")[0])
        child, offset = panel(parent, name + "_door", rect, "door", side, lo[1])
        visual(parent, src, t[~front], tf)
        visual(child, src, t[front], tf @ frame(offset, np.eye(3)), True)
        slots["LAB1P4"]["mechanisms"].append(child.get("name"))
        data["mechanisms"].append(child.get("name"))
    return data
