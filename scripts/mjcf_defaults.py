"""Named, file-local MJCF defaults shared by the ISS E exporters."""

import xml.etree.ElementTree as ET

VISUAL = "iva_visual"
EXTERNAL = "iva_contact"
COLLISION = "iva_collision"
DEWARS = ("tl", "tr", "bl", "br")


def geom(kind, affinity, hidden=False):
    attrs = {"contype": str(kind), "conaffinity": str(affinity)}
    if hidden:
        attrs.update(group="3", rgba="0 0 0 0")
    return attrs


GEOMS = {
    VISUAL: geom(0, 0),
    EXTERNAL: geom(0, 1),
    COLLISION: geom(0, 1, hidden=True),
}

# Bit 0 accepts external objects. Each Dewar has separate bits for the hidden
# interlock and for contact between its door hardware and its own trays.
for i, quadrant in enumerate(DEWARS):
    lock = 2 << (2 * i)
    door = lock << 1
    prefix = f"iva_melfi_{quadrant}_"
    GEOMS[prefix + "door"] = geom(door, 1)
    GEOMS[prefix + "tray"] = geom(0, 1 | door)
    GEOMS[prefix + "hull"] = geom(0, 1 | door, hidden=True)
    GEOMS[prefix + "cam"] = geom(lock, 0, hidden=True)
    GEOMS[prefix + "keeper"] = geom(0, lock, hidden=True)

SITES = {
    "iva_marker": {"type": "sphere", "size": "0.005", "rgba": "0 0 0 0"},
    "iva_target": {"type": "sphere", "size": "0.004", "rgba": "0 0 0 0"},
}


def joint(damping, friction):
    return {
        "limited": "true",
        "solreflimit": ".006 1",
        "damping": str(damping),
        "frictionloss": str(friction),
    }


JOINTS = {
    "iva_drawer": joint(9, 2),
    "iva_bin": joint(5, 1.1),
    "iva_panel": joint(0.38, 0.08),
    "iva_melfi_door": joint(0.27, 0.09),
    "iva_melfi_latch": joint(0.06, 0.025),
    "iva_melfi_tray": joint(3, 1),
}


def write_defaults(root):
    """Emit only referenced classes, including those copied from other models."""
    world = root.find("worldbody")
    defaults = ET.Element("default")
    for tag, definitions in (("geom", GEOMS), ("site", SITES), ("joint", JOINTS)):
        used = {element.get("class") for element in world.iter(tag)}
        if not used <= definitions.keys():
            raise ValueError(
                f"Unclassified {tag} or stale assets. Run scripts/build_iss.py"
            )
        for name, attrs in definitions.items():
            if name in used:
                child = ET.SubElement(defaults, "default", {"class": name})
                ET.SubElement(child, tag, attrs)
    # The operations builder starts with an already generated visual XML.
    old = root.find("default")
    if old is not None:
        root.remove(old)
    if len(defaults):
        root.insert(list(root).index(root.find("asset")), defaults)


def check_defaults(tree):
    """Check generated classes and prevent inline overrides of shared fields."""
    assert tree.find("compiler").get("inertiafromgeom") == "false"
    declared = {c.get("class"): c[0] for c in tree.findall("default/default")}
    used = set()
    for tag in ("geom", "site", "joint"):
        for instance in tree.find("worldbody").iter(tag):
            name = instance.get("class")
            used.add(name)
            template = declared[name]
            assert template.tag == tag
            assert not template.attrib.keys() & instance.attrib.keys(), instance.get(
                "name"
            )
            if tag == "geom":
                assert "mass" not in instance.attrib and "mass" not in template.attrib
    assert used == declared.keys()
