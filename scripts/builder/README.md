# ISS build stages

Run [download.py](../download.py) once to cache the NASA FBX. [build.py](../build.py) starts from that FBX on each invocation. It stops at the requested stage and writes just that stage. Every output includes the standalone modules, connector rings, local meshes and textures, `assembly.json` and `interior.xml`. All stages use [assemble.py](../assemble.py) to assemble the saved XML files.

| Stage | Entry point | Changes |
|---|---|---|
| `visual` | `build/visual/interior.xml` | Unsplit source geometry with original materials, local body frames and port sites |
| `collisions` | `build/collisions/interior.xml` | Cabin walls, mounted equipment, tracks and closed fronts |
| `handrails` | `build/handrails/interior.xml` | Separate grip bodies, instance IDs, sites, hulls and supports |
| `mechanisms` (default) | `iss/interior.xml` | Moving equipment, joint limits, contact pairs and interlocks |

The first three outputs have no joints. The repository ignores them. A complete rebuild overwrites the generated files in `iss/`. To inspect a specific stage, use its name with both commands.

```sh
python scripts/build.py --stage handrails
python scripts/assemble.py --check build/handrails
python scripts/view.py --stage handrails --module destiny --overlay
```

## 1. Shared source processing

[download.py](source/download.py) verifies the archive and restores textures. Blender runs [extract.py](source/extract.py). [catalog.py](source/catalog.py) indexes children in FBX order and records rack membership. [names.py](source/names.py) assigns stable names. [frames.py](source/frames.py) measures interfaces, establishes module origins and constructs the body trees. [materials.py](source/materials.py) and [export.py](source/export.py) write the visual model.

The [source checks](../checks/source.py) compare the FBX hierarchy, faces, materials, corner positions, normals and UVs. The visual stage keeps the 339 original material slots and 474,527 triangles. There are no collision geoms or handrail IDs.

## 2. Static collisions by module

Each of the 12 modules and the [connector rings](collisions/connectors/__init__.py) has a package under `collisions/<module>/`. [build_cabins](collisions/__init__.py) looks up `build(cabin)` in each package listed in [station.GROUPS](../station.py). The entry point receives the module body, local frames, mesh index, source triangles and guide planes.

Keep local dimensions in the package, as in [Kibo](collisions/kibo/__init__.py) and [Unity](collisions/unity/__init__.py). Split larger assemblies into files alongside the entry point. Use [common.py](collisions/common.py) for shared passage shapes and hatch covers, and [guides.py](collisions/guides.py) for track geometry and seating planes. A module with moving equipment can return its mounting frames for the mechanism stage.

[Destiny](collisions/destiny/__init__.py) groups fixed parts by function. [shell.py](collisions/destiny/shell.py) fits the rims and corners. [equipment.py](collisions/destiny/equipment.py) fits CEVIS and workstations. [racks.py](collisions/destiny/racks.py) fits cabinet walls, drawer guides and stationary catches. [melfi.py](collisions/destiny/melfi.py) fits dewar sockets, dividers and stops. [fronts.py](collisions/destiny/fronts.py) covers 37 openings at their closed poses. These temporary surfaces provide contact with the closed faces. They omit the moving handles, latches and internal hardware.

## 3. Handrails by module

[identify.py](handrails/identify.py) groups material slots by module and pairs grips with supports. [split.py](handrails/split.py) partitions their faces and assigns stable station-wide IDs. Identification and partitioning share the connected components of each slot. Only changed meshes are exported again. The builder checks the split visual model against the FBX before attaching the fixed contacts. [contacts.py](handrails/contacts.py) fits a convex grip and two boxes per support using the fixed seating planes.

Use the common algorithm for ordinary mounts. Keep local exceptions with their module, such as [Cupola cross-material brackets](handrails/cupola.py), [Kibo seating planes](handrails/kibo.py) and [Destiny bank names](handrails/destiny.py). Both rigid stages run [enclosure checks](../checks/collisions.py) and probe every closed front. The handrail stage also runs [grip and mount checks](../checks/handrails.py).

## 4. Moving equipment by module

[build_mechanisms](mechanisms/__init__.py) dispatches to the modules with moving hardware. Keep each module's code in `mechanisms/<module>/`. [common.py](mechanisms/common.py) provides joints, inertia and grasp sites. The [stage checks](../checks/stages.py) compare each temporary front with its articulated replacement at zero displacement, including shape, size, position and orientation. The remaining fixed contacts must retain their owners and parameters. For example, the static stage locates the four MELFI lids. Only the mechanism stage cuts the openings in the original skin.

### Destiny

| Family | Bays | Module |
|---|---|---|
| EXPRESS drawers with linked releases | O1, O2, O4, P2 | [express.py](mechanisms/destiny/express.py) |
| BRIC-LED trays | O4, P2 | [bric.py](mechanisms/destiny/bric.py) |
| Hinged access doors with independent catches | O3, P6, S6, D6 | [doors.py](mechanisms/destiny/doors.py) |
| MSG drawers with original grips | S2 | [msg.py](mechanisms/destiny/msg.py) |
| ER11B bottom-hinged lockers | P4 | [lockers.py](mechanisms/destiny/lockers.py) |
| MELFI doors, bayonet locks and trays | S1 | [melfi.py](mechanisms/destiny/melfi.py) |

[build.py](mechanisms/destiny/build.py) selects the equipment that moves in each bay. [config.py](mechanisms/destiny/config.py) shares names, dimensions and latch locations between fixed and moving parts. [defaults.py](mechanisms/destiny/defaults.py) defines contact masks and joint defaults. Check for overlapping bits before adding a contact pair.

For a new door, build the opening, fixed keeper and a temporary closed front in the cabin pass. Name the temporary geom after its moving counterpart with the suffix `_closed_proxy`. Use the [rack mesh helpers](common/mesh.py) to transfer the selected faces and original material to the door. Put the hinge, moving latch and grasp sites in the mechanism family. Record the mechanism in the bay and update [joint selection](../load_model.py) if its FBX owner lies outside the bay subtree. Test travel, stops and relocking in [motion.py](../checks/motion.py).

## Assembly invariants

Keep module roots at identity. The order in [assembly.json](../../iss/assembly.json) determines station body order and which module supplies a shared texture. Within a module, the source exporter writes textures and materials followed by file meshes. Generated assets start with an inline hull or a material after the file meshes. The assembler collects those additions after all source assets to preserve MuJoCo indices. All poses use metres and unit quaternions in WXYZ order. Hinge ranges use radians.

Run from the repository root. Only the last command needs the simulation environment and restored textures.

```sh
python -m unittest discover -s scripts/tests
python scripts/assemble.py --check
python scripts/check.py --exact
```
