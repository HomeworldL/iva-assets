"""Stable body and geometry names for the pinned ISS E export."""

import re

from station import GROUPS

SOURCE_ROOT = "ISS_Assembled_Interior"


def snake(source):
    text = re.sub(r"([a-z])([A-Z])", r"\1_\2", source)
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def module_name(key, name):
    if name == GROUPS[key]:
        return key
    if key == "connectors":
        return "connectors_ring_" + name.split(".")[-1]
    # Only drop redundant group qualifiers, never rack numbers or side labels.
    core = re.sub(
        r"^(?:US_Lab|USLab|Node[123]|JPM|Columbus|Cupola|Airlock|JLP|PMM|Bishop|BEAM)[_. ]+",
        "",
        name,
        flags=re.IGNORECASE,
    )
    core = re.sub(r"^CollapsedForUnity", "shell", core)
    core = re.sub(r"^Int[ _.]+", "", core)
    return key + "_" + snake(core)


def express_id(key, base):
    no = base.split("_")[-2]
    return key + "_express_" + no.lower().zfill(2)


def body_names(scene):
    names = {SOURCE_ROOT: "iss_e"}
    for key, group in scene["groups"].items():
        for name, rec in group["objects"].items():
            if name.startswith("EXPRESS_"):
                base = name if name.endswith("_Base") else rec["parent"]
                assert base.endswith("_Base") and base.startswith("EXPRESS_")
                label = express_id(key, base)
                if name != base:
                    # Some equipment omits the rack number or spells 9B as 9.
                    suffix = re.sub(
                        r"^EXPRESS_Racks?_ATLAS_(?:(?:\d+[AB]?|Galley)[_ ])?", "", name
                    )
                    label += "_" + snake(suffix)
                    # Two distinct POLAR meshes under rack 6, only one has the source prefix.
                    if label == "destiny_express_06_polar":
                        label += "_01" if "_6_" in name else "_02"
            else:
                label = module_name(key, name)
            names[name] = label
            for bone in rec.get("bones", {}):
                names[bone] = key + "_" + snake(bone)
    if names.keys() != scene["nodes"].keys():
        raise ValueError("Incomplete source hierarchy")
    seen = {}
    for source, label in names.items():
        if label in seen:
            raise ValueError(f"Ambiguous name {label}: {source}, {seen[label]}")
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", label):
            raise ValueError(label)
        seen[label] = source
    return names


def geom_name(label, part, count):
    suffix = "" if count == 1 else "_" + part.rsplit("__", 1)[1].zfill(2)
    return label + "_visual" + suffix
