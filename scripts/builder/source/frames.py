"""Measure ISS E reference frames in station metres from the extracted FBX."""

import numpy as np
from builder.common.mjcf import add, model, pose, rigid
from station import GROUPS

# Owners at the negative and positive ends of each ring's shortest station axis.
RINGS = (
    ("airlock", "unity"),
    ("unity", "tranquility"),
    ("unity", "destiny"),
    ("destiny", "harmony"),
    ("columbus", "harmony"),
    ("harmony", "kibo"),
    ("kibo", "jlp"),
    ("tranquility", "pmm"),
    (None, "harmony"),
)
# No separate ring in this asset. Sample only the rim facing Tranquility.
CANDIDATES = {
    "cupola": ("Cupola_Int_Cabin", 2, 1, 72),
    "beam": ("BEAM_Interior", 0, 1, 28),
    "bishop": ("Bishop_Airlock", 1, -1, 52),
}


def port_frame(points, axis, sign):
    center = points.mean(axis=0)
    z = np.linalg.svd(points - center, full_matrices=False)[2][-1]
    z *= np.sign(z[axis]) * sign
    guide = np.eye(3)[0 if axis == 2 else 2]
    x = guide - z * (guide @ z)
    x /= np.linalg.norm(x)
    frame = np.eye(4)
    frame[:3, :3] = np.column_stack((x, np.cross(z, x), z))
    frame[:3, 3] = center
    return frame


def measure_frames(scene, ref):
    def vertices(key, obj):
        parts = scene["groups"][key]["objects"][obj]["parts"]
        xyz = np.concatenate([ref[p][:, :, :3].reshape(-1, 3) for p in parts])
        return np.unique(xyz, axis=0).astype(float)

    sites = {key: {} for key in GROUPS}
    origins = {"connectors": np.zeros(3)}
    primary = {"airlock": 0, "destiny": 2, "columbus": 4, "kibo": 5, "jlp": 6, "pmm": 7}
    hubs = {key: [] for key in ("unity", "harmony", "tranquility")}
    for i, owners in enumerate(RINGS):
        v = vertices("connectors", f"Module_Connect.{i:03d}")
        axis = np.ptp(v, axis=0).argmin()
        heights = v[:, axis] - v[:, axis].mean()
        for sign, side, key, neighbor in (
            (-1, "neg", *owners),
            (1, "pos", *owners[::-1]),
        ):
            rim = v[sign * heights > 0]
            assert len(rim) == 32
            frame = port_frame(rim, axis, sign)
            sites["connectors"][f"connectors_ring_{i:03d}_{side}"] = frame
            if key is None:
                continue
            # Outward normals oppose one another. Both frames share their X axis.
            sites[key][f"{key}_port_{neighbor or 'unpaired_008'}"] = frame @ np.diag(
                [1, -1, -1, 1]
            )
            center = frame[:3, 3]
            if key in hubs:
                projection = np.eye(3)
                projection[axis, axis] = 0
                hubs[key].append((projection, projection @ center))
            elif primary[key] == i:
                origins[key] = center

    for key, constraints in hubs.items():
        planes, centers = zip(*constraints)
        origin, _, rank, _ = np.linalg.lstsq(
            np.vstack(planes), np.concatenate(centers), rcond=None
        )
        assert rank == 3
        origins[key] = origin

    for key, (obj, axis, sign, count) in CANDIDATES.items():
        v = vertices(key, obj)
        distance = v[:, axis] * sign
        rim = v[distance > distance.max() - 0.00005]
        assert len(rim) == count
        frame = port_frame(rim, axis, sign)
        origins[key] = frame[:3, 3]
        sites[key][f"{key}_port_tranquility_candidate"] = frame
    return origins, sites


def build_frames(key, scene, children, origin, sites, names):
    """Create the original body tree and interface sites, keeping world transforms."""
    top, _, world = model(key)
    frames = {}
    group = scene["groups"][key]
    records = dict(group["objects"])
    for obj in group["objects"].values():
        records.update(obj.get("bones", {}))

    def visit(name, parent, parent_frame):
        rec = records[name]
        if parent is world:
            assert not rec.get("parts")
            frame = parent_frame
        else:
            frame = rigid(rec["world"])
        # Keep FBX keys intact for traversal, mesh references and all descendants.
        body_name = names[name]
        body = add(
            parent, "body", name=body_name, **pose(np.linalg.inv(parent_frame) @ frame)
        )
        frames[body_name] = frame
        for child in children[name]:
            visit(child, body, frame)

        return body

    local_to_station = np.eye(4)
    local_to_station[:3, 3] = origin
    root = visit(GROUPS[key], world, local_to_station)
    for name, frame in sites.items():
        add(
            root,
            "site",
            {"class": "iva_marker"},
            name=name,
            **pose(np.linalg.inv(local_to_station) @ frame),
        )
    assert len(list(world.iter("body"))) == len(records)
    return top, frames
