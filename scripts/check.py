"""Check portable ISS models without the original FBX, Blender or build cache."""

import argparse
import hashlib
import xml.etree.ElementTree as ET
from contextlib import chdir
from pathlib import Path

import mujoco as mj
import numpy as np
from assemble import regenerate
from checks import mechanisms, motion
from checks.handrails import check_handrails
from checks.motion import QUADS, door_clearance, forward
from load_model import load_model
from station import GROUPS, ISS, model_path

# SHA-256 of sorted sha256sum lines with paths relative to iss/ and LF endings.
MANIFEST_SHA256 = "960817517bb2bf00e63ca59b464b332b2478eba184a3cd1f8a5fc1431f0711fa"


# The published models retain the original 68-joint layout.
ER = "destiny_express_07"
DRAWERS = {
    ER + "_drawer_01": 0.20,
    ER + "_drawer_02": 0.36,
    "destiny_express_01_drawer_02": 0.36,
    "destiny_express_02_drawer_01": 0.36,
    "destiny_express_06_drawer": 0.36,
}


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


def check_joint_ranges(xml, model):
    """MJCF and compiled limits must agree in metres and radians."""
    hinge_degrees = {"iva_panel": 80, "iva_melfi_door": 90, "iva_melfi_latch": 120}
    for node in xml.find("worldbody").iter("joint"):
        name = node.get("name")
        limits = model.joint(name).range
        np.testing.assert_array_equal(
            limits, np.fromstring(node.get("range"), sep=" "), err_msg=name
        )
        if node.get("type") == "hinge":
            expected = np.deg2rad(hinge_degrees[node.get("class")])
            np.testing.assert_allclose(
                limits, [0, expected], rtol=0, atol=1e-12, err_msg=name
            )


def check_exact(root):
    paths = sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in {".xml", ".obj", ".png"}
    )
    manifest = hashlib.sha256()
    for name in paths:
        with (root / name).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        manifest.update(f"{digest}  {name}\n".encode())
    if manifest.hexdigest() != MANIFEST_SHA256:
        raise ValueError(
            f"Unexpected ISS manifest for {len(paths)} assets: {manifest.hexdigest()} "
            f"(expected {MANIFEST_SHA256})"
        )
    print(f"PASS: {len(paths)} assets match the reference SHA-256 manifest", flush=True)


def check_asset(key, rebuilt):
    path = model_path(key, Path("."))
    xml = ET.parse(path)
    assert xml.find("compiler").get("angle") == "radian", path
    for node in xml.find("asset"):
        if file := node.get("file"):
            assert not Path(file).is_absolute(), file
            resource = (path.parent / file).resolve()
            assert resource.is_file() and resource.is_relative_to(
                path.parent.resolve()
            ), file
    model = mj.MjModel.from_xml_path(path.as_posix())
    assert not model.opt.gravity.any() and model.opt.timestep == 0.002
    expected = 97 if rebuilt else 68
    assert model.njnt == (expected if key in ("destiny", None) else 0)
    if model.njnt:
        if rebuilt:
            mechanisms.check_joint_ranges(xml, model)
        else:
            check_joint_ranges(xml, model)
    if rebuilt and model.nuser_geom:
        check_handrails(model, mj.MjData(model))
    labels = {}
    if model.nuser_geom:
        for i in np.flatnonzero(model.geom_user[:, 0]):
            g = model.geom(i)
            assert g.name.endswith("_visual") and not (g.contype[0] or g.conaffinity[0])
            labels[g.name] = model.geom_user[i, 0]
    if key is None:
        counts = (694, 4986, 376) if rebuilt else (664, 3132, 359)
        assert (model.nbody, model.ngeom, model.nsite) == counts
        assert len(labels) == 258 and set(labels.values()) == set(range(1, 249))
        data = mj.MjData(model)
        if rebuilt:
            mechanisms.check_open_bays(model, data)
            motion.sequence(model, data)
            motion.mechanics(model, data)
        else:
            sequence(model, data)
            mechanics(model, data)
        door_clearance(model, data)
    return labels


def check_frozen(joints, count, labels, rebuilt):
    model = load_model("interior.xml", joints=joints)
    assert (model.nbody, model.njnt, model.ngeom, model.nsite) == (
        count + 1,
        count,
        4986 if rebuilt else 3132,
        376 if rebuilt else 359,
    )
    assert np.count_nonzero(model.body_mass) == count
    assert np.count_nonzero(model.geom_contype | model.geom_conaffinity) == (
        3117 if rebuilt else 1602
    )
    assert all(model.geom(name).user[0] == value for name, value in labels.items())
    data = mj.MjData(model)
    mj.mj_step(model, data, nstep=10)
    assert not data.ncon and not data.warning.number.any()
    print(f"PASS: {count} joints, {model.nbody} bodies after fusion", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=ISS)
    parser.add_argument(
        "--exact",
        action="store_true",
        help="Require byte-identical XML, OBJ and PNG files",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    try:
        regenerate(args.directory, check=True)
        print(
            "PASS: interior.xml matches the standalone models and assembly.json",
            flush=True,
        )
        if args.exact:
            check_exact(args.directory)
    except (ET.ParseError, OSError, ValueError) as exc:
        parser.exit(1, f"Asset verification failed: {exc}\n")
    with chdir(args.directory):
        paths = {model_path(k, Path(".")) for k in (*GROUPS, None)}
        assert set(Path(".").rglob("*.xml")) == paths, (
            "Unexpected set of ISS entry points"
        )
        rebuilt = ET.parse("interior.xml").find("equality") is not None
        standalone = {}
        for key in GROUPS:
            standalone.update(check_asset(key, rebuilt))
        labels = check_asset(None, rebuilt)
        assert labels == standalone
        print("PASS: 14 portable models, 248 handrails, Destiny mechanisms", flush=True)
        for joints, count in (
            ([], 0),
            ("destiny_express_07_drawer_02_slide", 3 if rebuilt else 1),
            ("destiny_melfi_tl_*", 6),
            (None, 97 if rebuilt else 68),
        ):
            check_frozen(joints, count, labels, rebuilt)


if __name__ == "__main__":
    main()
