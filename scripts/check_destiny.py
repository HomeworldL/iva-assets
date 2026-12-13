"""Regression checks for the optional Destiny operations MJCFs."""

import json
import os
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from catalog import CATALOG
from destiny import DRAWERS, ER, MANIFEST, MODULE, PART, STATION
from mjcf_defaults import VISUAL, check_defaults
from rail_meshes import unpack
from station import CACHE, FBX_SHA256, ROOT, model_path

QUADS = ("tl", "tr", "bl", "br")


def corners(m, d, label, offset):
    g = m.geom(label).id
    i = m.geom_dataid[g]
    sl = slice(m.mesh_faceadr[i], m.mesh_faceadr[i] + m.mesh_facenum[i])
    rot = d.geom_xmat[g].reshape(3, 3)
    v = (
        m.mesh_vert[m.mesh_vertadr[i] + m.mesh_face[sl]] @ rot.T
        + d.geom_xpos[g]
        + offset
    )
    normals = m.mesh_normal[m.mesh_normaladr[i] + m.mesh_facenormal[sl]] @ rot.T
    uv = m.mesh_texcoord[m.mesh_texcoordadr[i] + m.mesh_facetexcoord[sl]].astype(float)
    uv[:, :, 1] = 1 - uv[:, :, 1]
    return np.concatenate((v, normals, uv), axis=2)


def geometry(m, d, ref, meta, offset, slots):
    raw = ref[PART]
    runs = meta["moving_source_faces"]
    assert len(runs) == 8
    moved = {name + "_visual": unpack(ids) for name, ids in runs.items()}
    assert sum(map(len, moved.values())) == 812
    keep = unpack(meta["remainder"])
    clipped = unpack(meta["cut_source_faces"])
    assert len(clipped) == 14
    assert np.array_equal(
        np.sort(np.concatenate([keep, clipped, *moved.values()])),
        unpack(slots["LAB1S1"]["source_faces"][PART]),
    )
    err = np.zeros(8)
    for label, ids in {meta["source_geom"]: keep, **moved}.items():
        a = corners(m, d, label, offset)
        err = np.maximum(err, abs(a[: len(ids)] - raw[ids]).max((0, 1)))
        if label in moved:
            assert len(a) == len(ids)
        else:
            cuts = a[len(ids) :, :, :3]
            assert len(cuts) == meta["clipped_triangles"]
    assert err[:3].max() < 4e-6 and err[3:6].max() < 1e-5 and err[6:].max() < 2e-6, err

    def area(a):
        e = a[:, 1:] - a[:, 0:1]
        return np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1).sum() / 2

    # Four 40-sided apertures through two layers. Check area after compilation.
    delta = area(raw[clipped, :, :3]) - area(cuts)
    assert abs(delta - 8 * 40 * 0.183**2 * np.tan(np.pi / 40)) < 1e-5, delta

    # Compare the full closed rest pose per source mesh after clipping, including
    # area-weighted position and UV. Seams can increase the triangle count.
    def moments(t):
        e = t[:, 1:, :3] - t[:, :1, :3]
        weight = np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) / 2
        return np.r_[weight.sum(), weight @ t[:, :, [0, 1, 2, 6, 7]].mean(1)]

    result = {}
    for label, source in meta["cabin"]["source_visuals"].items():
        result[source] = result.get(source, 0) + moments(corners(m, d, label, offset))
    result[PART] += moments(raw[clipped]) - moments(
        corners(m, d, meta["source_geom"], offset)[len(keep) :]
    )
    for ids in moved.values():
        result[PART] += moments(raw[ids])
    assert len(result) == 25
    for key, actual in result.items():
        assert np.allclose(actual, moments(ref[key]), atol=2e-5, rtol=5e-6), (
            key,
            actual,
            moments(ref[key]),
        )
    return max(err[:3])


def verify_index(index, slots, ref, origin):
    assert set(slots) == {f"LAB1{s}{i}" for i in range(1, 7) for s in "OPDS"}
    assert {k: s["equipment"][0] for k, s in slots.items() if s["equipment"]} == {
        "LAB1P2": ER,
        "LAB1P4": "destiny_express_11b",
        "LAB1O1": "destiny_express_02",
        "LAB1O2": "destiny_express_01",
        "LAB1O4": "destiny_express_06",
        "LAB1S1": "destiny_melfi",
        "LAB1D3": "destiny_worf_camera_mount",
    }
    total = 0
    for i in range(1, 7):
        name = f"destiny_racks_{i:03d}"
        for geom in index["nodes"][name]["geoms"]:
            mesh = index["geoms"][geom]["mesh"]
            used = []
            for label, slot in slots.items():
                if mesh not in slot["source_faces"]:
                    continue
                assert slot["section"] == name and label[-1] == str(i)
                ids = unpack(slot["source_faces"][mesh])
                t = ref[mesh][ids, :, :3] - origin
                axis, sign = {"S": (1, -1), "P": (1, 1), "D": (2, -1), "O": (2, 1)}[
                    label[4]
                ]
                assert (sign * t[:, :, axis] > abs(t[:, :, 3 - axis])).all()
                used.extend(ids)
            assert sorted(used) == list(range(len(ref[mesh])))
            total += len(used)
    assert total == 12268


def forward(m, d):
    mj.mj_forward(m, d)
    assert not d.ncon, [
        (m.geom(c.geom1).name, m.geom(c.geom2).name, c.dist) for c in d.contact
    ][:4]


def check_separation(m, meta, geoms, assembled):
    """Verify the visual and collision sets partition the compiled scene."""
    active = (m.geom_contype | m.geom_conaffinity) != 0
    visible = np.array(
        [geoms[m.geom(i).name]["class"] == VISUAL for i in range(m.ngeom)]
    )
    assert visible.sum() == (1530 if assembled else 1073)
    assert np.array_equal(visible, ~active)
    assert np.array_equal(m.geom_group == 3, active)
    assert np.all(m.geom_matid[active] == -1) and np.all(m.geom_rgba[active, 3] == 0)
    assert np.all(m.geom_matid[visible] >= 0)
    assert meta["contact_only"] == meta["contact_geoms"]
    pairs = meta["paired_visuals"]
    assert len(pairs) == len(set(pairs.values())) == 287
    for collision, visual in pairs.items():
        a, b = m.geom(collision).id, m.geom(visual).id
        assert active[a] and visible[b]
        for field in (m.geom_bodyid, m.geom_type, m.geom_pos, m.geom_quat, m.geom_size):
            assert np.array_equal(field[a], field[b]), collision


def contact_layout(m, meta):
    """Check compiled masks by the contacts they permit, independent of bit order."""
    ids = np.flatnonzero(m.geom_contype | m.geom_conaffinity)
    names = [m.geom(i).name for i in ids]
    assert set(names) == set(meta["contact_geoms"])
    expected = {
        f"{name}_{part}"
        for name in DRAWERS
        for part in (
            "faceplate",
            "enclosure",
            "left_handle",
            "right_handle",
            "left_post_0",
            "left_post_1",
            "right_post_0",
            "right_post_1",
        )
    }
    pairs, locks, hulls = set(), set(), set()
    for q in QUADS:
        prefix = f"destiny_melfi_{q}_"
        door = [
            prefix + p for p in ("door_lining", "latch_hub", "latch_grip", "latch_post")
        ]
        trays = [
            f"{prefix}tray_{t}_{p}"
            for t in QUADS
            for p in ("hull", "pull", "tab_0", "tab_1")
        ]
        lock = (prefix + "latch_cam", prefix + "keeper")
        expected.update(
            [*door, *trays, *lock, prefix + "divider_0", prefix + "divider_1"]
        )
        pairs.add(tuple(sorted(lock)))
        pairs.update(tuple(sorted((a, b))) for a in door for b in trays)
        locks.update(lock)
        hulls.update(t for t in trays if t.endswith("_hull"))
    assert {
        n for n in names if n.startswith("destiny_melfi_") or "_drawer" in n
    } == expected
    assert len(meta["cabin"]["rail_bodies"]) == 57
    for name in meta["cabin"]["rail_bodies"]:
        expected.update(name + "_" + part for part in ("bar", "support_0", "support_1"))
    for name in meta["cabin"]["mechanisms"]:
        expected.update(
            name + "_" + part for part in ("case", "grip", "post_0", "post_1")
        )
    assert expected <= set(names), expected - set(names)
    assert len(ids) == 638, len(ids)
    # The default external geom has contype=conaffinity=1.
    assert {
        name
        for i, name in zip(ids, names)
        if (m.geom_contype[i] | m.geom_conaffinity[i]) & 1
    } == set(names) - locks
    directed = (m.geom_contype[ids, None] & m.geom_conaffinity[ids]) != 0
    actual = {
        tuple(sorted((names[i], names[j])))
        for i, j in zip(*np.where(np.triu(directed | directed.T)))
    }
    assert actual == pairs, actual ^ pairs
    assert not (locks | hulls) & meta["paired_visuals"].keys()
    assert {int(m.geom_dataid[m.geom(n).id]) for n in hulls} == {
        m.mesh("destiny_melfi_tray_hull").id
    }


def door_clearance(m, d):
    # First contact angles from the original 250-geom model, sampled every
    # quarter degree as the door closes. Check both sides of each transition.
    reference = {
        "tl": (10.5, 32.5, 51.25),
        "tr": (9, 28.5, 46.75),
        "bl": (18.25, 82.5, 87.75),
        "br": (25.25, 82.5, 87.75),
    }
    for q in QUADS:
        name = f"destiny_melfi_{q}"
        for t, angles in reference.items():
            tray = f"{name}_tray_{t}"
            for distance, angle in zip((0.05, 0.15, 0.28), angles, strict=True):
                mj.mj_resetData(m, d)
                d.joint(name + "_latch_hinge").qpos[0] = np.deg2rad(120)
                d.joint(tray + "_slide").qpos[0] = distance
                hinge = d.joint(name + "_door_hinge")
                hinge.qpos[0] = np.deg2rad(angle + 0.25)
                forward(m, d)
                hinge.qpos[0] = np.deg2rad(angle)
                mj.mj_forward(m, d)
                assert d.ncon, (tray, distance, angle)
                for c in d.contact:
                    parts = {m.geom(i).name for i in c.geom}
                    assert name + "_door_lining" in parts and any(
                        p.startswith(tray + "_") for p in parts
                    ), parts


def sequence(m, d):
    mj.mj_resetData(m, d)
    forward(m, d)
    groups = [[], [], []]
    for i in range(m.njnt):
        name = m.joint(i).name
        group = (
            0
            if "_latch_" in name
            else 1
            if name.endswith("_door_hinge") and name.startswith("destiny_melfi_")
            else 2
        )
        groups[group].append(i)
    assert list(map(len, groups)) == [4, 4, 60]
    starts = d.site_xpos.copy()
    for ids in groups:
        for t in np.linspace(0, 1, 41):
            d.qpos[ids] = t * m.jnt_range[ids, 1]
            forward(m, d)
    for drawer, limit in DRAWERS.items():
        for side in ["left", "right"]:
            sid = m.site(f"{drawer}_{side}_grasp").id
            direction = [0, -limit, 0] if drawer.startswith(ER) else [0, 0, -limit]
            assert np.allclose(d.site_xpos[sid] - starts[sid], direction, atol=1e-6)
    for part in QUADS:
        name = "destiny_melfi_" + part
        assert np.allclose(
            d.body(name + "_door").xmat.reshape(3, 3)[:, 2], [0, 0, -1], atol=1e-7
        )
        for q in QUADS:
            sid = m.site(name + "_tray_" + q + "_grasp").id
            assert np.allclose(d.site_xpos[sid] - starts[sid], [0, 0.28, 0], atol=1e-7)
    for ids in groups[::-1]:
        for t in np.linspace(1, 0, 41):
            d.qpos[ids] = t * m.jnt_range[ids, 1]
            forward(m, d)
    assert np.max(abs(d.site_xpos - starts)) < 1e-10


def mechanics(m, d):
    # Deliberately load the locked doors and pull the trays through closed doors.
    for q in QUADS:
        name = "destiny_melfi_" + q
        hinge = name + "_door_hinge"
        latch = name + "_latch_hinge"
        mj.mj_resetData(m, d)
        d.joint(hinge).qfrc_applied[0] = 1
        mj.mj_step(m, d, nstep=250)
        assert d.ncon and 0 < d.joint(hinge).qpos[0] < 0.015
        assert any(
            {m.geom(i).name for i in c.geom} == {name + "_latch_cam", name + "_keeper"}
            for c in d.contact
        )
        mj.mj_resetData(m, d)
        d.joint(latch).qpos[0] = np.deg2rad(120)
        d.joint(hinge).qfrc_applied[0] = 1
        mj.mj_step(m, d, nstep=250)
        assert d.joint(hinge).qpos[0] > 0.2
        for t in QUADS:
            j = f"{name}_tray_{t}_slide"
            mj.mj_resetData(m, d)
            d.joint(j).qfrc_applied[0] = 5
            mj.mj_step(m, d, nstep=250)
            assert d.ncon and 0 < d.joint(j).qpos[0] < 0.015
            mj.mj_resetData(m, d)
            d.joint(latch).qpos[0] = np.deg2rad(120)
            d.joint(hinge).qpos[0] = np.pi / 2
            d.joint(j).qfrc_applied[0] = 5
            mj.mj_step(m, d, nstep=250)
            assert 0.15 < d.joint(j).qpos[0] < 0.282
    for drawer in DRAWERS:
        mj.mj_resetData(m, d)
        name = drawer + "_slide"
        joint = d.joint(name)
        joint.qfrc_applied[0] = 15
        mj.mj_step(m, d, nstep=750)
        assert abs(joint.qpos[0] - m.joint(name).range[1]) < 0.003
        joint.qfrc_applied[0] = -15
        mj.mj_step(m, d, nstep=750)
        assert abs(joint.qpos[0]) < 0.003
    assert not d.warning.number.any()


def cabin_contacts(xml, meta, slots):
    """Probe the generated shapes with a default-mask body after static fusion."""
    # Strip render-only assets from the test copy, leaving every contact geom.
    root = xml.getroot()
    root.find("compiler").set("fusestatic", "true")
    active = set(meta["contact_geoms"])  # Already checked against the compiled model.
    for body in root.iter("body"):
        for g in body.findall("geom"):
            if g.get("name") not in active:
                body.remove(g)
            else:
                g.attrib.pop("material", None)
    keep = {g.get("mesh") for g in root.find("worldbody").iter("geom")}
    assets = root.find("asset")
    for item in list(assets):
        if item.tag != "mesh" or item.get("name") not in keep:
            assets.remove(item)
    probe = ET.SubElement(root.find("worldbody"), "body", name="probe")
    ET.SubElement(probe, "freejoint")
    ET.SubElement(
        probe,
        "inertial",
        pos="0 0 0",
        mass=".3",
        diaginertia="1.728e-5 1.728e-5 1.728e-5",
    )
    ET.SubElement(probe, "geom", type="sphere", size=".012", mass=".3", name="probe")
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    assert m.nbody == 70 and m.ngeom == 639

    def touch(pos):
        d.body("probe").xfrc_applied[:] = 0
        d.qpos[-7:-4] = pos
        mj.mj_forward(m, d)
        return {m.geom(i).name for c in d.contact for i in c.geom}

    for rail in meta["cabin"]["rail_bodies"]:
        mj.mj_resetData(m, d)
        mj.mj_forward(m, d)
        target = rail + "_bar"
        assert target in touch(d.site(rail + "_center").xpos.copy()), target

    # Every feature must be pullable by force applied to the probe alone.
    for name in [*DRAWERS, *meta["cabin"]["mechanisms"]]:
        mj.mj_resetData(m, d)
        mj.mj_forward(m, d)
        direction = -d.body(name).xmat.reshape(3, 3)[:, 1]
        site = name + ("_right_grasp" if name in DRAWERS else "_grasp")
        contacts = touch(d.site(site).xpos - 0.024 * direction)
        assert not contacts, (name, contacts)
        d.body("probe").xfrc_applied[:3] = direction * 15
        mj.mj_step(m, d, nstep=50)
        j = m.body(name).jntadr[0]
        assert d.qpos[m.jnt_qposadr[j]] > 0.001 and not d.warning.number.any(), name

    # A wider probe samples the centre line, wall coverage and both open ports.
    # Recompile so MuJoCo also updates the broad-phase bounds.
    probe.find("geom").set("size", ".10")
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    for x in np.linspace(-0.1, 8.48, 180):
        assert not touch([x, 0, 0]), x
    for name in ("unity", "harmony"):
        p = d.site("destiny_port_" + name).xpos.copy()
        for a in np.arange(8) * np.pi / 4:
            hits = touch(p + [0, 0.70 * np.cos(a), 0.70 * np.sin(a)])
            assert any("_rim_" in s for s in hits), (name, a)
    for key, slot in slots.items():
        assert slot["body"] == "destiny_" + key.lower()
        direction = {"O": [0, 0, 1], "D": [0, 0, -1], "P": [0, 1, 0], "S": [0, -1, 0]}[
            key[4]
        ]
        x = 6.9 - (int(key[5]) - 1) * 1.066
        for dx in [-0.34, 0, 0.34]:
            for z in [-0.72, 0, 0.72]:
                start = (
                    np.array([x + dx, 0.0, 0.0]) + np.cross([1, 0, 0], direction) * z
                )
                assert any(
                    touch(start + r * np.array(direction))
                    for r in np.arange(0.45, 2.16, 0.08)
                ), (key, dx, z)


def sweep(m, d):
    """Check actual clearance, including neighbours rejected by contact masks."""
    mj.mj_resetData(m, d)
    mj.mj_forward(m, d)
    ids = np.flatnonzero(m.geom_contype | m.geom_conaffinity)

    def boxes():
        rotation = d.geom_xmat.reshape(-1, 3, 3)
        center = d.geom_xpos + (rotation @ m.geom_aabb[:, :3, None])[:, :, 0]
        radius = (np.abs(rotation) @ m.geom_aabb[:, 3:, None])[:, :, 0]
        return center, radius

    origins, radii = boxes()
    for j, body in enumerate(m.jnt_bodyid):
        moving = ids[m.geom_bodyid[ids] == body]
        others = ids[m.geom_bodyid[ids] != body]
        if m.body(body).name.startswith("destiny_melfi_"):
            # Its intentional internal contacts are covered by mechanics().
            others = np.array(
                [g for g in others if not m.geom(g).name.startswith("destiny_melfi_")]
            )
        for fraction in np.linspace(0, 1, 16):
            d.qpos[:] = 0
            d.qpos[j] = fraction * m.jnt_range[j, 1]
            mj.mj_forward(m, d)
            centers, extents = boxes()
            for a in moving:
                near = (
                    abs(centers[a] - origins[others]) < extents[a] + radii[others]
                ).all(axis=1)
                for b in others[near]:
                    distance = mj.mj_geomDistance(m, d, a, b, 0.001, None)
                    assert distance >= -0.0002, (
                        m.geom(a).name,
                        m.geom(b).name,
                        distance,
                    )


def check(path, ref, meta, origin, slots):
    assembled = path == STATION
    xml = ET.parse(path)
    check_defaults(xml)
    orig = ET.parse(model_path(None if assembled else "destiny"))
    new = {g.get("name"): g.attrib for g in xml.find("worldbody").iter("geom")}
    for g in orig.find("worldbody").iter("geom"):
        if g.get("name") not in meta["cabin"]["replaced"]:
            assert new[g.get("name")] == g.attrib
    m = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
    d = mj.MjData(m)
    assert m.njnt == m.nv == m.nq == 68 and m.nu == 0
    check_separation(m, meta, new, assembled)
    contact_layout(m, meta)
    assert not m.opt.gravity.any() and not (m.ncam or m.nlight)
    assert np.all(m.body_mass[m.jnt_bodyid] > 0) and np.all(
        m.body_inertia[m.jnt_bodyid] > 0
    )
    assert set(meta["joints"]) == {m.joint(i).name for i in range(m.njnt)}
    for name, r in meta["joints"].items():
        assert np.allclose(
            m.joint(name).range,
            np.array(r["range"]) * (np.pi / 180 if r["unit"] == "degrees" else 1),
        )
    forward(m, d)
    err = geometry(m, d, ref, meta, np.zeros(3) if assembled else origin, slots)
    sequence(m, d)
    mechanics(m, d)
    door_clearance(m, d)
    if not assembled:
        sweep(m, d)
        cabin_contacts(xml, meta, slots)
        print(
            "PASS: 68 joint sweeps, 44 probe pulls, 57 rails, 216 wall rays and two open ports"
        )
    print(
        path.name,
        m.njnt,
        "joints",
        m.nbody,
        "bodies",
        m.ngeom,
        "geoms, 638 active, 48 closing checks,",
        "max retained xyz error",
        err,
        flush=True,
    )


def main():
    if not __debug__:
        raise ValueError("Run without -O")
    os.chdir(ROOT)
    index = json.loads(CATALOG.read_bytes())
    manifest = json.loads(MANIFEST.read_bytes())
    assert manifest["fbx_sha256"] == index["source_sha256"] == FBX_SHA256
    origin = np.array(index["modules"]["destiny"]["origin_m"])
    with np.load(CACHE / "reference.npz") as ref:
        verify_index(index, manifest["slots"], ref, origin)
        for path in [MODULE, STATION]:
            check(path, ref, manifest["operations"], origin, manifest["slots"])
    print(
        "PASS: 24 slot partitions, S1 mesh split, motion, collision masks, interlocks and drawer limits"
    )


if __name__ == "__main__":
    main()
