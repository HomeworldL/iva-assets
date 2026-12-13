"""CPU microbenchmark for alternative static layouts. No assets are changed."""

import json
import os
import time
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from catalog import CATALOG, HIERARCHY
from station import CACHE, ROOT, reference_path


def compile_case(case, index):
    if case == "hierarchy":
        return mj.MjModel.from_xml_path(HIERARCHY.relative_to(ROOT).as_posix())
    tree = ET.parse(reference_path())
    tree.find("compiler").set("assetdir", "iss")
    bodies = {b.get("name"): b for b in tree.iter("body")}
    if case == "no_rail_sites":
        for rail in index["handrails"].values():
            owner = bodies[rail["body"]]
            owner.remove(owner.find(f"site[@name='{rail['site']}']"))
    elif case not in ("full", "full_repeat"):
        # Only change the compiler settings on an in-memory copy.
        tree.find("compiler").set("fusestatic", "true")
        keep = set(index["modules"])
        if case == "single":
            keep = {"iss_e"}
        elif case == "interactive":
            keep.update(index["racks"])
            keep.update(d for r in index["racks"].values() for d in r["drawers"])
            keep.update(
                n
                for n in index["nodes"]
                if "hatch" in n or ("_door" in n and "_express_" not in n)
            )
        elif case == "fused":
            keep.clear()
        else:
            assert case == "modules"
        for name in keep:
            bodies[name].set("fuse", "false")
    return mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))


def measure(case, index):
    model = compile_case(case, index)
    assert model.ngeom == len(index["geoms"]) and model.nv == model.njnt == 0
    expected = {
        "full": (571, 286),
        "full_repeat": (571, 286),
        "hierarchy": (323, 286),
        "no_rail_sites": (571, 38),
        "interactive": (97, 286),
        "modules": (14, 286),
        "single": (2, 286),
        "fused": (1, 286),
    }
    assert (model.nbody, model.nsite) == expected[case], case
    data = mj.MjData(model)
    mj.mj_step(model, data, nstep=500)
    # Verify rail lookups survive runtime fusion, including the module-only case.
    if case == "modules":
        for record in index["handrails"].values():
            body = data.body(record["module"])
            center = body.xpos + body.xmat.reshape(3, 3) @ record["center_m"]
            assert np.linalg.norm(center - record["station_center_m"]) < 3e-9
    for name, record in index["handrails"].items():
        for geom in record["geoms"]:
            model.geom(geom)
        if case != "no_rail_sites":
            site = data.site(record["site"])
            assert np.linalg.norm(site.xpos - record["station_center_m"]) < 3e-9
        if case in ("full", "full_repeat", "no_rail_sites"):
            assert (
                np.linalg.norm(data.body(name).xpos - record["station_center_m"]) < 3e-9
            )
    samples = []
    for _ in range(15):
        start = time.perf_counter_ns()
        mj.mj_step(model, data, nstep=2000)
        samples.append((time.perf_counter_ns() - start) / 2e6)
    result = {
        "nbody": model.nbody,
        "nsite": model.nsite,
        "median_us": float(np.median(samples)),
        "samples_us": samples,
    }
    print(case, model.nbody, model.nsite, round(result["median_us"], 3), flush=True)
    return result


def main():
    os.chdir(ROOT)
    index = json.loads(CATALOG.read_bytes())
    results = {
        name: measure(name, index)
        for name in (
            "full",
            "no_rail_sites",
            "interactive",
            "modules",
            "single",
            "fused",
            "hierarchy",
            "full_repeat",
        )
    }
    report = {"mujoco": mj.__version__, "steps_per_sample": 2000, "results": results}
    (CACHE / "static-benchmark.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
