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

**IVA Assets** turns the [NASA ISS E interior](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) into MuJoCo scenes for navigation, grasping and mobile manipulation. Explore **12 modules**, locate **248 handrails** or operate **68 passive joints** in Destiny. Bring your own robot and task code.

## Quickstart

Install Conda and Blender 4.5 LTS. Put Blender on your PATH or set `BLENDER_EXE` to its executable. Run these commands from the repository root. We tested Blender 4.5.12, Python 3.12 and MuJoCo 4.1.0.

```sh
conda env create -f environment.yml
conda activate iva
python scripts/download.py
python scripts/build.py
python scripts/view.py
```

The [downloader](scripts/download.py) verifies SHA-256 checksums and caches NASA files in `raw/nasa/iss_e/`. If you already have the archive, run `python scripts/download.py --archive /path/to/ISS_E.zip` instead of the download command. The checkout contains scripts and documentation. Source data, generated models and reports stay local.

Drag with the left mouse button to orbit, right to pan or middle to zoom. **Home** fits the view. In the station viewer, **I** isolates a module and **Tab** or **Shift+Tab** cycles through modules.

```sh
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
- **Handrails** — In the station, `model.geom_user[:, 0]` stores instance IDs 1–248. Zero means unlabeled. Each rail has a `_center` site, a bar and two support collision shapes. In Cupola two visual geoms share each rail ID.
- **Contact** — The station has 1,530 visual and 1,602 collision geoms. Use `contype="1" conaffinity="1"` for external contact geoms. Collision shapes, limits and inertial properties are simulation estimates.

The optional [loader](scripts/load_model.py) freezes unselected joints at their initial poses and fuses static bodies in memory. This example keeps only the right EXPRESS 07 drawer active.

```python
from scripts.load_model import load_model

model = load_model("iss/interior.xml", joints=["destiny_express_07_drawer_02_slide"])
```

| `joints` argument | Movable joints |
|---|---|
| `[]` | None, for navigation |
| `["destiny_express_07_drawer_02_slide"]` | One drawer |
| `["destiny_melfi_tl_*"]` | Six joints for the upper-left MELFI door, latch and trays |
| Omitted | All 68 passive joints |

Keep each interlocked mechanism together. Query geoms and sites by name after fusion or pass `fuse=False` to preserve body names.

To pin a revision in another project, run `git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets` and build inside that directory.

## Verification

Run `python scripts/check.py` on a local build or `python scripts/check.py ../export/iss` on a copy. The checks load the station and 13 standalone models without Blender or the FBX.

| Build option | Local output |
|---|---|
| `python scripts/build.py --render` | 15 Filament views in `reports/renders/` |
| `python scripts/build.py --keep-intermediate` | Source mappings and rack inspections in `reports/source/`. Then try `python scripts/view.py --rack destiny_express_01`. |

## License and credits

The [MIT License](LICENSE) covers original code, configuration, documentation text, the passage map and contributor-authored simulation definitions. Retain the copyright and permission notices when distributing copies or substantial portions. See [NOTICE](NOTICE) for the scope and exclusions.

NASA supplied the [ISS E geometry and textures](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/). The MIT grant excludes NASA and third-party material, the renders and animations, and IVA branding. Before sharing a built model or reusing media, check the [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) and any third-party terms. A downstream project can run the downloader and builder locally.

The panorama uses extra lighting for presentation only. This project is independent of NASA. No endorsement is implied.

---

<p align="center">
  <a href="docs/media/iva.png"><img src="docs/media/iva.png" width="96" alt="IVA series mascot gripping a handrail"></a><br>
  <strong>IVA Robotics</strong> · <a href="docs/media/iva.svg">Series icon</a> · <a href="docs/media/iva.png">Mascot</a>
</p>
