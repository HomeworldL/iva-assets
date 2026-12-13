# PMM · 永久多用途舱

![PMM 舱内视角](../../../docs/media/modules/pmm.webp)

从 Tranquility 经 007 环进入。碰撞保留空柜位凹室与收窄的舱段末端。机柜固定。

- **模型** `pmm.xml` 源自 ISS E 的 `PMM`，含 11 个原始网格、23,355 个三角面、60 个视觉件和 182 个固定碰撞件。
- **接口** `pmm_port_tranquility`。
- **扶手** 40 根，整站实例 ID 199–238。中心 site 示例为 `pmm_handrail_001_center`。

```sh
python scripts/view.py --module pmm
python scripts/view.py --module pmm --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
