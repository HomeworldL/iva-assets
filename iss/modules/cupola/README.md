# Cupola · 观测舱

![中央窗与六面斜窗](../../../docs/media/modules/cupola.webp)

Enter directly from Tranquility. Contact shapes cover the opening, six side windows, central window and workstation. The glass retains its source opacity. All 22 skeletal frames and the window covers remain fixed.

Each rail has separate visual geoms for its bar and brackets. Group them by `user[0]` to recover ten complete instances.

从 Tranquility 可直接进入，两个舱段之间没有独立连接环。碰撞覆盖入口、六面斜窗、中央窗和工作站。

每根扶手的金属杆和支座分属两个视觉 geom，共用同一个 `user[0]`。按 ID 合并可得到 10 个完整实例。

玻璃沿用源透明度。22 个骨骼坐标系保持静态，窗盖固定在 FBX 初始姿态。

| Meshes 原网格 | Triangles 三角面 | Visuals 视觉件 | Colliders 碰撞件 | Rails 扶手 | IDs 实例编号 |
|---:|---:|---:|---:|---:|---:|
| 11 | 31,102 | 30 | 52 | 10 | 239–248 |

- **MJCF** `cupola.xml` · **ISS E** `Cupola`
- **Ports / 接口** `cupola_port_tranquility_candidate`
- **Rail center / 扶手中心示例** `cupola_handrail_001_center`

```sh
python scripts/view.py --module cupola
python scripts/view.py --module cupola --collisions
```

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md)
