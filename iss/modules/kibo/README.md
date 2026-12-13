# Kibo · 日本实验舱

![Kibo 舱内视角](../../../docs/media/modules/kibo.webp)

经 005 环通向 Harmony。006 环朝向 JLP，两侧舱门关闭。碰撞包含机柜外沿、转运区和固定实验气闸。

- **模型** `kibo.xml` 源自 ISS E 的 `JPM`，含 41 个原始网格、27,789 个三角面、95 个视觉件和 124 个固定碰撞件。
- **接口** `kibo_port_harmony`、`kibo_port_jlp`。
- **扶手** 34 根，整站实例 ID 83–116。中心 site 示例为 `kibo_handrail_001_center`。

```sh
python scripts/view.py --module kibo
python scripts/view.py --module kibo --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
