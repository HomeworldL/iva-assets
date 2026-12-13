# ISS E 米制装配

整站入口为 `iss/interior.xml`。[安装与下载](../README.md) · [碰撞](station-contacts.md) · [语义索引](iss-catalog.md)

## 保真约定

构建时先核对 322 个 FBX 节点、248 个扶手子 body 及 594 个原始视觉件，再生成最终机构。下表和包围盒描述这一步的源几何。最终整站含 world 在内共有 664 个 body、359 个 site。根 body 仍为 `iss_e`。Cupola 的每根扶手都有两个不同材质的视觉件。

- Cupola_Int_Glass 的源父级为 Cupola，采用 Blender 读取的蒙皮绑定姿态保持玻璃原位。骨骼按静态变换保留。未导出可播放的骨骼蒙皮或 BlendShape 动画。
- FBX 的 UnitScaleFactor 为 1，根节点缩放为 100。Blender 导入后，项目对所有舱段和连接件统一应用一次长度换算。
- 最终模型使用零重力、显式惯量和独立碰撞几何。灯光和相机由查看器提供。
- [PBR 和材质转换范围](pbr-and-bodies.md)单独记录。渲染图不作为逐像素一致的证明。

## 尺度约定

[提取脚本](../scripts/builder/extract.py) 对 Blender 导入的顶点、对象和骨骼平移统一乘 0.1。OBJ、MJCF 和相机预设都以米表示，无需再次缩放。该比例只适用于固定版本的 ISS E FBX，未经实物标定。

整站可视包围盒为 22.665 × 20.585 × 8.539 m。Destiny、Harmony 的 X 向跨度分别为 8.383 m 和 6.181 m，Kibo 的 Y 向跨度为 10.334 m。验收脚本在单舱和整站分别检查 Destiny 的跨度。

## 局部坐标与接口

[frames.py](../scripts/builder/frames.py) 从 ISS E 网格计算局部原点和接口。这些是项目定义的几何参考，未经 NASA 实物接口标定。所有分组轴向与整站平行。单舱根位姿为单位变换，整站只在对应根节点写入平移 `O`，因此 `p_station = O + p_local`。下级对象保持原装配位置。用整站坐标访问独立舱段时需先减去 `O`。

| 分组 | 原点依据 |
|---|---|
| Unity、Harmony、Tranquility | 各端面中心沿连接环最短轴作直线，取到各线距离平方和最小的点 |
| Destiny、Kibo | 分别取朝 Unity 的 002 正端、朝 Harmony 的 005 正端 |
| Airlock、Columbus、JLP、PMM | 依次取 000 负端、004 负端、006 正端、007 正端 |
| Cupola、BEAM、Bishop | 朝 Tranquility 一侧的候选边缘中心 |
| connectors | 整站原点 |

整站的 286 个透明 site 包含 248 个扶手中心点和 38 个连接参考点。以下仅列连接参考点，均挂在所属分组的根 body 上。9 个连接环各有两个端面，共 18 个。17 个端面各有一个对应舱侧 site，另有 3 个单侧候选。它们没有碰撞、约束或动力学作用。

| 连接环 | 负端所属舱段 | 正端所属舱段 |
|---|---|---|
| 000 | airlock | unity |
| 001 | unity | tranquility |
| 002 | unity | destiny |
| 003 | destiny | harmony |
| 004 | columbus | harmony |
| 005 | harmony | kibo |
| 006 | kibo | jlp |
| 007 | tranquility | pmm |
| 008 | 未匹配 | harmony |

- 正负端按环最短轴的整站坐标区分。每端用 32 个去重顶点求中心、拟合平面，保留两端实际偏差。舱侧使用对应环端面的中心，属于装配约定。
- 例如 `destiny_port_unity` 与 `connectors_ring_002_pos` 同心。两侧 +Z 分别朝各自外侧，方向相反。+X 取整站 Z 轴在端面内的投影，沿 Z 的环改用整站 X 轴。+Y 按右手系确定。运行 `mj_forward` 后可读取 `data.site("destiny_port_unity").xpos` 和 `xmat`。
- 008 仅正端与 `harmony_port_unpaired_008` 配对。Cupola、BEAM、Bishop 在各自指定网格上取朝向 Tranquility 的极值面附近 0.05 mm 内的顶点拟合，名称以 `_port_tranquility_candidate` 结尾。未在 Tranquility 上添加推测的配对点。
- 校验分别检查 site 的存储四元数和运行时旋转。MuJoCo 对接近单位旋转的 site 可能直接沿用父坐标轴，脚本允许此时旋转矩阵的 Frobenius 范数误差小于 2×10⁻⁶。配对中心误差须小于 10⁻⁸ m。

## 查看

在仓库根目录使用 iva 环境。默认从斜上方显示整站全景，按可视网格与窗口宽高比自动取景。原有的 15 个预设机位仍可使用。查看器只在运行时创建自由相机和头灯。

| 操作 | 功能 |
|---|---|
| 左键拖动 | 围绕观察中心旋转 |
| 右键拖动 | 平移，按住 Shift 时沿水平面移动 |
| 中键上下拖动、滚轮 | 缩放 |
| `Home` 或 `0` | 对当前可见模型重新取全景 |
| `I` | 隔离当前分组或恢复整站。全景下重新取景，舱内视角下保持相机位姿 |
| `Tab` / `Shift+Tab` | 下一组 / 上一组。在单组全景中保持全景，其他情况下进入目标组的首个预设 |
| `←` / `→` | 从全景进入当前预设，之后按顺序切换预设 |
| `Esc` | 退出 |

查看器在内存中合并静态 body。导航模式只剩 world，开放所有关节时保留 world 和 68 个可动 body。XML 保留完整层级。

## 组成

[station.py](../scripts/station.py) 中的 `GROUPS` 定义了分组与 FBX 原名的对应关系。

| MJCF 根名称 | FBX 组 | 原网格 | 可视几何 | 三角面 |
|---|---|---:|---:|---:|
| [destiny](../iss/modules/destiny/README.md) | US_Lab | 66 | 137 | 67,138 |
| [unity](../iss/modules/unity/README.md) | Node1 | 16 | 33 | 52,877 |
| [harmony](../iss/modules/harmony/README.md) | Node2 | 31 | 47 | 45,847 |
| [kibo](../iss/modules/kibo/README.md) | JPM | 41 | 95 | 27,789 |
| [columbus](../iss/modules/columbus/README.md) | Columbus | 38 | 88 | 25,470 |
| [tranquility](../iss/modules/tranquility/README.md) | Node3 | 22 | 40 | 46,685 |
| [cupola](../iss/modules/cupola/README.md) | Cupola | 11 | 30 | 31,102 |
| [airlock](../iss/modules/airlock/README.md) | Airlock_Int_Sys | 11 | 37 | 32,789 |
| [jlp](../iss/modules/jlp/README.md) | JLP | 6 | 15 | 10,374 |
| [pmm](../iss/modules/pmm/README.md) | PMM | 11 | 60 | 23,355 |
| [bishop](../iss/modules/bishop/README.md) | Bishop Empty | 2 | 2 | 57,278 |
| [beam](../iss/modules/beam/README.md) | BEAM_Empty | 1 | 1 | 53,247 |
| [connectors](../iss/connectors/README.md) | Module_Connectors | 9 | 9 | 576 |
| iss_e（整站） | ISS_Assembled_Interior | 265 | 594 | 474,527 |

## 重新生成与验收

按 [README](../README.md) 下载并构建。构建前核对 [FBX 的 SHA-256](../scripts/station.py)。默认验收无需图形窗口。可用 `python scripts/build.py --render` 增加 15 个渲染视角，用 `python scripts/view.py --smoke` 检查窗口回读和切换。

默认构建先在临时目录验收，随后只复制最终模型及其引用的网格和贴图。需要查阅原始面号时使用 `--keep-intermediate`，以下文件位于 `reports/source/`。

| 文件 | 核验内容 |
|---|---|
| `hierarchy.csv` | 源 FBX ID、原名、父级和 MJCF 名称 |
| `verification.json` | 原始面数、材质、坐标、舱段、机柜与贴图指纹核对结果 |
| `provenance.json` | 源节点到几何和扶手的映射、支座候选、分割面序 |
| `destiny-provenance.json` | 24 个柜位及其设备关联、机构推定依据、原始网格拆面范围 |
| `racks/` | 34 个源几何独立检查视图，依赖同目录树中的网格 |

整站检查 1,423,581 个三角面角点，相对换算后 Blender 导入数据的最大位置偏差必须小于 0.000004 m。原件中有 12 个无效角点法线。Columbus 的两片贴章按几何法线补齐，Harmony 的两片零面积三角面使用备用方向。所有面保留，无效法线不计入有效法线比较。

原始输入、派生 XML、OBJ、PNG 和 reports 目录均由 Git 忽略。
