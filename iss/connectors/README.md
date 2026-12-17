# Connectors · 连接环

![从 002 连接环看向 Destiny](../../docs/media/modules/connectors.webp)

`connectors.xml` uses the station frame. Each of the nine ISS E `Module_Connectors` meshes has one visual geom, eight collision boxes and two end sites. The rings have open centers. Adjacent hatches determine passage.

`connectors.xml` 沿用整站原点。9 个环来自 ISS E 的独立网格，每环有 1 个视觉件、8 个碰撞盒和 2 个端面 site。各环中间都留有通孔，实际通行还取决于相邻舱门。

![ISS E 舱段通行示意图](../../docs/media/passages.svg)

| Ring 环号 | − End 负端 | + End 正端 | Passage 通行 |
|---|---|---|---|
| 000 | Airlock | Unity | Open 开放 |
| 001 | Unity | Tranquility | Open 开放 |
| 002 | Unity | Destiny | Open 开放 |
| 003 | Destiny | Harmony | Open 开放 |
| 004 | Columbus | Harmony | Open 开放 |
| 005 | Harmony | Kibo | Open 开放 |
| 006 | Kibo | JLP | Both hatches closed 两侧关闭 |
| 007 | Tranquility | PMM | Open 开放 |
| 008 | Unpaired 未配对 | Harmony | Closed at Harmony Harmony 侧关闭 |

The shortest axis defines the negative and positive ends. The two sites in each matched pair share a center and have opposite outward +Z axes. After `mj_forward`, inspect `xpos` and `xmat` on the sites below.

正负端按环的最短轴区分。以 002 为例，`connectors_ring_002_neg` 对应 `unity_port_destiny`，`connectors_ring_002_pos` 对应 `destiny_port_unity`。配对 site 同心，各自的 +Z 朝外，方向相反。运行 `mj_forward` 后读取 site 的 `xpos` 和 `xmat`。

Dashed lines mark estimated openings on Cupola, BEAM and Bishop. Each has a single site fitted to its rim, without a separate ring or matching site on Tranquility. Green marks an open passage and orange marks a blocked or unpaired end.

Cupola、BEAM、Bishop 朝向 Tranquility 的接口各有一个 `_port_tranquility_candidate` 参考点，来自舱口边缘拟合。三处均无独立连接环，Tranquility 侧也没有补建配对点。图中虚线表示这些候选接口。绿色表示模型内开放，橙色表示阻挡或未配对。

```sh
python scripts/view.py --module connectors --collisions
```

[Station](../../README.md#modules) · [整站与舱段](../../README.zh-CN.md#舱段) · [Frames / 坐标构建](../../scripts/builder/source/frames.py)
