# iva-assets

Modular ISS interior assets for intravehicular robotics. This repository builds a static MuJoCo 4.1 PBR assembly from the NASA ISS E internal FBX. Each of the 13 group roots uses its directory name in MJCF. The station root and all descendants within the groups keep their FBX names. The assembly preserves the FBX hierarchy, sibling order, axes and station origin. Each standalone module has its own [local origin and port frames](docs/iss-e.md#局部坐标与接口). All lengths use a uniform project scale of 0.1 metres per Blender import unit.

## Build from source

1. Install Blender 4.5 LTS and Conda. Make Blender available on PATH or set `BLENDER_EXE` to the executable.
2. Download [NASA ISS E (Internal)](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) and extract the single FBX to `raw/nasa/iss_e/`. The builder checks its [SHA-256](scripts/station.py).
3. Run the following commands from the repository root.

```sh
conda env create -f environment.yml
conda activate iva
python scripts/build_iss.py
```

The build invokes Blender, exports the meshes and original textures, writes 14 PBR models and validates all of them with MuJoCo. Use `python scripts/build_iss.py --blender "path/to/blender"` to select a specific executable.

| Output | Contents |
|---|---|
| `iss_e.xml` | Entire ISS E interior assembly |
| `modules/<name>/<name>.xml` | 12 individually loadable modules or facility groups |
| `shared/connectors/connectors.xml` | Nine independent connector rings |
| `build/iss_e/` | Local extraction cache, hierarchy CSV and validation reports |

## Body names

Use `model.body("destiny")` in either the full assembly or the standalone Destiny model. This replaces `model.body("US_Lab")`. The [group mapping](docs/iss-e.md#组成) covers all 13 groups. After building, `build/iss_e/hierarchy.csv` lists the FBX node IDs, original names, parents and corresponding MJCF names.

## Inspect

```sh
python scripts/view_iss.py
python scripts/view_iss.py --module destiny
python scripts/check_iss.py --render
```

The viewer and optional render checks use Filament with OpenGL. The viewer starts with an overview. Press `Home` or `0` to fit the visible model again. Drag with the left button to orbit, the right button to pan, or the middle button to zoom. The wheel also zooms. Hold Shift while dragging with the right button to move in the horizontal plane.

In the full station, press `I` to isolate the selected group or restore the assembly. Use `Tab` or `Shift+Tab` to cycle groups. The isolated overview fits each new group. Use the arrow keys (left/right) to enter and cycle interior presets. Press Esc to quit.

The viewer supplies its own free camera and headlight at runtime. The MJCF contains 38 invisible reference sites and no lights, cameras or joints. Contact is disabled. The Destiny interior spans about 8.383 m along X. This is a simulation scale for the pinned FBX. Flight hardware dimensions have not been independently calibrated.

The inputs, generated models, geometry, images and reports stay local. This independent project uses NASA source material. See [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). No NASA endorsement is implied.

[整站构建与验收](docs/iss-e.md) · [材质与转换边界](docs/pbr-and-bodies.md)
