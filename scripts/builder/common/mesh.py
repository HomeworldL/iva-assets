"""Transfer mesh faces and interpolate material coordinates."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from builder.common.mjcf import VISUAL, export_obj
from builder.common.mjcf import add as ADD
from builder.common.parts import frame


@dataclass
class RackMeshes:
    """Source data and output writer shared by the cabin and its moving hardware."""

    root: ET.Element
    directory: Path
    frames: dict
    ref: dict
    original: dict = field(default_factory=dict)
    source_visuals: dict = field(default_factory=dict)

    def detach(self, parent, geom):
        src = geom.get("mesh")
        self.original[src] = geom
        parent.remove(geom)
        self.root.find("asset").remove(self.root.find(f"asset/mesh[@name='{src}']"))
        return src

    def mesh(self, name, tri, transform):
        file = export_obj(name, tri, transform, self.directory)
        ADD(self.root.find("asset"), "mesh", name=name, file=file, inertia="shell")
        return name

    def visual(self, parent, src, tri, tf, original=None):
        if not len(tri):
            return
        name = parent.get("name") + "_skin_" + src.split("__")[-1]
        label = original or name + "_visual"
        ADD(
            parent,
            "geom",
            {"class": VISUAL},
            name=label,
            type="mesh",
            mesh=self.mesh(name, tri, tf),
            material=self.original[src].get("material"),
        )
        self.source_visuals[label] = src

    def move_panel(self, child, sources, local, offset, cuts):
        """Transfer the moving face to its panel and retain the fixed remainder."""
        center, rot = local[:3, 3], local[:3, :3]
        tf = frame(center + rot @ offset, rot)
        for src, t in sources.items():
            clip = cuts.get(src.split("__")[-1], cuts["default"])
            if clip is not None:
                sources[src], moved = split_faces(t, center, rot, clip)
                self.visual(child, src, moved, tf)
        assert child.find("geom[@type='mesh']") is not None, child.get("name")


def split_faces(triangles, center, rotation, rect):
    """Clip against one service opening. Preserve both sides and interpolate UVs."""
    xyz = (triangles[:, :, :3] - center) @ rotation
    x0, x1, z0, z1 = rect
    lo, hi = xyz.min(1), xyz.max(1)
    hit = (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)
    if not hit.any():
        return triangles, triangles[:0]
    inside, outside = [], []

    def emit(poly, dest):
        for j in range(2, len(poly)):
            a, b, c = poly[0], poly[j - 1], poly[j]
            if np.linalg.norm(np.cross(b[:3] - a[:3], c[:3] - a[:3])) > 1e-10:
                dest.append([a, b, c])

    for tri in triangles[hit]:
        poly = list(tri)
        for axis, edge, sign in ((0, x0, 1), (0, x1, -1), (2, z0, 1), (2, z1, -1)):
            if not poly:
                break
            remain, off = [], []
            for i, a in enumerate(poly):
                b = poly[i - 1]
                u = sign * ((a[:3] - center) @ rotation[:, axis] - edge)
                v = sign * ((b[:3] - center) @ rotation[:, axis] - edge)
                if (u >= 0) != (v >= 0):
                    p = a + (b - a) * u / (u - v)
                    remain.append(p)
                    off.append(p)
                (remain if u >= 0 else off).append(a)
            emit(off, outside)
            poly = remain
        emit(poly, inside)

    def array(polys):
        out = np.asarray(polys, dtype=float).reshape(-1, 3, 8)
        out[:, :, 3:6] /= np.maximum(
            np.linalg.norm(out[:, :, 3:6], axis=2, keepdims=True), 1e-12
        )
        return out

    return np.concatenate([triangles[~hit], array(outside)]), array(inside)
