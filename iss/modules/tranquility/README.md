# Tranquility · 节点舱 3

![Tranquility 舱内视角](../../../docs/media/modules/tranquility.webp)

Ring 001 leads to Unity and 007 to PMM. Cupola and BEAM are accessible. The Bishop hatch stays closed. Leave room around COLBERT and the hygiene partition. The three candidate sites belong to the adjoining modules.

经 001 环通向 Unity，007 环通向 PMM。Cupola 与 BEAM 的入口开放，Bishop 侧关闭。经过舱内分支时需绕开 COLBERT 和卫生区隔板。

三个无环接口的候选点分别挂在 Cupola、BEAM 和 Bishop 下。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 22 | 46,685 | 40 | 148 | 14 | 154–167 |

- **MJCF** `tranquility.xml` · **ISS E** `Node3`
- **Ports / 接口** `tranquility_port_unity`, `tranquility_port_pmm`
- **Rail center / 扶手中心示例** `tranquility_handrail_001_center`

```sh
python scripts/view.py --module tranquility
python scripts/view.py --module tranquility --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
