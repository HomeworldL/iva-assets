# Tranquility · 节点舱 3

![Tranquility 舱内视角](../../../docs/media/modules/tranquility.webp)

经 001 环通向 Unity，007 环通向 PMM。Cupola 与 BEAM 的入口开放，Bishop 侧关闭。经过舱内分支时需绕开 COLBERT 和卫生区隔板。

- **模型** `tranquility.xml` 源自 ISS E 的 `Node3`，含 22 个原始网格、46,685 个三角面、40 个视觉件和 84 个固定碰撞件。
- **接口** `tranquility_port_unity`、`tranquility_port_pmm`。
- **扶手** 14 根，整站实例 ID 154–167。中心 site 示例为 `tranquility_handrail_001_center`。

三个无环接口的候选点分别挂在 Cupola、BEAM 和 Bishop 下。

```sh
python scripts/view.py --module tranquility
python scripts/view.py --module tranquility --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
