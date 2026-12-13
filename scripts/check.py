"""Check portable ISS models without the original FBX, Blender or build cache."""

import argparse
import xml.etree.ElementTree as ET
from contextlib import chdir
from pathlib import Path

import mujoco as mj
import numpy as np
from checks.mechanisms import door_clearance, mechanics, sequence
from load_model import load_model
from station import GROUPS, ISS, model_path


def check_asset(key):
    path = model_path(key, Path("."))
    for node in ET.parse(path).find("asset"):
        if file := node.get("file"):
            assert not Path(file).is_absolute(), file
            resource = (path.parent / file).resolve()
            assert resource.is_file() and resource.is_relative_to(
                path.parent.resolve()
            ), file
    model = mj.MjModel.from_xml_path(path.as_posix())
    assert not model.opt.gravity.any() and model.opt.timestep == 0.002
    assert model.njnt == (68 if key in ("destiny", None) else 0)
    labels = {}
    if model.nuser_geom:
        for i in np.flatnonzero(model.geom_user[:, 0]):
            g = model.geom(i)
            assert g.name.endswith("_visual") and not (g.contype[0] or g.conaffinity[0])
            labels[g.name] = model.geom_user[i, 0]
    if key is None:
        assert (model.nbody, model.ngeom, model.nsite) == (664, 3132, 359)
        assert len(labels) == 258 and set(labels.values()) == set(range(1, 249))
        data = mj.MjData(model)
        sequence(model, data)
        mechanics(model, data)
        door_clearance(model, data)
    return labels


def check_frozen(joints, count, labels):
    model = load_model("interior.xml", joints=joints)
    assert (model.nbody, model.njnt, model.ngeom, model.nsite) == (
        count + 1,
        count,
        3132,
        359,
    )
    assert np.count_nonzero(model.body_mass) == count
    assert np.count_nonzero(model.geom_contype | model.geom_conaffinity) == 1602
    assert all(model.geom(name).user[0] == value for name, value in labels.items())
    data = mj.MjData(model)
    mj.mj_step(model, data, nstep=10)
    assert not data.ncon and not data.warning.number.any()
    print(f"PASS: {count} joints, {model.nbody} bodies after fusion", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=ISS)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    with chdir(args.directory):
        paths = {model_path(k, Path(".")) for k in (*GROUPS, None)}
        assert set(Path(".").rglob("*.xml")) == paths, (
            "Unexpected set of ISS entry points"
        )
        standalone = {}
        for key in GROUPS:
            standalone.update(check_asset(key))
        labels = check_asset(None)
        assert labels == standalone
        print("PASS: 14 portable models, 248 handrails, Destiny mechanisms", flush=True)
        for joints, count in (
            ([], 0),
            ("destiny_express_07_drawer_02_slide", 1),
            ("destiny_melfi_tl_*", 6),
            (None, 68),
        ):
            check_frozen(joints, count, labels)


if __name__ == "__main__":
    main()
