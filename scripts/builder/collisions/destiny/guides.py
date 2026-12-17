"""Destiny tracks fitted to individual rack meshes."""

import numpy as np
from builder.collisions.guides import Guide
from builder.common.geometry import bounds
from builder.common.shapes import block


def destiny_guides(body, key, triangles, center, rotation):
    """Fit the long, parallel lip faces in rack-local coordinates (+Y into rack)."""
    if key == "O5":
        return []  # This bank has a different, flush extrusion.
    dx, dy, dz = np.ptp(triangles, axis=1).T
    tops = triangles[(dz > 1.5) & (abs(dx - 0.0044) < 0.0001) & (dy < 0.0001)]
    assert len(tops) == 6, (key, len(tops))
    guides = []
    # S1's solid frame starts behind the MELFI face.
    panel = 0.032 if key == "S1" else 0.0
    for side, sign in enumerate((-1, 1)):
        lip = tops[tops[:, :, 0].mean(axis=1) * sign > 0]
        lo, hi = bounds(lip)
        x, top, _ = (lo + hi) / 2
        assert abs(hi[0] - lo[0] - 0.0208) < 0.0001
        if top >= panel:
            continue  # Recessed behind the existing flat proxy.
        normal = np.argmax(abs(rotation[:, 1]))
        depth = center[normal] + rotation[normal, 1] * top
        span = np.sort(rotation[3 - normal, 2] * np.array([lo[2], hi[2]]))
        guides.append(Guide(normal, depth, 0, center[0] + x, tuple(span)))
        # Approximate the bevels by flat lips. Preserve the 12 mm mouth
        # and limit groove depth to 7.8 mm where the frame is set back.
        floor = min(panel, top + 0.0078)
        z = (lo[2], hi[2])
        tag = f"guide_{side}"
        for i, direction in enumerate((-1, 1)):
            span = (x + direction * 0.006, x + direction * 0.0126)
            block(body, f"{tag}_lip_{i}", span, (top, floor), z)
        if floor < panel:
            block(body, tag + "_base", (x - 0.0126, x + 0.0126), (floor, panel), z)
    return guides
