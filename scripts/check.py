"""Check portable ISS models without the original FBX, Blender or build cache."""

import argparse
import hashlib
import xml.etree.ElementTree as ET
from contextlib import chdir
from pathlib import Path

import mujoco as mj
import numpy as np
from assemble import regenerate
from checks.handrails import check_handrails
from checks.mechanisms import check_joint_ranges, check_open_bays
from checks.motion import door_clearance, mechanics, sequence
from load_model import joint_inventory, load_model, prepare_model
from station import GROUPS, ISS, model_path

# SHA-256 of sorted sha256sum lines with paths relative to iss/ and LF endings.
MANIFEST_SHA256 = "69acbbda5d78513380e97b52c7bf5c2deee8bd1e52c56cafd7e56ea5bc158c9a"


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
    assert model.njnt == (97 if key in ("destiny", None) else 0)
    if model.njnt:
        check_joint_ranges(xml, model)
    if model.nuser_geom:
        check_handrails(model, mj.MjData(model))
    labels = {}
    if model.nuser_geom:
        for i in np.flatnonzero(model.geom_user[:, 0]):
            g = model.geom(i)
            assert g.name.endswith("_visual") and not (g.contype[0] or g.conaffinity[0])
            labels[g.name] = model.geom_user[i, 0]
    if key is None:
        assert (model.nbody, model.ngeom, model.nsite) == (694, 4986, 376)
        assert len(labels) == 258 and set(labels.values()) == set(range(1, 249))
        data = mj.MjData(model)
        check_open_bays(model, data)
        sequence(model, data)
        mechanics(model, data)
        door_clearance(model, data)
    return labels


def check_scopes():
    """Each Destiny joint belongs to one rack, including detached equipment."""
    path = Path("interior.xml")
    inventory = joint_inventory(path)
    racks = {key: names for key, names in inventory.items() if ":" in key}
    counts = {
        "o": [6, 6, 7, 7, 0, 0],
        "p": [0, 7, 0, 8, 0, 9],
        "s": [24, 4, 0, 0, 0, 9],
        "d": [0, 0, 0, 0, 0, 10],
    }
    assert {key: len(names) for key, names in racks.items()} == {
        f"destiny:{side}{i}": n
        for side, row in counts.items()
        for i, n in enumerate(row, 1)
    }
    assert sorted(j for names in racks.values() for j in names) == inventory["destiny"]
    assert joint_inventory("modules/destiny/destiny.xml") == {
        "destiny": inventory["destiny"],
        **racks,
    }
    for scope in ("all", *inventory):
        spec = prepare_model(path, remove_joints=scope)
        removed = inventory["destiny" if scope == "all" else scope.lower()]
        assert {j.name for j in spec.joints} == set(inventory["destiny"]) - set(removed)
        assert len(spec.equalities) == 8 - sum(
            n.endswith("_bolts_slide") for n in removed
        )
    for selectors in ("destiny:O7", ["all", "destiny:O7"], ["destiny:O7", "all"]):
        with np.testing.assert_raises_regex(ValueError, "Unknown ISS rack"):
            prepare_model(path, remove_joints=selectors)
    with np.testing.assert_raises_regex(ValueError, "Specify either"):
        prepare_model(path, joints=[], remove_joints="all")
    print("PASS: module and rack joint selectors", flush=True)


def check_frozen(joints, count, labels, *, remove_joints=None, links=None):
    model = load_model("interior.xml", joints=joints, remove_joints=remove_joints)
    assert (model.nbody, model.njnt, model.ngeom, model.nsite) == (
        count + 1,
        count,
        4986,
        376,
    )
    if links is None:
        links = (
            8
            if joints is None
            else int(count == 3 and joints.startswith("destiny_express_"))
        )
    assert model.neq == links
    assert np.count_nonzero(model.body_mass) == count
    assert np.count_nonzero(model.geom_contype | model.geom_conaffinity) == 3117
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
        standalone = {}
        for key in GROUPS:
            standalone.update(check_asset(key))
        labels = check_asset(None)
        assert labels == standalone
        print("PASS: 14 portable models, 248 handrails, Destiny mechanisms", flush=True)
        check_scopes()
        check_frozen(
            None, 84, labels, remove_joints=["destiny:O1", "destiny:o3"], links=6
        )
        check_frozen("destiny:P6", 9, labels, links=0)
        for joints, count in (
            ([], 0),
            ("destiny_express_07_drawer_02_slide", 3),
            ("destiny_express_07_drawer_01_release_slide", 3),
            ("destiny_express_01_drawer_02_slide", 3),
            ("destiny_lab1o3_door_01_hinge", 4),
            ("destiny_lab1o3_door_02_latch_1_slide", 3),
            ("destiny_melfi_tl_*", 6),
            ("destiny_express_01_sams_release_slide", 3),
            ("destiny_express_06_bric_led_tray_slide", 1),
            (None, 97),
        ):
            check_frozen(joints, count, labels)


if __name__ == "__main__":
    main()
