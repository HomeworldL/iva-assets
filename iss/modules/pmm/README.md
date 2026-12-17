# PMM · 永久多用途舱

![PMM 舱内视角](../../../docs/media/modules/pmm.webp)

Enter from Tranquility through ring 007. The fixed rack layout preserves the empty bay recess and the narrow end of the module.

从 Tranquility 经 007 环进入。碰撞保留空柜位凹室与收窄的舱段末端。机柜固定。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 11 | 23,355 | 60 | 406 | 40 | 199–238 |

- **MJCF** `pmm.xml` · **ISS E** `PMM`
- **Ports / 接口** `pmm_port_tranquility`
- **Rail center / 扶手中心示例** `pmm_handrail_001_center`

```sh
python scripts/view.py --module pmm
python scripts/view.py --module pmm --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
