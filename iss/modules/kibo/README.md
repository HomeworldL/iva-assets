# Kibo · 日本实验舱

![Kibo 舱内视角](../../../docs/media/modules/kibo.webp)

Ring 005 opens into Harmony. Both ends of ring 006 to JLP are closed. Collision shapes cover rack edges, the transfer area and the fixed experiment airlock.

经 005 环通向 Harmony。006 环朝向 JLP，两侧舱门关闭。碰撞包含机柜外沿、转运区和固定实验气闸。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 41 | 27,789 | 95 | 241 | 34 | 83–116 |

- **MJCF** `kibo.xml` · **ISS E** `JPM`
- **Ports / 接口** `kibo_port_harmony`, `kibo_port_jlp`
- **Rail center / 扶手中心示例** `kibo_handrail_001_center`

```sh
python scripts/view.py --module kibo
python scripts/view.py --module kibo --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
