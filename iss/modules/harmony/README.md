# Harmony · 节点舱 2

![Harmony 舱内视角](../../../docs/media/modules/harmony.webp)

Rings 003, 004 and 005 lead to Destiny, Columbus and Kibo. Ring 008 is closed here and unpaired at the far end. Contact shapes include four projecting crew compartments. Two degenerate `Node2_Int_Rack.PRT` triangles stay in place with fallback normals at six corners.

经 003、004、005 环分别通向 Destiny、Columbus 和 Kibo。008 环在本舱一侧关闭，另一端没有配对舱段。碰撞包含四处突出舱室。

`Node2_Int_Rack.PRT` 的两个退化三角面保持原位，6 个零法线角点使用备用方向。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 31 | 45,847 | 47 | 125 | 10 | 73–82 |

- **MJCF** `harmony.xml` · **ISS E** `Node2`
- **Ports / 接口** `harmony_port_destiny`, `harmony_port_columbus`, `harmony_port_kibo`, `harmony_port_unpaired_008`
- **Rail center / 扶手中心示例** `harmony_handrail_001_center`

```sh
python scripts/view.py --module harmony
python scripts/view.py --module harmony --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
