"""Detect candidate grips and pair their supports in each module."""

from collections import Counter, defaultdict

import numpy as np
from builder.common.geometry import components, spans
from builder.handrails import destiny


def bars(t, pieces):
    parts = []
    for faces in pieces:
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
            midpoint = end.mean(0)
            best = None
            for other, points, c in parts:
                if other is faces or np.linalg.norm(c - midpoint) > 0.155:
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
    slots = defaultdict(list)
    for geom, record in sorted(catalog["geoms"].items()):
        slots[catalog["nodes"][record["node"]]["module"]].append((geom, record))
    catalog["handrails"] = {}
    catalog["review"] = {}
    pieces = {}
    for key, records in slots.items():
        identify_module(key, records, catalog, ref, pieces)
    return pieces


def identify_module(key, records, catalog, ref, pieces):
    numbers = Counter()
    origin = np.array(catalog["modules"][key]["origin_m"])
    for geom, record in records:
        node, mesh = record["node"], record["mesh"]
        source = ref[mesh][:, :, :3]
        parts = components(source)
        candidates = sorted(bars(source, parts), key=lambda b: b["faces"][0][0])
        if candidates or geom == "cupola_cabin_visual":
            pieces[geom] = parts
        for bar in candidates:
            matched = bar["status"] == "paired_supports"
            prefix = key + ("_handrail" if matched else "_bar_candidate")
            if key == "destiny":
                prefix += destiny.bank(node)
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
