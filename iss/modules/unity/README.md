# Unity · 节点舱 1

![Unity 舱内视角](../../../docs/media/modules/unity.webp)

Rings 000, 001 and 002 lead to Airlock, Tranquility and Destiny. Contact shapes preserve the axial passage, side openings, beveled corners and closed hatches.

经 000、001、002 环分别通向 Airlock、Tranquility 和 Destiny。碰撞保留轴向通道、分支开口、转角和其余关闭的舱门。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 16 | 52,877 | 33 | 136 | 15 | 58–72 |

- **MJCF** `unity.xml` · **ISS E** `Node1`
- **Ports / 接口** `unity_port_airlock`, `unity_port_tranquility`, `unity_port_destiny`
- **Rail center / 扶手中心示例** `unity_handrail_001_center`

```sh
python scripts/view.py --module unity
python scripts/view.py --module unity --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
