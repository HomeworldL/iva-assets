"""Build and validate the complete ISS E PBR assembly from the original FBX."""

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from builder.catalog import SOURCE_ROOT, body_names, catalog
from builder.contacts import add_static_modules
from builder.destiny import build_destiny
from builder.frames import measure_frames
from builder.handrails import identify, rail_frame, split_rails
from builder.mjcf import (
    VISUAL,
    add,
    export_obj,
    fmt,
    model,
    pose,
    rigid,
    save,
    write_defaults,
)
from checks.geometry import verify_source
from checks.mechanisms import verify_models
from station import (
    FBX_SHA256,
    GROUPS,
    ISS,
    REPORTS,
    ROOT,
    directory,
    model_path,
)


def make_materials(asset, scene, module, used, textures_dir):
    textures = {}
    roles = (
        ("Base Color", "rgb", 3),
        ("Emission Color", "emissive", 3),
        ("Normal", "normal", 3),
        ("Metallic", "metallic", 1),
    )
    for name, maps in scene["materials"].items():
        if name not in used:
            continue
        mat = ET.Element(
            "material",
            name=name,
            metallic="1" if "Metallic" in maps else "0",
            roughness=f"{maps['roughness']:.7g}",
        )
        if "Base Color" not in maps:
            mat.set("rgba", fmt([*maps["rgba"][:3], maps["opacity"]]))
        for field, role, channels in roles:
            if field not in maps:
                continue
            filename = maps[field]
            identifier = Path(filename).stem
            if maps.get("Alpha") == filename:
                channels = 4
            if identifier not in textures:
                dest = module / "textures" / filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(textures_dir / filename, dest)
                add(
                    asset,
                    "texture",
                    type="2d",
                    name=identifier,
                    file=dest.relative_to(module).as_posix(),
                    nchannel=str(channels),
                )
                textures[identifier] = (filename, channels)
            assert textures[identifier] == (filename, channels)
            add(mat, "layer", role=role, texture=identifier)
        asset.append(mat)


def add_rail_bodies(root, key, index):
    """Retain the original owners in the audit copy, including Cupola supports."""
    audit = copy.deepcopy(root)
    original = {b.get("name"): b for b in audit.iter("body")}
    bodies = {b.get("name"): b for b in root.iter("body")}
    for name, rail in sorted(index["handrails"].items()):
        if rail["module"] != key:
            continue
        attrs = {"name": rail["site"], "class": "iva_marker"}
        parent = bodies[rail["parent"]]
        bar = parent.find(f"geom[@name='{rail['geom']}']")
        transform = {k: bar.get(k) for k in ("pos", "quat")}
        add(original[rail["parent"]], "site", **attrs, **transform)
        body = add(parent, "body", name=name, **transform)
        for label in rail["geoms"]:
            owner = bodies[index["geoms"][label]["node"]]
            geom = owner.find(f"geom[@name='{label}']")
            owner.remove(geom)
            # All parts of an assembly were exported in the same bar frame.
            del geom.attrib["pos"], geom.attrib["quat"]
            body.append(geom)
        add(body, "site", **attrs)
    return audit


def build_module(work, key, scene, arrays, origin, sites, names, index, rack_visuals):
    group = scene["groups"][key]
    module = directory(key, work / "iss")
    (module / "meshes").mkdir(exist_ok=True, parents=True)
    top, asset, world = model(key)
    used = {
        m for rec in group["objects"].values() for m in rec.get("parts", {}).values()
    }
    make_materials(asset, scene, module, used, work / "textures")
    records = dict(group["objects"])
    for obj in group["objects"].values():
        records.update(obj.get("bones", {}))

    rack_geoms = {
        geom
        for rack in index["racks"].values()
        if rack["module"] == key
        for geom in rack["geoms"]
    }

    def visit(name, parent, parent_frame):
        rec = records[name]
        if parent is world:
            assert not rec.get("parts")
            frame = parent_frame
        else:
            frame = rigid(rec["world"])
        # Keep FBX keys intact for traversal, mesh references and all descendants.
        body_name = names[name]
        body = add(
            parent, "body", name=body_name, **pose(np.linalg.inv(parent_frame) @ frame)
        )
        for label in index["nodes"][body_name]["geoms"]:
            item = index["geoms"][label]
            part = item["mesh"]
            mat = rec["parts"][item.get("source_mesh", part)]
            rail = index["handrails"].get(item["body"])
            mesh_frame = rail_frame(rail) if rail else frame
            file = export_obj(part, arrays[part], mesh_frame, module)
            add(asset, "mesh", name=part, file=file, inertia="shell")
            geom = add(
                body,
                "geom",
                {"class": VISUAL},
                type="mesh",
                name=label,
                mesh=part,
                material=mat,
            )
            if rail:
                geom.set("user", str(rail["instance_id"]))
                geom.attrib.update(pose(np.linalg.inv(frame) @ mesh_frame))
            if rack_visuals is not None and label in rack_geoms:
                # Standalone previews retain module-local poses for comparison.
                visual = copy.deepcopy(geom)
                visual.attrib.update(pose(np.linalg.inv(local_to_station) @ mesh_frame))
                rack_visuals[visual.get("name")] = visual
        for child, node in scene["nodes"].items():
            if node["parent"] == name:
                visit(child, body, frame)

        return body

    local_to_station = np.eye(4)
    local_to_station[:3, 3] = origin
    root = visit(GROUPS[key], world, local_to_station)
    for name, frame in sites.items():
        add(
            root,
            "site",
            {"class": "iva_marker"},
            name=name,
            **pose(np.linalg.inv(local_to_station) @ frame),
        )
    assert len(list(world.iter("body"))) == len(records)
    audit = add_rail_bodies(root, key, index)
    write_defaults(top)
    return top, audit


def assemble(scene, origins, models, extra=()):
    # Keep the FBX asset order. New Destiny parts follow all source assets so
    # the compiled mesh and material indices match the original operations file.
    top, asset, world = model("iss_e")
    station = add(world, "body", name="iss_e")
    definitions = {}
    slugs = {name: slug for slug, name in GROUPS.items()}
    additions = []
    for group, record in scene["nodes"].items():
        if record["parent"] != SOURCE_ROOT:
            continue
        key = slugs[group]
        child = models[key]
        for element in child.find("asset"):
            ident = element.tag, element.get("name")
            signature = ET.tostring(element)
            if ident in definitions:
                if element.tag == "mesh" or definitions[ident] != signature:
                    raise ValueError(f"Conflicting asset {ident}")
                continue
            definitions[ident] = signature
            obj = copy.deepcopy(element)
            if "file" in obj.attrib:
                path = directory(key).relative_to(ISS) / obj.get("file")
                obj.set("file", path.as_posix())
            (additions if element in extra else asset).append(obj)
        body = copy.deepcopy(child.find("worldbody/body"))
        body.set("pos", fmt(origins[key]))
        station.append(body)
    asset.extend(additions)
    write_defaults(top)
    return top


def audit_tree(reference, audits):
    # The unmodified FBX hierarchy locates each rail under its source owner.
    doc = copy.deepcopy(reference)
    root = doc.find("worldbody/body")
    for i, child in enumerate(root):
        original = audits[child.get("name")]
        original.set("pos", child.get("pos"))
        root[i] = original
    return doc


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


def blender_executable(explicit):
    requested = explicit or os.environ.get("BLENDER_EXE")
    if requested:
        found = shutil.which(requested)
        if found:
            return str(Path(found).resolve())
        raise FileNotFoundError(f"Cannot find Blender executable: {requested}")
    found = shutil.which("blender")
    if found:
        return found
    if sys.platform == "win32":
        for base in (
            os.environ.get("ProgramFiles"),
            Path(ROOT.anchor) / "Program Files",
        ):
            if base:
                candidate = Path(base) / "Blender Foundation/Blender 4.5/blender.exe"
                if candidate.is_file():
                    return str(candidate)
    raise FileNotFoundError(
        "Install Blender 4.5 or pass --blender PATH to its executable"
    )


def publish(work, models):
    # Publish only files referenced by the final models. Source-only cabinet
    # meshes stay in the scratch directory with the extraction.
    stage = work / "iss"
    resources = set()
    for key, root in models.items():
        folder = model_path(key, stage).parent
        for item in root.find("asset"):
            if item.get("file"):
                path = folder / item.get("file")
                assert (
                    path.resolve().is_relative_to(folder.resolve()) and path.is_file()
                ), path
                resources.add(path)
    for path in [*sorted(resources), *(model_path(key, stage) for key in models)]:
        dest = ISS / path.relative_to(stage)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)


def build(work, inspect=False, render=False):
    print("2/4  Measuring frames and partitioning the FBX", flush=True)
    scene = json.loads((work / "source.json").read_bytes())
    assert scene["sha256"] == FBX_SHA256
    with np.load(work / "reference.npz") as archive:
        arrays = dict(archive)
    origins, sites = measure_frames(scene, arrays)
    names = body_names(scene)
    index = catalog(scene, origins)
    identify(index, arrays)
    split_rails(arrays, index)
    rack_visuals = {} if inspect else None
    models, audits = {}, {}
    for key in GROUPS:
        models[key], audits[key] = build_module(
            work,
            key,
            scene,
            arrays,
            origins[key],
            sites[key],
            names,
            index,
            rack_visuals,
        )
    reference = assemble(scene, origins, models)
    hierarchy = audit_tree(reference, audits)
    print("3/4  Checking FBX faces, frames, materials and labels", flush=True)
    if inspect:
        export_racks(reference, index, rack_visuals, work)
    stage = work / "iss"
    verify_source(
        scene,
        arrays,
        origins,
        sites,
        index,
        models,
        reference,
        hierarchy,
        stage,
        work if inspect else None,
    )

    print("4/4  Fitting mechanisms and validating contacts", flush=True)
    # Preserve source bodies for the independent post-build comparison.
    visuals = {
        key: copy.deepcopy(doc.find("worldbody/body")) for key, doc in models.items()
    }
    visuals[None] = reference.find("worldbody/body")
    destiny = models["destiny"]
    assets = destiny.find("asset")
    original = set(assets)
    slots, meta = build_destiny(
        destiny, directory("destiny", stage), index, scene, arrays
    )
    if inspect:
        (work / "destiny-provenance.json").write_text(
            json.dumps({"slots": slots, "geometry": meta}, indent=2, allow_nan=False),
            encoding="utf8",
        )
    add_static_modules(models, index, arrays, scene)
    models[None] = assemble(scene, origins, models, set(assets) - original)
    for key, doc in models.items():
        doc.insert(1, ET.Element("option", gravity="0 0 0"))
        write_defaults(doc)
        save(doc, model_path(key, stage))
    verify_models(stage, visuals, index, slots, meta, arrays, render)
    publish(work, models)
    print(f"Verified {len(models)} models. Entry point: {model_path()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blender", help="Blender executable (also BLENDER_EXE or PATH)"
    )
    parser.add_argument("--render", action="store_true", help="check 15 Filament views")
    parser.add_argument(
        "--keep-intermediate",
        action="store_true",
        help="retain the FBX extraction, inspection models and reports in reports/source",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    os.chdir(ROOT)
    if args.keep_intermediate:
        folder = REPORTS / "source"
        folder.mkdir(parents=True, exist_ok=True)
        workspace = nullcontext(folder)
    else:
        workspace = TemporaryDirectory(dir=ROOT, prefix=".iss-")
    with workspace as folder:
        work = Path(folder)
        print("1/4  Reading NASA ISS E with Blender", flush=True)
        subprocess.run(
            [
                blender_executable(args.blender),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                "scripts/builder/extract.py",
                "--",
                str(work.relative_to(ROOT)),
            ],
            check=True,
        )
        build(work, args.keep_intermediate, args.render)


if __name__ == "__main__":
    main()
