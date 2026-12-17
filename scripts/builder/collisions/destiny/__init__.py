"""Destiny's fixed equipment, 24 rack fronts and their mounting frames."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import numpy as np
from builder.collisions.destiny import racks
from builder.collisions.destiny.equipment import cevis, workstations
from builder.collisions.destiny.fronts import closed_fronts
from builder.collisions.destiny.guides import destiny_guides
from builder.collisions.destiny.melfi import dewar_frame, mount_dewars
from builder.collisions.destiny.shell import shell
from builder.collisions.destiny.source import PART, dewar_groups, positions
from builder.common.geometry import unpack
from builder.common.mjcf import add as ADD
from builder.common.mjcf import pose
from builder.common.parts import add_materials, frame, proxy

# Right-handed rack axes: +X toward Harmony, +Y into the rack, +Z along the face.
NORMAL = {"P": (0, 1, 0), "S": (0, -1, 0), "O": (0, 0, 1), "D": (0, 0, -1)}
# Typical panel depth from the Destiny axis (mm), measured on the pinned export.
DEPTH = {
    "P": (1067, 1092, 1080, 1093, 1091, 1080),
    "S": (1100, 1111, 1125, 1125, 1102, 1090),
    "O": (1074, 1074, 1091, 1080, 1073, 1079),
    "D": (1099, 1099, 1102, 1140, 1099, 1112),
}


@dataclass
class Bay:
    body: ET.Element
    local: np.ndarray
    sources: dict
    doors: list = field(default_factory=list)
    assets: ET.Element = field(default_factory=lambda: ET.Element("asset"))


@dataclass
class Lab:
    slots: dict
    groups: list
    bays: dict = field(default_factory=dict)
    materials: ET.Element = field(default_factory=lambda: ET.Element("asset"))
    strikes: ET.Element = field(default_factory=lambda: ET.Element("asset"))
    hulls: ET.Element = field(default_factory=lambda: ET.Element("asset"))

    def assets(self):
        # In the full build these batches interleave with the moving meshes.
        yield from self.materials
        yield from self.strikes
        yield from self.hulls
        for bay in self.bays.values():
            yield from bay.assets


def build(cabin):
    """Install fixed parts before detecting rails or creating any joints."""
    module, frames, index, ref = cabin.body, cabin.frames, cabin.index, cabin.ref
    origin = frames["destiny"][:3, 3]
    slots = positions(index, ref, origin)
    groups = dewar_groups(ref[PART], origin)
    lab = Lab(slots, groups)
    add_materials(lab.materials)
    racks.express_guides(module)
    racks.express_strikes(module, lab.strikes)
    mount_dewars(module, frames, origin, groups)
    shell(module, lab.hulls)
    workstations(lab.hulls, module, index, ref, origin)
    cevis(lab.hulls, module, index, ref, origin)
    for label, slot in slots.items():
        key = label[-2:]
        face, n = key[0], int(key[1])
        y = np.array(NORMAL[face])
        x = np.array([1, 0, 0])
        rot = np.column_stack((x, y, np.cross(x, y)))
        cx = 6.9 - (n - 1) * 1.066
        center = origin + np.array([cx, 0, 0]) + y * (DEPTH[face][n - 1] * 0.001)
        base = slot["section"]
        parent = module.find(f".//body[@name='{base}']")
        tf = frames[base]
        local = frame(center, rot)
        name = "destiny_" + label.lower()
        body = ADD(parent, "body", name=name, **pose(np.linalg.inv(tf) @ local))
        slot["body"] = name
        slot["front_depth_m"] = DEPTH[face][n - 1] * 0.001
        enclosing = (
            0.96 - cx if n == 6 else -0.533,
            7.51 - cx if n == 1 else 0.533,
            -1.11,
            1.11,
        )
        sources = {m: ref[m][unpack(ids)] for m, ids in slot["source_faces"].items()}
        xyz = np.concatenate([t[:, :, :3] for t in sources.values()])
        cabin.guides.extend(
            destiny_guides(body, key, (xyz - center) @ rot, center - origin, rot)
        )
        bay = lab.bays[label] = Bay(body, local, sources)
        if key in racks.DOOR_BAYS:
            bay.doors = racks.door_mounts(body, key, cx, enclosing)
        elif key == "S2":
            racks.msg_frame(body, enclosing)
        elif key == "S1":
            dewar_frame(body, cx, enclosing, groups, bay.assets, rot)
        elif key == "P4":
            racks.locker_frame(body, cx, enclosing, module)
        elif key in racks.EXPRESS_BAYS:
            racks.express_frame(key, body, cx, enclosing, module, rot)
        elif key == "D3":
            racks.compartment(
                body, enclosing, (4.36 - cx, 5.19 - cx, -0.57, 0.41), 0.86
            )
            proxy(body, "camera", [4.502 - cx, 0.476, -0.097], [0.398, 0.20, 0.20])
        else:
            left, right, lo, hi = enclosing
            proxy(
                body,
                "front",
                [(left + right) / 2, 0.035, (lo + hi) / 2],
                [right - left, 0.07, hi - lo],
            )

    cabin.fronts.extend(closed_fronts(module, lab.bays, frames, ref))
    cabin.assets.extend(lab.assets())
    return lab
