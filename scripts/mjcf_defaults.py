"""Named, file-local MJCF defaults shared by the ISS E exporters."""

import xml.etree.ElementTree as ET

VISUAL = "iva_visual"
COLLISION = "iva_collision"
DEWARS = ("tl", "tr", "bl", "br")


GEOMS = {
    VISUAL: {"contype": "0", "conaffinity": "0"},
    COLLISION: {"contype": "0", "conaffinity": "1", "group": "3", "rgba": "0 0 0 0"},
}

# Bit 0 accepts external objects. Each Dewar has separate bits for the hidden
# interlock and for contact between its door hardware and its own trays.
MELFI = {}
for i, quadrant in enumerate(DEWARS):
    lock = 2 << (2 * i)
    door = lock << 1
    prefix = f"iva_melfi_{quadrant}_"
    MELFI[prefix + "door"] = {"contype": str(door)}
    MELFI[prefix + "tray"] = {"conaffinity": str(1 | door)}
    MELFI[prefix + "cam"] = {"contype": str(lock), "conaffinity": "0"}
    MELFI[prefix + "keeper"] = {"conaffinity": str(lock)}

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
        special = used.intersection(MELFI) if tag == "geom" else set()
        if special:
            used = (used - special) | {COLLISION}
        if not used <= definitions.keys():
            raise ValueError(
                f"Unclassified {tag} or stale assets. Run scripts/build_iss.py"
            )
        for name, attrs in definitions.items():
            if name in used:
                child = ET.SubElement(defaults, "default", {"class": name})
                ET.SubElement(child, tag, attrs)
                if name == COLLISION:
                    for sub in sorted(special):
                        mask = ET.SubElement(child, "default", {"class": sub})
                        ET.SubElement(mask, "geom", MELFI[sub])
    # The operations builder starts with an already generated visual XML.
    old = root.find("default")
    if old is not None:
        root.remove(old)
    if len(defaults):
        root.insert(list(root).index(root.find("asset")), defaults)


def check_defaults(tree):
    """Check generated classes and prevent inline overrides of shared fields."""
    assert tree.find("compiler").get("inertiafromgeom") == "false"
    declared = {c.get("class"): c[0] for c in tree.findall("default//default")}
    nested = tree.findall(f"default/default[@class='{COLLISION}']/default")
    assert {c.get("class") for c in nested} == declared.keys() & MELFI.keys()
    used = set()
    for tag in ("geom", "site", "joint"):
        for instance in tree.find("worldbody").iter(tag):
            name = instance.get("class")
            used.add(name)
            template = declared[name]
            assert template.tag == tag
            fields = set(template.attrib)
            if name in MELFI:
                fields.update(declared[COLLISION].attrib)
                used.add(COLLISION)
            assert not fields & instance.attrib.keys(), instance.get("name")
            if tag == "geom":
                assert "mass" not in instance.attrib and "mass" not in template.attrib
    assert used == declared.keys()
