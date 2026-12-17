"""Motion, latch and clearance checks shared by the builder and portable verifier."""

import mujoco as mj
import numpy as np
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

OBSTRUCTED = ER + "_drawer_01"
# Contact-free preview bounds for the simultaneous sweep. Test the actual
# physical stops under load separately, including each MSRR door.
CLEAR_TRAVEL = {
    OBSTRUCTED: 0.217,
    MSG_OBSTRUCTED: 0.0025,
    "destiny_lab1o3_door_01": np.deg2rad(67),
    "destiny_lab1o3_door_02": np.deg2rad(72),
}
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


def forward(m, d):
    mj.mj_forward(m, d)
    assert not d.ncon, [
        (m.geom(c.geom1).name, m.geom(c.geom2).name, c.dist) for c in d.contact
    ][:4]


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
            if "_latch_" in name or name.endswith(("_release_slide", "_bolts_slide"))
            else 1
            if name.endswith("_door_hinge") and name.startswith("destiny_melfi_")
            else 2
        )
        groups[group].append(i)
    assert list(map(len, groups)) == [44, 4, 49]
    # Simultaneous motion stops just before the first CEVIS or MSG contact.
    # Exercise the actual physical stop separately under load below.
    travel = m.jnt_range[:, 1].copy()
    for name, limit in CLEAR_TRAVEL.items():
        travel[m.body(name).jntadr[0]] = limit
    # Preserve the complete two-triangle BRIC front, including both ports.
    for tray in BRIC_TRAYS:
        front = m.geom(tray + "_fascia_visual")
        assert front.bodyid[0] == m.body(tray).id
        assert m.mesh_facenum[front.dataid[0]] == 2
        xyz = corners(m, d, front.name, 0)[:, :, :3] @ d.body(tray).xmat.reshape(3, 3)
        np.testing.assert_allclose(
            np.ptp(xyz, axis=(0, 1)), [0.481658, 0, 0.26925], atol=0.00001
        )
    for slot in ("o5", "p1", "s3", "s4", "d1", "d2", "d5"):
        prefix = "destiny_lab1" + slot
        assert m.geom(prefix + "_front").group[0] == 3
        assert not any(m.joint(i).name.startswith(prefix + "_") for i in range(m.njnt))

    def free_edge(door):
        leaf = d.body(door)
        return (
            leaf.xpos + leaf.xmat.reshape(3, 3)[:, 2] * m.geom(door + "_case").size[2]
        )

    lockers = [f"destiny_express_11b_generic_locker_{i:02d}_door" for i in range(1, 9)]
    edges = {door: free_edge(door) for door in lockers}
    starts = d.site_xpos.copy()
    for ids in groups:
        for t in np.linspace(0, 1, 41):
            d.qpos[ids] = t * travel[ids]
            forward(m, d)
    for tray in BRIC_TRAYS:
        sid = m.site(tray + "_grasp").id
        np.testing.assert_allclose(
            d.site_xpos[sid] - starts[sid],
            0.28 * d.xaxis[m.joint(tray + "_slide").id],
            atol=1e-6,
        )
    for number in range(1, 5):
        drawer = f"destiny_lab1s2_bin_{number:02d}"
        for i, suffix in enumerate(("_grasp", "_other_grasp")):
            assert m.geom(f"{drawer}_handle_{i}_visual").bodyid[0] == m.body(drawer).id
            site = m.site(drawer + suffix).id
            np.testing.assert_allclose(
                d.site_xpos[site], d.geom(f"{drawer}_grip_{i}").xpos, atol=1e-6
            )
            np.testing.assert_allclose(
                d.site_xpos[site] - starts[site],
                travel[m.joint(drawer + "_slide").id]
                * d.xaxis[m.joint(drawer + "_slide").id],
                atol=1e-6,
            )
    for drawer, limit in DRAWERS.items():
        for side in ["left", "right"]:
            sid = m.site(f"{drawer}_{side}_grasp").id
            handle = m.geom(f"{drawer}_{side}_handle")
            assert handle.type[0] == mj.mjtGeom.mjGEOM_BOX
            assert handle.bodyid[0] == m.body(drawer + "_release").id
            np.testing.assert_allclose(
                d.geom_xpos[handle.id], d.site_xpos[sid], atol=1e-9
            )
            j = m.joint(drawer + "_slide").id
            assert m.jnt_range[j, 1] == limit == 0.36
            direction = d.xaxis[j] * (travel[j] + 0.009)
            assert np.allclose(d.site_xpos[sid] - starts[sid], direction, atol=1e-6)
    for door in lockers:
        j = m.joint(door + "_hinge").id
        np.testing.assert_allclose(d.xaxis[j], [1, 0, 0], atol=1e-7)
        edge = free_edge(door)
        # The free edge ends 0.34 in above the offset pivot at 90 degrees.
        assert edges[door][2] > edge[2]
        assert abs(edge[2] - d.xanchor[j, 2] - 0.34 * 0.0254) < 1e-6
        assert edges[door][1] - edge[1] > 0.15
        np.testing.assert_allclose(
            d.body(door).xmat.reshape(3, 3)[:, 2], [0, -1, 0], atol=1e-7
        )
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
            d.qpos[ids] = t * travel[ids]
            forward(m, d)
    assert np.max(abs(d.site_xpos - starts)) < 1e-10


def check_linked_drawer(m, d, drawer):
    slide = d.joint(drawer + "_slide")
    release = d.joint(drawer + "_release_slide")
    pins = d.joint(drawer + "_bolts_slide")
    force = d.body(drawer + "_release").xfrc_applied

    def tug():
        slide.qfrc_applied[0] = 6
        mj.mj_step(m, d, nstep=300)
        assert abs(slide.qpos[0]) < 0.001
        assert {m.geom(g).name for c in d.contact for g in c.geom} == {
            f"{drawer}_{side}_{part}"
            for side in ("left", "right")
            for part in ("keeper", "pin")
        }
        slide.qfrc_applied[0] = 0

    tug()
    direction = d.xaxis[m.joint(drawer + "_slide").id].copy()
    force[:3] = 15 * direction
    mj.mj_step(m, d, nstep=750)
    if drawer == OBSTRUCTED:
        assert 0.217 < slide.qpos[0] < 0.229
        assert {m.geom(g).name for c in d.contact for g in c.geom} == {
            drawer + "_left_hub",
            "destiny_cevis_bike_part_4",
        }
    else:
        assert abs(slide.qpos[0] - m.joint(drawer + "_slide").range[1]) < 0.001
        assert abs(release.qpos[0] - 0.009) < 0.0005
    assert abs(pins.qpos[0] - release.qpos[0]) < 0.0001
    force[:3] = -15 * direction
    mj.mj_step(m, d, nstep=750)
    force[:3] = 0
    mj.mj_step(m, d, nstep=150)
    assert max(abs(j.qpos[0]) for j in (slide, release, pins)) < 0.0005
    tug()
    assert not d.warning.number.any()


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
    # Pull and push along the moving door normal at each P4 corner knob.
    # These doors start released. No direct joint torque or pose reset mid-cycle.
    for number in range(1, 9):
        door = f"destiny_express_11b_generic_locker_{number:02d}_door"
        for side in ("left", "right"):
            mj.mj_resetData(m, d)
            forward(m, d)
            site = d.site(f"{door}_{side}_grasp")
            leaf = d.body(door)
            np.testing.assert_allclose(
                site.xpos, d.geom(f"{door}_{side}_knob").xpos, atol=1e-7
            )
            for force, target in ((-4, np.pi / 2), (4, 0)):
                for _ in range(45):
                    d.qfrc_applied[:] = 0
                    mj.mj_applyFT(
                        m,
                        d,
                        force * leaf.xmat.reshape(3, 3)[:, 1],
                        np.zeros(3),
                        site.xpos,
                        leaf.id,
                        d.qfrc_applied,
                    )
                    mj.mj_step(m, d, nstep=10)
                assert abs(d.joint(door + "_hinge").qpos[0] - target) < 0.01, door
                assert not d.ncon and not d.warning.number.any()
    for number in range(1, 5):
        drawer = f"destiny_lab1s2_bin_{number:02d}"
        mj.mj_resetData(m, d)
        slide = d.joint(drawer + "_slide")
        slide.qfrc_applied[0] = 8
        mj.mj_step(m, d, nstep=650)
        if drawer == MSG_OBSTRUCTED:
            assert CLEAR_TRAVEL[drawer] < slide.qpos[0] < 0.003
            assert {m.geom(g).name for c in d.contact for g in c.geom} == {
                drawer + "_hub_0",
                "destiny_msg_arm_1",
            }
        else:
            assert abs(slide.qpos[0] - 0.23) < 0.001 and not d.ncon
        slide.qfrc_applied[0] = -8
        mj.mj_step(m, d, nstep=650)
        assert abs(slide.qpos[0]) < 0.001 and not d.warning.number.any()
    for door in PANEL_CATCHES:
        # Pull with one catch still engaged, testing every keeper separately.
        hinge = d.joint(door + "_hinge")
        catches = msrr_latches(door)
        slides = [d.joint(latch + "_slide") for latch in catches]

        def release(slide):
            slide.qfrc_applied[0] = 2
            mj.mj_step(m, d, nstep=150)
            slide.qfrc_applied[0] = 0
            mj.mj_step(m, d, nstep=300)
            assert abs(slide.qpos[0] - MSRR_STROKE) < 0.0002, slide.name

        for lock_id, locked in enumerate(catches):
            mj.mj_resetData(m, d)
            for i, slide in enumerate(slides):
                if i != lock_id:
                    release(slide)
            hinge.qfrc_applied[0] = 1
            mj.mj_step(m, d, nstep=250)
            assert 0 < hinge.qpos[0] < 0.006, locked
            assert {m.geom(g).name for c in d.contact for g in c.geom} == {
                locked + "_bolt",
                locked + "_keeper",
            }
        mj.mj_resetData(m, d)
        # A small nudge below the detent must not release a catch.
        slides[0].qfrc_applied[0] = 0.5
        mj.mj_step(m, d, nstep=150)
        slides[0].qfrc_applied[0] = 0
        mj.mj_step(m, d, nstep=300)
        assert abs(slides[0].qpos[0]) < 0.0002
        # No reset between cycles. Only door torque after the last release.
        for _ in range(2):
            for slide in slides:
                release(slide)
            assert all(abs(s.qpos[0] - MSRR_STROKE) < 0.0002 for s in slides)
            hinge.qfrc_applied[0] = 1
            mj.mj_step(m, d, nstep=820)
            if door in CLEAR_TRAVEL:
                clear = CLEAR_TRAVEL[door]
                assert clear < hinge.qpos[0] < clear + np.deg2rad(4), door
                assert {m.geom(g).name for c in d.contact for g in c.geom} == {
                    door + "_case",
                    "destiny_cevis_mount_part_16",
                }, door
            else:
                assert (
                    abs(hinge.qpos[0] - np.deg2rad(80)) < np.deg2rad(1) and not d.ncon
                ), door
            assert all(abs(s.qpos[0] - MSRR_STROKE) < 0.0002 for s in slides), door
            hinge.qfrc_applied[0] = -1
            mj.mj_step(m, d, nstep=940)
            hinge.qfrc_applied[0] = 0
            mj.mj_step(m, d, nstep=300)
            assert all(abs(s.qpos[0]) < 0.0002 for s in slides)
            hinge.qfrc_applied[0] = 2.2
            mj.mj_step(m, d, nstep=250)
            assert 0 < hinge.qpos[0] < 0.006, door
            assert {m.geom(g).name for c in d.contact for g in c.geom} == {
                latch + suffix for latch in catches for suffix in ("_bolt", "_keeper")
            }
            hinge.qfrc_applied[0] = 0
            mj.mj_step(m, d, nstep=250)
        if door not in MSRR:
            continue
        # Geometric check of the folded pose seen in ESA 2202_024. This is
        # not a path through the fixed bike mount in the assembled scene.
        mj.mj_resetData(m, d)
        hinge.qpos[0] = np.pi
        mj.mj_forward(m, d)
        other = next(n for n in MSRR if n != door)
        for a, b in ((door, other), (other, door)):
            for latch in msrr_latches(a):
                assert (
                    mj.mj_geomDistance(
                        m,
                        d,
                        m.geom(latch + "_thumb").id,
                        m.geom(b + "_case").id,
                        0.02,
                        None,
                    )
                    > 0.001
                )
    for tray in BRIC_TRAYS:
        mj.mj_resetData(m, d)
        slide = d.joint(tray + "_slide")
        for force, target in [(8, 0.28), (-8, 0)]:
            slide.qfrc_applied[0] = force
            mj.mj_step(m, d, nstep=500)
            assert abs(slide.qpos[0] - target) < 0.001 and not d.warning.number.any(), (
                tray
            )
    for drawer in DRAWERS:
        mj.mj_resetData(m, d)
        check_linked_drawer(m, d, drawer)
