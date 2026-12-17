"""Build and validate the complete ISS E PBR assembly from the original FBX."""

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from assemble import LAYOUT, assemble, from_modules, save_layout
from builder import handrails
from builder.collisions import build_cabins
from builder.common.mjcf import fmt, save, write_defaults
from builder.mechanisms import build_mechanisms
from builder.source.catalog import catalog, source_children
from builder.source.export import export_racks, export_visuals
from builder.source.frames import build_frames, measure_frames
from builder.source.names import SOURCE_ROOT, body_names
from checks.collisions import fixed_contacts
from checks.mechanisms import verify_models
from checks.source import SourceAudit, check_source, verify_source
from checks.stages import front_poses, verify_fronts, verify_static
from station import (
    FBX_SHA256,
    GROUPS,
    ROOT,
    STAGES,
    model_path,
    source_reports,
    stage_root,
)


def layout_from_fbx(scene, origins):
    slugs = {name: slug for slug, name in GROUPS.items()}
    return [
        {"name": slugs[group], "pos": fmt(origins[slugs[group]]), "quat": "1 0 0 0"}
        for group, record in scene["nodes"].items()
        if record["parent"] == SOURCE_ROOT
    ]


def blender_executable(explicit):
    requested = explicit or os.environ.get("BLENDER_EXE")
    if requested:
        found = shutil.which(requested)
        if found:
            return str(Path(found).resolve())
        raise FileNotFoundError(f"Cannot find Blender executable: {requested}")
    found = shutil.which("blender")
    if found:
        return found
    if sys.platform == "win32":
        for base in (
            os.environ.get("ProgramFiles"),
            Path(ROOT.anchor) / "Program Files",
        ):
            if base:
                candidate = Path(base) / "Blender Foundation/Blender 4.5/blender.exe"
                if candidate.is_file():
                    return str(candidate)
    raise FileNotFoundError(
        "Install Blender 4.5 or pass --blender PATH to its executable"
    )


def publish(work, models, output):
    # Publish only files referenced by the final models. Source-only cabinet
    # meshes stay in the scratch directory with the extraction.
    stage = work / "iss"
    resources = {stage / LAYOUT}
    for key, root in models.items():
        folder = model_path(key, stage).parent
        for item in root.find("asset"):
            if item.get("file"):
                path = folder / item.get("file")
                assert (
                    path.resolve().is_relative_to(folder.resolve()) and path.is_file()
                ), path
                resources.add(path)
    for path in [*sorted(resources), *(model_path(key, stage) for key in models)]:
        dest = output / path.relative_to(stage)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)


def build(work, inspect=False, render=False, target="mechanisms"):
    output = stage_root(target)
    stage = work / "iss"
    print("visual     Exporting the original FBX hierarchy and materials", flush=True)
    scene = json.loads((work / "source.json").read_bytes())
    assert scene["sha256"] == FBX_SHA256
    with np.load(work / "reference.npz") as archive:
        arrays = dict(archive)
    children = source_children(scene)
    names = body_names(scene)
    origins, sites = measure_frames(scene, arrays)
    index = catalog(scene, children, names, origins)
    models, frames = {}, {}
    for key in GROUPS:
        models[key], frames[key] = build_frames(
            key, scene, children, origins[key], sites[key], names
        )
    layout = layout_from_fbx(scene, origins)

    with_rails = target in ("handrails", "mechanisms")
    rack_visuals = {} if inspect else None
    for key, doc in models.items():
        export_visuals(work, doc, frames[key], scene, arrays, index, rack_visuals)
    original = assemble(layout, models)
    checks = SourceAudit(scene, names)

    def audit(reference, hierarchy):
        if inspect:
            export_racks(reference, index, rack_visuals, work)
        verify_source(
            scene,
            arrays,
            origins,
            sites,
            index,
            models,
            reference,
            hierarchy,
            stage,
            checks,
            work if inspect else None,
        )
        visuals = {
            key: copy.deepcopy(doc.find("worldbody/body"))
            for key, doc in models.items()
        }
        visuals[None] = reference.find("worldbody/body")
        return visuals

    if not with_rails:
        visuals = audit(original, original)
    else:
        check_source(scene, original, stage, checks)
        del original

    if target != "visual":
        print(
            "collisions Fitting static cabins, equipment and closed fronts", flush=True
        )
        fixed = build_cabins(models, frames, index, arrays)

    if with_rails:
        print("handrails  Separating grips and seating supports by module", flush=True)
        hierarchy, rails = handrails.separate(
            work, models, frames, scene, arrays, index, rack_visuals, layout
        )
        visuals = audit(assemble(layout, models), hierarchy)

    if target != "visual":
        fixed.attach()
        if with_rails:
            rail_assets = handrails.fit(models, rails, index, arrays, fixed.guides)

    assert all(doc.find(".//joint") is None for doc in models.values())
    if target == "mechanisms":
        print("mechanisms Replacing closed fronts with Destiny hardware", flush=True)
        # Contact-only copies need the defaults for the newly added fixed geoms.
        write_defaults(models["destiny"])
        closed = front_poses(models["destiny"])
        fixed.remove_fronts()
        baseline = {key: fixed_contacts(doc) for key, doc in models.items()}
        slots, meta = build_mechanisms(
            models, stage, frames, arrays, fixed, rails, rail_assets
        )
        for key, doc in models.items():
            assert fixed_contacts(doc) == baseline[key], (
                f"{key} mechanisms changed fixed contacts"
            )
        if inspect:
            (work / "destiny-provenance.json").write_text(
                json.dumps(
                    {"slots": slots, "geometry": meta}, indent=2, allow_nan=False
                ),
                encoding="utf8",
            )

    print(f"Assembling and validating {target}", flush=True)
    save_layout(stage, layout)
    for key, doc in models.items():
        doc.insert(1, ET.Element("option", gravity="0 0 0"))
        write_defaults(doc)
        save(doc, model_path(key, stage))
    # Use exactly the same standalone files and assembly path as the CLI.
    models[None] = from_modules(stage)
    save(models[None], model_path(None, stage))
    if target == "mechanisms":
        verify_fronts(models["destiny"], closed)
        verify_models(stage, visuals, index, slots, meta, arrays, render)
    else:
        verify_static(stage, target, visuals, index, render)
    publish(work, models, output)
    print(f"Verified {len(models)} models. Entry point: {model_path(None, output)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage",
        choices=STAGES,
        default="mechanisms",
        help="stop at a stage in build/<stage>/ or publish mechanisms to iss/ (default)",
    )
    parser.add_argument(
        "--blender", help="Blender executable (also BLENDER_EXE or PATH)"
    )
    parser.add_argument("--render", action="store_true", help="check 15 Filament views")
    parser.add_argument(
        "--keep-intermediate",
        action="store_true",
        help="retain the FBX extraction, inspection models and reports in reports/source",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable validation")
    os.chdir(ROOT)
    if args.keep_intermediate:
        folder = source_reports(args.stage)
        folder.mkdir(parents=True, exist_ok=True)
        workspace = nullcontext(folder)
    else:
        workspace = TemporaryDirectory(dir=ROOT, prefix=".iss-")
    with workspace as folder:
        work = Path(folder)
        print("Reading NASA ISS E with Blender", flush=True)
        subprocess.run(
            [
                blender_executable(args.blender),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                "scripts/builder/source/extract.py",
                "--",
                str(work.relative_to(ROOT)),
            ],
            check=True,
        )
        build(work, args.keep_intermediate, args.render, args.stage)


if __name__ == "__main__":
    main()
