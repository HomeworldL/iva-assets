# Cupola · 观测舱

![中央窗与六面斜窗](../../../docs/media/modules/cupola.webp)

从 Tranquility 可直接进入，两个舱段之间没有独立连接环。碰撞覆盖入口、六面斜窗、中央窗和工作站。

- **模型** `cupola.xml` 源自 ISS E 的 `Cupola`，含 11 个原始网格、31,102 个三角面、30 个视觉件和 52 个固定碰撞件。
- **接口** `cupola_port_tranquility_candidate`。
- **扶手** 10 根，整站实例 ID 239–248。中心 site 示例为 `cupola_handrail_001_center`。

每根扶手的金属杆和支座分属两个视觉 geom，共用同一个 `user[0]`。按 ID 合并可得到 10 个完整实例。

玻璃沿用源透明度。22 个骨骼坐标系保持静态，窗盖固定在 FBX 初始姿态。

```sh
python scripts/view.py --module cupola
python scripts/view.py --module cupola --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
