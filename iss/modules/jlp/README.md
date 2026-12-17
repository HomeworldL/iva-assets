# JLP · 日本实验后勤舱

![JLP 舱内视角](../../../docs/media/modules/jlp.webp)

Fixed hatches block both ends of ring 006 to Kibo. Load JLP on its own to inspect the entrance, rack edges and end wall.

006 环连接 Kibo。两侧固定舱门都关闭，整站中无法从 Kibo 进入。单舱可以查看入口、机柜外沿与端壁。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 6 | 10,374 | 15 | 105 | 9 | 190–198 |

- **MJCF** `jlp.xml` · **ISS E** `JLP`
- **Ports / 接口** `jlp_port_kibo`
- **Rail center / 扶手中心示例** `jlp_handrail_001_center`

```sh
python scripts/view.py --module jlp
python scripts/view.py --module jlp --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
