# Destiny · 美国实验舱

![从 Destiny 过道朝 Harmony 方向看](../../../docs/media/modules/destiny.webp)

整站的 **68 个被动关节** 都在本舱。`destiny.xml` 含 1,073 个视觉件、638 个碰撞件和 57 根扶手（实例 ID 1–57）。通道两端为 `destiny_port_unity` 和 `destiny_port_harmony`。单舱原点在 Unity 侧的 002 环正端。

| EXPRESS 07 · 抽屉伸缩 | MELFI · 解锁、翻门与抽拉托盘 |
|:---:|:---:|
| [![ER07 抽屉沿导轨拉出并收回](../../../docs/media/er07.webp)](../../../docs/media/er07.webp) | [![MELFI 依次转动锁柄、翻开圆门、拉出托盘](../../../docs/media/melfi.webp)](../../../docs/media/melfi.webp) |

## 先试一个抽屉

```sh
python scripts/view.py --operations
```

按 **1** 选择 EXPRESS 07 右抽屉，按 **Space** 拉出，按 **Backspace** 收回。按 **3** 切到 MELFI 左上圆门，连续按 **Space** 可依次解锁、翻门、拉出托盘。托盘收回后按 **T** 换一个。

- **1 / 2** 选 ER07 右、左抽屉。**3–6** 选 MELFI 左上、右上、左下、右下圆门。**7–9** 选 ER01、ER02、ER06。
- **← / →** 轮换 48 个预设。切换工位会复位关节。加 `--collisions` 查看接触面。
- 预览直接写入 `qpos`，会绕过接触阻挡。运行 `python scripts/check.py` 检验互锁与行程。

## 柜位与关节

ISS E 的 6 个 `US_Lab_Int_Racks` 网格区段跨越多个柜位。构建时按空间位置划分为 24 个固定柜位。O、P、D、S 分别表示舱顶、左舷、舱底、右舷。柜位局部 +X 朝 Harmony，+Y 朝柜内。[NASA 布置图](https://ntrs.nasa.gov/api/citations/20240004178/downloads/20240004178%20Final.pdf#page=7)用于参考，编号只描述本模型。

| 柜位 | 可动件 | 关节数 |
|---|---|---:|
| O1、O2、O4、P2 | ER02、ER01、ER06、ER07 抽屉 | 5 |
| P4 | ER11B 柜门 | 8 |
| O3、P1、P6、S6、D6 | 侧开检修门 | 11 |
| D1、D2、D5、S3、S4 | 翻盖 | 10 |
| O5、S2 | 抽拉盒，行程 230 mm | 10 |
| S1 | MELFI 的 4 扇门、4 个锁柄、16 个托盘 | 24 |
| O6、P3、P5、S5、D3、D4 | 固定面板、工作站及观察窗 | 0 |

## 原始几何与仿真假设

**ER07** 沿用 ISS E 的抽屉前板和位姿，参考 [NASA 抽屉示意图](https://ntrs.nasa.gov/api/citations/20140011636/downloads/20140011636.pdf#page=6)补建箱体、双把手、导轨、盖板和后部接口。01 为避让 CEVIS 限位至 200 mm，02 可拉出 360 mm。后部接口只有外形。试用 `destiny_express_07_drawer_02_slide` 单独加载右抽屉关节。

**MELFI** 从原始机柜拆出圆门，参考[操作手册](https://www.ibiblio.org/apollo/Shuttle/Payload/STS-121%20MELFI%20User%20Manual.pdf#page=167)和 [NASA 冷藏设备资料](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=326)补建锁柄、挡块、隔板和每门四个托盘。锁柄转动 120° 后凸轮让开挡块，门可向下翻转 90°。托盘可抽出 280 mm，始终留在导轨内。用 `destiny_melfi_tl_*` 一起保留左上圆舱的六个关节。

**接触与标注** 可抓取位置用 `_grasp` 标记，扶手中心如 `destiny_handrail_aft_029_center`。外部物体用 `1/1` 接触掩码，可接触 630 个碰撞件。另 8 个仅用于内部互锁。自定义掩码时保留最低位，避开第 1–8 位（从 0 计）。质量、惯量、摩擦、转轴和行程均为仿真近似。

[整站与加载示例](../../../README.md#integration) · [连接环](../../connectors/README.md) · [机构检查](../../../scripts/checks/mechanisms.py)
