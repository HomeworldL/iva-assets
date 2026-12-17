"""Shared MJCF defaults, local frames and mesh export."""

import xml.etree.ElementTree as ET

import numpy as np
from builder.mechanisms import JOINTS, MECHANISM_MASKS
from scipy.spatial.transform import Rotation
from station import xml_bytes

VISUAL = "iva_visual"
COLLISION = "iva_collision"
GEOMS = {
    VISUAL: {"contype": "0", "conaffinity": "0"},
    COLLISION: {"contype": "0", "conaffinity": "1", "group": "3", "rgba": "0 0 0 0"},
}

SITES = {
    "iva_marker": {"type": "sphere", "size": "0.005", "rgba": "0 0 0 0"},
    "iva_target": {"type": "sphere", "size": "0.004", "rgba": "0 0 0 0"},
}


def write_defaults(root):
    """Emit only referenced classes, including those copied from other models."""
    world = root.find("worldbody")
    defaults = ET.Element("default")
    for tag, definitions in (("geom", GEOMS), ("site", SITES), ("joint", JOINTS)):
        used = {element.get("class") for element in world.iter(tag)}
        special = used.intersection(MECHANISM_MASKS) if tag == "geom" else set()
        if special:
            used = (used - special) | {COLLISION}
        if not used <= definitions.keys():
            raise ValueError(
                f"Unclassified {tag} or stale assets. Run scripts/build.py"
            )
        for name, attrs in definitions.items():
            if name in used:
                child = ET.SubElement(defaults, "default", {"class": name})
                ET.SubElement(child, tag, attrs)
                if name == COLLISION:
                    for sub in sorted(special):
                        mask = ET.SubElement(child, "default", {"class": sub})
                        ET.SubElement(mask, "geom", MECHANISM_MASKS[sub])
    # Recompute classes after adding contacts and mechanisms.
    old = root.find("default")
    if old is not None:
        root.remove(old)
    if len(defaults):
        root.insert(list(root).index(root.find("asset")), defaults)


def check_defaults(tree):
    """Check generated classes and prevent inline overrides of shared fields."""
    assert tree.find("compiler").get("angle") == "radian"
    assert tree.find("compiler").get("inertiafromgeom") == "false"
    declared = {c.get("class"): c[0] for c in tree.findall("default//default")}
    nested = tree.findall(f"default/default[@class='{COLLISION}']/default")
    assert {c.get("class") for c in nested} == declared.keys() & MECHANISM_MASKS.keys()
    used = set()
    for tag in ("geom", "site", "joint"):
        for instance in tree.find("worldbody").iter(tag):
            name = instance.get("class")
            used.add(name)
            template = declared[name]
            assert template.tag == tag
            fields = set(template.attrib)
            if name in MECHANISM_MASKS:
                fields.update(declared[COLLISION].attrib)
                used.add(COLLISION)
            assert not fields & instance.attrib.keys(), instance.get("name")
            if tag == "geom":
                assert "mass" not in instance.attrib and "mass" not in template.attrib
    assert used == declared.keys()


add = ET.SubElement


def fmt(v):
    return " ".join(f"{x:.13g}" for x in v)


def save(root, path):
    path.write_bytes(xml_bytes(root))


def model(name):
    top = ET.Element("mujoco", model=name)
    add(top, "compiler", angle="radian", inertiafromgeom="false", fusestatic="false")
    return top, add(top, "asset"), add(top, "worldbody")


def export_obj(key, part, transform, module):
    # Blender's split UVs and corner normals have independent OBJ indices.
    # Keeping original triangle order also permits exact per-corner round-trip checks.
    a = part.reshape(-1, 8)
    r = transform[:3, :3]
    xyz = (a[:, :3] - transform[:3, 3]) @ r
    nrm = a[:, 3:6] @ r
    # Blender has 12 undefined corner normals. Preserve the faces and UVs.
    invalid = np.linalg.norm(nrm, axis=1) < 0.5
    if invalid.any():
        triangles = xyz.reshape(-1, 3, 3)
        normal = np.cross(
            triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
        )
        length = np.linalg.norm(normal, axis=1)
        normal[length > 0] /= length[length > 0, None]
        normal[length == 0] = (0, 0, 1)
        nrm[invalid] = np.repeat(normal, 3, axis=0)[invalid]
    path = module / "meshes" / (key + ".obj")
    with path.open("w", encoding="ascii", newline="\n") as file:
        indices = []
        for tag, values in [("v", xyz), ("vt", a[:, 6:]), ("vn", nrm)]:
            unique, inv = np.unique(values, axis=0, return_inverse=True)
            indices.append(inv.reshape(-1) + 1)
            np.savetxt(
                file, unique, fmt=tag + " " + " ".join(["%.10g"] * values.shape[1])
            )
        faces = np.stack(indices, axis=1).reshape(-1, 9)
        np.savetxt(file, faces, fmt="f %d/%d/%d %d/%d/%d %d/%d/%d")
    return path.relative_to(module).as_posix()


def rigid(matrix):
    w = np.array(matrix, dtype=float)
    u, _, vt = np.linalg.svd(w[:3, :3])
    w[:3, :3] = u @ vt
    assert np.linalg.det(w[:3, :3]) > 0
    return w


def pose(matrix):
    return {
        "pos": fmt(matrix[:3, 3]),
        "quat": fmt(np.roll(Rotation.from_matrix(matrix[:3, :3]).as_quat(), 1)),
    }
