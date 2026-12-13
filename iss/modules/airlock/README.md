# Airlock · 气闸舱

![Airlock 舱内视角](../../../docs/media/modules/airlock.webp)

经 000 环通向 Unity。设备区、过渡段和乘员气闸均有接触面。出舱口固定关闭，无法从本舱进入舱外。

- **模型** `airlock.xml` 源自 ISS E 的 `Airlock_Int_Sys`，含 11 个原始网格、32,789 个三角面、37 个视觉件和 92 个固定碰撞件。
- **接口** `airlock_port_unity`。
- **扶手** 22 根，整站实例 ID 168–189。中心 site 示例为 `airlock_handrail_001_center`。

```sh
python scripts/view.py --module airlock
python scripts/view.py --module airlock --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
