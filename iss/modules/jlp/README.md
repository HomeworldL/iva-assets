# JLP · 日本实验后勤舱

![JLP 舱内视角](../../../docs/media/modules/jlp.webp)

006 环连接 Kibo。两侧固定舱门都关闭，整站中无法从 Kibo 进入。单舱可以查看入口、机柜外沿与端壁。

- **模型** `jlp.xml` 源自 ISS E 的 `JLP`，含 6 个原始网格、10,374 个三角面、15 个视觉件和 37 个固定碰撞件。
- **接口** `jlp_port_kibo`。
- **扶手** 9 根，整站实例 ID 190–198。中心 site 示例为 `jlp_handrail_001_center`。

```sh
python scripts/view.py --module jlp
python scripts/view.py --module jlp --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
