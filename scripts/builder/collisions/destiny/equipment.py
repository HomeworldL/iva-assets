"""Convex contacts for equipment projecting from the Destiny racks."""

import numpy as np
from builder.common.geometry import bounds, components
from builder.common.mjcf import COLLISION, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import proxy
from scipy.spatial import ConvexHull


def hull(asset, body, tag, vertices):
    # Work in a local frame to preserve thin edges at MJCF float precision.
    v = np.unique(vertices.reshape(-1, 3).round(5), axis=0)
    v = v[ConvexHull(v).vertices]
    center = (v.min(0) + v.max(0)) / 2
    name = body.get("name") + "_" + tag
    ADD(asset, "mesh", name=name, vertex=fmt((v - center).round(6).ravel()))
    ADD(
        body,
        "geom",
        {"class": COLLISION},
        name=name,
        type="mesh",
        mesh=name,
        pos=fmt(center),
    )


def workstations(asset, module, index, ref, origin):
    """Split joined FBX parts at the hinges and brackets of the pinned export.

    The source has two mirrored consoles. Heights and seam coordinates below
    are in mm in the module frame. The luminous screen quads have no thickness
    and are already inside the display housings.
    """

    def parts(key):
        t = ref[index["geoms"]["destiny_" + key]["mesh"]][:, :, :3] - origin
        return [
            np.unique(t[ids].reshape(-1, 3), axis=0) * 1000 for ids in components(t)
        ]

    def add(tag, v):
        hull(asset, module, tag, v / 1000)

    for key, label in (("elbow_screens", "screen"), ("elbows", "arm")):
        for j, v in enumerate(parts(key + "_visual")):
            add(f"msg_{label}_{j}", v)
    for geom in module.findall("geom"):
        if geom.get("name").startswith("destiny_msg_"):
            geom.set("class", "iva_msg_stop")
    av = parts("mss_av_visual_00")
    assert len(av) == 26
    add("p5_console", av[0])
    # Three angled P5 displays. Their pivots are welded to the casings,
    # and the right-hand display also shares vertices with a laptop.
    for i, j in enumerate((1, 8, 14)):
        v = av[j]
        x, y, z = v.T
        add(f"p5_monitor_{i}", v[z > 325])
        add(
            f"p5_pivot_{i}",
            v[(z <= 325) & (z > 275) & (y > 870) & ((j != 14) | (x > 2835))],
        )

    # Each laptop has two thin leaves. Keep the wedge between them empty.
    for label, j in (("p5", 14), ("s5", 4)):
        v = av[j]
        x, y, z = v.T
        lower = label == "s5"
        laptop = (
            (x > 2535) & (x < 2790) & (z < 266) if lower else (x < 2835) & (z < 283)
        )
        add(label + "_keyboard", v[laptop & (z < 100)])
        add(
            label + "_screen", v[laptop & (abs(y) > (867 if lower else 886)) & (z > 50)]
        )
    add("s5_pivot", av[4][(av[4][:, 2] > 265) & (av[4][:, 0] < 2544)])
    for i, j in enumerate((11, 20)):
        v = av[j]
        z = v[:, 2]
        add(f"s5_screen_{i}", v[z >= (372 if i == 0 else 402)])
        add(f"s5_keyboard_{i}", v[z <= (404 if i == 0 else 405)])
    for i, j in enumerate((15, 21)):
        add(f"s5_stand_{i}", av[j])

    for label, j in (("p5", 3), ("s5", 2)):
        v = av[j]
        # Use P5 coordinates to select the matching faces on both sides.
        x, y, z = (v if j == 3 else v * [-1, -1, 1] + [5369.754, 18.28, 17.027]).T
        add(label + "_table", v[(z >= -36) & (z < 44) & (x < 3013)])
        add(label + "_mouse", v[x > 3010])
        add(label + "_left_leg", v[(x < 2556) & (x > 2500) & (z < 130) & (y > 835)])
        add(label + "_right_leg", v[(x > 2830) & (x < 3001) & (z < 43) & (y > 695)])
        # Stop before the rail running along the rear clamps. Its own
        # contact mesh already occupies the channel through those clamps.
        add(label + "_controller", v[(z > 129) & (x < 2570) & (y < 1000)])
        add(label + "_bracket", v[(z > 40) & (x >= 2550) & (y > 985) & (z < 230)])
        add(
            label + "_controls",
            v[(z > 40) & (z < 98) & (x > 2870) & (x < 3000) & (y < 840)],
        )
    for j in (6, 7, 19, 22):
        v = av[j]
        add(f"mss_foot_{j}", v[v[:, 2] > (-224 if j in (6, 19) else -221)])
    # Only the rigid inline housings, not the flexible cables between them.
    wires = parts("mss_av_wires_visual")
    for j in (11, 12, 13):
        add(f"s5_wire_housing_{j}", wires[j])


def cevis_mount(asset, module, j, part):
    """Leave the open CEVIS frame and head strap hollow."""
    if j == 7:
        # Square tubing. The top rail and centre post sit behind the head pad.
        for i, (x1, x2, z1, z2) in enumerate(
            (
                (4237, 4289, -959, 829),
                (5220, 5272, -959, 829),
                (4289, 5220, 777, 829),
                (4289, 5220, -510, -458),
                (4289, 5220, -959, -907),
                (4736, 4773, -458, 777),
                (4596, 4648, -907, -510),
                (4902, 4954, -907, -510),
            )
        ):
            proxy(
                module,
                f"cevis_strut_{i}",
                [(x1 + x2) / 2000, 0.8155, (z1 + z2) / 2000],
                [(x2 - x1) / 1000, 0.053, (z2 - z1) / 1000],
            )
    elif j == 15:
        v = part.mean(1)
        # Group whole triangles by angular sector. A single hull closes the
        # space between the pad and the flexible brow band.
        angle = np.arctan2(v[:, 1] - 0.632, v[:, 0] - 4.724)
        sector = np.rint(angle * 6 / np.pi).astype(int) % 12
        for k in range(12):
            tris = part[sector == k]
            hull(asset, module, f"cevis_strap_{k}", tris)
    elif j == 0:
        # Approximate the corner pad with 5 mm of clearance at the
        # neighbouring locker edge (ER11B locker 02 swings past this pad).
        v = part.reshape(-1, 3)
        center = (v.min(0) + v.max(0)) / 2
        hull(asset, module, f"cevis_mount_part_{j}", center + 0.93 * (v - center))
    elif j in (1, 2, 3, 10, 13, 19, 22, 23, 24, 26, 27, 34):
        hull(asset, module, f"cevis_mount_part_{j}", part)
    else:
        return False
    return True


def cevis(asset, module, index, ref, origin):
    for key in ("destiny_cevis_bike_visual", "destiny_cevis_mount_visual"):
        t = ref[index["geoms"][key]["mesh"]][:, :, :3] - origin
        tag = key.removeprefix("destiny_").replace("_visual", "")
        for j, ids in enumerate(components(t)):
            part = t[ids]
            if "mount" in key and cevis_mount(asset, module, j, part):
                continue
            lo, hi = bounds(part)
            if np.max(hi - lo) >= 0.20:
                proxy(
                    module, f"{tag}_part_{j}", (lo + hi) / 2, np.maximum(hi - lo, 0.012)
                )
    for geom in module.findall("geom"):
        if geom.get("name").startswith("destiny_cevis_"):
            geom.set("class", "iva_cevis")
