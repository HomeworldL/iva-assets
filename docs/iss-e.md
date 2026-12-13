# ISS E 米制装配

本地生成入口为 `iss_e.xml`，使用 MuJoCo 4.1 的 Filament PBR 材质。原始 FBX 放在 `raw/nasa/iss_e/`，该目录只放一个解压后的 FBX 文件。

唯一装配来源为 [NASA ISS E Internal](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) 的 FBX。整站沿用 FBX 原点和轴向，单舱只平移原点，统一按米表示长度。分组根节点使用所在目录名。参见[命名、扶手索引与机柜加载](iss-catalog.md)。

## 保真约定

- 整站 `iss_e.xml` 和各单组 XML 都保留各自的 FBX 节点、父级和原始同级顺序。整站以 `iss_e` 为根，下接 13 个分组。默认 `fusestatic="false"`。
- 整站有 322 个原始节点（265 个 Mesh、35 个 Null、22 个 LimbNode）和 248 个新增扶手 body，合计 570 个显式 body，含 world 为 571 个。每根扶手有独立中心 site。Cupola 的 10 根各有两个不同材质的视觉 geom，其余 238 根各有一个。
- `build/iss_e/hierarchy.xml` 用于核对 322 个原始节点。该核对版沿用相同的 OBJ、贴图与 geom 名称。每个 geom 挂在对应源节点下，扶手 site 挂在杆件的源节点下。
- `iss_e.json` 记录 FBX ID、原名、规范名和所属对象。OBJ 文件名、mesh 资源名及材质槽保留源映射。
- Cupola_Int_Glass 的源父级为 Cupola，采用 Blender 读取的蒙皮绑定姿态保持玻璃原位。骨骼按静态变换保留。未导出可播放的骨骼蒙皮或 BlendShape 动画。
- FBX 的 UnitScaleFactor 为 1，根节点缩放为 100。Blender 导入后，项目对所有舱段和连接件统一应用一次长度换算。
- 静态资产不声明灯光、头灯、相机、重力选项、关节或任务对象。禁用接触与惯量推断，保留静态层级。模型加载后仍有 MuJoCo 的引擎默认设置。光照、传感器、场景尺度适配及动力学应由下游环境决定。
- [PBR 和材质转换范围](pbr-and-bodies.md)单独记录。渲染图不作为逐像素一致的证明。

## 尺度约定

[station.py](../scripts/station.py) 将每个 Blender 导入单位换算为 0.1 m。这是针对当前 FBX 的仿真约定，未逐舱进行实物尺寸标定。提交 `a4c70b3` 保留了换算前的基线。

[提取脚本](../scripts/extract_iss.py) 将网格世界坐标、对象及骨骼平移同时乘以 0.1。旋转、法线、UV 和材质保持不变。OBJ、MJCF、相机预设都已采用米，下游加载时无需再次缩放。更新旧工作目录时运行 `python scripts/build_iss.py`，同时刷新提取缓存与模型。

| 测量范围 | 基线导入单位 | 当前尺寸 |
|---|---:|---:|
| Destiny 内部网格 X 向跨度 | 83.83116 | 8.38312 m |
| Harmony 内部网格 X 向跨度 | 61.80509 | 6.18051 m |
| Kibo 内部网格 Y 向跨度 | 103.34170 | 10.33417 m |
| ISS E 内景轴对齐包围盒 X × Y × Z | 226.654 × 205.851 × 85.386 | 22.665 × 20.585 × 8.539 m |

以上为可视网格范围。验收脚本在单舱和整站分别检查 Destiny 的 X 向跨度，以检测漏缩放或重复缩放。

## 局部坐标与接口

[frames.py](../scripts/frames.py) 从 ISS E 网格计算局部原点和接口。这些是项目定义的几何参考，未经 NASA 实物接口标定。所有分组轴向与整站平行。单舱根位姿为单位变换，整站只在对应根节点写入平移 `O`，因此 `p_station = O + p_local`。下级对象保持原装配位置。用旧版整站坐标访问独立舱段时需先减去 `O`。

| 分组 | 原点依据 |
|---|---|
| Unity、Harmony、Tranquility | 各端面中心沿连接环最短轴作直线，取到各线距离平方和最小的点 |
| Destiny、Kibo | 分别取朝 Unity 的 002 正端、朝 Harmony 的 005 正端 |
| Airlock、Columbus、JLP、PMM | 依次取 000 负端、004 负端、006 正端、007 正端 |
| Cupola、BEAM、Bishop | 朝 Tranquility 一侧的候选边缘中心 |
| connectors | 整站原点 |

整站的 286 个透明 site 包含 248 个 扶手中心点和 38 个连接参考点。以下仅列连接参考点，均挂在所属分组的根 body 上。9 个连接环各有两个端面，共 18 个。17 个端面各有一个对应舱侧 site，另有 3 个单侧候选。它们没有碰撞、约束或动力学作用。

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

`view_iss.py` 先读取分组根位置和各 geom 的归属，再在内存中启用 `fusestatic`。整站、单组与机柜预览均编译成仅含 world 的模型。正式 XML 不变。

整站启动时默认选中 Destiny。按 `I`，再用 `Tab` 或 `Shift+Tab` 可逐舱看全景。隔离目标跟随选中的分组，鼠标移动不改变选择。连接环单独归入 `connectors`。使用 `--module` 时只加载该组，禁用隔离与跨组切换。

~~~powershell
conda activate iva
python scripts/view_iss.py
python scripts/view_iss.py --module destiny
python scripts/view_iss.py --rack destiny_express_01
~~~

## 组成

[station.py](../scripts/station.py) 中的 `GROUPS` 将 MJCF 根名称映射到源 FBX 对象。每个分组单独加载时与整站装配时使用同一名称。已有代码如果按名称查找分组根节点，请使用表中第一列，例如将 `model.body("US_Lab")` 改为 `model.body("destiny")`。更新本地模型后再运行依赖新名称的脚本。

| MJCF 根名称 | FBX 组 | 原网格 | 可视几何 | 三角面 |
|---|---|---:|---:|---:|
| [destiny](../modules/destiny/README.md) | US_Lab | 66 | 137 | 67,138 |
| [unity](../modules/unity/README.md) | Node1 | 16 | 33 | 52,877 |
| [harmony](../modules/harmony/README.md) | Node2 | 31 | 47 | 45,847 |
| [kibo](../modules/kibo/README.md) | JPM | 41 | 95 | 27,789 |
| [columbus](../modules/columbus/README.md) | Columbus | 38 | 88 | 25,470 |
| [tranquility](../modules/tranquility/README.md) | Node3 | 22 | 40 | 46,685 |
| [cupola](../modules/cupola/README.md) | Cupola | 11 | 30 | 31,102 |
| [airlock](../modules/airlock/README.md) | Airlock_Int_Sys | 11 | 37 | 32,789 |
| [jlp](../modules/jlp/README.md) | JLP | 6 | 15 | 10,374 |
| [pmm](../modules/pmm/README.md) | PMM | 11 | 60 | 23,355 |
| [bishop](../modules/bishop/README.md) | Bishop Empty | 2 | 2 | 57,278 |
| [beam](../modules/beam/README.md) | BEAM_Empty | 1 | 1 | 53,247 |
| [connectors](../shared/connectors/README.md) | Module_Connectors | 9 | 9 | 576 |
| iss_e（整站） | ISS_Assembled_Interior | 265 | 594 | 474,527 |

## 重新生成与验收

本地使用 Blender 4.5.12、Python 3.12 和 MuJoCo 4.1。首次安装运行 `conda env create -f environment.yml`。在仓库根目录启动构建。

~~~powershell
conda activate iva
python scripts/build_iss.py
~~~

构建脚本按命令行参数 `--blender`、环境变量 `BLENDER_EXE` 和系统 PATH 查找 Blender，Windows 上还会尝试系统盘和仓库所在磁盘的常见安装位置。原始 FBX 的 SHA-256 应为 `bb884b3f5fdae3fe6116bd2241b44e8efb2f804de8785840431f400ebfa09816`。

默认执行全部结构与几何检查，无需打开窗口。可选 `python scripts/build_iss.py --render` 额外检查 15 个视角。若已构建并保留本地缓存，可单独运行 `python scripts/check_iss.py` 或 `python scripts/check_iss.py --render`。使用 `python scripts/view_iss.py --smoke` 检查实际窗口回读。

验收报告保存在 `build/iss_e/` 下。

| 文件 | 核验内容 |
|---|---|
| `hierarchy.csv` | 源 FBX ID、类型、原名、父级及核对版 MJCF 对应节点 |
| `source-check.json` | 直接解析 FBX 连接表、逐网格三角面、材质归属和内嵌图片指纹，核对整站输出，列出分组根改名映射 |
| `verification.json` | 13 个独立分组、两种整站层级、机柜及索引的验收结果，包含换算系数、当前模型坐标下的包围盒、整站原点偏移、接口名称、尺寸、位姿、位置、有效法线、UV、PBR 材质及贴图绑定 |
| `renders/` | 仅在启用 `--render` 后生成的 15 个检查视角 |

整站检查 1,423,581 个三角面角点，相对换算后 Blender 导入数据的最大位置偏差必须小于 0.000004 m。原件中有 12 个无效角点法线。Columbus 的两片贴章按几何法线补齐，Harmony 的两片零面积三角面使用备用方向。所有面保留，无效法线不计入有效法线比较。

原始输入、派生 XML、iss_e.json、OBJ、PNG 和 build 目录均由 Git 忽略。
