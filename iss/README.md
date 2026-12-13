# ISS interior

The [build](../README.md#build) produces one MJCF per asset. Copy this directory as a unit to load the station from another project.

| Entry | Frame | Contents |
|---|---|---|
| `interior.xml` | Station | 12 modules and nine rings |
| `modules/<name>/<name>.xml` | Module | Standalone cabin with its own meshes and textures |
| `connectors/connectors.xml` | Station | Nine rings, 18 interface sites and 72 contact boxes |

All models use zero gravity. Only [Destiny](modules/destiny/README.md) has moving equipment. The outer shell and external structures are outside the scope of this interior. See [frames](../docs/iss-e.md), [handrails](../docs/iss-catalog.md) and [passages](../docs/station-contacts.md).

Handrail IDs are stored in visual geom `user[0]`. All runtime paths are relative to the XML. No external JSON index is required.
