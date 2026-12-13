# Bishop · 商业气闸舱

![Bishop 舱内视角](../../../docs/media/modules/bishop.webp)

入口朝向 Tranquility 的固定关闭舱门，整站中无法穿过。可单独加载本舱查看入口、内壁和端壁。

- **模型** `bishop.xml` 源自 ISS E 的 `Bishop Empty`，含 2 个原始网格、57,278 个三角面、2 个视觉件和 21 个固定碰撞件。
- **接口** `bishop_port_tranquility_candidate`。

未识别出具有成对支座的扶手，本舱没有扶手实例标签。

```sh
python scripts/view.py --module bishop
python scripts/view.py --module bishop --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
