# BEAM · 扩展舱

![BEAM 舱内视角](../../../docs/media/modules/beam.webp)

Enter from Tranquility through an opening without a separate ring. Collision shapes cover the entrance, lining, storage area and end wall. Seven strap-like features remain in the mesh without rigid handrail IDs.

从 Tranquility 可进入储物区域。碰撞覆盖入口、内衬、储物区和端壁。与 Tranquility 之间没有独立连接环。

原网格中的 7 处带状结构保留原貌，未分配刚性扶手 ID。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 1 | 53,247 | 1 | 22 | 0 | — |

- **MJCF** `beam.xml` · **ISS E** `BEAM_Empty`
- **Ports / 接口** `beam_port_tranquility_candidate`

```sh
python scripts/view.py --module beam
python scripts/view.py --module beam --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
