# iva-assets

Build the [NASA ISS E interior](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) locally as MuJoCo models. The station includes 12 modules, nine connector rings and 248 labeled handrails. [The assembled model](iss/README.md) uses metres, zero gravity and a fixed station frame. It has 1,530 visual geoms, 1,602 collision geoms and 68 passive joints, all in Destiny. Contact shapes, mechanics and inertial properties are simulation approximations. See [passage limits](docs/station-contacts.md) and [Destiny mechanisms](iss/modules/destiny/README.md).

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

The build checks the FBX before validating the assembled cabin and all 13 standalone models. Keep the generated XML and asset directories together. A source checkout contains the scripts and documentation. Downloads, derived models and reports stay local.

## Load

~~~python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss/interior.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
print(model.opt.gravity, data.site("destiny_handrail_aft_029_center").xpos)
~~~

Copy the entire `iss/` directory for the station or just one module folder for standalone use. Each module includes its own textures. The models have no Python package dependency. To pin this repository under another project, run `git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets` and build inside that directory.

## Select mechanisms

The optional [loader](scripts/load_model.py) compiles a copy of the model. By default it keeps all joints and fuses static bodies. Pass `fuse=False` to preserve body names. Use site and geom names after fusion.

~~~python
from scripts.load_model import load_model

path = "iss/interior.xml"
navigation = load_model(path, joints=[])
one_drawer = load_model(path, joints=["destiny_express_07_drawer_02_slide"])
one_dewar = load_model(path, joints=["destiny_melfi_tl_*"])
~~~

Omitted mechanisms stay at their initial pose. Keep interlocked parts together so the latch, door and trays can move in sequence. Unknown patterns raise an error.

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
