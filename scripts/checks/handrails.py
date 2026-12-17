"""Grip, support and guide contacts, including reachability along the rod."""

import mujoco as mj
import numpy as np
from checks.probe import probe_model


def check_handrails(m, d):
    """Follow both feet of every grip to static structure, ignoring contact masks."""
    mj.mj_forward(m, d)
    active = np.flatnonzero(m.geom_contype | m.geom_conaffinity)
    rails, guides, fixed = set(), set(), set()
    for i in active:
        name = m.geom(i).name
        if "_handrail_" in name:
            rails.add(i)
        elif "_guide_" in name:
            guides.add(i)
        elif m.body_weldid[m.geom_bodyid[i]] == 0:
            fixed.add(i)
    bars = {i for i in rails if m.geom(i).name.endswith("_bar")}
    assert len(rails) == 5 * len(bars)
    labels = set(m.geom_user[:, 0]) - {0} if m.nuser_geom else set()
    assert len(bars) == len(labels)

    # Reject gaps larger than 10 micrometres. Use AABBs only to prune queries.
    rot = d.geom_xmat.reshape(-1, 3, 3)
    center = d.geom_xpos + (rot @ m.geom_aabb[:, :3, None])[:, :, 0]
    radius = (np.abs(rot) @ m.geom_aabb[:, 3:, None])[:, :, 0]

    def joined(i, j):
        return mj.mj_geomDistance(m, d, i, j, 0.001, None) < 1e-5

    def contacts(i, candidates):
        near = np.flatnonzero(
            (abs(center - center[i]) <= radius + radius[i] + 1e-5).all(axis=1)
        )
        return {j for j in near if j in candidates and j != i and joined(i, j)}

    # A floating guide must not count as a backing surface. Some PMM
    # beams are anchored at the ends only, through transverse members.
    remaining = guides.copy()
    while remaining:
        attached = {i for i in remaining if contacts(i, fixed)}
        assert attached, [m.geom(i).name for i in remaining]
        remaining -= attached
        fixed.update(attached)

    def vertices(i):
        k = m.geom_dataid[i]
        start = m.mesh_vertadr[k]
        return (
            m.mesh_vert[start : start + m.mesh_vertnum[k]] @ rot[i].T + d.geom_xpos[i]
        )

    seated = 0
    # Feet on rack guides, counting both ends. Others land on the shell or other grips.
    expected = {
        "destiny": 102,
        "unity": 8,
        "harmony": 12,
        "kibo": 48,
        "columbus": 66,
        "tranquility": 28,
        "airlock": 20,
        "jlp": 8,
        "pmm": 80,
        "cupola": 0,
    }
    for bar in bars:
        name = m.geom(bar).name.removesuffix("_bar")
        assert m.geom_type[bar] == mj.mjtGeom.mjGEOM_MESH
        assert m.geom_dataid[bar] == m.mesh(name + "_hull").id
        visual = vertices(m.geom(name + "_visual").id)
        distances = np.linalg.norm(vertices(bar)[:, None] - visual, axis=2)
        assert distances.min(axis=1).max() < 5e-6, name
        for j in (0, 1):
            tag = name + f"_support_{j}"
            post, base = m.geom(tag).id, m.geom(tag + "_base").id
            for i in (post, base):
                assert m.geom_type[i] == mj.mjtGeom.mjGEOM_BOX
                assert m.geom_bodyid[i] == m.geom_bodyid[bar]
            assert joined(bar, post) and joined(post, base), tag
            mounts = contacts(base, fixed)
            if not mounts:
                # Four Destiny workstation grips sit on transverse grips.
                assert name in {
                    "destiny_handrail_aft_" + suffix
                    for suffix in ("009", "010", "013", "014")
                } and contacts(base, bars - {bar}), tag
            if mounts & guides:
                members = [m.geom(i).name for i in mounts & guides]
                if name.startswith("kibo_"):
                    assert len(members) == 1 and members[0].endswith("_rib"), tag
                else:
                    lips = [part for part in members if "_lip_" in part]
                    assert len(lips) == 2 and lips[0][:-1] == lips[1][:-1], tag
                seated += 1
    modules = {m.geom(i).name.split("_handrail_")[0] for i in bars}
    assert seated == sum(expected[key] for key in modules), seated


def verify_rails(xml, model, index):
    m, d, touch = probe_model(xml, 0.012)
    assert len(index["handrails"]) == 248
    for name, rail in index["handrails"].items():
        p = np.array(rail["station_center_m"])
        assert np.linalg.norm(p - d.site(name + "_center").xpos) < 1e-6
        for suffix in (
            "bar",
            "support_0",
            "support_1",
            "support_0_base",
            "support_1_base",
        ):
            n = name + "_" + suffix
            assert model.geom(n).bodyid[0] == model.body(name).id
            assert n in touch(d.geom(n).xpos.copy()), n
        assert touch(p) == {name + "_bar"}, (name, touch(p))
        axis = np.array(rail["axes"][0])
        for fraction in np.linspace(-0.36, 0.36, 9):
            hits = touch(p + fraction * rail["dims_m"][0] * axis)
            assert name + "_bar" in hits and all("_handrail_" in n for n in hits), (
                name,
                hits,
            )

    # A free sphere must retain velocity in a clear zero-gravity corridor.
    start = np.array(index["modules"]["unity"]["origin_m"])
    mj.mj_resetData(m, d)
    d.qpos[-7:-4] = start
    d.qvel[-6] = 0.1
    mj.mj_step(m, d, nstep=1000)
    assert np.allclose(d.qpos[-7:-4] - start, [0.2, 0, 0], atol=1e-10)
    assert np.allclose(d.qvel[-6:-3], [0.1, 0, 0]) and not d.warning.number.any()
