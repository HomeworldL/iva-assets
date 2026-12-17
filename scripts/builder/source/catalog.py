"""Index the source hierarchy, material slots, and rack membership."""

from builder.source.names import geom_name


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


def source_children(scene):
    """Group direct descendants once, preserving FBX order for every export."""
    children = {name: [] for name in scene["nodes"]}
    for name, node in scene["nodes"].items():
        if node["parent"] in children:
            children[node["parent"]].append(name)
    return children


def catalog(scene, children, names, origins):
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
                members.extend(names[n] for n in children[name])
            racks[label] = {
                "module": key,
                "kind": kind,
                "members": members,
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
        "handrails": {},
        "review": {},
    }
