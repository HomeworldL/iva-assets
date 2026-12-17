"""Export original FBX bodies and material slots to standalone MJCFs."""

import copy
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from builder.common.mjcf import (
    VISUAL,
    add,
    export_obj,
    model,
    pose,
    save,
    write_defaults,
)
from builder.source.materials import make_materials
from station import directory


def export_visuals(
    work,
    top,
    frames,
    scene,
    arrays,
    index,
    rack_visuals,
    *,
    changed=None,
    instances=None,
):
    """Export FBX visuals. On a split, reuse unchanged meshes and material maps."""
    root = top.find("worldbody/body")
    key = root.get("name")
    asset = top.find("asset")
    group = scene["groups"][key]
    module = directory(key, work / "iss")
    if changed is None:
        (module / "meshes").mkdir(exist_ok=True, parents=True)
        used = {
            mat
            for rec in group["objects"].values()
            for mat in rec.get("parts", {}).values()
        }
        make_materials(asset, scene, module, used, work / "textures")
    instances = instances or {}
    rack_geoms = set()
    if rack_visuals is not None:
        to_local = np.linalg.inv(frames[key])
        rack_geoms = {
            geom
            for rack in index["racks"].values()
            if rack["module"] == key
            for geom in rack["geoms"]
        }

    # File meshes follow their owners in source traversal order. Preserve
    # untouched XML elements, even when a neighbouring slot is split.
    meshes = {mesh.get("name"): mesh for mesh in asset.findall("mesh")}
    first_mesh = len(asset) - len(meshes)
    ordered = []
    for body in root.iter("body"):
        body_name = body.get("name")
        if changed is not None and body_name not in changed:
            ordered.extend(meshes[g.get("mesh")] for g in body.findall("geom"))
            continue
        previous = {g.get("mesh"): g for g in body.findall("geom")}
        frame = frames[body_name]
        node = index["nodes"][body_name]
        if not node["geoms"] and not previous:
            continue
        rec = group["objects"][node["source"]]
        visuals = []
        for label in node["geoms"]:
            item = index["geoms"][label]
            part = item["mesh"]
            if part in previous:
                ordered.append(meshes[part])
                visuals.append(previous[part])
                continue
            mat = rec["parts"][item.get("source_mesh", part)]
            instance = instances.get(item["body"])
            mesh_frame = instance[1] if instance else frame
            file = export_obj(part, arrays[part], mesh_frame, module)
            ordered.append(ET.Element("mesh", name=part, file=file, inertia="shell"))
            geom = ET.Element(
                "geom",
                {"class": VISUAL},
                type="mesh",
                name=label,
                mesh=part,
                material=mat,
            )
            visuals.append(geom)
            if instance:
                geom.set("user", str(instance[0]))
                geom.attrib.update(pose(np.linalg.inv(frame) @ mesh_frame))
            if rack_visuals is not None and label in rack_geoms:
                # Standalone previews retain module-local poses for comparison.
                visual = copy.deepcopy(geom)
                visual.attrib.update(pose(to_local @ mesh_frame))
                rack_visuals[visual.get("name")] = visual
        body[: len(previous)] = visuals
    asset[first_mesh:] = ordered
    if changed is None:
        write_defaults(top)


def relocate(asset, folder, station_dir):
    for entry in asset:
        if "file" in entry.attrib:
            path = station_dir / entry.get("file")
            entry.set("file", Path(os.path.relpath(path, folder)).as_posix())


def export_racks(station, index, rack_visuals, work):
    # Generate standalone views using the same meshes, in the owning module frame.
    for label, rack in index["racks"].items():
        path = work / "racks" / (label + ".xml")
        path.parent.mkdir(exist_ok=True, parents=True)
        top, asset, world = model(label)
        body = add(world, "body", name=label)
        selected = [rack_visuals[g] for g in rack["geoms"]]
        meshes = {g.get("mesh") for g in selected}
        materials = {g.get("material") for g in selected}
        textures = {
            layer.get("texture")
            for mat in station.findall("asset/material")
            if mat.get("name") in materials
            for layer in mat
        }
        keep = {"mesh": meshes, "texture": textures, "material": materials}
        for entry in station.find("asset"):
            if entry.get("name") in keep[entry.tag]:
                asset.append(copy.deepcopy(entry))
        relocate(asset, path.parent, work / "iss")
        body.extend(copy.deepcopy(selected))
        write_defaults(top)
        save(top, path)
