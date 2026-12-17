"""Source triangle selections and dimensions of the Destiny racks."""

import numpy as np
from builder.common.geometry import bounds, components, spans

S1 = "destiny_racks_001"
DEWAR_RADIUS = 0.183
PART = "US_Lab_Int_Racks_001__0"
# With the observer facing S1, right = -X, up = +Z, out = +Y in Destiny.
AXES = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)


def positions(index, ref, origin):
    """Index source triangles without adding rigid frames or changing FBX parents."""
    slots = {}
    for i in range(1, 7):
        name = f"destiny_racks_{i:03d}"
        for letter in "OPDS":
            slots[f"LAB1{letter}{i}"] = {
                "section": name,
                "source_faces": {},
                "equipment": [],
                "triangles": 0,
            }
        for g in index["nodes"][name]["geoms"]:
            mesh = index["geoms"][g]["mesh"]
            t = ref[mesh][:, :, :3] - origin
            y, z = t[:, :, 1], t[:, :, 2]
            labels = np.where(
                abs(y) > abs(z), np.where(y > 0, "P", "S"), np.where(z > 0, "O", "D")
            )
            assert (labels == labels[:, :1]).all()
            for letter in np.unique(labels):
                ids = np.flatnonzero(labels[:, 0] == letter)
                rec = slots[f"LAB1{letter}{i}"]
                rec["source_faces"][mesh] = spans(ids)
                rec["triangles"] += len(ids)
    assert len(slots) == 24 and sum(s["triangles"] for s in slots.values()) == 12268
    centers = {}
    for key, slot in slots.items():
        if key[4] in "OP":
            pts = [ref[s][:, :, :3] for s in slot["source_faces"]]
            centers[key] = bounds(np.concatenate(pts)).mean(0)[0] - origin[0]
    for name in index["racks"]:
        if not name.startswith("destiny_express_"):
            continue
        base = index["nodes"][name]["geoms"][0]
        center = bounds(ref[index["geoms"][base]["mesh"]][:, :, :3]).mean(0) - origin
        x, y, z = center
        assert max(y, z) > 0
        letter = "P" if y > z else "O"
        distance, loc = min(
            (abs(cx - x), k) for k, cx in centers.items() if k[4] == letter
        )
        assert distance < 0.10
        slots[loc]["equipment"].append(name)
    slots["LAB1D3"]["equipment"].append("destiny_worf_camera_mount")
    slots["LAB1S1"]["equipment"].append("destiny_melfi")
    assert slots["LAB1P2"]["equipment"] == ["destiny_express_07"]
    return slots


def dewar_groups(raw, origin):
    """Locate repeated connected parts in the pinned FBX, in visual reading order."""
    t = raw[:, :, :3] - origin
    cc = [(ids, bounds(t[ids]).mean(0)) for ids in components(t)]
    lids = sorted(
        [(ids, q) for ids, q in cc if len(ids) == 97 and q[1] < -1],
        key=lambda pair: (-round(pair[1][2], 2), -pair[1][0]),
    )
    assert len(lids) == 4
    groups = []
    for ids, q in lids:
        center = q.copy()
        center[1] = t[ids, :, 1].max()

        def pick(n, offset, center=center):
            target = center + AXES @ offset
            matches = [
                f for f, c in cc if len(f) == n and np.linalg.norm(c - target) < 0.012
            ]
            assert len(matches) == 1
            return matches[0]

        door = np.sort(
            np.concatenate(
                [
                    ids,
                    pick(34, [0, 0, 0]),
                    pick(19, [0.153, -0.165, -0.006]),
                    pick(19, [-0.165, -0.165, -0.006]),
                ]
            )
        )
        handle = pick(34, [0.056, 0.16, -0.003])
        groups.append((center, door, handle))
    return groups


def locker_front(t, tf):
    """Locate the two aisle-facing triangles in an ER11B locker."""
    xyz = (t[:, :, :3] - tf[:3, 3]) @ tf[:3, :3]
    front = xyz[:, :, 1].max(1) < xyz[:, :, 1].min() + 0.001
    assert front.sum() == 2
    lo, hi = bounds(xyz[front])
    rect = (lo[0], hi[0], lo[2], hi[2])
    return front, rect, lo[1]
