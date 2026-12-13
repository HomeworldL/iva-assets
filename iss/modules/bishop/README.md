# Bishop · 商业气闸舱

![Bishop 舱内视角](../../../docs/media/modules/bishop.webp)

A fixed, closed hatch in Tranquility blocks access. Load Bishop separately to inspect the entrance and walls. No handrails with paired supports were identified.

入口朝向 Tranquility 的固定关闭舱门，整站中无法穿过。可单独加载本舱查看入口、内壁和端壁。

未识别出具有成对支座的扶手，本舱没有扶手实例标签。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 2 | 57,278 | 2 | 21 | 0 | — |

- **MJCF** `bishop.xml` · **ISS E** `Bishop Empty`
- **Ports / 接口** `bishop_port_tranquility_candidate`

```sh
python scripts/view.py --module bishop
python scripts/view.py --module bishop --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
