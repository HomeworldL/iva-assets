# BEAM · 扩展舱

![BEAM 舱内视角](../../../docs/media/modules/beam.webp)

从 Tranquility 可进入储物区域。碰撞覆盖入口、内衬、储物区和端壁。与 Tranquility 之间没有独立连接环。

- **模型** `beam.xml` 源自 ISS E 的 `BEAM_Empty`，含 1 个原始网格、53,247 个三角面、1 个视觉件和 22 个固定碰撞件。
- **接口** `beam_port_tranquility_candidate`。

原网格中的 7 处带状结构保留原貌，未分配刚性扶手 ID。

```sh
python scripts/view.py --module beam
python scripts/view.py --module beam --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
