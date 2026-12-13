# Destiny · FBX 层级、扶手和机柜

参考版 `destiny.xml` 保留 66 个源网格的 67,138 个三角面、137 个视觉 geom 和 57 根扶手。操作版 `destiny_operations.xml` 包含 638 个碰撞件和 68 个被动关节。整站使用 `iss_e_operations.xml`。两种操作版均为零重力。

## 查看操作版

从仓库根目录运行以下命令。重建操作版需要已有的完整静态导出和 FBX 缓存。

~~~sh
python scripts/destiny.py
python scripts/check_destiny.py
python scripts/view_iss.py --operations
~~~

`1` 选择 ER07 右抽屉 02，`2` 选择左抽屉 01。`3` 到 `6` 依次选择从过道看向 S1 时的左上、右上、左下和右下圆门。`7` 到 `9` 选择 ER01、ER02 和 ER06 抽屉。左右方向键轮换全部 48 个预设，包括 ER11B 和普通柜位。空格推进一步，退格键逆序收回。圆门操作依次是转锁柄、向下翻门和抽出托盘。托盘收回时按 `T` 循环切换所选托盘。切换工位会复位所有关节。预览直接设置关节位姿并执行前向计算，力学验证由检查脚本另外执行。

## 柜位和 body

`racks.json` 的 `slots` 将 6 个 FBX 区段中 12,268 个三角面按舱内方向归到 24 个位置。每个位置包含 `section`、`source_faces`、`triangles` 和 `equipment`。面号按原网格分别从 0 起算，区间左闭右开。方向 O、P、D、S 依次为舱顶、左舷、舱底、右舷。位置编号和设备关联是项目对原模型的空间判读，可对照 [NASA 舱内布置图](https://ntrs.nasa.gov/api/citations/20240004178/downloads/20240004178%20Final.pdf#page=7)。静态版保留 6 个区段。操作版将原始面按方位分到 24 个固定 body，例为 `destiny_lab1o3`。各柜位局部 +X 指向 Harmony，+Y 指向柜内，+Z 由右手定则确定。静态 body 仅在查看器加载时折叠。

| 柜位 | 原始区段 | 另有独立 body 的设备 |
|---|---|---|
| LAB1O2 | `destiny_racks_002` | `destiny_express_01` |
| LAB1P2 | `destiny_racks_002` | `destiny_express_07` |
| LAB1S1 | `destiny_racks_001` | 操作版新增 `destiny_melfi` |

`equipment` 只列已关联的独立设备。以 `body` 定位柜位，以 `mechanisms` 获取操作对象，以 `mechanism_basis` 区分固定设备和推定机构。MELFI 列出四扇门，托盘和锁柄按同一圆舱前缀检索。静态版查找使用原始面号。操作版中 S1 的拆面和开孔记录在 `operations` 下。可用 `source_drawer_geoms` 和 `source_moving_geoms` 查原始面，用 `inferred_geoms` 和 `contact_only` 查补件和隐藏接触件。

## 可操作范围

`scripts/destiny_cabin.py` 根据原表面的位置和纹理分界裁出面板，插值 UV 和法线。固定部分和活动部分分别导出，原材质保持不变。关门时按源网格校验总面积、面积加权位置和 UV。柜内衬板、把手、活动方向、轴心和行程属于项目推定。原始 FBX 没有提供普通柜门的运动约束，柜位编号也不代表在轨配置。

| 柜位 | 操作版建模 | 依据与限制 |
|---|---|---|
| O1、O2、O4、P2 | ER02、ER01、ER06、ER07 共 5 个抽屉 | 复用 FBX 命名抽屉和前板，沿局部 −Y 拉出。除 ER07 的 01 外，行程均为 360 mm。O2 的两个无门柜盒保持开口 |
| P4 | ER11B 的 8 扇门 | 从每个原柜盒的 10 个三角面拆出前面 2 个。侧壁固定，门从外侧铰链向过道旋转 |
| O3、P1、P6、S6、D6 | 11 扇侧开检修门 | 按面板或贴图划分，D6 只开一侧。保留外框及中间支架 |
| D1、D2、D5、S3、S4 | 10 块翻盖 | 舱底沿中缝翻开，侧面沿外缘翻开，避让邻近扶手 |
| O5、S2 | 10 个抽拉盒 | O5 两列各四个，S2 取避开屏幕支臂的两格。行程 230 mm。内部按封闭箱体近似 |
| S1 | 4 扇门、4 个锁柄、16 个托盘 | 按下文的机械互锁建模 |
| O6、P3、P5、S5、D3、D4 | 固定面板、工作站和观察窗等 | 保留表面和接触，D3 包含观察窗凹腔。没有足够依据设置活动件 |

普通门和翻盖限位为 80°。操作版用每个活动件的 `_grasp` site 标注抓取位置。新门板与抽拉盒没有额外锁扣。原始面来源可查 `operations.cabin.source_visuals`。局部开合的验证假设其他机柜在关闭位置。

## EXPRESS 和 MELFI 的来源与近似

操作版采用无重力环境。68 个关节全部被动，无执行器。手抓点为透明 site。XML 和清单中的铰链角度使用度，编译后 MuJoCo 使用弧度。

| 部位 | 原始数据或工程参考 | 项目补建与假设 |
|---|---|---|
| ER07 | 沿用两个抽屉的原始 body、位姿和各 2 个三角面的贴图前板。[NASA ISIS 抽屉图，第 6 页](https://ntrs.nasa.gov/api/citations/20140011636/downloads/20140011636.pdf#page=6) 提供双把手、导轨、连接器及 26 lb 空重参考 | 按带盖设备箱补建，前板后有箱体、盖、两侧导轨、固定双把手和后部接口外形。沿局部 −Y 抽拉，01 限 200 mm，02 限 360 mm。左侧为 CEVIS 及把手留余量。接口无插接物理，未模拟独立锁扣 |
| S1 门与锁柄 | 从原始 `US_Lab_Int_Racks_001__0` 拆出 812 个三角面，包括门、通气件、斜条及下部两侧附件。按 [MELFI 手册 §6.9.1](https://www.ibiblio.org/apollo/Shuttle/Payload/STS-121%20MELFI%20User%20Manual.pdf#page=167) 采用 120° 锁柄和底部 90° 铰链 | 每扇门一个转轴，锁柄为子 body，增加可握杆、门内衬和接触限位。锁柄转向、轴心与接触结构为近似。用隐藏凸点与挡块近似卡口锁，未复刻齿轮、密封压缩或开位保持机构 |
| S1 内部 | [NASA 冷藏设备手册 H.5.6.2.1](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=326) 说明每个圆舱有四个可抽出托盘 | 原网格有两层遮挡面。操作版对 14 个三角面重新裁剪，保留孔外插值 UV 和法线。补建十字隔板、16 个独立托盘、隔热块和刚性拉带。每个托盘沿舱内方向平移 280 mm，保留在导轨内，未模拟取下、软带形变或温度变化 |

`destiny_melfi_tl_door_hinge`、`destiny_melfi_tl_latch_hinge` 和 `destiny_melfi_tl_tray_tl_slide` 分别控制左上门、其锁柄和该门内的左上托盘。托盘与门同属一个固定圆舱，开门不会带着托盘翻转。后缀 `tl/tr/bl/br` 为本项目按正面视角分配的位置名。每个圆舱局部 +X 向右、+Y 向上、+Z 朝过道。

ER07 质量参考同类空抽屉，S1 采用估计质量。惯量、质心、阻尼、摩擦和滑动行程均为仿真假设。全站各舱均有碰撞，只有 Destiny 有活动机构。电线、小型紧固件及贴花未各自建碰撞体。屏幕、支臂、CEVIS 和工作站按主要外形近似。接触互锁允许少量柔顺和间隙，直接改写 qpos 会绕过物理阻挡。

## MJCF 属性与几何分工

在 `worldbody` 中用 `iva_visual` 识别视觉件。碰撞件使用 `iva_collision` 或其 MELFI 子类。287 对共用尺寸和位姿的几何各自输出视觉件和碰撞件。原名用于接触查询，视觉件加 `_visual` 后缀。可查 `racks.json` 的 `operations.paired_visuals`。扶手等一对多关系由所属 body 表达。

关节和接触模板见 [mjcf_defaults.py](../../scripts/mjcf_defaults.py)。质量、质心和惯量由活动 body 的 `inertial` 单独给出，编译选项 `inertiafromgeom="false"`。接入其他 MJCF 时应保留模板和编译选项。

| 机构 | 数量 | 质量 (kg) | 阻尼 | 干摩擦损失 |
|---|---:|---:|---:|---:|
| EXPRESS 抽屉 | 5 | 11.79 | 9 | 2 |
| 检修门及翻盖 | 29 | 0.57–3.42 | 0.38 | 0.08 |
| 抽拉盒 | 10 | 2.4 | 5 | 1.1 |
| MELFI 圆门 | 4 | 3 | 0.27 | 0.09 |
| MELFI 锁柄 | 4 | 0.16 | 0.06 | 0.025 |
| MELFI 托盘 | 16 | 1.25 | 3 | 1 |

滑动关节阻尼和干摩擦分别使用 N·s/m 和 N，转动关节使用 N·m·s/rad 和 N·m。数值是仿真假设。

## 操作版碰撞与配对

Destiny 在单舱和整站中均有 **638 个参与接触的 geom**，包括 436 个盒、158 个胶囊、8 个圆柱、4 个球和 32 个凸网格。清单 `operations.contact_geoms` 只列 Destiny 的接触件。所有碰撞件均透明，兼容字段 `operations.contact_only` 与该列表相同。质量与惯量由运动 body 的 `inertial` 单独提供。

| 部位 | 简化方式 | 数量 |
|---|---|---:|
| 5 个 EXPRESS 抽屉 | 每个保留箱体、前板、双把手和四根支柱 | 40 |
| MELFI | 每舱 8 个本体接触件及 4 个托盘，每盘 4 件 | 96 |
| 29 扇新门或翻盖、10 个抽拉盒 | 每件一个主体盒、握杆及两根支柱 | 156 |
| 24 个柜位的固定部分 | 深框同时充当侧壁，按开口与分隔共用背板和隔板 | 120 |
| 57 根扶手 | 每根一个矩形杆体和两端支撑。尺寸从源网格在扶手局部坐标系内测得 | 171 |
| 两端通道和四角 | 各 8 块凸体围成开口，另有 4 条纵向角梁 | 20 |
| 主要突出设备 | 屏幕有向盒、支臂胶囊和设备分块盒 | 35 |

所有托盘共用 `destiny_melfi_tray_hull` 网格。构建脚本从隔热块、底板、加强筋和五个分格的顶点生成凸包，保留手指穿入拉环的空间。凸包会填平主体凹槽，暂不支持向分格内放置样品的精细接触。

在 Destiny 内，默认外部物体使用 `contype="1" conaffinity="1"`，能接触除 8 个互锁件外的 630 个碰撞体。接入自定义机器人时，需保留外部物体的 `contype` 最低位，避免占用机构内部的第 1 至 8 位（从 0 起算）。按 `tl/tr/bl/br` 顺序，每个圆舱独占两位，分别用于凸轮和固定挡块之间的接触、门与锁柄对本舱托盘的接触。抽屉行程由滑动关节约束。除了 MELFI 同一圆舱内的门与托盘、凸轮与挡块，固定设施与其他机构之间不求解内部接触。外部机器人仍能与指定表面接触。

[检查脚本](../../scripts/check_destiny.py) 在单舱与整站分别验证柜位、原始面、碰撞配对、机械互锁、回程限位和 48 组关门间隙。单舱还逐关节扫掠，以小球探测 57 根握杆、拉动 44 个机构，检查两端通道和 216 条舱壁路径。

## 层级

静态单舱有 128 个显式 body，包括原始 66 个网格节点和 5 个空节点，以及项目新增的 57 个扶手。MuJoCo 另加 world。保留 `destiny` 的局部原点和两个连接口 site。

| 节点 | FBX 对象和用途 |
|---|---|
| `destiny_structure` | `US_Lab_Int_Structure`，结构分组，包含框架、舱壁、灯具、金属件、CEVIS 支架和机柜区段 |
| `destiny_metals_aft`、`destiny_metals_fwd` | `US_Lab_Int_Metals_AFT`、`US_Lab_Int_Metals_FWD`，后部和前部金属件。每个节点保留一份剩余网格，分别新增 30 和 27 个扶手子 body |
| `destiny_racks` | `US_Lab_Int_Racks`，6 个原始机柜区段，可能跨柜位。`destiny_worf_camera_mount` 属于第 003 区段 |
| `destiny_express_*` | 5 个 EXPRESS 机柜直接挂在 `destiny` 下，保留 5 块抽屉正面和 31 个其他设备子节点 |
| `destiny_cevis_mount` → `destiny_cevis_bike` | `Cevis.Mount` → `CEVIS.Bike`，[带隔振和稳定装置的健身自行车](https://www.nasa.gov/directorates/esdmd/hhp/muscle-risk/)支架和车体 |
| `destiny_details` | `US_Lab_Int_Details`，包含 Elbows、Elbow Screens、MSS_AV 设备和线缆分组，与 `destiny_structure` 平级 |
| `destiny_patches` | `USLab_Patches`，使用 `Patches1` 材质的徽章贴片网格，直接挂在 `destiny` 下 |

脚本扫描整个模型。Destiny 通过两端支座筛选的 57 根杆件恰好都来自两个 Metals 网格。父级表达 FBX 几何来源，不代表实物安装对象。其他舱段也按杆件实际来源选择父节点。

~~~text
destiny
└── destiny_structure
    └── destiny_metals_aft
        ├── geom: destiny_metals_aft_visual  (mesh: destiny_metals_aft_remainder)
        └── body: destiny_handrail_aft_029
            ├── geom: destiny_handrail_aft_029_visual
            └── site: destiny_handrail_aft_029_center
~~~

每根扶手的 body 位姿相对于源金属节点。其原点在杆件中心，visual 和 site 的 MJCF 局部位姿均为单位变换。读取世界坐标使用 `data.body(name).xpos` 或 `data.site(name + "_center").xpos`，避免把子节点的局部坐标当成舱段坐标。

## 分割标签

参考版与操作版使用相同的 `handrails.json`。后部扶手 ID 为 1–30，前部为 31–57。运行 `python scripts/segment_rails.py --module destiny`，输出位于 `build/iss_e/destiny_masks/`。详见[分割与坐标查询](../../docs/iss-catalog.md)。
