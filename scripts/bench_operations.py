"""Paired CPU timings for separate visual geoms or whole-station contacts."""

import argparse
import json
import time
import xml.etree.ElementTree as ET
from contextlib import chdir

import mujoco as mj
import numpy as np
from destiny import MANIFEST, MODULE, STATION
from mjcf_defaults import COLLISION
from station import CACHE

CASES = {
    "rest": (None, 0),
    "ER07": ("destiny_express_07_drawer_02_slide", 15),
    "MELFI": ("destiny_melfi_tl_door_hinge", 1),
    "P4": ("destiny_express_11b_generic_locker_03_door_hinge", 0.5),
    "O5": ("destiny_lab1o5_bin_07_slide", 4),
}
STEPS, REPEATS, SAMPLES = 250, 4, 20


def compile_pair(path, pairs, station_contacts=False):
    """Reconstruct either baseline in memory without modifying saved files."""
    tree = ET.parse(path)
    tree.find("compiler").set("fusestatic", "true")

    def compile_xml():
        with chdir(path.parent):
            return mj.MjModel.from_xml_string(
                ET.tostring(tree.getroot(), encoding="unicode")
            )

    split = compile_xml()
    if station_contacts:
        for body in tree.iter("body"):
            for geom in body.findall("geom"):
                if geom.get("class") == COLLISION and not geom.get("name").startswith(
                    "destiny_"
                ):
                    body.remove(geom)
        baseline = compile_xml()
        assert baseline.nbody == split.nbody == 69
        assert baseline.ngeom == 2168 and split.ngeom > baseline.ngeom
        return baseline, split
    for body in tree.iter("body"):
        geoms = {g.get("name"): g for g in body.findall("geom")}
        for name in pairs.keys() & geoms.keys():
            collision = geoms[name]
            visual = geoms[pairs[name]]
            # Keep the material and shape, taking the effective masks from MuJoCo.
            mask = split.geom(name)
            visual.set("name", name)
            visual.set("contype", str(mask.contype[0]))
            visual.set("conaffinity", str(mask.conaffinity[0]))
            body.remove(collision)
    shared = compile_xml()
    assert split.ngeom - shared.ngeom == len(pairs) == 287
    assert shared.nbody == split.nbody == 69

    def active(model):
        return {
            model.geom(i).name
            for i in np.flatnonzero(model.geom_contype | model.geom_conaffinity)
        }

    assert active(shared) == active(split)
    assert sum(n.startswith("destiny_") for n in active(split)) == 638
    return shared, split


def reset(model, data, case):
    mj.mj_resetData(model, data)
    joint, force = CASES[case]
    if joint:
        data.joint(joint).qfrc_applied[0] = force


def measure(models, case, labels):
    runs = [(m, mj.MjData(m)) for m in models]
    for m, d in runs:
        reset(m, d, case)
    # Warm up and check the full trajectory outside the timed section.
    for _ in range(STEPS):
        for m, d in runs:
            mj.mj_step(m, d)
        a, b = (d for _, d in runs)
        assert np.array_equal(a.qpos, b.qpos) and np.array_equal(a.qvel, b.qvel)
        assert a.ncon == b.ncon
    us = np.empty((SAMPLES, 2))
    for i in range(SAMPLES):
        for j in (1, 0) if i % 2 else (0, 1):
            m, d = runs[j]
            elapsed = 0
            for _ in range(REPEATS):
                reset(m, d, case)
                start = time.perf_counter_ns()
                mj.mj_step(m, d, nstep=STEPS)
                elapsed += time.perf_counter_ns() - start
                assert not d.warning.number.any()
            us[i, j] = elapsed / (1000 * STEPS * REPEATS)
    shared, split = np.median(us, axis=0)
    delta = 100 * (split / shared - 1)
    print(f"{case:6} {shared:.2f} -> {split:.2f} us/step ({delta:+.1f}%)", flush=True)
    return {
        labels[0]: float(shared),
        labels[1]: float(split),
        "change_pct": float(delta),
        "paired_samples_us": us.tolist(),
    }


def main():
    if not __debug__:
        raise ValueError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--station-contacts",
        action="store_true",
        help="compare contacts in Destiny alone vs all modules in the full assembly",
    )
    station_contacts = parser.parse_args().station_contacts
    pairs = json.loads(MANIFEST.read_bytes())["operations"]["paired_visuals"]
    report = {
        "mujoco": mj.__version__,
        "fusestatic": True,
        "steps": STEPS,
        "repeats": REPEATS,
        "samples": SAMPLES,
    }
    labels = (
        ("destiny_only_us", "all_modules_us")
        if station_contacts
        else ("shared_us", "split_us")
    )
    for path in (STATION,) if station_contacts else (MODULE, STATION):
        models = compile_pair(path, pairs, station_contacts)
        print(path.name, models[0].ngeom, "->", models[1].ngeom, flush=True)
        report[path.name] = {case: measure(models, case, labels) for case in CASES}
        del models
    output = (
        "station-contacts-benchmark.json"
        if station_contacts
        else "operations-benchmark.json"
    )
    (CACHE / output).write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
