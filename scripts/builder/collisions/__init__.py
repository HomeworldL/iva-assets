"""Stage rigid contacts by module, then attach them once after the visual audit."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from importlib import import_module

from builder.collisions.common import closed_hatches
from builder.collisions.guides import Guides
from station import GROUPS

# Resolve only the pinned module names, including the connector assembly.
BUILDERS = {key: import_module(f"{__name__}.{key}").build for key in GROUPS}


@dataclass
class Cabin:
    body: ET.Element
    guides: Guides
    frames: dict
    index: dict
    ref: dict
    assets: list = field(default_factory=list)
    fronts: list = field(default_factory=list)


@dataclass
class FixedCabins:
    guides: dict = field(default_factory=dict)
    mounts: dict = field(default_factory=dict)
    additions: list = field(default_factory=list)
    fronts: list = field(default_factory=list)

    def attach(self):
        for parent, children in self.additions:
            parent.extend(children)

    def remove_fronts(self):
        for parent, geom in self.fronts:
            parent.remove(geom)


def build_cabins(models, frames, index, ref):
    fixed = FixedCabins()
    for key, doc in models.items():
        body = doc.find("worldbody/body")
        cabin = Cabin(body, Guides(body), frames[key], index, ref)
        parents = {parent: len(parent) for parent in body.iter("body")}
        mounts = BUILDERS[key](cabin)
        if mounts is not None:
            fixed.mounts[key] = mounts
        closed_hatches(cabin, parents)
        assert body.find(".//joint") is None
        fixed.guides[key] = cabin.guides
        fixed.fronts.extend(cabin.fronts)
        if cabin.assets:
            fixed.additions.append((doc.find("asset"), cabin.assets))
        # Keep complete subtrees and their order. The FBX owners must remain
        # unmodified until the source and split meshes have passed their checks.
        for parent, start in parents.items():
            if len(parent) > start:
                fixed.additions.append((parent, parent[start:]))
                del parent[start:]
    return fixed
