# iva-assets

Modular ISS interior assets for intravehicular robotics. This repository builds a static MuJoCo 4.1 PBR assembly from the NASA ISS E internal FBX. The station preserves the 322 FBX nodes under their original parents, with normalized names. The assembly adds 248 static handrail bodies in 10 modules, with 570 explicit bodies, 594 visual geoms and 286 transparent sites in total. The [catalog](docs/iss-catalog.md) records the full source hierarchy, handrail instances and rack membership. Each standalone module has its own [local origin and port frames](docs/iss-e.md#局部坐标与接口). All lengths use a uniform project scale of 0.1 metres per Blender import unit.

## Build from source

1. Install Blender 4.5 LTS and Conda. Make Blender available on PATH or set `BLENDER_EXE` to the executable.
2. Download [NASA ISS E (Internal)](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) and extract the single FBX to `raw/nasa/iss_e/`. The builder checks its [SHA-256](scripts/station.py).
3. Run the following commands from the repository root.

```sh
conda env create -f environment.yml
conda activate iva
python scripts/build_iss.py
```

The build invokes Blender, exports the meshes and original textures, writes 14 runtime models, a source-only body hierarchy for comparison and 34 rack views, then validates all of them with MuJoCo. Use `python scripts/build_iss.py --blender "path/to/blender"` to select a specific executable.

| Output | Contents |
|---|---|
| `iss_e.xml` | Entire ISS E interior assembly |
| `iss_e_operations.xml` | Whole station with 68 passive joints and 638 contact geoms in Destiny. Other modules remain visual only |
| `modules/destiny/destiny_operations.xml` | Standalone Destiny with 24 rack bays, 57 contact-enabled rails, open end ports and the same mechanisms |
| `modules/destiny/racks.json` | 24 rack positions, original face ranges, inferred parts and the 287 collision-to-visual name mappings in `operations.paired_visuals` |
| `modules/<name>/<name>.xml` | 12 individually loadable modules or facility groups |
| `shared/connectors/connectors.xml` | Nine independent connector rings |
| `modules/<name>/handrails.json` | Station-wide instance IDs, meshes, visual geoms, bodies, center sites, source faces and candidates awaiting review |
| `iss_e.json` | Machine-readable names, module frames, rack memberships and handrail geometry |
| `build/iss_e/hierarchy.xml` | Inspection assembly preserving all 322 source nodes with normalized names |
| `build/iss_e/racks/*.xml` | Separate visual models for 12 EXPRESS racks and 22 source rack sections |
| `build/iss_e/` | Local extraction cache, hierarchy CSV and validation reports |

## Names and lookup

Use `model.body("destiny_handrail_aft_029")`, `model.geom("destiny_handrail_aft_029_visual")` and `data.site("destiny_handrail_aft_029_center")` in both runtime models. Resolve runtime geom IDs by name. Instance masks use the same IDs in standalone and assembled models. Use the `geoms` list for every instance, including both material slots on Cupola. BEAM and Bishop have no confirmed instances. See [names, units and migration](docs/iss-catalog.md).

## Inspect

```sh
python scripts/view_iss.py
python scripts/view_iss.py --module destiny
python scripts/view_iss.py --operations
python scripts/check_destiny.py
python scripts/view_iss.py --rack destiny_express_01
python scripts/check_iss.py --render
python scripts/segment_rails.py
python scripts/segment_rails.py --module destiny
python scripts/bench_static.py
python scripts/bench_operations.py
```

The segmentation script writes a [local gallery](build/iss_e/handrails.html) and 8-bit ID masks. Zero denotes background.

The viewer snapshots the module origins and geom ownership before compiling all static bodies into world. This happens in memory for station, module and rack views. The MJCF files retain their full trees. The viewer and optional render checks use Filament with OpenGL. The viewer starts with an overview. Press `Home` or `0` to fit the visible model again. Drag with the left button to orbit, the right button to pan, or the middle button to zoom. The wheel also zooms. Hold Shift while dragging with the right button to move in the horizontal plane.

In the full station, press `I` to isolate the selected group or restore the assembly. Use `Tab` or `Shift+Tab` to cycle groups. The isolated overview fits each new group. Use the arrow keys (left/right) to enter and cycle interior presets. Press Esc to quit.

The viewer supplies its own free camera and headlight at runtime. The reference `iss_e.xml` contains 38 interface sites and 248 handrail center sites and no lights, cameras or joints. Contact is disabled in this reference. The Destiny interior spans about 8.383 m along X. This is a simulation scale for the pinned FBX. Flight hardware dimensions have not been independently calibrated.

In `--operations`, use Left and Right to cycle 48 presets. Keys 1–2 select EXPRESS 07 drawers, 3–6 select MELFI doors and 7–9 select EXPRESS 01, 02 and 06 drawers. Space advances one step and Backspace reverses one step. T cycles trays before extension. The viewer interpolates joint positions. The [mechanism checks and assumptions](modules/destiny/README.md) describe the inferred service panels, separate force tests and limits of contact coverage.

The inputs, generated models, geometry, images and reports stay local. This independent project uses NASA source material. See [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). No NASA endorsement is implied.

[整站构建与验收](docs/iss-e.md) · [材质与转换边界](docs/pbr-and-bodies.md)
