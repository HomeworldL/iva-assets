# 连接环 · Module_Connectors

![从 002 连接环看向 Destiny](../../docs/media/modules/connectors.webp)

`connectors.xml` 沿用整站原点。9 个环来自 ISS E 的独立网格，每环有 1 个视觉件、8 个碰撞盒和 2 个端面 site。各环中间都留有通孔，实际通行还取决于相邻舱门。

![ISS E 舱段通行示意图](../../docs/media/passages.svg)

| 环号 | 负端 | 正端 | 装配后 |
|---|---|---|---|
| 000 | Airlock | Unity | 开放 |
| 001 | Unity | Tranquility | 开放 |
| 002 | Unity | Destiny | 开放 |
| 003 | Destiny | Harmony | 开放 |
| 004 | Columbus | Harmony | 开放 |
| 005 | Harmony | Kibo | 开放 |
| 006 | Kibo | JLP | 两侧舱门关闭 |
| 007 | Tranquility | PMM | 开放 |
| 008 | 未配对 | Harmony | Harmony 侧关闭 |

正负端按环的最短轴区分。以 002 为例，`connectors_ring_002_neg` 对应 `unity_port_destiny`，`connectors_ring_002_pos` 对应 `destiny_port_unity`。配对 site 同心，各自的 +Z 朝外，方向相反。运行 `mj_forward` 后读取 site 的 `xpos` 和 `xmat`。

Cupola、BEAM、Bishop 朝向 Tranquility 的接口各有一个 `_port_tranquility_candidate` 参考点，来自舱口边缘拟合。三处均无独立连接环，Tranquility 侧也没有补建配对点。图中虚线表示这些候选接口。绿色表示模型内开放，橙色表示阻挡或未配对。

```sh
python scripts/view.py --module connectors --collisions
```

[整站与舱段](../../README.md#modules) · [坐标构建](../../scripts/builder/frames.py)
