"""Identify rails and split the FBX material slots into labelled assemblies."""

from collections import Counter, defaultdict

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def components(t):
    # Ignore UV/normal seams. Do not weld across source material slots.
    v, ids = np.unique(t.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = (ids.ravel(), ids[:, [1, 2, 0]].ravel())
    graph = coo_matrix((np.ones(ids.size), edges), shape=(len(v), len(v)))
    _, labels = connected_components(graph, directed=False)
    groups = labels[ids[:, 0]]
    return np.split(
        np.argsort(groups, kind="stable"), np.cumsum(np.bincount(groups))[:-1]
    )


def spans(indices):
    """Half-open runs of OBJ face indices in this material slot, starting at zero."""
    cuts = np.flatnonzero(np.diff(indices) != 1) + 1
    return [[int(run[0]), int(run[-1]) + 1] for run in np.split(indices, cuts)]


def bars(t):
    parts = []
    for faces in components(t):
        v = np.unique(t[faces].reshape(-1, 3), axis=0)
        if len(v) >= 4:
            parts.append((faces, v, v.mean(axis=0)))
    for faces, v, center in parts:
        if len(faces) < 8 or np.ptp(v, axis=0).max() < 0.05:
            continue
        axes = np.linalg.svd(v - center, full_matrices=False)[2]
        axes = axes[np.argsort(-np.ptp(v @ axes.T, axis=0))]
        for axis in axes[:2]:
            if axis[np.abs(axis).argmax()] < 0:
                axis *= -1
        axes[2] = np.cross(axes[0], axes[1])
        local = v @ axes.T
        length, width, depth = np.ptp(local, axis=0)
        if not (
            0.016 <= depth <= 0.022
            and 0.027 <= width <= 0.038
            and 0.095 <= length < 2.3
        ):
            continue
        mid = (local.max(0) + local.min(0)) / 2 @ axes
        supports = []
        for sign in (-1, 1):
            u = sign * local[:, 0]
            end = v[u >= u.max() - 0.001]
            best = None
            for other, points, c in parts:
                if other is faces or np.linalg.norm(c - end.mean(0)) > 0.155:
                    continue
                gap = np.linalg.norm(points[:, None] - end, axis=2).min()
                if gap <= 0.010 and (best is None or gap < best[0]):
                    best = (gap, other)
            if best is not None:
                gap, other = best
                supports.append(
                    {
                        "end": sign,
                        "vertex_gap_m": round(float(gap), 8),
                        "faces": spans(other),
                        "count": len(other),
                    }
                )
        paired = (
            len(supports) == 2
            and supports[0]["faces"] != supports[1]["faces"]
            and supports[0]["count"] == supports[1]["count"]
        )
        ends = mid + np.outer([-0.5, 0.5], axes[0]) * length
        yield {
            "center": mid,
            "ends": ends,
            "dims_m": [length, width, depth],
            "axes": axes,
            "status": "paired_supports" if paired else "review",
            "faces": spans(faces),
            "supports": supports,
        }


def identify(catalog, ref):
    numbers = Counter()
    catalog["handrails"] = {}
    catalog["review"] = {}
    for geom, record in sorted(catalog["geoms"].items()):
        node, mesh = record["node"], record["mesh"]
        key = catalog["nodes"][node]["module"]
        origin = np.array(catalog["modules"][key]["origin_m"])
        source = ref[mesh][:, :, :3]
        for bar in sorted(bars(source), key=lambda b: b["faces"][0][0]):
            matched = bar["status"] == "paired_supports"
            prefix = key + ("_handrail" if matched else "_bar_candidate")
            if node in ("destiny_metals_aft", "destiny_metals_fwd"):
                prefix += "_" + node.split("_")[-1]
            numbers[prefix] += 1
            label = f"{prefix}_{numbers[prefix]:03d}"
            center, ends = bar.pop("center"), bar.pop("ends")
            bar.update(
                module=key,
                parent=node,
                body=record["body"],
                geom=geom,
                center_m=(center - origin).round(9).tolist(),
                endpoints_m=(ends - origin).round(9).tolist(),
                station_center_m=center.round(9).tolist(),
                axes=bar["axes"].round(9).tolist(),
                dims_m=np.round(bar["dims_m"], 9).tolist(),
            )
            catalog["handrails" if matched else "review"][label] = bar


# Append new groups, never renumber a previous group. Zero is background.
COUNTS = {
    "destiny": 57,
    "unity": 15,
    "harmony": 10,
    "kibo": 34,
    "columbus": 37,
    "tranquility": 14,
    "airlock": 22,
    "jlp": 9,
    "pmm": 40,
    "cupola": 10,
}


def unpack(runs):
    return np.concatenate([np.arange(a, b) for a, b in runs])


def partition(source, rails):
    """Assign adjacent mounting plates and feet as well as the bar and end brackets."""
    t = source[:, :, :3]
    pieces = components(t)
    centers = np.array([(t[f].min((0, 1)) + t[f].max((0, 1))) / 2 for f in pieces])
    piece_id = np.empty(len(t), dtype=int)
    for i, faces in enumerate(pieces):
        piece_id[faces] = i

    def component(record):
        faces = unpack(record["faces"])
        i = int(piece_id[faces[0]])
        assert np.array_equal(pieces[i], faces)
        return i

    # Reserve every rod and every primary bracket before looking for backing pieces.
    reserved = [
        component(item) for rail in rails.values() for item in [rail, *rail["supports"]]
    ]
    assert len(set(reserved)) == 3 * len(rails)
    pool = sorted(set(range(len(pieces))) - set(reserved))
    # Signature of the primary bracket -> search radius and adjacent pieces
    # (triangle counts). Guard against assigning a nearby, unrelated fixture.
    profiles = {
        18: (0.050, {(10, 18), (2, 18), (20,)}),
        232: (0.080, {(12,)}),
        78: (0.044, {(48, 56)}),
        44: (0.071, {(192,), (25, 32, 56), (16, 25, 32, 56)}),
        192: (0.035, {(42,)}),
        198: (0.050, {(12,)}),
    }
    claimed = np.zeros(len(t), dtype=bool)
    for label, rail in rails.items():
        indices = [component(rail)]
        for support in rail["supports"]:
            primary = component(support)
            radius, permitted = profiles[support["count"]]
            if rail["parent"] == "kibo_shell_airlock":
                radius = 0.056
            near = [
                j
                for j in pool
                if np.linalg.norm(centers[primary] - centers[j]) < radius
            ]
            signature = tuple(sorted(len(pieces[j]) for j in near))
            if signature not in permitted:
                raise ValueError(f"{label}: unexpected support components {signature}")
            support["backing_faces"] = spans(
                np.sort(np.concatenate([pieces[j] for j in near]))
            )
            indices.extend([primary, *near])
        ids = np.sort(np.concatenate([pieces[j] for j in indices]))
        if claimed[ids].any() or np.any(np.diff(ids) == 0):
            raise ValueError(f"{label}: reused triangles")
        claimed[ids] = True
        rail["assembly_faces"] = spans(ids)
        yield label, ids
    yield None, np.flatnonzero(~claimed)


def rail_frame(rail, local=False):
    frame = np.eye(4)
    frame[:3, :3] = np.asarray(rail["axes"]).T
    frame[:3, 3] = rail["center_m" if local else "station_center_m"]
    return frame


def cupola_mounts(index, ref):
    """Match the ten isolated metal rods to distinct cabin-material brackets."""
    cabin = index["geoms"]["cupola_cabin_visual"]["mesh"]
    xyz = ref[cabin][:, :, :3]
    pieces = components(xyz)
    used = set()
    for key, rail in list(index["review"].items()):
        if rail["module"] != "cupola":
            continue
        assert rail["parent"] == "cupola_metal"
        name = key.replace("_bar_candidate_", "_handrail_")
        rod = ref[index["geoms"][rail["geom"]]["mesh"]][unpack(rail["faces"]), :, :3]
        expected = {36: (20, 64), 44: (16,)}[len(rod)]
        for end, endpoint in zip((-1, 1), rail["endpoints_m"], strict=True):
            target = np.array(endpoint) + index["modules"]["cupola"]["origin_m"]
            # The 16-face supports have sparse vertices. Test end proximity
            # independently from the 10 mm same-slot vertex pairing rule.
            near = [
                i
                for i, f in enumerate(pieces)
                if np.linalg.norm(xyz[f] - target, axis=2).min() < 0.035
            ]
            assert tuple(sorted(len(pieces[i]) for i in near)) == expected, name
            assert used.isdisjoint(near)
            used.update(near)
            ids = np.sort(np.concatenate([pieces[i] for i in near]))
            rail["supports"].append(
                {
                    "end": end,
                    "source_mesh": cabin,
                    "count": len(ids),
                    "faces": spans(ids),
                    "backing_faces": [],
                    "endpoint_vertex_gap_m": float(
                        np.linalg.norm(xyz[ids] - target, axis=2).min()
                    ),
                }
            )
        rail.update(status="cross_material_supports", candidate=key)
        index["handrails"][name] = index["review"].pop(key)


def split_rails(ref, index):
    """Put source faces in exactly one output mesh, preserving original material slots."""
    cupola_mounts(index, ref)
    instance_id = 0
    by_slot = defaultdict(dict)
    rails = index["handrails"]
    for key, count in COUNTS.items():
        start = instance_id
        for name, r in sorted(rails.items()):
            if r["module"] != key:
                continue
            assert name not in index["nodes"]
            index["modules"][key]["bodies"][name] = r["parent"]
            source = r["geom"]
            geom = name + "_visual"
            instance_id += 1
            r.update(
                instance_id=instance_id,
                site=name + "_center",
                mesh=name,
                body=name,
                geom=geom,
                geoms=[geom],
                source_geom=source,
                source_mesh=index["geoms"][source]["mesh"],
            )
            by_slot[source][name] = r
            if key == "cupola":
                by_slot["cupola_cabin_visual"][name] = r
                r["geoms"].append(name + "_mounts_visual")
        assert instance_id - start == count, key
    assert sum(COUNTS.values()) == len(rails) <= 255
    for source, subset in by_slot.items():
        record = index["geoms"][source]
        node = record["node"]
        mesh = record["mesh"]
        src = ref[mesh]
        if node in ("cupola_cabin", "cupola_metal"):
            chunks = []
            for name, rail in subset.items():
                rail["assembly_faces"] = rail["faces"]
                rail["mount_faces"] = spans(
                    np.sort(
                        np.concatenate([unpack(s["faces"]) for s in rail["supports"]])
                    )
                )
                chunks.append(
                    (
                        name,
                        unpack(
                            rail["mount_faces" if node == "cupola_cabin" else "faces"]
                        ),
                    )
                )
            rest = np.setdiff1d(
                np.arange(len(src)), np.concatenate([ids for _, ids in chunks])
            )
            chunks.append((None, rest))
        else:
            chunks = list(partition(src, subset))
        assert np.array_equal(
            np.sort(np.concatenate([ids for _, ids in chunks])), np.arange(len(src))
        ), source
        members = index["nodes"][node]["geoms"]
        for name, ids in chunks:
            if name is None:
                if not len(ids):
                    members.remove(source)
                    del index["geoms"][source]
                    continue
                part = source.replace("_visual", "") + "_remainder"
                record.update(mesh=part, source_mesh=mesh, source_faces=spans(ids))
            else:
                part = name + ("_mounts" if node == "cupola_cabin" else "")
                geom = part + "_visual"
                assert geom not in index["geoms"]
                index["geoms"][geom] = {
                    "node": node,
                    "body": name,
                    "mesh": part,
                    "source_mesh": mesh,
                    "source_faces": spans(ids),
                    "instance_id": rails[name]["instance_id"],
                }
                members.append(geom)
            assert part not in ref
            ref[part] = src[ids]
    # Rack views include the new visuals belonging to the PMM rack sections.
    for rack in index["racks"].values():
        rack["geoms"] = [g for n in rack["members"] for g in index["nodes"][n]["geoms"]]
