"""Extract all original ISS E groups into a private measurement cache. Run in Blender 4.5."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from station import (
    FBX_SHA256,
    GROUPS,
    METERS_PER_IMPORT_UNIT,
    safe,
    verified_source,
)

CACHE = Path(sys.argv[sys.argv.index("--") + 1])
TEX = CACHE / "textures"


def load_source(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True)
    bpy.context.view_layer.update()


def vertices(obj):
    verts = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get("co", verts.ravel())
    w = np.array(obj.matrix_world)
    return (verts @ w[:3, :3].T + w[:3, 3]) * METERS_PER_IMPORT_UNIT


def material_maps(mat, images):
    maps = {}
    for node in mat.node_tree.nodes:
        if node.type != "TEX_IMAGE":
            continue
        img = node.image
        filename = Path(img.filepath.replace(chr(92), "/")).name
        data = img.packed_file.data
        digest = hashlib.sha256(data).hexdigest()
        if images.setdefault(filename, digest) != digest:
            raise ValueError(f"Texture name collision: {filename}")
        dest = TEX / filename
        if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
            dest.write_bytes(data)
        for link in node.outputs["Color"].links:
            role = (
                "Normal" if link.to_node.type == "NORMAL_MAP" else link.to_socket.name
            )
            maps[role] = filename
        for link in node.outputs["Alpha"].links:
            maps[link.to_socket.name] = filename
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and not bsdf.inputs["Roughness"].is_linked:
        maps["roughness"] = float(bsdf.inputs["Roughness"].default_value)
    if bsdf and not bsdf.inputs["Alpha"].is_linked:
        maps["opacity"] = float(bsdf.inputs["Alpha"].default_value)
    if "Base Color" not in maps:
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        maps["rgba"] = list(shader.inputs["Base Color"].default_value)
    return maps


def read_fbx_tree(path):
    # Read object connections directly. Blender reparents skinned glass to the rig.
    from io_scene_fbx import parse_fbx

    tree, version = parse_fbx.parse(str(path))
    sections = {e.id: e for e in tree.elems}
    objects = sections[b"Objects"].elems
    models = {e.props[0]: e for e in objects if e.id == b"Model"}

    def name(e):
        return e.props[1].split(bytes(1))[0].decode("utf-8")

    def props(e):
        return {
            p.props[0]: p.props[4:]
            for ps in e.elems
            if ps.id == b"Properties70"
            for p in ps.elems
            if p.id == b"P"
        }

    settings = props(sections[b"GlobalSettings"])
    assert settings[b"UnitScaleFactor"] == [1.0] and settings[b"UpAxis"] == [2]
    nodes = {}
    for link in sections[b"Connections"].elems:
        rel, child, parent = link.props[:3]
        if rel != b"OO" or child not in models or (parent and parent not in models):
            continue
        node = models[child]
        label = name(node)
        assert label not in nodes
        nodes[label] = {
            "parent": name(models[parent]) if parent else None,
            "kind": node.props[2].decode(),
            "uid": child,
        }
    assert len(nodes) == len(models) == 322
    assert [k for k, v in nodes.items() if not v["parent"]] == [
        "ISS_Assembled_Interior"
    ]
    assert (
        props(models[nodes["ISS_Assembled_Interior"]["uid"]])[b"Lcl Scaling"]
        == [100.0] * 3
    )
    emission = {
        name(e): props(e)[b"EmissiveFactor"][0]
        for e in objects
        if e.id == b"Material" and b"EmissiveFactor" in props(e)
    }
    # Binary-level reference independent of Blender's evaluated mesh data.
    geometries = {
        e.props[0]: e for e in objects if e.id == b"Geometry" and e.props[2] == b"Mesh"
    }
    materials = {e.props[0]: name(e) for e in objects if e.id == b"Material"}
    bound, faces = {}, {}
    for link in sections[b"Connections"].elems:
        rel, child, parent = link.props[:3]
        if rel != b"OO" or parent not in models:
            continue
        owner = name(models[parent])
        if child in geometries:
            indices = next(
                e.props[0]
                for e in geometries[child].elems
                if e.id == b"PolygonVertexIndex"
            )
            faces[owner] = len(indices) - 2 * sum(i < 0 for i in indices)
        if child in materials:
            bound.setdefault(owner, []).append(materials[child])
    embedded = {
        hashlib.sha256(e.props[0]).hexdigest()
        for n in objects
        if n.id == b"Video"
        for e in n.elems
        if e.id == b"Content" and e.props
    }
    assert len(faces) == 265 and sum(faces.values()) == 474527
    assert len(materials) == 41 and len(embedded) == 97
    raw = {
        "version": version,
        "faces": faces,
        "materials": sorted(materials.values()),
        "bound": bound,
        "embedded": sorted(embedded),
    }
    return nodes, emission, raw


def extract():
    CACHE.mkdir(exist_ok=True, parents=True)
    TEX.mkdir(exist_ok=True, parents=True)
    if not __debug__:
        raise RuntimeError(
            "Run extraction without Python optimization to enable validation"
        )
    path = verified_source()
    nodes, emission, raw = read_fbx_tree(path)
    load_source(path)
    root = bpy.data.objects["ISS_Assembled_Interior"]
    assert set(GROUPS.values()) == {o.name for o in root.children}
    assert np.allclose(np.array(root.matrix_world), np.eye(4))
    scene = {
        "sha256": FBX_SHA256,
        "raw": raw,
        "scale": METERS_PER_IMPORT_UNIT,
        "groups": {},
        "materials": {},
        "images": {},
        "nodes": nodes,
        "fbx_emissive_factor": emission,
    }
    arrays = {}

    def visit(o):
        w = np.array(o.matrix_world)
        w[:3, 3] *= METERS_PER_IMPORT_UNIT
        rec = {
            "parent": None if o == group_root else nodes[o.name]["parent"],
            "world": w.tolist(),
            "kind": o.type,
        }
        group["objects"][o.name] = rec
        if o.type == "MESH":
            m = o.data
            m.calc_loop_triangles()
            v = vertices(o)
            ids = np.array([t.vertices[:] for t in m.loop_triangles])
            loops = np.array([t.loops[:] for t in m.loop_triangles])
            slots = np.array([t.material_index for t in m.loop_triangles])
            uv = np.array([p.uv[:] for p in m.uv_layers.active.data])[loops]
            n = np.array([c.vector[:] for c in m.corner_normals])[loops]
            n = n @ np.linalg.inv(w[:3, :3])
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-15)
            rec["parts"] = {}
            for slot in np.unique(slots):
                mat = m.materials[slot]
                if mat.name not in scene["materials"]:
                    scene["materials"][mat.name] = material_maps(mat, scene["images"])
                key = safe(o.name) + f"__{slot}"
                assert key not in arrays
                mask = slots == slot
                rec["parts"][key] = mat.name
                arrays[key] = np.concatenate([v[ids[mask]], n[mask], uv[mask]], axis=-1)
        elif o.type == "ARMATURE":
            rec["bones"] = {}
            for b in o.pose.bones:
                w = np.array(o.matrix_world @ b.matrix)
                w[:3, 3] *= METERS_PER_IMPORT_UNIT
                rec["bones"][b.name] = {
                    "parent": b.parent.name if b.parent else None,
                    "world": w.tolist(),
                }
        else:
            assert o.type == "EMPTY"
        for child in sorted(o.children, key=lambda x: x.name):
            visit(child)

    for key, source in GROUPS.items():
        group_root = bpy.data.objects[source]
        group = {"objects": {}}
        scene["groups"][key] = group
        visit(group_root)
        xyz = np.vstack(
            [
                arrays[k][:, :, :3].reshape(-1, 3)
                for ob in group["objects"].values()
                for k in ob.get("parts", {})
            ]
        )
        group["bounds"] = [xyz.min(0).tolist(), xyz.max(0).tolist()]
    extracted = {n for g in scene["groups"].values() for n in g["objects"]}
    bones = {
        n
        for g in scene["groups"].values()
        for r in g["objects"].values()
        for n in r.get("bones", {})
    }
    assert extracted | bones | {root.name} == set(nodes)
    assert sum(len(a) for a in arrays.values()) == 474527
    assert sum(len(g["objects"]) for g in scene["groups"].values()) == 299
    np.savez(CACHE / "reference.npz", **arrays)
    (CACHE / "source.json").write_text(json.dumps(scene, indent=2), encoding="utf-8")
    print("Extracted", len(scene["groups"]), len(arrays), len(scene["images"]))


if __name__ == "__main__":
    extract()
