"""Simplified static interior contacts for the pinned ISS E mesh, in metres."""

import copy
import xml.etree.ElementTree as ET
from itertools import product

import numpy as np
from build_iss import fmt, pose, rigid, save
from frames import RINGS
from mjcf_defaults import COLLISION
from rail_meshes import unpack
from scipy.spatial.transform import Rotation
from station import GROUPS, model_path, operations_path

X, Y, Z = range(3)
BASIS = np.eye(3)


def save_operations(xml, key=None):
    """Apply the same zero-gravity setting to every standalone and assembled model."""
    xml.set("model", xml.get("model") + "_operations")
    xml.insert(1, ET.Element("option", gravity="0 0 0"))
    save(xml, operations_path(key))


def primitive(body, tag, pos, dims, rotation=None, kind="box"):
    assert np.min(dims) > 0, (tag, dims)
    attrs = {"pos": fmt(pos)}
    if rotation is not None:
        tf = np.eye(4)
        tf[:3, 3] = pos
        tf[:3, :3] = rotation
        attrs = pose(tf)
    ET.SubElement(
        body,
        "geom",
        {"class": COLLISION},
        name=f"{body.get('name')}_{tag}",
        type=kind,
        size=fmt(np.asarray(dims) * 0.5),
        **attrs,
    )


def add_rails(module, index, ref):
    """Measure each bracket in its own bar frame, including cross-material mounts."""
    rods = {
        k: v for k, v in index["handrails"].items() if v["module"] == module.get("name")
    }
    sources = {}
    for name, rail in rods.items():
        body = module.find(f".//body[@name='{name}']")
        primitive(body, "bar", [0, 0, 0], rail["dims_m"])
        for j, s in enumerate(rail["supports"]):
            mesh = s.get("source_mesh", rail["source_mesh"])
            if mesh not in sources:
                sources[mesh] = ref[mesh][:, :, :3]
            faces = unpack(s["faces"] + s["backing_faces"])
            vertices = (sources[mesh][faces] - rail["station_center_m"]) @ np.asarray(
                rail["axes"]
            ).T
            lo, hi = vertices.min((0, 1)), vertices.max((0, 1))
            primitive(body, f"support_{j}", (lo + hi) / 2, hi - lo)
    return list(rods)


def block(body, tag, x, y, z):
    """Axis-aligned box from three intervals in the module frame."""
    lo, hi = np.sort([x, y, z], axis=1).T
    primitive(body, tag, (lo + hi) / 2, hi - lo)


def passage(body, tag, axis, a, b, radius, outer=1.2, skip=()):
    """Four wall panels around a clear passage. Leave side branches open."""
    for side in range(3):
        if side == axis:
            continue
        for sign in (-1, 1):
            if (side, sign) in skip:
                continue
            limits = [(-outer, outer)] * 3
            limits[axis] = (a, b)
            limits[side] = (sign * radius, sign * outer)
            block(body, f"{tag}_{'xyz'[side]}{'p' if sign > 0 else 'n'}", *limits)


def facets(body, tag, axis, a, b, radius, count, thick=0.09, phase=0):
    """Tangent panels for curved walls, optionally tapered along the axis."""
    r0, r1 = np.broadcast_to(radius, 2)
    delta = (r1 - r0) / (b - a)
    normal = BASIS[axis]
    for i in range(count):
        angle = i * 2 * np.pi / count + phase
        radial = BASIS[(axis + 1) % 3] * np.cos(angle) + BASIS[(axis + 2) % 3] * np.sin(
            angle
        )
        along = (normal + delta * radial) / np.hypot(1, delta)
        tangent = np.cross(normal, radial)
        outward = np.cross(tangent, along)
        center = (a + b) * normal / 2 + (r0 + r1) * radial / 2 + outward * thick / 2
        size = [
            thick,
            2 * (max(r0, r1) + thick) * np.tan(np.pi / count),
            np.hypot(b - a, r1 - r0) + 0.01,
        ]
        primitive(
            body,
            f"{tag}_{i:02}",
            center,
            size,
            np.column_stack((outward, tangent, along)),
        )


def connectors(module, ref):
    """Fit eight tangent planes to each rounded-square FBX ring in its body frame."""
    for i in range(len(RINGS)):
        body = module.find(f"body[@name='connectors_ring_{i:03}']")
        xyz = ref[f"Module_Connect.{i:03}__0"][:, :, :3].reshape(-1, 3)
        center = (xyz.min(0) + xyz.max(0)) / 2
        axis = np.ptp(xyz, axis=0).argmin()
        rot = Rotation.from_quat(
            np.roll(np.fromstring(body.get("quat"), sep=" "), -1)
        ).as_matrix()
        origin = np.fromstring(body.get("pos"), sep=" ")
        normal = BASIS[axis]
        for j in range(8):
            a = j * np.pi / 4
            radial = BASIS[(axis + 1) % 3] * np.cos(a) + BASIS[(axis + 2) % 3] * np.sin(
                a
            )
            radius = np.max((xyz - center) @ radial)
            frame = np.column_stack((radial, np.cross(normal, radial), normal))
            primitive(
                body,
                f"rim_{j}",
                rot.T @ (center - origin + (radius + 0.15) * radial),
                [0.30, 0.78 if j % 2 else 1.34, np.ptp(xyz[:, axis]) + 0.008],
                rot.T @ frame,
            )


def hubs(m, key):
    # Direct axial corridor interrupted by a four-way cross. The four corner
    # blocks fill the space between adjacent branches without capping a port.
    axis = Y if key == "tranquility" else X
    start = -2.5 if key == "unity" else -3.78
    end = 1.475 if key == "unity" else 1.365
    passage(m, "rack_bank", axis, start, -0.69, 1.07)
    passage(m, "forward", axis, 0.69, end, 1.07)
    passage(m, "entry", axis, start, -3.05 if key == "unity" else -4.30, 0.724)
    passage(m, "exit", axis, end, 1.91 if key == "unity" else 1.80, 0.716)
    sides = [i for i in range(3) if i != axis]
    for j, (u, v) in enumerate(product((-1, 1), repeat=2)):
        # Chamfer the hub so transverse bars remain reachable over their length.
        radial = (u * BASIS[sides[0]] + v * BASIS[sides[1]]) / np.sqrt(2)
        frame = np.column_stack((radial, np.cross(BASIS[axis], radial), BASIS[axis]))
        primitive(m, f"corner_{j}", radial * 1.47, [0.28, 0.75, 1.38], frame)
    for i in sides:
        for sign in (-1, 1):
            length = 1.88 if i != Z else 1.78
            if key == "harmony" and i == Z and sign < 0:
                length = 1.88
            if key == "tranquility" and sign < 0:
                length = 1.83 if i == Z else 1.77
            passage(
                m,
                f"branch_{i}_{int(sign > 0)}",
                i,
                1.07 * sign,
                length * sign,
                0.69,
                outer=1.07,
            )
    if key == "harmony":
        # Four projecting crew quarters, not a continuous narrow tunnel.
        for side in (Y, Z):
            for sign in (-1, 1):
                limits = [(-3.37, -2.51), (-0.53, 0.53), (-0.53, 0.53)]
                limits[side] = (0.79 * sign, 1.07 * sign)
                block(m, f"quarters_{side}_{int(sign > 0)}", *limits)
    if key == "tranquility":
        block(m, "colbert_deck", (-0.10, 1.07), (-2.71, -2.47), (-0.88, 0.9))
        block(m, "colbert_console", (-0.91, 0.14), (-3.45, -2.76), (-1.07, -0.81))
        block(m, "whc", (0.10, 1.07), (-1.15, -0.75), (-0.98, 0.95))
        block(m, "whc_partition", (0.34, 1.07), (-1.92, -1.76), (-0.95, 0.95))


def kibo(m):
    passage(m, "entry", Y, 0, 1.05, 0.686)
    passage(m, "rack_bank", Y, 1.05, 7.54, 1.091, 1.55, skip=((Z, 1),))
    block(m, "overhead", (-1.2, 1.2), (1.05, 6.94), (1.09, 1.23))
    passage(m, "transfer", Y, 7.54, 9.76, 1.16, 1.55, skip=((Z, 1), (X, 1), (X, -1)))
    for j, s in enumerate((-1, 1)):
        block(m, f"side_{j}", (1.43 * s, 1.55 * s), (7.54, 9.76), (-1.24, 1.45))
        block(m, f"shoulder_{j}", (0.69 * s, 1.55 * s), (6.94, 8.31), (1.10, 1.22))
    # This branch is offset from the module origin by the JLP ring position.
    for j, s in enumerate((-1, 1)):
        block(m, f"jlp_edge_{j}", (0.69 * s, 0.78 * s), (6.94, 8.31), (1.10, 1.87))
        y = 7.624 + s * 0.69
        block(m, f"jlp_lip_{j}", (-0.78, 0.78), (y, y + 0.09 * s), (1.09, 1.87))
    block(m, "port_roof", (-1.55, 1.55), (8.31, 9.76), (1.30, 1.45))
    block(m, "stowed_hatch", (-1.55, 1.55), (8.31, 8.41), (1.10, 1.30))
    block(m, "end", (-1.55, 1.55), (9.75, 9.85), (-1.24, 1.45))
    # Fixed science airlock projecting into the transfer bay.
    primitive(
        m,
        "science_airlock",
        [0, 9.08, -0.45],
        [1.38, 1.45],
        np.column_stack((BASIS[Z], BASIS[X], BASIS[Y])),
        "cylinder",
    )


def pmm(m):
    passage(m, "entry", X, 0, 1.14, 0.742, outer=2.16)
    # Missing racks leave full-depth recesses on three sides. Keep these open.
    for j, (a, b) in enumerate(((1.14, 1.23), (2.25, 3.35), (4.39, 5.51))):
        passage(m, f"bank_{j}", X, a, b, 1.135, 2.16)
    for j, (a, b) in enumerate(((1.23, 2.25), (3.35, 4.39))):
        facets(m, f"bay_{j}", X, a, b, 2.09, 12)
        if j == 0:
            block(m, "nadir", (a, b), (-1.16, 1.16), (-2.16, -1.135))
        for i, (y, z) in enumerate(product((-1, 1), repeat=2)):
            block(m, f"jamb_{j}_{i}", (a, b), (y, 2.16 * y), (z, 2.16 * z))
    facets(m, "aft", X, 5.50, 6, (1.86, 1.0), 12)
    block(m, "end", (6, 6.1), (-1.23, 1.23), (-1.23, 1.23))


def shell(m, key):
    # Panel dimensions are rounded fits to axial and transverse FBX sections.
    if key in ("unity", "harmony", "tranquility"):
        hubs(m, key)
    elif key == "pmm":
        pmm(m)
    elif key == "kibo":
        kibo(m)
    elif key == "columbus":
        passage(m, "entry", Y, -0.995, 0, 0.738)
        passage(m, "rack_bank", Y, -5.56, -0.995, 1.116)
        block(m, "overhead_unit", (-0.82, 0.82), (-5.27, -4.39), (0.85, 1.12))
        block(m, "end", (-1.2, 1.2), (-5.69, -5.56), (-1.2, 1.2))
    elif key == "jlp":
        passage(m, "entry", Z, 0, 0.75, 0.702)
        passage(m, "rack_bank", Z, 0.75, 2.99, 1.10)
        block(m, "end", (-1.2, 1.2), (-1.2, 1.2), (2.99, 3.06))
    elif key == "airlock":
        passage(m, "entry", Y, -0.31, 0, 0.736, 1.74)
        passage(m, "equipment", Y, -2.07, -0.31, 1.09, 1.74, skip=((Z, -1), (Z, 1)))
        for j, s in enumerate((-1, 1)):
            block(
                m, f"stowage_{j}", (-1.16, 1.16), (-2.07, -0.31), (1.63 * s, 1.74 * s)
            )
        passage(m, "transfer", Y, -2.62, -2.07, 0.74, 1.74)
        facets(m, "crew_lock", Y, -5.03, -2.62, 0.78, 12, thick=0.32)
        block(m, "eva_hatch", (-0.52, 0.52), (-4.66, -3.64), (-0.83, -0.747))
        block(m, "end", (-0.87, 0.87), (-5.13, -5.03), (-0.87, 0.87))
    elif key == "cupola":
        facets(m, "entry", Z, -0.39, 0, 0.72, 8, thick=0.35)
        facets(m, "cabin", Z, -0.68, -0.39, 0.889, 6, phase=np.pi / 6)
        facets(m, "windows", Z, -1.25, -0.68, (0.416, 0.889), 6, phase=np.pi / 6)
        block(m, "central_window", (-0.54, 0.54), (-0.54, 0.54), (-1.32, -1.25))
        block(m, "workstation", (0.35, 0.55), (-0.46, 0.44), (-0.85, -0.42))
    elif key == "beam":
        facets(m, "entry", X, -0.62, 0, 0.65, 8, thick=0.35)
        facets(m, "liner", X, -3.65, -0.62, 0.76, 12)
        block(m, "stowage", (-2.49, -0.62), (0.51, 0.76), (-0.27, 0.27))
        block(m, "end", (-3.77, -3.65), (-0.86, 0.86), (-0.86, 0.86))
    elif key == "bishop":
        facets(m, "entry", Y, 0, 0.32, 0.66, 8, thick=0.35)
        facets(m, "liner", Y, 0.32, 1.51, 0.75, 12)
        block(m, "end", (-0.85, 0.85), (1.51, 1.61), (-0.85, 0.85))
    else:
        raise KeyError(key)


def add_static_modules(station, index, ref, scene):
    """Emit standalone and assembled contacts from exactly the same body trees."""
    for key in GROUPS:
        if key == "destiny":
            continue
        xml = ET.parse(model_path(key)).getroot()
        module = xml.find("worldbody/body")
        if key == "connectors":
            connectors(module, ref)
        else:
            shell(module, key)
            add_rails(module, index, ref)
            # Closed variants coexist with stowed hatches in this FBX. Keep
            # the visible barriers, including both faces of the Kibo-JLP link.
            for g in list(module.iter("geom")):
                if not g.get("name").endswith("_closed_visual"):
                    continue
                pts = ref[g.get("mesh")][:, :, :3].astype(float)
                lo, hi = pts.min((0, 1)), pts.max((0, 1))
                name = index["geoms"][g.get("name")]["body"]
                source = index["nodes"][name]["source"]
                frame = rigid(scene["groups"][key]["objects"][source]["world"])
                rot = frame[:3, :3].T
                # Extend only the buried edges into the frame to close seams.
                dims = hi - lo
                dims[dims > 1.0] = 1.50
                primitive(
                    module.find(f".//body[@name='{name}']"),
                    "collision",
                    rot @ ((lo + hi) / 2 - frame[:3, 3]),
                    dims,
                    rot,
                )
        save_operations(xml, key)
        target = station.find(f"worldbody/body/body[@name='{key}']")
        target[:] = copy.deepcopy(list(module))
