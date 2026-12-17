"""Validate the saved, independently loadable pre-mechanism stages."""

import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from builder.common.mjcf import VISUAL, check_defaults
from checks.collisions import verify_ids, verify_station
from checks.handrails import check_handrails
from checks.probe import probe_model
from station import ROOT, model_path


def front_poses(root, names=None):
    """Compare closed panels in module coordinates even when their owners change."""
    model, data, _ = probe_model(ET.ElementTree(root), 0.004)
    suffix = "_closed_proxy"
    if names is None:
        names = {
            g.get("name").removesuffix(suffix)
            for g in root.find("worldbody").iter("geom")
            if g.get("name").endswith(suffix)
        }
        assert len(names) == 37
    else:
        assert not any(
            g.get("name").endswith(suffix) for g in root.find("worldbody").iter("geom")
        )
        suffix = ""
    poses = {}
    for name in names:
        i = model.geom(name + suffix).id
        poses[name] = np.r_[
            model.geom_type[i], model.geom_size[i], data.geom_xpos[i], data.geom_xmat[i]
        ]
    return poses


def verify_fronts(root, before):
    after = front_poses(root, before)
    for name, expected in before.items():
        np.testing.assert_allclose(
            after[name], expected, rtol=0, atol=1e-9, err_msg=name
        )


def verify_static(stage, target, visuals, index, render):
    path = model_path(None, stage)
    xml = ET.parse(path)
    check_defaults(xml)
    model = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
    assert model.njnt == model.nv == model.nu == model.neq == 0
    assert not model.body_mass.any() and not model.opt.gravity.any()
    assert len(index["handrails"]) == (248 if target == "handrails" else 0)
    verify_ids(model, index)
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    assert not data.ncon
    geoms = {g.get("name"): g.attrib for g in xml.find("worldbody").iter("geom")}
    for original in visuals[None].iter("geom"):
        assert geoms[original.get("name")] == original.attrib
    if target == "visual":
        assert not (model.geom_contype.any() or model.geom_conaffinity.any())
        assert all(g["class"] == VISUAL for g in geoms.values())
    else:
        fronts = [name for name in geoms if name.endswith("_closed_proxy")]
        assert len(fronts) == 37
        _, d, touch = probe_model(xml, 0.004)
        for name in fronts:
            assert name in touch(d.geom(name).xpos.copy()), name
        if target == "handrails":
            check_handrails(model, data)
        verify_station(xml, model, index, stage, visuals)
    print(
        f"PASS: {model.ngeom} geoms, {np.count_nonzero(model.geom_contype | model.geom_conaffinity)} contacts, zero joints"
    )
    if render:
        from view import render_views

        render_views(model, data)
