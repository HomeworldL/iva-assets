"""MSG drawers, original paired grips and monitor arm contact."""

import numpy as np
from builder.common.geometry import bounds, components
from builder.common.mjcf import COLLISION, VISUAL
from builder.common.mjcf import add as ADD
from builder.common.parts import box, frame, proxy
from builder.mechanisms.common import cuboid, moving, panel_body, point
from builder.mechanisms.destiny.config import MSG_FRONTS, MSG_OBSTRUCTED


def drawers(body):
    for i, rect in enumerate(MSG_FRONTS, 1):
        name = f"destiny_lab1s2_bin_{i:02d}"
        child = ADD(body, "body", name=name)
        center, width, height = panel_body(child, rect)
        size = [width - 0.009, 0.36, height - 0.009]
        com = [0, 0.36 / 2 + 0.001, 0]
        moving(
            child,
            "slide",
            [0, -1, 0],
            0.23,
            2.4,
            com,
            cuboid(2.4, size),
            joint_class="iva_bin",
        )
        box(child, "case", com, size, "alloy", COLLISION)
        yield child, center, {"default": rect}


def handles(meshes, local):
    """Reparent the two original handles per active MSG drawer, keeping all UVs."""
    root = meshes.root
    owner = "destiny_metals_fwd"
    geom = root.find(f".//geom[@name='{owner}_visual']")
    key = geom.get("mesh")
    raw = meshes.ref[key]
    xyz = (raw[:, :, :3] - local[:3, 3]) @ local[:3, :3]
    groups = components(raw[:, :, :3])
    keep = np.ones(len(raw), bool)
    for i in range(1, len(MSG_FRONTS) + 1):
        name = f"destiny_lab1s2_bin_{i:02d}"
        body = root.find(f".//body[@name='{name}']")
        center = np.fromstring(body.get("pos"), sep=" ")
        handles = []
        for ids in groups:
            if len(ids) != 103:
                continue
            lo, hi = bounds(xyz[ids] - center)
            if (
                lo[0] < -0.245
                or hi[0] > 0.245
                or max(abs(lo[2]), abs(hi[2])) > 0.08
                or lo[1] < -0.06
                or hi[1] > 0
            ):
                continue
            handles.append((lo[0], ids))
        assert len(handles) == 2, name
        for j, (_, ids) in enumerate(sorted(handles)):
            assert keep[ids].all()
            keep[ids] = False
            tag = name + f"_handle_{j}"
            ADD(
                body,
                "geom",
                {"class": VISUAL},
                type="mesh",
                name=tag + "_visual",
                mesh=meshes.mesh(tag, raw[ids], local @ frame(center, np.eye(3))),
                material=geom.get("material"),
            )
            meshes.source_visuals[tag + "_visual"] = key
            # Profile of the exposed straight part between the head and hub.
            v = xyz[ids] - center
            lo, hi = bounds(v)
            shaft = v[
                (v[:, :, 2] > lo[2] + 0.080)
                & (v[:, :, 2] < hi[2] - 0.036)
                & (v[:, :, 1] < -0.04)
            ]
            u = (shaft[:, 0].min() + shaft[:, 0].max()) / 2
            assert 0.017 < np.ptp(shaft[:, 0]) < 0.019
            z = (lo[2] + hi[2]) / 2
            proxy(
                body,
                f"grip_{j}",
                [u, -0.0498, z],
                [0.018, 0.012, 0.086],
            )
            sign = 1 if j == 0 else -1
            proxy(
                body,
                f"head_{j}",
                [u + sign * 0.021, -0.050, z - 0.049],
                [0.060, 0.012, 0.023],
            )
            proxy(
                body,
                f"hub_{j}",
                [u - 0.005 * sign, -0.030, z + 0.046],
                [0.049, 0.052, 0.029],
            )
            proxy(
                body,
                f"post_{j}",
                [u, -0.026, z - 0.049],
                [0.018, 0.044, 0.018],
            )
            point(body, "grasp" if j == 0 else "other_grasp", [u, -0.0498, z])
        if name == MSG_OBSTRUCTED:
            for g in body.findall("geom"):
                if g.get("class") == COLLISION:
                    g.set("class", "iva_msg_drawer")
    transform = meshes.frames[owner]
    root.find("asset").remove(root.find(f"asset/mesh[@name='{key}']"))
    meshes.mesh(key, raw[keep], transform)
    meshes.source_visuals[geom.get("name")] = key
