"""Fixed recesses, mounting guides and the stationary halves of rack locks."""

import numpy as np
from builder.common.mjcf import COLLISION, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import box, proxy
from builder.mechanisms.destiny.config import (
    BOLT_RADIUS,
    BOLT_Y,
    BRIC_RECT,
    DRAWERS,
    EXPRESS_PINS,
    MSRR_STROKE,
    catches,
    express_rack,
)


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
        COLLISION,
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
            COLLISION if 0 < j < cols else None,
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
            COLLISION if 0 < j < rows else None,
        )


EXPRESS_BAYS = {"O1": "02", "O2": "01", "O4": "06", "P2": "07"}


def express_guides(root):
    for rack_name in dict.fromkeys(express_rack(n) for n in DRAWERS):
        rack = root.find(f".//body[@name='{rack_name}']")
        for j, x in enumerate([-0.472, 0, 0.472]):
            box(
                rack,
                f"guide_{j}",
                [x, 0.312, -0.735967],
                [0.008, 0.589, 0.034],
                "steel",
            )
        box(rack, "drawer_back", [0, 0.643, -0.735967], [0.942, 0.008, 0.19], "panel")


def express_strikes(root, asset):
    ramp = "destiny_express_keeper_ramp"
    # Vertical retaining face at +Y, shallow sloped approach from the cabin.
    section = [
        (-0.015, -0.012),
        (0.0106, -0.012),
        (0.0106, 0.003),
        (0.005, 0.003),
        (-0.015, -0.007),
    ]
    vertices = [(x, y, z) for x in (-0.008, 0.008) for y, z in section]
    ADD(asset, "mesh", name=ramp, vertex=fmt(np.ravel(vertices)))
    for name in DRAWERS:
        rack_name = express_rack(name)
        rack = root.find(f".//body[@name='{rack_name}']")
        drawer = rack.find(f"body[@name='{name}']")
        origin = np.fromstring(drawer.get("pos"), sep=" ")
        for side, x in EXPRESS_PINS:
            tag = f"{name}_{side}"
            mask = "iva_" + tag.removeprefix("destiny_")
            ADD(
                rack,
                "geom",
                {"class": mask + "_keeper"},
                name=tag + "_keeper",
                type="mesh",
                mesh=ramp,
                pos=fmt(origin + [x, 0, -0.062]),
            )


def express_frame(key, body, cx, enclosing, root, transform):
    prefix = "destiny_express_" + EXPRESS_BAYS[key]
    rack = root.find(f".//body[@name='{prefix}']")
    x, _, z = np.fromstring(rack.get("pos"), sep=" ") @ transform
    x -= cx
    left, right, low, high = enclosing
    # Tile non-overlapping bands. The entire lower row has moving fronts.
    split = z - 0.61
    compartment(
        body,
        (left, right, low, split),
        (x - 0.482, x + 0.482, z - 0.845, z - 0.627),
        0.642,
    )
    upper = ADD(body, "body", name=body.get("name") + "_open_lockers")
    if key == "O2":
        # One empty bay above MERLIN, then two shallower open lockers.
        middle = ADD(body, "body", name=body.get("name") + "_merlin_opening")
        compartment(
            middle,
            (left, right, split, z),
            (x, x + 0.482, z - 0.341, z - 0.072),
            0.421,
        )
        compartment(
            upper,
            (left, right, z, high),
            (x, x + 0.482, z + 0.068, z + 0.608),
            0.352,
            2,
        )
    elif key == "O1":
        # The empty double bay has no intermediate shelf.
        compartment(
            upper,
            (left, right, split, high),
            (x - 0.482, x, z + 0.069, z + 0.607),
            0.421,
        )
    else:
        housing = rack.find(f"body[@name='{prefix}_bric_led']")
        dx, _, dz = np.fromstring(housing.get("pos"), sep=" ")
        a, b, c, d = BRIC_RECT
        opening = (x + dx + a, x + dx + b, z + dz + c, z + dz + d)
        compartment(upper, (left, right, split, high), opening, 0.421)


def locker_frame(body, cx, enclosing, root):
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


def msg_frame(body, enclosing):
    compartment(
        body,
        enclosing,
        (-0.481, 0.489, 0.087, 0.621),
        0.39,
        3,
        2,
        True,
        divider=0.003,
    )
    for label, z in (("top", 0.176), ("bottom", 0.532)):
        proxy(body, "fixed_" + label, [-0.239, 0.195, z], [0.482, 0.39, 0.176])


def strikes(rack, name, side):
    for index, latch, point in catches(name):
        start = np.array(point)
        prefix = f"iva_catch_{index}"
        key = latch.removeprefix(rack.get("name") + "_")
        box(
            rack,
            key + "_keeper",
            start + [0, 0.0095, 0],
            [0.007, 0.003, 0.014],
            None,
            prefix + "_keeper",
        )
        # Clears every slider at rest. A small closing stroke pushes the
        # bolt past the detent, then the spring completes the return.
        slope = np.arctan(0.40)
        normal = np.array([np.sin(slope), np.cos(slope), 0])
        tip = [MSRR_STROKE, BOLT_Y + 0.00025, 0]
        box(
            rack,
            key + "_ramp",
            start + (tip + (BOLT_RADIUS + 0.001) * normal) * [side, 1, 1],
            [0.016, 0.002, 0.014],
            None,
            prefix + "_keeper",
            euler=fmt([0, 0, -side * slope]),
        )


# Projected service openings in mm (module X and rack Z). These are inferred
# from seams/hinges, inset to clear jambs and nearby rails, not flight dimensions.
# x0, x1, z0, z1. Side doors hinge at the central spine.
# Keep O5 (latched locker fronts), S3/S4 (bi-fold doors) and P1 (unverified
# pivot) intact. Their previous straight pulls / simple hinges were speculative.
PANELS = {
    "P6": (1102, 2010, -669, 827),
    "S6": (1110, 2020, -827, 669),
    "O3": (4312, 5240, -795, 878),
}
D6_DOORS = (
    (-0.486, -0.034, -0.943, 0.619),
    (0.001, 0.470, 0.150, 0.619),
    (0.001, 0.470, -0.943, -0.106),
)

DOOR_BAYS = {*PANELS, "D6"}


def rectangles(body, key, cx, enclosing):
    if key == "D6":
        # Two right leaves share the central hinge line. The service band
        # between them stays with the rack, including its collision surface.
        compartment(body, enclosing, (-0.490, 0.472, -0.947, 0.623), 0.39, visible=True)
        proxy(body, "spine", [-0.0165, 0.195, -0.162], [0.035, 0.39, 1.57])
        proxy(body, "service", [0.236, 0.195, 0.022], [0.47, 0.39, 0.256])
        for i, rect in enumerate(D6_DOORS, 1):
            yield i, rect, 1 if i == 1 else -1
        return

    x0, x1, z0, z1 = PANELS[key]
    x = np.linspace(x0, x1, 3) * 0.001 - cx
    tcs = key in ("P6", "S6")
    if tcs:
        x[0], x[-1] = (-0.511, 0.483) if key == "P6" else (-0.496, 0.501)
    z0, z1 = z0 * 0.001, z1 * 0.001
    compartment(
        body,
        enclosing,
        (x[0], x[-1], z0, z1),
        0.39,
        cols=2 if tcs else 1,
        visible=True,
        divider=0.086,
    )
    for i, side in enumerate((1, -1)):
        left, right = x[i] + 0.004, x[i + 1] - 0.004
        if tcs:
            left += i * 0.043
            right -= (1 - i) * 0.043
        rect = (left, right, z0 + 0.004, z1 - 0.004)
        # The two facing racks mirror each other. One column has a
        # separate short service door, while the other is full height.
        if (key, i) in (("P6", 1), ("S6", 0)):
            seam = -0.333 if key == "P6" else 0.343
            lower = (*rect[:2], rect[2], seam - 0.009)
            upper = (*rect[:2], seam + 0.009, rect[3])
            rect, small = (upper, lower) if key == "P6" else (lower, upper)
            yield 3, small, side
        yield i + 1, rect, side


def skin_cut(key, rect, cx):
    # Only __1 has the recessed lock texture. Leave fixed guides on __0.
    if key == "D6":
        return None if rect[0] > 0 else (-0.458, rect[1], *rect[2:])
    if key in ("P6", "S6"):
        lo, hi, *_ = PANELS[key]
        return (
            max(rect[0], lo * 0.001 - cx + 0.004),
            min(rect[1], hi * 0.001 - cx - 0.004),
            *rect[2:],
        )
    return rect


def door_mounts(body, key, cx, enclosing):
    """Reserve each leaf's parent before its fixed catches, in published order."""
    mounts = []
    for i, rect, side in rectangles(body, key, cx, enclosing):
        name = f"{body.get('name')}_door_{i:02d}"
        leaf = ADD(body, "body", name=name)
        strikes(body, name, side)
        mounts.append((leaf, side, {"default": rect, "0": skin_cut(key, rect, cx)}))
    return mounts
