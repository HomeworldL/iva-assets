"""Shared walls, curved panels, junctions and hatch contacts."""

from itertools import product

import numpy as np
from builder.common.shapes import BASIS, Z, block, primitive


def passage(body, tag, axis, a, b, radius, outer=1.2, skip=(), panels=None):
    """Four wall panels around a clear passage. Leave side branches open."""
    for side in range(3):
        if side == axis:
            continue
        for sign in (-1, 1):
            if (side, sign) in skip:
                continue
            limits = [(-outer, outer)] * 3
            limits[axis] = (a, b)
            panel = (panels or {}).get((side, sign), radius)
            limits[side] = (sign * panel, sign * outer)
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


def hub(m, axis, start, end, entry, exit_plane, *, panels=None, branches=None):
    """Crossing passages with open transfer ports and chamfered corners."""
    passage(m, "rack_bank", axis, start, -0.69, 1.07, panels=panels)
    passage(m, "forward", axis, 0.69, end, 1.07)
    passage(m, "entry", axis, start, entry, 0.724)
    passage(m, "exit", axis, end, exit_plane, 0.716)
    sides = [i for i in range(3) if i != axis]
    for j, (u, v) in enumerate(product((-1, 1), repeat=2)):
        # Chamfer the hub so transverse bars remain reachable over their length.
        radial = (u * BASIS[sides[0]] + v * BASIS[sides[1]]) / np.sqrt(2)
        frame = np.column_stack((radial, np.cross(BASIS[axis], radial), BASIS[axis]))
        primitive(m, f"corner_{j}", radial * 1.47, [0.28, 0.75, 1.38], frame)
    for i in sides:
        for sign in (-1, 1):
            length = (branches or {}).get((i, sign), 1.78 if i == Z else 1.88)
            passage(
                m,
                f"branch_{i}_{int(sign > 0)}",
                i,
                1.07 * sign,
                length * sign,
                0.69,
                outer=1.07,
            )


def closed_hatches(cabin, source_bodies):
    # Closed variants coexist with stowed hatches. Retain both faces of Kibo-JLP.
    for body in source_bodies:
        name = body.get("name")
        if not name.endswith("_closed"):
            continue
        node = cabin.index["nodes"][name]
        for label in node["geoms"]:
            if not label.endswith("_closed_visual"):
                continue
            pts = cabin.ref[cabin.index["geoms"][label]["mesh"]][:, :, :3].astype(float)
            lo, hi = pts.min((0, 1)), pts.max((0, 1))
            frame = cabin.frames[name]
            rot = frame[:3, :3].T
            dims = hi - lo
            dims[dims > 1.0] = 1.50
            primitive(
                body, "collision", rot @ ((lo + hi) / 2 - frame[:3, 3]), dims, rot
            )
