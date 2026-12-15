"""Check portable ISS models without the original FBX, Blender or build cache."""

import argparse
import hashlib
import xml.etree.ElementTree as ET
from contextlib import chdir
from pathlib import Path

import mujoco as mj
import numpy as np
from checks.mechanisms import check_joint_ranges, door_clearance, mechanics, sequence
from load_model import load_model
from station import GROUPS, ISS, model_path

# SHA-256 of sorted sha256sum lines with paths relative to iss/ and LF endings.
MANIFEST_SHA256 = "960817517bb2bf00e63ca59b464b332b2478eba184a3cd1f8a5fc1431f0711fa"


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


def check_asset(key):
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
    assert model.njnt == (68 if key in ("destiny", None) else 0)
    if model.njnt:
        check_joint_ranges(xml, model)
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
    parser.add_argument(
        "--exact",
        action="store_true",
        help="Require byte-identical XML, OBJ and PNG files",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    if args.exact:
        try:
            check_exact(args.directory)
        except (OSError, ValueError) as exc:
            parser.exit(1, f"Asset verification failed: {exc}\n")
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
