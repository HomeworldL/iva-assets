"""Validate all autonomous MJCF files and the assembled station against FBX corners."""

import argparse
import csv
import hashlib
import json
import os
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import mujoco as mj
import numpy as np
from frames import RINGS, measure_frames
from station import (
    CACHE,
    FBX_SHA256,
    GROUPS,
    METERS_PER_IMPORT_UNIT,
    ROOT,
    directory,
    model_path,
    verified_source,
)

GROUP_ROOTS = {source: key for key, source in GROUPS.items()}


def mjcf_name(source):
    return GROUP_ROOTS.get(source, source)


def check_tree(path, model, scene, key):
    assert scene["scale"] == METERS_PER_IMPORT_UNIT, "Rebuild the FBX cache at the current scale"
    tree = ET.parse(path)
    assert {e.tag for e in tree.iter()} <= {
        "mujoco",
        "compiler",
        "asset",
        "texture",
        "material",
        "layer",
        "mesh",
        "worldbody",
        "body",
        "geom",
        "site",
    }
    assert not any(
        set(m.attrib) & {"emission", "shininess", "specular"}
        for m in tree.findall("asset/material")
    )
    assert model.nlight == model.ncam == model.njnt == 0
    nodes = scene["nodes"]

    def visit(name, parent):
        bid = model.body(mjcf_name(name)).id
        assert model.body_parentid[bid] == parent, name
        yield mjcf_name(name)
        for child, entry in nodes.items():
            if entry["parent"] == name:
                yield from visit(child, bid)

    root = GROUPS[key] if key else "ISS_Assembled_Interior"
    expected = list(visit(root, 0))
    assert expected == [b.get("name") for b in tree.iter("body")]
    assert expected == [model.body(i).name for i in range(1, model.nbody)]
    assert key or len(expected) == len(nodes) == 322
    if not key:
        assert np.allclose(model.body_pos[1], 0) and np.allclose(model.body_quat[1], [1, 0, 0, 0])
    return len(expected)


def check_group(model, data, scene, ref, key, assembled, origin, sites):
    group = scene["groups"][key]
    errors, used = [], set()
    lower = np.full(3, np.inf)
    upper = np.full(3, -np.inf)
    undefined = faces = bones = 0
    root = model.body("ISS_Assembled_Interior").id if assembled else 0

    offset = np.zeros(3) if assembled else origin
    group_id = model.body(key).id
    for name, frame in sites.items():
        site = model.site(name)
        assert model.site_bodyid[site.id] == group_id and site.rgba[3] == 0
        world = data.site(name)
        assert np.linalg.norm(world.xpos + offset - frame[:3, 3]) < 1e-8, name
        # MuJoCo can skip near-identity rotations via site_sameframe. Check
        # the stored frame strictly, then bound the runtime approximation.
        stored = np.empty(9)
        mj.mju_quat2Mat(stored, site.quat)
        assert np.linalg.norm(stored.reshape(3, 3) - frame[:3, :3]) < 1e-8, name
        tolerance = 2e-6 if model.site_sameframe[site.id] else 1e-8
        assert np.linalg.norm(world.xmat - stored) < tolerance, name

    def check_frame(bid, entry):
        expected = np.array(entry["world"])
        if bid == group_id:
            expected = np.eye(4)
            expected[:3, 3] = origin
        assert np.linalg.norm(data.xpos[bid] + offset - expected[:3, 3]) < 1e-8
        u, _, vt = np.linalg.svd(expected[:3, :3])
        assert np.linalg.norm(data.xmat[bid].reshape(3, 3) - u @ vt) < 1e-8

    def body(name):
        return model.body(mjcf_name(name)).id

    for name, rec in group["objects"].items():
        bid = body(name)
        parent = rec["parent"]
        assert model.body_parentid[bid] == (body(parent) if parent else root)
        check_frame(bid, rec)
        for bone, entry in rec.get("bones", {}).items():
            bone_id = model.body(bone).id
            p = entry["parent"]
            assert model.body_parentid[bone_id] == (model.body(p).id if p else bid)
            check_frame(bone_id, entry)
            bones += 1
        for part, mat in rec.get("parts", {}).items():
            gid = model.geom(part).id
            assert model.geom_bodyid[gid] == bid and gid not in used
            used.add(gid)
            mid = model.geom_matid[gid]
            assert model.mat(mid).name == mat
            color = scene["materials"][mat].get("Base Color")
            if color:
                tex = model.mat_texid[mid, int(mj.mjtTextureRole.mjTEXROLE_RGB)]
                assert tex >= 0 and model.tex(tex).name == Path(color).stem
            i = model.geom_dataid[gid]
            assert model.mesh(i).name == part
            first = model.mesh_faceadr[i]
            sl = slice(first, first + model.mesh_facenum[i])
            xyz = model.mesh_vert[model.mesh_vertadr[i] + model.mesh_face[sl]]
            n = model.mesh_normal[model.mesh_normaladr[i] + model.mesh_facenormal[sl]]
            uv = model.mesh_texcoord[
                model.mesh_texcoordadr[i] + model.mesh_facetexcoord[sl]
            ].astype(float)
            uv[:, :, 1] = 1 - uv[:, :, 1]
            r = data.geom_xmat[gid].reshape(3, 3)
            pts = xyz @ r.T + data.geom_xpos[gid]
            lower = np.minimum(lower, pts.min(axis=(0, 1)))
            upper = np.maximum(upper, pts.max(axis=(0, 1)))
            orig = ref[part]
            assert pts.shape == orig[:, :, :3].shape
            valid = np.linalg.norm(orig[:, :, 3:6], axis=2) > 0.5
            assert np.all(np.isfinite(n)) and np.all(np.linalg.norm(n, axis=2) > 0.99)
            undefined += int((~valid).sum())
            faces += len(orig)
            errors.append(
                [
                    np.linalg.norm(pts + offset - orig[:, :, :3], axis=2).max(),
                    np.linalg.norm((n @ r.T - orig[:, :, 3:6])[valid], axis=1).max(initial=0.0),
                    np.abs(uv - orig[:, :, 6:]).max(),
                ]
            )
    xyz, nrm, uv = np.max(errors, axis=0).tolist()
    if assembled:
        print(f"{key:14} {faces:6} faces   max position error {xyz:.3g}", flush=True)
    assert xyz < 4e-6 and nrm < 1e-5 and uv < 2e-6
    # Independent regression anchor: X span of US_Lab in the unscaled a4c70b3 export.
    # A matching but incorrectly scaled reference and MJCF must still fail this test.
    if key == "destiny":
        assert abs(upper[0] - lower[0] - 8.383116) < 1e-5, "Unexpected Destiny scale"
    return {
        "bounds_m": [lower.tolist(), upper.tolist()],
        "station_origin_m": origin.tolist(),
        "ports": list(sites),
        "size_m": (upper - lower).tolist(),
        "faces": faces,
        "geoms": len(used),
        "frames": len(group["objects"]),
        "bones": bones,
        "max_xyz_m": xyz,
        "max_normal_l2": nrm,
        "max_uv": uv,
        "repaired_zero_normals": undefined,
    }


def check_model(scene, ref, origins, sites, key=None, render=False):
    assembled = key is None
    path = model_path(key)
    model = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    assert not (model.geom_contype.any() or model.geom_conaffinity.any() or model.body_mass.any())
    count = check_tree(path, model, scene, key)
    assert model.nv == 0
    check_materials(model, scene)
    groups = {
        k: check_group(model, data, scene, ref, k, assembled, origins[k], sites[k])
        for k in GROUPS
        if assembled or k == key
    }

    def total(field):
        return sum(g[field] for g in groups.values())

    assert model.nsite == sum(len(g["ports"]) for g in groups.values())
    assert total("faces") == model.nmeshface
    assert total("geoms") == model.ngeom == model.nmesh
    assert total("frames") + total("bones") + 1 + int(assembled) == model.nbody
    lower = np.min([g["bounds_m"][0] for g in groups.values()], axis=0)
    upper = np.max([g["bounds_m"][1] for g in groups.values()], axis=0)
    stats = {
        "size_m": (upper - lower).tolist(),
        "groups": groups,
        "source_bodies": count,
        "lights": model.nlight,
        "faces": model.nmeshface,
        "materials": model.nmat,
        "textures": model.ntex,
        "bytes_texture": model.ntexdata,
        "cameras": model.ncam,
        "meshes": model.nmesh,
        "sites": model.nsite,
    }
    if not assembled:
        return stats
    assert model.nmeshface == 474527 and model.ngeom == len(ref.files)
    assert model.nmat == len(scene["materials"]) and total("bones") == 22
    assert total("repaired_zero_normals") == 12
    assert model.nmat == 41 and model.ntex == 97 and model.nmesh == 339
    assert model.nsite == 38
    for i, owners in enumerate(RINGS):
        for side, owner, other in (("neg", *owners), ("pos", *owners[::-1])):
            if owner is None:
                continue
            ring = data.site(f"connectors_ring_{i:03d}_{side}")
            port = data.site(f"{owner}_port_{other or 'unpaired_008'}")
            assert np.linalg.norm(port.xpos - ring.xpos) < 1e-8
            relative = ring.xmat.reshape(3, 3).T @ port.xmat.reshape(3, 3)
            assert np.linalg.norm(relative - np.diag([1, -1, -1])) < 1e-6
    if render:
        from view_iss import render_views

        stats["images"] = render_views(model, data)
    return stats


def check_materials(model, scene):
    roles = [
        ("Base Color", "RGB"),
        ("Normal", "NORMAL"),
        ("Metallic", "METALLIC"),
        ("Emission Color", "EMISSIVE"),
    ]
    for i in range(model.nmat):
        maps = scene["materials"][model.mat(i).name]
        assert abs(model.mat_roughness[i] - maps["roughness"]) < 1e-6
        assert model.mat_metallic[i] == int("Metallic" in maps)
        if "Base Color" not in maps:
            assert np.allclose(model.mat_rgba[i], [*maps["rgba"][:3], maps["opacity"]])
        for tag, role in roles:
            tex = model.mat_texid[i, getattr(mj.mjtTextureRole, "mjTEXROLE_" + role)]
            if tag in maps:
                assert tex >= 0 and model.tex(tex).name == Path(maps[tag]).stem
            else:
                assert tex < 0


def check_source(scene):
    """Check XML, OBJ and PNG files against raw FBX records before compilation."""
    raw, nodes = scene["raw"], scene["nodes"]
    doc = ET.parse(model_path())
    asset = doc.find("asset")
    roots = {name for name, x in nodes.items() if x["parent"] == "ISS_Assembled_Interior"}
    assert roots == set(GROUP_ROOTS) and len(roots) == len(GROUPS) == 13
    source_names = {mjcf_name(name): name for name in nodes}
    assert len(source_names) == len(nodes) == 322, "Duplicate MJCF body name"
    bodies = {source_names[b.get("name")]: b for b in doc.iter("body")}
    assert set(bodies) == set(nodes) and len(list(doc.iter("body"))) == 322
    assert {m.get("name") for m in asset.findall("material")} == set(raw["materials"])
    meshes = {m.get("name"): ROOT / m.get("file") for m in asset.findall("mesh")}
    rows = {}
    for name, b in [(None, doc.find("worldbody")), *bodies.items()]:
        children = [source_names[child.get("name")] for child in b.findall("body")]
        assert children == [n for n, rec in nodes.items() if rec["parent"] == name]
        for child in children:
            rec = nodes[child]
            rows[child] = {
                "fbx_id": rec["uid"],
                "fbx_type": rec["kind"],
                "fbx_name": child,
                "fbx_parent": rec["parent"],
                "triangles": raw["faces"].get(child, 0),
                "mjcf_body": bodies[child].get("name"),
                "mjcf_parent": b.get("name"),
                "geoms": len(bodies[child].findall("geom")),
            }
    for name, b in bodies.items():
        geoms = b.findall("geom")
        assert bool(geoms) == (nodes[name]["kind"] == "Mesh")
        count = 0
        for geom in geoms:
            assert geom.get("material") in raw["bound"][name]
            with meshes[geom.get("mesh")].open("rb") as f:
                count += sum(line.startswith(b"f ") for line in f)
        assert count == raw["faces"].get(name, 0), name
    used = {
        hashlib.sha256((ROOT / t.get("file")).read_bytes()).hexdigest()
        for t in asset.findall("texture")
    }
    assert used == set(raw["embedded"])
    with (CACHE / "hierarchy.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(next(iter(rows.values()))))
        writer.writeheader()
        writer.writerows(rows[name] for name in bodies)
    return {
        "sha256": scene["sha256"],
        "fbx_version": raw["version"],
        "models": Counter(r["kind"] for r in nodes.values()),
        "matched_nodes_and_parents": len(rows),
        "renamed_roots": GROUP_ROOTS,
        "unchanged_names": sum(r["fbx_name"] == r["mjcf_body"] for r in rows.values()),
        "ordered_children": True,
        "matching_mesh_triangle_counts": len(raw["faces"]),
        "triangles": sum(raw["faces"].values()),
        "textures_verified": len(used),
        "materials": len(raw["materials"]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    os.chdir(ROOT)
    verified_source()
    scene = json.loads((CACHE / "source.json").read_bytes())
    assert scene["sha256"] == FBX_SHA256
    source = check_source(scene)
    copies = set()
    for k, group in scene["groups"].items():
        materials = {m for rec in group["objects"].values() for m in rec.get("parts", {}).values()}
        files = {
            p
            for m in materials
            for p in scene["materials"][m].values()
            if isinstance(p, str) and p in scene["images"]
        }
        for file in files:
            path = directory(k) / "assets/textures" / file
            assert hashlib.sha256(path.read_bytes()).hexdigest() == scene["images"][file]
        copies.update(files)
    assert copies == set(scene["images"])
    with np.load(CACHE / "reference.npz") as ref:
        origins, sites = measure_frames(scene, ref)
        modules = {k: check_model(scene, ref, origins, sites, k) for k in GROUPS}
        assembly = check_model(scene, ref, origins, sites, render=args.render)
    report = {
        "meters_per_import_unit": scene["scale"],
        "fbx": scene["sha256"],
        "mujoco": mj.__version__,
        "images": len(copies),
        "station": assembly,
        "standalone": modules,
    }
    (CACHE / "source-check.json").write_text(json.dumps(source, indent=2), encoding="utf-8")
    (CACHE / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("PASS")


if __name__ == "__main__":
    main()
