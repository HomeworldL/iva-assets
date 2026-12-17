"""Validate the complete station contact model and the passive Destiny mechanisms."""

import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from builder.collisions.destiny.source import PART
from builder.common.geometry import unpack
from builder.common.mjcf import VISUAL, check_defaults
from builder.mechanisms.destiny.config import (
    BRIC_TRAYS,
    DRAWERS,
    ER,
    MSG_OBSTRUCTED,
    MSRR,
    MSRR_STROKE,
    PANEL_CATCHES,
    msrr_latches,
)
from checks.collisions import verify_ids, verify_station
from checks.handrails import check_handrails
from checks.motion import (
    CLEAR_TRAVEL,
    OBSTRUCTED,
    QUADS,
    corners,
    door_clearance,
    forward,
    mechanics,
    sequence,
)
from checks.probe import probe_model
from station import ROOT, model_path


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
    assert len(result) == 26
    # Fixed shell and sliding front must exactly cover each original BRIC tile.
    for tray in BRIC_TRAYS:
        fixed = tray.removesuffix("_tray") + "_visual"
        key = m.mesh(m.geom(fixed).dataid[0]).name
        result[key] = moments(corners(m, d, fixed, offset)) + moments(
            corners(m, d, tray + "_fascia_visual", offset)
        )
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


def check_separation(m, meta, geoms, assembled):
    """Verify the visual and collision sets partition the compiled scene."""
    active = (m.geom_contype | m.geom_conaffinity) != 0
    visible = np.array(
        [geoms[m.geom(i).name]["class"] == VISUAL for i in range(m.ngeom)]
    )
    assert visible.sum() == (1869 if assembled else 1412)
    assert np.array_equal(visible, ~active)
    assert np.array_equal(m.geom_group == 3, active)
    assert np.all(m.geom_matid[active] == -1) and np.all(m.geom_rgba[active, 3] == 0)
    assert np.all(m.geom_matid[visible] >= 0)
    pairs = meta["paired_visuals"]
    assert len(pairs) == len(set(pairs.values())) == 481
    for collision, visual in pairs.items():
        a, b = m.geom(collision).id, m.geom(visual).id
        assert active[a] and visible[b]
        for field in (m.geom_bodyid, m.geom_type, m.geom_pos, m.geom_quat, m.geom_size):
            assert np.array_equal(field[a], field[b]), collision


def contact_layout(m, meta):
    """Check compiled masks by the contacts they permit, independent of bit order."""
    ids = np.flatnonzero(m.geom_contype | m.geom_conaffinity)
    local = np.array([m.geom(i).name.startswith("destiny_") for i in ids])
    assert np.all(m.geom_contype[ids[~local]] == 0)
    assert np.all(m.geom_conaffinity[ids[~local]] == 1)
    ids = ids[local]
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
    expected.update(
        f"{drawer}_{side}_{part}"
        for drawer in DRAWERS
        for side in ("left", "right")
        for part in (
            "head",
            "hub",
            "latch_0",
            "latch_1",
            "shank_0",
            "shank_1",
            "fork_0_0",
            "fork_0_1",
            "fork_1_0",
            "fork_1_1",
        )
    )
    pairs, locks, hulls = set(), set(), set()
    cevis = [n for n in names if n.startswith("destiny_cevis_")]
    assert len(cevis) == 45
    pairs.update(
        (a, b) for a in cevis for b in expected if b.startswith(OBSTRUCTED + "_")
    )
    pairs.update((a, b + "_case") for a in cevis for b in MSRR)
    pairs.update(
        tuple(sorted((part, screen)))
        for part in names
        if part.startswith(MSG_OBSTRUCTED + "_")
        for screen in names
        if screen.startswith("destiny_msg_")
    )
    for drawer in DRAWERS:
        for side in ("left", "right"):
            tag = f"{drawer}_{side}"
            lock = (tag + "_keeper", tag + "_pin")
            pairs.add(lock)
            locks.update(lock)
            expected.update(lock)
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
        n
        for n in names
        if n.startswith(("destiny_melfi_", *(d + "_" for d in DRAWERS)))
    } == expected
    assert len(meta["cabin"]["rail_bodies"]) == 57
    for name in meta["cabin"]["rail_bodies"]:
        expected.update(
            name + "_" + part
            for part in (
                "bar",
                "support_0",
                "support_1",
                "support_0_base",
                "support_1_base",
            )
        )
    site_names = {m.site(i).name for i in range(m.nsite)}
    geom_names = {m.geom(i).name for i in range(m.ngeom)}
    for name in meta["cabin"]["mechanisms"]:
        parts = ("case",)
        if name in PANEL_CATCHES:
            for latch in msrr_latches(name):
                for suffix in ("_bolt", "_keeper", "_ramp"):
                    locks.add(latch + suffix)
                    expected.add(latch + suffix)
                # Shared bits across spatially separated doors. The swept
                # clearance test also checks other doors' strikes.
                index = latch.rsplit("_", 1)[1]
                for panel, (_, points) in PANEL_CATCHES.items():
                    if int(index) <= len(points):
                        for end in ("_keeper", "_ramp"):
                            stop = f"{panel}_latch_{index}{end}"
                            pairs.add(tuple(sorted((latch + "_bolt", stop))))
                expected.update(
                    latch + "_" + part for part in ("plate", "rib_0", "rib_1", "thumb")
                )
                assert m.site(latch + "_grasp").bodyid[0] == m.body(latch).id
        if name.startswith("destiny_express_11b_generic_locker_"):
            parts = ("case", "left_stud", "left_knob", "right_stud", "right_knob")
        if not name.startswith("destiny_lab1s2_bin_"):
            for part in ("grip", "post_0", "post_1"):
                assert name + "_" + part not in geom_names
                assert name + "_" + part + "_visual" not in geom_names
            assert name + "_grasp" not in site_names
        else:
            parts = (
                "case",
                *(
                    f"{part}_{i}"
                    for i in (0, 1)
                    for part in ("grip", "head", "hub", "post")
                ),
            )
        expected.update(name + "_" + part for part in parts)
    assert expected <= set(names), expected - set(names)
    assert len(ids) == 1325, len(ids)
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


def equipment_rays(m, d):
    """Check screen depth, the open space under P5 and MELFI frame corners."""
    origin = d.body("destiny").xpos

    def check(start, side, tag, tolerance):
        depths = []
        gid = np.zeros(1, np.int32)
        for group in (0, 3):
            mask = np.zeros(6, np.uint8)
            mask[group] = 1
            depth = mj.mj_ray(m, d, start, np.array([0.0, side, 0.0]), mask, 1, -1, gid)
            assert depth > 0, (tag, group)
            depths.append(depth)
        name = m.geom(gid[0]).name
        assert (
            name.startswith("destiny_" + tag) and abs(depths[0] - depths[1]) < tolerance
        ), (name, tag, depths)

    for x, z, side, tag in (
        (4.755, 0.095, 1, "cevis_strut_5"),
        (4.725, 0.375, 1, "cevis_strap_"),
        (2.705, 0.165, 1, "p5_screen"),
        (2.675, 0.445, 1, "p5_monitor_1"),
        (2.675, -0.105, 1, "lab1p5_front"),
        (2.675, 0.165, -1, "s5_screen"),
        (2.675, 0.515, -1, "s5_screen_0"),
        (2.935, 0.505, -1, "s5_screen_1"),
        (5.585, -0.225, -1, "msg_screen_0"),
        (6.345, 0.185, -1, "msg_screen_1"),
    ):
        check(origin + [x, 0, z], side, tag, 0.012)
    for q in QUADS:
        center = d.body("destiny_melfi_" + q).xpos
        check(center + [0.165, 1.1, 0.165], -1, "lab1s1_rim_", 0.002)


def check_open_bays(m, d):
    """Check for invisible walls across the ER02 double and ER01 single bay."""
    mj.mj_resetData(m, d)
    forward(m, d)
    active = m.geom_group == 3
    alpha = m.geom_rgba[active, 3].copy()
    try:
        m.geom_rgba[active, 3] = 1
        equipment_rays(m, d)
        for rack, x, z, half_height in [
            ("02", -0.241, 0.338, 0.23),
            ("01", 0.241, -0.207, 0.1),
        ]:
            body = d.body("destiny_express_" + rack)
            frame = body.xmat.reshape(3, 3)
            for dx in (-0.21, 0, 0.21):
                for dz in np.linspace(-half_height, half_height, 5):
                    start = body.xpos + frame @ [x + dx, -0.1, z + dz]
                    for group in (0, 3):
                        mask = np.zeros(6, np.uint8)
                        mask[group] = 1
                        gid = np.zeros(1, np.int32)
                        depth = (
                            mj.mj_ray(m, d, start, frame[:, 1].copy(), mask, 1, -1, gid)
                            - 0.1
                        )
                        assert abs(depth - 0.421) < 0.001, (
                            rack,
                            dx,
                            dz,
                            group,
                            depth,
                            gid,
                        )
    finally:
        m.geom_rgba[active, 3] = alpha


def cabin_contacts(xml, meta, slots):
    """Probe the generated shapes with a default-mask body after static fusion."""
    m, d, touch = probe_model(xml, 0.012, mass=0.3)
    assert m.nbody == 99 and m.ngeom == 1326

    for rail in meta["cabin"]["rail_bodies"]:
        mj.mj_resetData(m, d)
        mj.mj_forward(m, d)
        target = rail + "_bar"
        assert target in touch(d.site(rail + "_center").xpos.copy()), target

    # Probe the drawer and tray handles. Locker knobs are loaded in mechanics().
    bins = [
        n for n in meta["cabin"]["mechanisms"] if n.startswith("destiny_lab1s2_bin_")
    ]
    assert len(bins) == 4
    for name in [*DRAWERS, *BRIC_TRAYS, *bins]:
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
    m, d, touch = probe_model(xml, 0.1, mass=0.3)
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
        name = m.body(body).name
        drawer = name.removesuffix("_release").removesuffix("_bolts")
        if drawer in DRAWERS:
            # Include child hardware in the drawer sweep. Only same-drawer
            # telescoping interfaces and internal stops are allowed to overlap.
            if name == drawer:
                moving = np.array(
                    [g for g in ids if m.body(m.geom_bodyid[g]).name.startswith(drawer)]
                )
            others = np.array(
                [g for g in others if not m.geom(g).name.startswith(drawer + "_")]
            )
        door = name.split("_latch_")[0]
        if door in PANEL_CATCHES:
            # The plate, sliding tab and hidden lock overlap by design.
            # Sweep the complete released assembly against the rest of the cabin.
            own = {g for g in ids if m.geom(g).name.startswith(door + "_")}
            if name == door:
                moving = np.array(
                    [
                        g
                        for g in sorted(own)
                        if not m.geom(g).name.endswith(("_keeper", "_ramp"))
                    ]
                )
            others = np.array([g for g in others if g not in own])
        if name.startswith("destiny_melfi_"):
            # Its intentional internal contacts are covered by mechanics().
            others = np.array(
                [g for g in others if not m.geom(g).name.startswith("destiny_melfi_")]
            )
        for fraction in np.linspace(0, 1, 16):
            d.qpos[:] = 0
            d.qpos[j] = fraction * m.jnt_range[j, 1]
            if name in DRAWERS:
                for suffix in ("_release_slide", "_bolts_slide"):
                    d.joint(name + suffix).qpos[0] = 0.009
            if name in PANEL_CATCHES:
                for latch in msrr_latches(name):
                    d.joint(latch + "_slide").qpos[0] = MSRR_STROKE
            if name in CLEAR_TRAVEL:
                d.qpos[j] = fraction * CLEAR_TRAVEL[name]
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


def check_joint_ranges(xml, model):
    """MJCF and compiled limits must agree in metres and radians."""
    hinge_degrees = {
        "iva_msrr_door": 80,
        "iva_locker": 90,
        "iva_melfi_door": 90,
        "iva_melfi_latch": 120,
    }
    for node in xml.find("worldbody").iter("joint"):
        name = node.get("name")
        limits = model.joint(name).range
        np.testing.assert_array_equal(
            limits, np.fromstring(node.get("range"), sep=" "), err_msg=name
        )
        if node.get("class") == "iva_msrr_latch":
            assert node.get("type") == "slide"
            np.testing.assert_array_equal(limits, [0, MSRR_STROKE])
        if node.get("type") == "hinge":
            expected = (
                np.pi
                if name.removesuffix("_hinge") in MSRR
                else np.deg2rad(hinge_degrees[node.get("class")])
            )
            np.testing.assert_allclose(
                limits, [0, expected], rtol=0, atol=1e-12, err_msg=name
            )


def check(key, stage, visuals, ref, meta, origin, slots, index, render):
    path = model_path(key, stage)
    assembled = key is None
    xml = ET.parse(path)
    check_defaults(xml)
    orig = visuals[key]
    new = {g.get("name"): g.attrib for g in xml.find("worldbody").iter("geom")}
    contacts = [
        n for n, g in new.items() if n.startswith("destiny_") and g["class"] != VISUAL
    ]
    meta["contact_geoms"] = contacts
    meta["paired_visuals"] = {
        n: n + "_visual"
        for n in contacts
        if n + "_visual" in new and n + "_visual" not in index["geoms"]
    }
    for g in orig.iter("geom"):
        if g.get("name") not in meta["cabin"]["replaced"]:
            assert new[g.get("name")] == g.attrib
    m = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
    d = mj.MjData(m)
    verify_ids(m, index, None if assembled else "destiny")
    assert m.njnt == m.nv == m.nq == 97 and m.nu == 0 and m.neq == 8
    check_separation(m, meta, new, assembled)
    contact_layout(m, meta)
    assert not m.opt.gravity.any() and m.opt.timestep == 0.002
    assert not (m.ncam or m.nlight)
    assert set(np.flatnonzero(m.body_mass)) == set(m.jnt_bodyid)
    assert np.all(m.geom_condim == 3)
    internal = np.array(
        [
            m.geom(i).name.startswith("destiny_express_")
            and m.geom(i).name.endswith(("_pin", "_keeper"))
            for i in range(m.ngeom)
        ]
    )
    assert internal.sum() == 32
    bolts = np.array(
        [
            m.geom(i).name.startswith("destiny_lab1")
            and m.geom(i).name.endswith("_bolt")
            for i in range(m.ngeom)
        ]
    )
    assert bolts.sum() == 24 and np.all(m.geom_priority[bolts] == 1)
    stiff = internal | bolts
    assert np.allclose(m.geom_friction[bolts], [0.03, 0.001, 0.0001])
    assert np.allclose(m.geom_friction[~stiff], [1, 0.005, 0.0001])
    assert np.allclose(m.geom_solref[~stiff], [0.02, 1])
    assert np.allclose(m.geom_solimp[~stiff], [0.9, 0.95, 0.001, 0.5, 2])
    assert np.allclose(m.geom_friction[internal], [0.08, 0.001, 0.0001])
    assert np.allclose(m.geom_solref[stiff], [0.004, 1])
    assert np.allclose(m.geom_solimp[stiff], [0.98, 0.999, 0.001, 0.5, 2])
    assert np.all(m.body_mass[m.jnt_bodyid] > 0) and np.all(
        m.body_inertia[m.jnt_bodyid] > 0
    )
    check_joint_ranges(xml, m)
    forward(m, d)
    check_handrails(m, d)
    err = geometry(m, d, ref, meta, np.zeros(3) if assembled else origin, slots)
    check_open_bays(m, d)
    sequence(m, d)
    mechanics(m, d)
    door_clearance(m, d)
    if assembled:
        verify_station(xml, m, index, stage, visuals)
        if render:
            from view import render_views

            # Clearance checks intentionally end in contact. Render the home pose.
            mj.mj_resetData(m, d)
            forward(m, d)
            render_views(m, d)
    else:
        sweep(m, d)
        cabin_contacts(xml, meta, slots)
        print(
            "PASS: 97 joint sweeps, 14 probe pulls, 57 rails, 216 wall rays and two open ports"
        )
    print(
        path.name,
        m.njnt,
        "joints",
        m.nbody,
        "bodies",
        m.ngeom,
        "geoms,",
        np.count_nonzero(m.geom_contype | m.geom_conaffinity),
        "active, 37 closing checks,",
        "max retained xyz error",
        err,
        flush=True,
    )


def verify_models(stage, visuals, index, slots, meta, ref, render):
    origin = np.array(index["modules"]["destiny"]["origin_m"])
    verify_index(index, slots, ref, origin)
    for key in ("destiny", None):
        check(key, stage, visuals, ref, meta, origin, slots, index, render)
    print(
        "PASS: 24 slot partitions, S1 mesh split, motion, collision masks, interlocks and drawer limits"
    )
