<h1 align="center"><img src="docs/media/iva-assets.svg" width="100%" alt="IVA Assets · ISS interiors for robot simulation"></h1>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#modules">Modules</a> ·
  <a href="#destiny-in-motion">Mechanisms</a> ·
  <a href="#integration">Integration</a> ·
  <a href="#verification">Verification</a> ·
  <a href="#license-and-credits">License</a>
</p>

[![Panoramic view of the assembled ISS E interior in MuJoCo](docs/media/station.webp)](docs/media/station.webp)

**IVA Assets** turns the [NASA ISS E interior](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) into MuJoCo scenes for navigation, grasping and mobile manipulation. Explore **12 modules**, locate **248 handrails** or operate **97 passive joints** in Destiny. Bring your own robot and task code.

## Quickstart

The checkout includes the station, 12 modules and nine connector rings as MJCF and OBJ files. Handrails and movable rack parts are already separated. To add the textures, run this command from the repository root with Python 3.12. Only the standard library is needed for this step.

```sh
python scripts/download.py
```

The [downloader](scripts/download.py) fetches the NASA ISS E archive, verifies the archive and FBX by SHA-256 and caches the source in `raw/nasa/iss_e/`. For offline setup, use `python scripts/download.py --archive /path/to/ISS_E.zip`.

The script fills missing PNGs and **replaces modified textures** with the originals embedded in the FBX. It leaves matching textures, XML and OBJ files untouched.

You can now [load the station](#integration) from `iss/interior.xml` with MuJoCo 4.1.0. Blender is only needed to rebuild the geometry.

### Inspect the station

The viewer and physics checks use the project environment.

```sh
conda env create -f environment.yml
conda activate iva
python scripts/check.py --exact
python scripts/view.py
```

Drag with the left mouse button to orbit, right to pan or middle to zoom. **Home** fits the view. In the station viewer, **I** isolates a module and **Tab** or **Shift+Tab** cycles through modules.

Press **V** for visuals (default), **C** for collisions or **B** for a 50/50 overlay. Switching preserves the camera and selected module. Choose one startup flag from `--visual`, `--collisions` and `--overlay` (alias `--叠加`). These controls work in station, module and mechanism views. Source racks (`--rack`) only have visuals.

```sh
python scripts/view.py --module destiny --overlay
python scripts/view.py --module cupola --collisions
python scripts/view.py --operations
python scripts/segment_rails.py
```

Use **Space** and **Backspace** to step through [Destiny mechanisms](iss/modules/destiny/README.md). Open `reports/handrails.html` for instance masks. Inspect materials in the Filament viewer because the mask renderer may omit some texture channels.

## Modules

Select a module name for its guide or an image for the full view.

| [Destiny](iss/modules/destiny/README.md) | [Kibo](iss/modules/kibo/README.md) | [Columbus](iss/modules/columbus/README.md) |
|:---:|:---:|:---:|
| [![Laboratory aisle looking toward Harmony](docs/media/modules/destiny.webp)](docs/media/modules/destiny.webp) | [![Blue handrails along the Japanese laboratory](docs/media/modules/kibo.webp)](docs/media/modules/kibo.webp) | [![Equipment racks around the central aisle](docs/media/modules/columbus.webp)](docs/media/modules/columbus.webp) |

| [Unity](iss/modules/unity/README.md) | [Harmony](iss/modules/harmony/README.md) | [Tranquility](iss/modules/tranquility/README.md) |
|:---:|:---:|:---:|
| [![Axial passage and side hatches](docs/media/modules/unity.webp)](docs/media/modules/unity.webp) | [![Crew compartments along the corridor](docs/media/modules/harmony.webp)](docs/media/modules/harmony.webp) | [![Passage beside fixed equipment](docs/media/modules/tranquility.webp)](docs/media/modules/tranquility.webp) |

| [JLP](iss/modules/jlp/README.md) | [PMM](iss/modules/pmm/README.md) | [BEAM](iss/modules/beam/README.md) |
|:---:|:---:|:---:|
| [![Japanese logistics module lined with storage racks](docs/media/modules/jlp.webp)](docs/media/modules/jlp.webp) | [![Storage racks and a narrow end passage](docs/media/modules/pmm.webp)](docs/media/modules/pmm.webp) | [![Lined walls and a flexible duct](docs/media/modules/beam.webp)](docs/media/modules/beam.webp) |

| [Cupola](iss/modules/cupola/README.md) | [Airlock](iss/modules/airlock/README.md) | [Bishop](iss/modules/bishop/README.md) |
|:---:|:---:|:---:|
| [![Six side windows and a central window](docs/media/modules/cupola.webp)](docs/media/modules/cupola.webp) | [![Crew airlock and closed outer hatch](docs/media/modules/airlock.webp)](docs/media/modules/airlock.webp) | [![Round end wall of the commercial airlock](docs/media/modules/bishop.webp)](docs/media/modules/bishop.webp) |

### Destiny in motion

| EXPRESS 07 · Sliding drawer | MELFI · Latch, door and tray |
|:---:|:---:|
| [![EXPRESS 07 drawer extending and retracting](docs/media/er07.webp)](docs/media/er07.webp) | [![MELFI latch rotating, door folding down and tray sliding out](docs/media/melfi.webp)](docs/media/melfi.webp) |

These previews drive joints through preset poses. The [Destiny guide](iss/modules/destiny/README.md) covers controls, travel limits and contact-based interlocks.

### Station map

![Cabin connections. Kibo to JLP and the Bishop entrance are blocked. Ring 008 has no second module.](docs/media/passages.svg)

Fixed doors block **Kibo–JLP** and **Tranquility–Bishop**. Ring **008** ends at a closed Harmony hatch. The three dashed connections use estimated interfaces without separate rings. Clearance depends on your robot. The model covers the interior only. See the [connector guide](iss/connectors/README.md) for ring IDs and interface frames.

## Integration

Load `iss/interior.xml` for the station or `iss/modules/<name>/<name>.xml` for a single module. For local use, keep the `iss/` tree or the module folder together with its meshes and textures. No project-specific Python package or JSON index is required.

```python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss/interior.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
print(data.site("destiny_handrail_aft_029_center").xpos)
```

- **Frames** — The station is fixed with zero gravity and a 2 ms timestep. Lengths are in metres. Assembly translates each module root without rotating its axes.
- **Angles** — All MJCF files declare `<compiler angle="radian">`. When merging with a robot scene that uses radians, copy `euler` and hinge `range` values directly without further conversion. Slide ranges are in metres.
- **Handrails** — In the station, `model.geom_user[:, 0]` stores instance IDs 1–248. Zero means unlabeled. Each rail has a `_center` site, a bar and two supports. Each `_bar` uses a convex hull of the source grip. Each support has two boxes, e.g. `_support_0` and `_support_0_base`. Use the site for the grip frame since MuJoCo recentres mesh geoms. In Cupola two visual geoms share each rail ID.
- **Mounting** — Slotted guides use paired lips, while Kibo has solid ribs. In the overlay, orange marks handrails and teal marks rack guides. End frames, angled mounts and the Cupola window supports follow the local structure.
- **Contact** — The station has 1,869 visual and 3,117 collision geoms. Use `contype="1" conaffinity="1"` for external contact geoms. Collision shapes, limits and inertial properties are simulation estimates.

### Remove joints by module or rack

The [loader](scripts/load_model.py) removes joints in memory and fixes their bodies at the initial pose. Visuals, contacts and sites remain. Pass `fuse=False` to preserve body names. Use either `remove_joints` to exclude a selection or `joints` to keep only that selection. Both work with `prepare_model` before compilation.

```python
from scripts.load_model import load_model

model = load_model("iss/interior.xml", remove_joints=["destiny:O1", "destiny:O3"])
# 84 joints and 6 equalities remain
```

| Argument | Remaining joints | Remaining equalities |
|---|---:|---:|
| Omitted | 97 | 8 |
| `remove_joints="all"` or `joints=[]` | 0 | 0 |
| `remove_joints="destiny"` | 0 | 0 |
| `remove_joints="destiny:O3"` | 90 | 8 |
| `joints="destiny:O3"` | 7 | 0 |
| `joints=["destiny:O1", "destiny:P6"]` | 15 | 2 |
| `joints="destiny_express_07_drawer_02_slide"` | 3 | 1 |
| `joints="destiny_lab1o3_door_01_hinge"` | 4 | 0 |
| `joints="destiny_melfi_tl_*"` | 6 | 0 |

All moving joints are currently in Destiny. Module and rack selectors are case insensitive. Use `destiny:O1` for either the station or the standalone module. Fixed bays such as O5 are valid empty selections. Unknown bays raise an error. Each entry below is the number of joints in that rack.

| Destiny | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| O overhead | 6 | 6 | 7 | 7 | 0 | 0 |
| P port | 0 | 7 | 0 | 8 | 0 | 9 |
| D deck | 0 | 0 | 0 | 0 | 0 | 10 |
| S starboard | 24 | 4 | 0 | 0 | 0 | 9 |

Joint names and shell patterns still work. Selecting a T-tab or its hinge selects the entire leaf. Each EXPRESS drawer includes its linkage and equality. Use a wildcard for a complete MELFI compartment.

```bash
python scripts/load_model.py --names
python scripts/view.py --remove-joints all
python scripts/view.py --module destiny --remove-joints destiny:O1 destiny:O3
python scripts/view.py --operations --keep-joints destiny:P6
```

To pin a revision as a Git submodule, run both commands from the parent project.

```sh
git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets
python assets/iva_assets/scripts/download.py
```

From the parent project, load `assets/iva_assets/iss/interior.xml`.

## Verification

Run `python scripts/check.py` on a local build or `python scripts/check.py ../export/iss` on a copy that includes `assembly.json`. The script checks assembly consistency before loading the station and 13 standalone models in MuJoCo. Add `--exact` to require the pinned SHA-256 manifest for all 14 XML, 664 OBJ and 151 PNG files.

### Assemble the station from standalone XML files

The [assembler](scripts/assemble.py) reads the 12 module XML files, `iss/connectors/connectors.xml` and [assembly.json](iss/assembly.json). It updates only `iss/interior.xml` and uses only the Python standard library. Downstream applications still load the station XML directly.

```sh
python scripts/assemble.py
python scripts/assemble.py --check
```

Keep each module root at its local origin. The order and poses in `assembly.json` place the modules in the station, with `pos` in metres and `quat` in `w x y z` order. Reassemble after editing a module or pose. The read-only `--check` rebuilds in memory and returns a nonzero status on any byte difference. Both commands accept an asset directory, for example `python scripts/assemble.py --check ../export/iss`.

### Rebuild from the original FBX

To reproduce the reference build, complete the quickstart and activate the `iva` environment. Put Blender 4.5 LTS on PATH or set `BLENDER_EXE` to its executable. The reference build used Blender 4.5.12, Python 3.12.16 and MuJoCo 4.1.0.

The [builder](scripts/build.py) starts from the cached FBX and publishes only the selected stage. Every output contains standalone modules, connector rings, meshes, textures, placements and the assembled station. The first three stages have no joints and live in the ignored `build/` directory.

| Build command | Result | Station entry point |
|---|---|---|
| `python scripts/build.py --stage visual` | Original visuals with unsplit handrails and no collisions | `build/visual/interior.xml` |
| `python scripts/build.py --stage collisions` | Add fixed cabin contacts, equipment, tracks and closed fronts | `build/collisions/interior.xml` |
| `python scripts/build.py --stage handrails` | Split rails and add grip hulls, support contacts and grasp sites | `build/handrails/interior.xml` |
| `python scripts/build.py --stage mechanisms` | Replace closed fronts and add moving parts, joints and interlocks | `iss/interior.xml` |

The two rigid contact stages cover 37 drawer, door and lid openings in Destiny. The full build checks each replacement's shape, dimensions and home pose. Pass the same stage to the viewer. Omit `--module destiny` to inspect the station.

```sh
python scripts/view.py --stage visual --module destiny
python scripts/view.py --stage collisions --module destiny --collisions
python scripts/view.py --stage handrails --module destiny --overlay
python scripts/assemble.py --check build/handrails
```

Omitting `--stage` runs the full build and overwrites XML, OBJ, textures and `assembly.json` under `iss/`. Make lasting changes in the corresponding [builder modules](scripts/builder/README.md).

```sh
python scripts/build.py
python scripts/check.py --exact
git diff --stat -- iss/
```

| Build option | Local output |
|---|---|
| `python scripts/build.py --render` | 15 Filament views in `reports/renders/` |
| `python scripts/build.py --keep-intermediate` | Source mappings and rack inspections in `reports/source/`. Then try `python scripts/view.py --rack destiny_express_01`. |

For earlier stages, `--keep-intermediate` writes to `reports/source/<stage>/`. Pass the same `--stage` when opening a rack preview.

## License and credits

The [MIT License](LICENSE) covers original code, configuration, documentation text, the passage map and contributor-authored simulation definitions. Retain the copyright and permission notices when distributing copies or substantial portions. See [NOTICE](NOTICE) for the scope and exclusions.

NASA supplied the [ISS E geometry and textures](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/). The MIT grant excludes NASA and third-party material, the renders and animations, and IVA branding. Before sharing a built model or reusing media, check the [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) and any third-party terms.

The panorama uses extra lighting for presentation only. This project is independent of NASA. No endorsement is implied.

---

<p align="center">
  <a href="docs/media/iva.png"><img src="docs/media/iva.png" width="96" alt="IVA series mascot gripping a handrail"></a><br>
  <strong>IVA Robotics</strong> · <a href="docs/media/iva.svg">Series icon</a> · <a href="docs/media/iva.png">Mascot</a>
</p>
