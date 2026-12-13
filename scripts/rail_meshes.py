"""Partition material slots of the pinned ISS E export into handrail assemblies."""

from collections import defaultdict

import numpy as np
from handrails import components, spans
from station import GROUPS, directory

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


def label_path(key):
    return directory(key) / "handrails.json"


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
    by_group = {k: {} for k in GROUPS if k != "connectors"}
    by_slot = defaultdict(dict)
    rails = index["handrails"]
    for key, count in COUNTS.items():
        group = by_group[key]
        for name, r in sorted(rails.items()):
            if r["module"] != key:
                continue
            assert name not in index["nodes"]
            index["modules"][key]["bodies"][name] = r["parent"]
            source = r["geom"]
            geom = name + "_visual"
            r.update(
                instance_id=sum(len(g) for g in by_group.values()) + 1,
                site=name + "_center",
                mesh=name,
                body=name,
                geom=geom,
                geoms=[geom],
                source_geom=source,
                source_mesh=index["geoms"][source]["mesh"],
            )
            group[name] = r
            by_slot[source][name] = r
            if key == "cupola":
                by_slot["cupola_cabin_visual"][name] = r
                r["geoms"].append(name + "_mounts_visual")
        assert len(group) == count, (key, len(group))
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
    return {
        key: {
            "schema": 3,
            "module": key,
            "units": "m",
            "source_sha256": index["source_sha256"],
            "origin_m": index["modules"][key]["origin_m"],
            "background_id": 0,
            "axes": "rows in module coordinates: length, width, cross product",
            "face_indices": "zero-based half-open runs in source_mesh. Cupola mount_faces use supports[].source_mesh.",
            "handrails": group,
            "review": {k: v for k, v in index["review"].items() if v["module"] == key},
        }
        for key, group in by_group.items()
    }
