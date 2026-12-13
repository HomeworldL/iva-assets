# Columbus · 欧洲实验舱

![Columbus 舱内视角](../../../docs/media/modules/columbus.webp)

从 Harmony 经 004 环进入。碰撞覆盖机柜外沿、顶部设备和端壁。机柜固定。

- **模型** `columbus.xml` 源自 ISS E 的 `Columbus`，含 38 个原始网格、25,470 个三角面、88 个视觉件和 121 个固定碰撞件。
- **接口** `columbus_port_harmony`。
- **扶手** 37 根，整站实例 ID 117–153。中心 site 示例为 `columbus_handrail_001_center`。

`Columbus_Patches` 的两个三角面使用面法线补齐 6 个零法线角点。

```sh
python scripts/view.py --module columbus
python scripts/view.py --module columbus --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
