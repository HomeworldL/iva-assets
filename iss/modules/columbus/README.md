# Columbus · 欧洲实验舱

![Columbus 舱内视角](../../../docs/media/modules/columbus.webp)

Enter from Harmony through ring 004. Contact shapes cover fixed rack edges, overhead equipment and end walls. Face normals replace six zero corner normals on two `Columbus_Patches` triangles.

从 Harmony 经 004 环进入。碰撞覆盖机柜外沿、顶部设备和端壁。机柜固定。

`Columbus_Patches` 的两个三角面使用面法线补齐 6 个零法线角点。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 38 | 25,470 | 88 | 298 | 37 | 117–153 |

- **MJCF** `columbus.xml` · **ISS E** `Columbus`
- **Ports / 接口** `columbus_port_harmony`
- **Rail center / 扶手中心示例** `columbus_handrail_001_center`

```sh
python scripts/view.py --module columbus
python scripts/view.py --module columbus --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
