# iva-assets

Build the [NASA ISS E interior](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) locally as MuJoCo models. The station includes 12 modules, nine connector rings and 248 labeled handrails. Use the reference models for geometry and segmentation, or the operations models for contact and manipulation.

| Model | Visual geoms | Collision geoms | Passive joints | Gravity (m/s²) |
|---|---:|---:|---:|---|
| `iss_e.xml` | 594 | 0 | 0 | MuJoCo default, (0, 0, −9.81) |
| `iss_e_operations.xml` | 1,530 | 1,602 | 68 | (0, 0, 0) |

Both models use metres and a fixed station frame. Only Destiny has moving equipment. Collisions, joint axes, masses and friction are simulation approximations. Some hatches are closed. See [passage limits](docs/station-contacts.md) and [Destiny mechanisms](modules/destiny/README.md).

## Build

Install Conda and Blender 4.5 LTS. Run from the repository root. The tested setup uses Blender 4.5.12, Python 3.12 and MuJoCo 4.1.0.

~~~sh
conda env create -f environment.yml
conda activate iva
python scripts/download_iss.py
python scripts/build_iss.py
~~~

The downloader reuses a valid FBX or ZIP in `raw/nasa/iss_e/`. Otherwise it fetches the NASA ZIP in chunks, retries interrupted requests and checks both the ZIP and FBX against pinned SHA-256 digests.

- **Offline** — Run `python scripts/download_iss.py --archive /path/to/ISS_E.zip` or place the single verified FBX in the cache.
- **Checksum mismatch** — Move the mismatched file out of the cache before retrying. The downloader leaves existing files intact.
- **Blender outside PATH** — Set `BLENDER_EXE` or pass `--blender /path/to/blender` to the builder.

The build validates both model families. Keep the generated XML and asset directories together. A source checkout contains the scripts and documentation. Downloads, derived models and reports stay local.

## Load

~~~python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss_e_operations.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
print(model.opt.gravity, data.site("destiny_handrail_aft_029_center").xpos)
~~~

| Local output | Contents |
|---|---|
| `modules/<name>/<name>.xml` and `<name>_operations.xml` | Standalone reference and contact models in the [module frame](docs/iss-e.md#局部坐标与接口) |
| `shared/connectors/` | Both ring models in the station frame |
| `iss_e.json`, `modules/<name>/handrails.json` | [Source names, visual geom mappings, instance IDs and grasp references](docs/iss-catalog.md) |
| `modules/destiny/racks.json` | 24 rack locations, source faces, inferred parts and joint ranges |
| `build/iss_e/` | Extraction cache, inspection hierarchy, 34 rack views and validation reports |

## Inspect

~~~sh
python scripts/view_iss.py
python scripts/view_iss.py --collisions --module kibo
python scripts/view_iss.py --operations
python scripts/segment_rails.py
~~~

The viewer uses Filament with OpenGL. Drag with the left button to orbit, right to pan, or middle to zoom. Press Home to fit, I to isolate and Tab or Shift+Tab to cycle modules. Use the arrow keys for presets. In Destiny, Space and Backspace step through mechanism poses. Add `--collisions` to see the contact shapes. The viewer fuses static bodies in memory. Use named sites for runtime queries.

Open `build/iss_e/handrails.html` to inspect the segmentation masks. The classic renderer may skip single-channel textures in its RGB previews. The masks use geometry IDs. Check PBR appearance in the Filament viewer.

To rerun validation with cached assets, run `python scripts/check_iss.py` and `python scripts/check_destiny.py`. Add `--render` to the first command to check 15 views. [Build checks](docs/iss-e.md) · [PBR conversion](docs/pbr-and-bodies.md) · [Contact tests](docs/station-contacts.md)

This independent project uses NASA source material. See [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). No NASA endorsement is implied.
