"""Build and validate the complete ISS E PBR assembly from the original FBX."""

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from catalog import CATALOG, HIERARCHY, SOURCE_ROOT, body_names, catalog
from frames import measure_frames
from handrails import identify
from mjcf_defaults import VISUAL, write_defaults
from rail_meshes import label_path, rail_frame, split_rails
from scipy.spatial.transform import Rotation
from station import CACHE, GROUPS, ISS, ROOT, directory, model_path, reference_path

add = ET.SubElement


def fmt(v):
    return " ".join(f"{x:.13g}" for x in v)


def save(root, path):
    write_defaults(root)
    ET.indent(root, space="  ")
    path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def model(name):
    top = ET.Element("mujoco", model=name)
    add(top, "compiler", inertiafromgeom="false", fusestatic="false")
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


def make_materials(asset, scene, module, used):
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
                if (
                    not dest.exists()
                    or hashlib.sha256(dest.read_bytes()).hexdigest()
                    != scene["images"][filename]
                ):
                    shutil.copyfile(CACHE / "textures" / filename, dest)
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


def build_module(key, scene, arrays, origin, sites, names, index, rack_visuals):
    group = scene["groups"][key]
    module = directory(key)
    (module / "meshes").mkdir(exist_ok=True, parents=True)
    top, asset, world = model(key)
    used = {
        m for rec in group["objects"].values() for m in rec.get("parts", {}).values()
    }
    make_materials(asset, scene, module, used)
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
                geom.attrib.update(pose(np.linalg.inv(frame) @ mesh_frame))
            if geom.get("name") in rack_geoms:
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
    save(top, reference_path(key))
    return audit


def assemble(scene, origins, subtrees):
    # Merge the material and texture definitions once for the entire station.
    top, asset, world = model("iss_e")
    station = add(world, "body", name="iss_e")
    hierarchy = ET.Element("body", name="iss_e")
    definitions = {}
    slugs = {name: slug for slug, name in GROUPS.items()}
    for group, record in scene["nodes"].items():
        if record["parent"] != SOURCE_ROOT:
            continue
        key = slugs[group]
        child = ET.parse(reference_path(key))
        for element in child.find("asset"):
            kind, name = element.tag, element.get("name")
            ident = (kind, name)
            # Compare local definitions before rewriting their module-relative paths.
            signature = ET.tostring(element)
            if ident in definitions:
                if kind == "mesh" or definitions[ident] != signature:
                    raise ValueError(f"Conflicting {kind} definition: {name}")
                continue
            definitions[ident] = signature
            if "file" in element.attrib:
                path = directory(key).relative_to(ISS) / element.get("file")
                element.set("file", path.as_posix())
            asset.append(element)
        root = child.find("worldbody/body")
        root.set("pos", fmt(origins[key]))
        station.append(root)
        subtree = subtrees[key]
        subtree.set("pos", fmt(origins[key]))
        hierarchy.append(subtree)
    save(top, reference_path())
    world.clear()
    world.append(hierarchy)
    relocate(asset, HIERARCHY.parent)
    save(top, HIERARCHY)


def relocate(asset, folder):
    for entry in asset:
        if "file" in entry.attrib:
            path = ISS / entry.get("file")
            entry.set("file", Path(os.path.relpath(path, folder)).as_posix())


def export_racks(index, rack_visuals):
    # Generate standalone views using the same meshes, in the owning module frame.
    station = ET.parse(reference_path())
    for label, rack in index["racks"].items():
        path = ROOT / rack["xml"]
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
        relocate(asset, path.parent)
        body.extend(copy.deepcopy(selected))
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


def build_references():
    """Build geometry and labels from a single extraction before validation."""
    scene = json.loads((CACHE / "source.json").read_bytes())
    with np.load(CACHE / "reference.npz") as arrays:
        origins, sites = measure_frames(scene, arrays)
        names = body_names(scene)
        index = catalog(scene, origins)
        identify(index, arrays)
        arrays = dict(arrays)
        labels = split_rails(arrays, index)
        rack_visuals = {}
        subtrees = {
            key: build_module(
                key, scene, arrays, origins[key], sites[key], names, index, rack_visuals
            )
            for key in GROUPS
        }
    del arrays  # Release the FBX corner arrays before compiling the models.
    assemble(scene, origins, subtrees)
    export_racks(index, rack_visuals)
    for key, local in labels.items():
        label_path(key).write_text(
            json.dumps(local, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    CATALOG.write_text(
        json.dumps(index, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return len(index["racks"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blender", help="Blender executable (also BLENDER_EXE or PATH)"
    )
    parser.add_argument(
        "--render", action="store_true", help="also check 15 Filament views on a GPU"
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Python optimization disables validation. Run without -O.")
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
            "scripts/extract_iss.py",
        ],
        cwd=ROOT,
        check=True,
    )
    print("2/4  Building PBR modules and assembly", flush=True)
    rack_count = build_references()
    print("3/4  Validating source, geometry, hierarchy and materials", flush=True)
    cmd = [sys.executable, "scripts/check_iss.py"]
    if args.render:
        cmd.append("--render")
    subprocess.run(cmd, cwd=ROOT, check=True)
    print(
        "4/4  Building and validating station contacts and Destiny mechanisms",
        flush=True,
    )
    subprocess.run([sys.executable, "scripts/destiny.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "scripts/check_destiny.py"], cwd=ROOT, check=True)
    print(
        f"Verified {len(GROUPS) + 1} runtime models against FBX references, hierarchy and {rack_count} rack views. Assembly: {model_path()}"
    )


if __name__ == "__main__":
    main()
