"""Cupola brackets come from a different material slot than the grips."""

import numpy as np
from builder.common.geometry import bounds, components, spans, unpack


def cupola_mounts(index, ref, pieces):
    """Match the ten isolated metal rods to distinct cabin-material brackets."""
    cabin = index["geoms"]["cupola_cabin_visual"]["mesh"]
    xyz = ref[cabin][:, :, :3]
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


def cupola_bracket(triangles):
    """Separate the window clamp and inclined strut, or step the entry wedge."""
    if len(triangles) == 16:
        # The entry wedges flare towards the ring in both X and Y.
        outer = bounds(triangles)
        end = int(outer[:, 2].mean() > 0)
        vertices = triangles.reshape(-1, 3)
        inner = bounds(vertices[abs(vertices[:, 2]) < 0.01])
        inner[end, 2] = outer[1 - end, 2] = outer[:, 2].mean()
        return inner, outer, None

    plate, clamp = sorted(components(triangles), key=len)
    assert len(plate) == 20 and len(clamp) == 64
    # Fit the plate's long direction in YZ. The broad, flat window proxy
    # omits the reveal, so continue the strut until it meets that proxy.
    pts = triangles[plate]
    direction = np.array([0.0, -1.0, np.sign(pts[:, :, 2].mean()) * 0.65])
    direction /= np.linalg.norm(direction)
    x = np.array([1.0, 0.0, 0.0])
    rot = np.column_stack((x, direction, np.cross(x, direction)))
    base = bounds(pts @ rot)
    base[1, 1] += 0.050
    return bounds(triangles[clamp]), base, rot
