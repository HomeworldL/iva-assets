# Harmony · 节点舱 2

![Harmony 舱内视角](../../../docs/media/modules/harmony.webp)

经 003、004、005 环分别通向 Destiny、Columbus 和 Kibo。008 环在本舱一侧关闭，另一端没有配对舱段。碰撞包含四处突出舱室。

- **模型** `harmony.xml` 源自 ISS E 的 `Node2`，含 31 个原始网格、45,847 个三角面、47 个视觉件和 73 个固定碰撞件。
- **接口** `harmony_port_destiny`、`harmony_port_columbus`、`harmony_port_kibo`、`harmony_port_unpaired_008`。
- **扶手** 10 根，整站实例 ID 73–82。中心 site 示例为 `harmony_handrail_001_center`。

`Node2_Int_Rack.PRT` 的两个退化三角面保持原位，6 个零法线角点使用备用方向。

```sh
python scripts/view.py --module harmony
python scripts/view.py --module harmony --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
