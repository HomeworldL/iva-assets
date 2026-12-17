# Airlock · 气闸舱

![Airlock 舱内视角](../../../docs/media/modules/airlock.webp)

Ring 000 leads to Unity. Contact shapes cover the equipment area, transition and crew lock. The outer hatch stays closed.

经 000 环通向 Unity。设备区、过渡段和乘员气闸均有接触面。出舱口固定关闭，无法从本舱进入舱外。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 11 | 32,789 | 37 | 146 | 22 | 168–189 |

- **MJCF** `airlock.xml` · **ISS E** `Airlock_Int_Sys`
- **Ports / 接口** `airlock_port_unity`
- **Rail center / 扶手中心示例** `airlock_handrail_001_center`

```sh
python scripts/view.py --module airlock
python scripts/view.py --module airlock --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
