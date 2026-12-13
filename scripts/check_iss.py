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
from catalog import CATALOG, HIERARCHY, SOURCE_ROOT, body_names, catalog
from frames import RINGS, measure_frames
from handrails import identify
from mjcf_defaults import check_defaults
from rail_meshes import COUNTS, label_path, split_rails, unpack
from station import (
    CACHE,
    FBX_SHA256,
    GROUPS,
    ISS,
    METERS_PER_IMPORT_UNIT,
    ROOT,
    directory,
    reference_path,
    verified_source,
)

GROUP_ROOTS = {source: key for key, source in GROUPS.items()}


def check_tree(path, model, scene, key, detailed, index):
    names = body_names(scene)
    assert scene["scale"] == METERS_PER_IMPORT_UNIT, (
        "Rebuild the FBX cache at the current scale"
    )
    tree = ET.parse(path)
    check_defaults(tree)
    assert {e.tag for e in tree.iter()} <= {
        "mujoco",
        "compiler",
        "default",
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

    assert tree.find("compiler").get("fusestatic") == "false"
    rails_by_parent = {}
    if not detailed:
        for label, rail in sorted(index["handrails"].items()):
            rails_by_parent.setdefault(rail["parent"], []).append(label)

    def visit(name, parent):
        label = names[name]
        bid = model.body(label).id
        assert model.body_parentid[bid] == parent, name
        yield label
        for child, entry in nodes.items():
            if entry["parent"] == name:
                yield from visit(child, bid)
        for rail in rails_by_parent.get(label, []):
            assert model.body_parentid[model.body(rail).id] == bid
            yield rail

    root = GROUPS[key] if key else SOURCE_ROOT
    expected = list(visit(root, 0))
    assert expected == [b.get("name") for b in tree.iter("body")]
    assert expected == [model.body(i).name for i in range(1, model.nbody)]
    if not detailed:
        parents = {}
        for group in [key] if key else GROUPS:
            parents[group] = "world" if key else "iss_e"
            parents.update(index["modules"][group]["bodies"])
        if not key:
            parents["iss_e"] = "world"
        assert parents == {
            model.body(i).name: model.body(model.body_parentid[i]).name
            for i in range(1, model.nbody)
        }
    assert key or len(expected) == (322 if detailed else 570)
    if not key:
        assert np.allclose(model.body_pos[1], 0) and np.allclose(
            model.body_quat[1], [1, 0, 0, 0]
        )
    return len(expected)


def check_group(
    model, data, scene, ref, key, assembled, origin, sites, detailed, index
):
    names = body_names(scene)
    group = scene["groups"][key]
    errors, used = [], set()
    lower = np.full(3, np.inf)
    upper = np.full(3, -np.inf)
    undefined = faces = bones = 0
    root = model.body("iss_e").id if assembled else 0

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
        return model.body(names[name]).id

    for name, rec in group["objects"].items():
        bid = body(name)
        parent = rec["parent"]
        assert model.body_parentid[bid] == (body(parent) if parent else root)
        check_frame(bid, rec)
        for bone, entry in rec.get("bones", {}).items():
            bone_id = body(bone)
            p = entry["parent"]
            assert model.body_parentid[bone_id] == (body(p) if p else bid)
            check_frame(bone_id, entry)
            bones += 1
        for label in index["nodes"][names[name]]["geoms"]:
            item = index["geoms"][label]
            part = item["mesh"]
            mat = rec["parts"][item.get("source_mesh", part)]
            gid = model.geom(label).id
            owner = (
                bid
                if detailed
                else model.body(index["geoms"][model.geom(gid).name]["body"]).id
            )
            assert model.geom_bodyid[gid] == owner and gid not in used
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
                    np.linalg.norm((n @ r.T - orig[:, :, 3:6])[valid], axis=1).max(
                        initial=0.0
                    ),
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


def check_model(
    scene, ref, origins, sites, index, key=None, render=False, detailed=False
):
    assembled = key is None
    path = HIERARCHY if detailed else reference_path(key)
    if detailed:
        model = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
    else:
        tree = ET.parse(path)
        tree.find("compiler").set(
            "assetdir", (directory(key) if key else ISS).relative_to(ROOT).as_posix()
        )
        model = mj.MjModel.from_xml_string(
            ET.tostring(tree.getroot(), encoding="unicode")
        )
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    assert not (
        model.geom_contype.any()
        or model.geom_conaffinity.any()
        or model.body_mass.any()
    )
    count = check_tree(path, model, scene, key, detailed, index)
    assert model.nv == 0
    check_materials(model, scene)
    groups = {
        k: check_group(
            model, data, scene, ref, k, assembled, origins[k], sites[k], detailed, index
        )
        for k in GROUPS
        if assembled or k == key
    }

    def total(field):
        return sum(g[field] for g in groups.values())

    rail_sites = 0
    for label, rail in index["handrails"].items():
        if rail["module"] not in groups:
            continue
        sid = rail["site"]
        site = model.site(sid)
        owner = model.body(rail["parent"] if detailed else label).id
        assert site.rgba[3] == 0 and model.site_bodyid[site.id] == owner
        if not detailed:
            assert rail["body"] == rail["mesh"] == label
            assert model.body_parentid[owner] == model.body(rail["parent"]).id
            assert model.body_geomnum[owner] == len(rail["geoms"])
            for g in rail["geoms"]:
                assert model.geom_bodyid[model.geom(g).id] == owner
            assert np.array_equal(site.pos, [0, 0, 0])
            assert np.array_equal(site.quat, [1, 0, 0, 0])
            assert np.linalg.norm(data.xpos[owner] - data.site(sid).xpos) < 1e-12
            assert np.linalg.norm(data.xmat[owner] - data.site(sid).xmat) < 1e-12
        center = rail["station_center_m" if assembled else "center_m"]
        assert np.linalg.norm(data.site(sid).xpos - center) < 3e-9, label
        local_rot = np.empty(9)
        mj.mju_quat2Mat(local_rot, site.quat)
        stored = data.xmat[owner].reshape(3, 3) @ local_rot.reshape(3, 3)
        assert np.linalg.norm(stored.T - rail["axes"]) < 1e-8, label
        # A near-identity local quaternion can be skipped by mj_forward in the
        # audit copy (JLP 001). Check the exact pose above, and the live frame here.
        approx = detailed and model.site_sameframe[site.id]
        assert np.linalg.norm(data.site(sid).xmat.reshape(3, 3) - stored) < (
            3e-6 if approx else 1e-8
        ), label
        assert model.geom(rail["geom"]).name == label + "_visual"
        rail_sites += 1
    assert rail_sites == sum(COUNTS.get(k, 0) for k in groups)
    assert model.nsite == sum(len(g["ports"]) for g in groups.values()) + rail_sites
    assert total("faces") == model.nmeshface
    assert total("geoms") == model.ngeom == model.nmesh
    assert count + 1 == model.nbody
    lower = np.min([g["bounds_m"][0] for g in groups.values()], axis=0)
    upper = np.max([g["bounds_m"][1] for g in groups.values()], axis=0)
    stats = {
        "size_m": (upper - lower).tolist(),
        "groups": groups,
        "explicit_bodies": count,
        "lights": model.nlight,
        "faces": model.nmeshface,
        "materials": model.nmat,
        "textures": model.ntex,
        "bytes_texture": model.ntexdata,
        "cameras": model.ncam,
        "meshes": model.nmesh,
        "sites": model.nsite,
        "handrail_sites": rail_sites,
    }
    if not assembled:
        return stats
    assert model.nmeshface == 474527 and model.ngeom == len(index["geoms"])
    assert model.nmat == len(scene["materials"]) and total("bones") == 22
    assert total("repaired_zero_normals") == 12
    assert model.nmat == 41 and model.ntex == 97 and model.nmesh == 594
    assert model.nsite == 286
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
    names = body_names(scene)
    doc = ET.parse(HIERARCHY)
    asset = doc.find("asset")
    roots = {
        name for name, x in nodes.items() if x["parent"] == "ISS_Assembled_Interior"
    }
    assert roots == set(GROUP_ROOTS) and len(roots) == len(GROUPS) == 13
    source_names = {names[name]: name for name in nodes}
    assert len(source_names) == len(nodes) == 322, "Duplicate MJCF body name"
    bodies = {source_names[b.get("name")]: b for b in doc.iter("body")}
    assert set(bodies) == set(nodes) and len(list(doc.iter("body"))) == 322
    assert {m.get("name") for m in asset.findall("material")} == set(raw["materials"])
    meshes = {
        m.get("name"): HIERARCHY.parent / m.get("file") for m in asset.findall("mesh")
    }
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
        hashlib.sha256((HIERARCHY.parent / t.get("file")).read_bytes()).hexdigest()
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


def check_partition(index, ref):
    slots = {}
    for g in index["geoms"].values():
        if "source_faces" in g:
            source = g["source_mesh"]
            ids = unpack(g["source_faces"])
            assert np.array_equal(ref[g["mesh"]], ref[source][ids])
            slots.setdefault(source, []).append(ids)
    for source, groups in slots.items():
        assert np.array_equal(
            np.sort(np.concatenate(groups)), np.arange(len(ref[source]))
        ), source
    for name, r in index["handrails"].items():
        rod = unpack(r["faces"])
        mounts = []
        for s in r["supports"]:
            mounts.append(unpack(s["faces"]))
            if s["backing_faces"]:
                mounts.append(unpack(s["backing_faces"]))
        if r["module"] == "cupola":
            assert np.array_equal(
                unpack(r["mount_faces"]), np.sort(np.concatenate(mounts))
            )
            other = index["geoms"][r["geoms"][1]]
            assert all(s["source_mesh"] == other["source_mesh"] for s in r["supports"])
            assert r["mount_faces"] == other["source_faces"]
            mounts = []
        assert np.array_equal(
            unpack(r["assembly_faces"]), np.sort(np.concatenate([rod, *mounts]))
        ), name
        assert r["assembly_faces"] == index["geoms"][r["geom"]]["source_faces"]


def check_catalog(scene, ref, origins, index):
    assert index["schema"] == 4
    assert len(index["nodes"]) == 322 and len(index["geoms"]) == 594
    for geom in index["geoms"].values():
        if "instance_id" not in geom:
            assert geom["node"] == geom["body"]
    rails = index["handrails"]
    assert len(rails) == 248 and len(index["review"]) == 7
    assert sorted(r["instance_id"] for r in rails.values()) == list(range(1, 249))
    assert all(r["module"] == "beam" for r in index["review"].values())
    used = set()
    for label, bar in (rails | index["review"]).items():
        key = bar["module"]
        geom = index["geoms"][bar["geom"]]
        assert geom["body"] == bar["body"] and geom["node"] == bar["parent"]
        assert bar["body"] == (label if "instance_id" in bar else bar["parent"])
        axes = np.asarray(bar["axes"])
        assert (
            np.linalg.norm(axes @ axes.T - np.eye(3)) < 1e-8 and np.linalg.det(axes) > 0
        )
        endpoints = np.asarray(bar["endpoints_m"])
        assert np.linalg.norm(endpoints.mean(0) - bar["center_m"]) < 2e-9
        assert (
            np.linalg.norm(endpoints[1] - endpoints[0] - axes[0] * bar["dims_m"][0])
            < 3e-9
        )
        assert (
            np.linalg.norm(bar["center_m"] + origins[key] - bar["station_center_m"])
            < 3e-9
        )
        faces = ref[bar.get("source_mesh", geom["mesh"])]
        indices = [i for lo, hi in bar["faces"] for i in range(lo, hi)]
        for i in indices:
            pair = (bar.get("source_mesh", geom["mesh"]), i)
            assert pair not in used
            used.add(pair)
        coords = (faces[indices, :, :3] - bar["station_center_m"]) @ axes.T
        assert np.max(np.abs(np.ptp(coords, axis=(0, 1)) - bar["dims_m"])) < 5e-9
        if label in rails:
            assert len(bar["supports"]) == 2
            if key == "cupola":
                assert all(s["endpoint_vertex_gap_m"] < 0.035 for s in bar["supports"])
            else:
                assert all(s["vertex_gap_m"] <= 0.010 for s in bar["supports"])
            for g in bar["geoms"]:
                assert index["geoms"][g]["instance_id"] == bar["instance_id"]

    racks = index["racks"]
    express = [r for r in racks.values() if r["kind"] == "express"]
    assert len(express) == 12 and len(racks) == 34
    assert sum(len(r["members"]) for r in express) == 97
    assert sum(len(r["drawers"]) for r in express) == 13
    station = {
        g.get("name"): g.attrib
        for g in ET.parse(reference_path()).find("worldbody").iter("geom")
    }
    assert station.keys() == index["geoms"].keys()
    rack_geoms = set()
    for name, rack in racks.items():
        path = ROOT / rack["xml"]
        tree = ET.parse(path)
        check_defaults(tree)
        geoms = tree.findall("worldbody//geom")
        for g in geoms:
            target = station[g.get("name")]
            assert all(
                g.get(k) == v for k, v in target.items() if k not in ("pos", "quat")
            )
        assert {g.get("name") for g in geoms} == set(rack["geoms"])
        assert rack_geoms.isdisjoint(rack["geoms"])
        rack_geoms.update(rack["geoms"])
        model = mj.MjModel.from_xml_path(rack["xml"])
        assert model.nbody == 2 and model.body(1).name == name
        assert model.nv == model.njnt == model.nsite == 0
        assert model.ngeom == len(rack["geoms"])
        assert not (model.geom_contype.any() or model.geom_conaffinity.any())
        check_materials(model, scene)
        data = mj.MjData(model)
        mj.mj_forward(model, data)
        for g in rack["geoms"]:
            gid = model.geom(g).id
            i = model.geom_dataid[gid]
            sl = slice(
                model.mesh_faceadr[i], model.mesh_faceadr[i] + model.mesh_facenum[i]
            )
            xyz = model.mesh_vert[model.mesh_vertadr[i] + model.mesh_face[sl]]
            pts = xyz @ data.geom_xmat[gid].reshape(3, 3).T + data.geom_xpos[gid]
            orig = ref[index["geoms"][g]["mesh"]][:, :, :3]
            assert (
                np.max(np.linalg.norm(pts + origins[rack["module"]] - orig, axis=2))
                < 4e-6
            )
    return {
        "handrails": len(rails),
        "separate_visuals": sum(len(rail["geoms"]) for rail in rails.values()),
        "review": len(index["review"]),
        "express": len(express),
        "rack_sections": len(racks) - len(express),
        "rack_geoms": len(rack_geoms),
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
        materials = {
            m
            for rec in group["objects"].values()
            for m in rec.get("parts", {}).values()
        }
        files = {
            p
            for m in materials
            for p in scene["materials"][m].values()
            if isinstance(p, str) and p in scene["images"]
        }
        for file in files:
            path = directory(k) / "textures" / file
            assert (
                hashlib.sha256(path.read_bytes()).hexdigest() == scene["images"][file]
            )
        copies.update(files)
    assert copies == set(scene["images"])
    with np.load(CACHE / "reference.npz") as ref:
        origins, sites = measure_frames(scene, ref)
        expected = catalog(scene, origins)
        identify(expected, ref)
        ref = dict(ref)
        labels = split_rails(ref, expected)
        for key, local in labels.items():
            assert local == json.loads(label_path(key).read_bytes())
        assert expected == json.loads(CATALOG.read_bytes())
        check_partition(expected, ref)
        index = check_catalog(scene, ref, origins, expected)
        detailed = check_model(scene, ref, origins, sites, expected, detailed=True)
        modules = {
            k: check_model(scene, ref, origins, sites, expected, k) for k in GROUPS
        }
        assembly = check_model(scene, ref, origins, sites, expected, render=args.render)
    report = {
        "meters_per_import_unit": scene["scale"],
        "fbx": scene["sha256"],
        "mujoco": mj.__version__,
        "images": len(copies),
        "station": assembly,
        "hierarchy": detailed,
        "catalog": index,
        "standalone": modules,
    }
    (CACHE / "source-check.json").write_text(
        json.dumps(source, indent=2), encoding="utf-8"
    )
    (CACHE / "verification.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print("PASS")


if __name__ == "__main__":
    main()
