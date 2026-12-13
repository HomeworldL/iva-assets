"""Semantic names and static rack groups for the pinned ISS E export."""

import re

from station import CACHE, GROUPS, ROOT

SOURCE_ROOT = "ISS_Assembled_Interior"
HIERARCHY = CACHE / "hierarchy.xml"
CATALOG = ROOT / "iss_e.json"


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


def rack_kind(name):
    if name.startswith("EXPRESS_") and name.endswith("_Base"):
        return "express"
    if name.startswith("EXPRESS_") or "NoRack" in name or "LIGHTS" in name:
        return None
    if name.startswith(
        (
            "US_Lab_Int_Racks_",
            "Node2_Int_Rack.",
            "Node3_Int_Rack",
            "PMM_Racks_",
            "Airlock_Int_se_191_stowage_rack",
            "JLP_Int_Racks",
        )
    ):
        return "rack_section"
    return None


def catalog(scene, origins):
    names = body_names(scene)
    nodes, geoms, racks = {}, {}, {}
    groups = {k: {"origin_m": v.tolist(), "bodies": {}} for k, v in origins.items()}
    objects = {
        n: (k, r) for k, g in scene["groups"].items() for n, r in g["objects"].items()
    }
    for name, node in scene["nodes"].items():
        label = names[name]
        parent = names.get(node["parent"])
        item = nodes[label] = {
            "source": name,
            "fbx_id": node["uid"],
            "type": node["kind"],
            "parent": parent,
            "geoms": [],
        }
        if name not in objects:
            item["module"] = "cupola" if node["kind"] == "LimbNode" else None
            continue
        key, rec = objects[name]
        item["module"] = key
        parts = rec.get("parts", {})
        for part in parts:
            geom = geom_name(label, part, len(parts))
            if geom in geoms:
                raise ValueError(geom)
            item["geoms"].append(geom)
            geoms[geom] = {"node": label, "mesh": part, "body": label}
        kind = rack_kind(name)
        if kind and parts:
            members = [label]
            if kind == "express":
                members += [
                    names[n]
                    for n, child in scene["nodes"].items()
                    if child["parent"] == name
                ]
            racks[label] = {
                "module": key,
                "kind": kind,
                "members": members,
                "xml": f"build/iss_e/racks/{label}.xml",
            }
    # A standalone model starts at its module root. Keep the assembly root in nodes.
    for label, node in nodes.items():
        key = node["module"]
        if key and label != key:
            groups[key]["bodies"][label] = node["parent"]
    for label, rack in racks.items():
        rack["geoms"] = [
            geom for member in rack["members"] for geom in nodes[member]["geoms"]
        ]
        rack["drawers"] = [m for m in rack["members"] if "_drawer" in m]
    return {
        "schema": 4,
        "source_sha256": scene["sha256"],
        "units": "m",
        "coordinates": "module axes parallel to station, station = local + origin_m",
        "modules": groups,
        "nodes": nodes,
        "geoms": geoms,
        "racks": racks,
    }
