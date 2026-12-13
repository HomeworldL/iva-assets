<h1 align="center"><img src="docs/media/iva-assets.svg" width="100%" alt="IVA Assets · ISS interiors for robot simulation"></h1>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#modules">Modules</a> ·
  <a href="#destiny-in-motion">Mechanisms</a> ·
  <a href="#integration">Integration</a> ·
  <a href="#verification">Verification</a>
</p>

[![Panoramic view of the assembled ISS E interior in MuJoCo](docs/media/station.webp)](docs/media/station.webp)

**IVA Assets** turns the [NASA ISS E interior](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) into MuJoCo scenes for navigation, grasping and mobile manipulation. Explore **12 modules**, locate **248 handrails** or operate **68 passive joints** in Destiny. Bring your own robot and task code.

## Quickstart

Install Conda and Blender 4.5 LTS. Run from the repository root with Blender on your PATH or set `BLENDER_EXE` to the executable. Tested with Blender 4.5.12, Python 3.12 and MuJoCo 4.1.0.

```sh
conda env create -f environment.yml
conda activate iva
python scripts/download.py
python scripts/build.py
python scripts/view.py
```

The checkout contains build scripts and documentation. The [downloader](scripts/download.py) verifies SHA-256 checksums and caches NASA files in `raw/nasa/iss_e/`. For an existing archive, run `python scripts/download.py --archive /path/to/ISS_E.zip`. Source files, generated models and reports stay local.

Drag with the left mouse button to orbit, right to pan or middle to zoom. **Home** fits the view. **I** isolates a module. **Tab** and **Shift+Tab** cycle through modules.

```sh
python scripts/view.py --module cupola --collisions
python scripts/view.py --operations
python scripts/segment_rails.py
```

Use **Space** and **Backspace** to step through [Destiny mechanisms](iss/modules/destiny/README.md). Open `reports/handrails.html` for instance masks. Use the Filament viewer to inspect materials, since the mask renderer may omit some texture channels.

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

These previews drive the joints through preset poses. See the [Destiny guide](iss/modules/destiny/README.md) for controls, travel limits and contact-based interlocks.

### Station map

![Cabin connections. Kibo to JLP and the Bishop entrance are blocked. Ring 008 has no second module.](docs/media/passages.svg)

The map reflects the modeled hatch positions. Fixed doors block **Kibo–JLP** and **Tranquility–Bishop**. Ring **008** ends at a closed Harmony hatch. The three dashed connections use estimated interfaces without separate rings. Clearance depends on your robot. The exterior is out of scope. See the [connector guide](iss/connectors/README.md) for ring IDs and interface frames.

## Integration

Load `iss/interior.xml` for the station or `iss/modules/<name>/<name>.xml` for a single cabin. Copy the entire `iss/` tree or the selected module folder with its meshes and textures. No project-specific Python package or JSON index is required.

```python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss/interior.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
print(data.site("destiny_handrail_aft_029_center").xpos)
```

- **Frames** — Metres, zero gravity, a 2 ms timestep and a fixed station. Module axes stay parallel to the station axes. Assembly adds a translation to each module root.
- **Handrails** — Read `model.geom_user[:, 0]` on the station for instance IDs 1–248. Zero means unlabeled. Each rail has a `_center` site, a bar and two support collision shapes. Cupola assigns the same ID to two visual geoms per rail.
- **Contact** — The station has 1,530 visual and 1,602 collision geoms. Use `contype="1" conaffinity="1"` on external contact geoms. Collision shapes, joint limits and inertial properties are simulation estimates.
- **Motion** — All 68 joints are passive and belong to Destiny. The optional [loader](scripts/load_model.py) freezes unselected joints at their initial pose and fuses static bodies in memory.

```python
from scripts.load_model import load_model

station = "iss/interior.xml"
navigation = load_model(station, joints=[])
drawer = load_model(station, joints=["destiny_express_07_drawer_02_slide"])
freezer = load_model(station, joints=["destiny_melfi_tl_*"])
```

Keep a MELFI door, latch and trays together for the interlock to work. Omit `joints` to keep all mechanisms. Query geoms and sites by name after fusion, or pass `fuse=False` to preserve the body hierarchy.

To pin the assets in another project, run `git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets` and build inside that directory.

## Verification

Run `python scripts/check.py` on a local build or `python scripts/check.py ../export/iss` on a copy. These checks load the station and 13 standalone models without Blender or the FBX.

| Build option | Local output |
|---|---|
| `python scripts/build.py --render` | 15 Filament views in `reports/renders/` |
| `python scripts/build.py --keep-intermediate` | Source mappings and rack inspections in `reports/source/`. Try `python scripts/view.py --rack destiny_express_01` afterwards. |

---

<p align="center">
  <a href="docs/media/iva.png"><img src="docs/media/iva.png" width="96" alt="IVA series mascot gripping a handrail"></a><br>
  <strong>IVA Robotics</strong> · <a href="docs/media/iva.svg">Series icon</a> · <a href="docs/media/iva.png">Mascot</a>
</p>

Interior geometry and textures originate from NASA ISS E. The panorama uses additional lighting for presentation only. The module views are MuJoCo renders of the converted interior. This independent project has no implied NASA endorsement. See [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/).
