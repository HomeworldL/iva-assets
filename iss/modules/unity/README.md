# Unity · 节点舱 1

![Unity 舱内视角](../../../docs/media/modules/unity.webp)

经 000、001、002 环分别通向 Airlock、Tranquility 和 Destiny。碰撞保留轴向通道、分支开口、转角和其余关闭的舱门。

- **模型** `unity.xml` 源自 ISS E 的 `Node1`，含 16 个原始网格、52,877 个三角面、33 个视觉件和 84 个固定碰撞件。
- **接口** `unity_port_airlock`、`unity_port_tranquility`、`unity_port_destiny`。
- **扶手** 15 根，整站实例 ID 58–72。中心 site 示例为 `unity_handrail_001_center`。

```sh
python scripts/view.py --module unity
python scripts/view.py --module unity --collisions
```

[整站与舱段](../../../README.md#modules) · [连接环与坐标](../../connectors/README.md)
