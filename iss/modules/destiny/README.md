# Destiny · 美国实验舱

![从 Destiny 过道朝 Harmony 方向看](../../../docs/media/modules/destiny.webp)

All **97 passive joints** are in `destiny.xml`. It contains 1,412 visual geoms, 1,325 collision geoms and 57 handrails (IDs 1–57). The ports face Unity and Harmony. The module origin is at the positive end of ring 002, toward Unity.

整站的 **97 个被动关节** 都在本舱。`destiny.xml` 含 1,412 个视觉件、1,325 个碰撞件和 57 根扶手（实例 ID 1–57）。通道两端为 `destiny_port_unity` 和 `destiny_port_harmony`。单舱原点在 Unity 侧的 002 环正端。

| EXPRESS 07 · Drawer / 抽屉伸缩 | MELFI · Latch, door and tray / 解锁、翻门与抽拉托盘 |
|:---:|:---:|
| [![ER07 抽屉沿导轨拉出并收回](../../../docs/media/er07.webp)](../../../docs/media/er07.webp) | [![MELFI 依次转动锁柄、翻开圆门、拉出托盘](../../../docs/media/melfi.webp)](../../../docs/media/melfi.webp) |

## Handrail contacts · 扶手碰撞

Each `_bar` uses a convex hull of the original grip vertices. Each support has a post (`_support_0` or `_support_1`) and a separate foot (`_base` appended to the post name). Use the `_center` site for the rail frame, since MuJoCo recentres mesh geoms when compiling. Of the 114 feet, 102 seat on the two lips of 40 slotted rack guides, eight mount on other grips and four on the Unity end rim. The flat panel proxies remain unchanged.

每根 `_bar` 由原握杆顶点生成凸包。每个支座包含立柱（`_support_0` 或 `_support_1`）与底座（在立柱名后加 `_base`）。MuJoCo 编译时会重设网格局部坐标，定位扶手请用 `_center`。114 个底座中，102 个落在 40 条机柜导轨的双轨唇上，8 个搭在其他握杆上，4 个安装在 Unity 侧端框。面板沿用原平面碰撞。

```sh
python scripts/view.py --module destiny --overlay
```

## Controls · 操作预览

```sh
python scripts/view.py --operations
python scripts/view.py --operations --overlay
```

Choose **1 / 2** for the right or left ER07 drawer, **3–6** for the four MELFI doors (top left to bottom right, row by row), or **7–9** for ER01, ER02 and ER06. **← / →** cycles through all 37 presets and resets the joints. Add `--collisions` to see contact shapes.

Press **Space** to advance and **Backspace** to reverse. On panels with T-tabs, advance once per catch and once more to open. Backspace closes an open leaf and resets its catches together. For MELFI, unlock the latch, lower the door and pull out a tray. Press **T** with the tray retracted to select another. The preview sets joint positions directly. The preview stops at CEVIS or the MSG monitor arm. Run `python scripts/check.py` to test the physical interlocks.

按 **1** 选择 EXPRESS 07 右抽屉，按 **Space** 拉出，按 **Backspace** 收回。按 **3** 切到 MELFI 左上圆门，连续按 **Space** 可依次解锁、翻门、拉出托盘。托盘收回后按 **T** 换一个。

- **1 / 2** 选 ER07 右、左抽屉。**3–6** 选 MELFI 左上、右上、左下、右下圆门。**7–9** 选 ER01、ER02、ER06。
- **← / →** 轮换 37 个预设。切换工位会复位关节。加 `--collisions` 查看接触面。有滑扣的门盖每按一次空格把一处滑扣移向中缝并保持，全部缩回后再按一次开门。开门后按退格键关门，到位时该门各扣一起复位。
- 预览直接写入 `qpos`，ER07 左抽屉和 O3 柜门在首次接触 CEVIS 时停止，S2 右中抽屉在首次接触显示器支臂时停止。运行 `python scripts/check.py` 检验互锁与行程。

## Rack bays and joints · 柜位与关节

The builder partitions six ISS E mesh sections into 24 fixed bays by location. O, P, D and S denote overhead, port, deck and starboard. Local +X points toward Harmony and +Y into the rack. Bay names describe this model. The NASA layout below is a reference.

ISS E 的 6 个 `US_Lab_Int_Racks` 网格区段跨越多个柜位。构建时按空间位置划分为 24 个固定柜位。O、P、D、S 分别表示舱顶、左舷、舱底、右舷。柜位局部 +X 朝 Harmony，+Y 朝柜内。[NASA 布置图](https://ntrs.nasa.gov/api/citations/20240004178/downloads/20240004178%20Final.pdf#page=7)用于参考，编号只描述本模型。

| Bay 柜位 | Mechanism 机构 | Joints 关节数 |
|---|---|---:|
| O1、O2、O4、P2 | ER02 / ER01 / ER06 / ER07 drawers 八只抽屉及双侧联动锁 | 24 |
| O4、P2 | BRIC-LED storage trays 内部托盘 · 280 mm | 2 |
| P4 | ER11B bottom-hinged doors 下翻柜门 | 8 |
| O3 | MSRR · 2 hinged doors 侧门、5 independent catches 独立锁扣 | 7 |
| P6、S6、D6 | 9 access doors and 19 catches 侧开检修门及滑扣 | 28 |
| D1、D2、D5 | Fixed deck panels 固定盖板 | 0 |
| S2 | MSG drawers 抽屉 · 230 mm nominal 标称 | 4 |
| S1 | MELFI · 4 doors 门、4 latches 锁柄、16 trays 托盘 | 24 |
| O5、O6、P1、P3、P5、S3、S4、S5、D3、D4 | Fixed panels, workstation and window 固定面板、工作站及观察窗 | 0 |

## Geometry and assumptions · 原始几何与仿真假设

**Rack review** follows the [NASA bay map](https://ntrs.nasa.gov/api/citations/20250003356/downloads/SAMS_Splinter_Session_POIWG_56_2025-04-16.pdf#page=3). The facility assignment can change over time. The simulation uses the ISS E textures and mesh boundaries for each specific location.

**机构复核** 参考 [NASA 柜位图](https://ntrs.nasa.gov/api/citations/20250003356/downloads/SAMS_Splinter_Session_POIWG_56_2025-04-16.pdf#page=3)。在轨布局随时间变化，模型位置以 ISS E 为准。固定表示本版没有模拟该动作。

| Bay 柜位 | Decision 决策 | Evidence and limits 依据与边界 |
|---|---|---|
| O5 | Fixed · 移除 8 个直拉关节 | [RSR 图 3](https://ntrs.nasa.gov/api/citations/20060028231/downloads/20060028231.pdf#page=5)显示带锁柜门，内部另装托盘或包袋。未核实每扇门的开向。 |
| S3、S4 | Fixed · 移除 4 个独立翻盖关节 | [CIR 与 FIR 结构说明](https://ntrs.nasa.gov/api/citations/20060003630/downloads/20060003630.pdf#page=6)描述上下双折门。折叠联动和光学台运动尚未建模。 |
| P1 | Fixed · 移除 2 个推定侧铰链 | [OGS 资料](https://ntrs.nasa.gov/api/citations/20150016495/downloads/20150016495.pdf#page=9)提及其他位置的柜门，无法据此确定本柜的转轴。 |
| O3、P6、S6、D6 | Side doors · 11 个侧开关节 | [MSRR 开门记录](https://www.nasa.gov/blogs/stationreport/2019/07/17/iss-daily-summary-report-7-17-2019/)。O3 按中缝折叠，标称 π rad。两扇门在当前舱内分别约 68.3°、73.8° 接触 CEVIS 支架。P6、S6 和 D6 的 80° 是估计值。D6 左门、右上门、右下门共用中央立柱，右侧中间条带固定。 |
| D1、D2、D5 | Fixed · 固定 | 原位横扶手挡住三个下盖和 D2、D5 上盖。D1 上盖原可打开，三柜统一固定。[NASA 图 9.7-1](https://www.nasa.gov/wp-content/uploads/2023/03/human-integration-design-handbook-revision-1.pdf#page=834)展示可拆卸扶手与座椅导轨的连接。未模拟拆装或移动。 |
| S2 | Slides · 4 个抽拉关节 | [ESA MSG 说明](https://wsn.spaceflight.esa.int/docs/Factsheets/14%20MSG%20HR.pdf#page=2)及 [NASA 布局图](https://ntrs.nasa.gov/api/citations/20140011706/downloads/20140011706.pdf#page=26)显示三只储物抽屉和一只视频抽屉。保留左中 01、左下 02（视频），新增左上 03 和右中 04。各带一对原始握柄及两个抓点，未模拟解锁。左列可拉出 230 mm，04 约 2.8 mm 后触及显示器支臂。 |

**O3 / MSRR** — NASA photographs show [three left and two right catches](https://images-assets.nasa.gov/image/KSC-2009-2178/KSC-2009-2178~orig.jpg), [both leaves open at the centre](https://images-assets.nasa.gov/image/KSC-2009-2179/KSC-2009-2179~orig.jpg) and the [right leaf folded over the left in orbit](https://images-assets.nasa.gov/image/iss038e008298/iss038e008298~orig.jpg). In [ESA/NASA footage at 01:44–01:46](https://www.esa.int/esatv/Videos/2022/02/Materials_science_in_motion_Cosmic_Kiss) the astronaut closes the right leaf. Its upper T-tab shifts toward the seam and then returns. The time lapse does not show how the leaf was unlocked or what causes the tab to return.

The model places independent catches on the five texture marks. Move each tab toward the seam past the 9 mm detent and let go. A polynomial spring holds it near 11 mm. Any remaining engaged bolt blocks opening. To relock, release the tab and press the leaf against the frame. A compliant hinge stop allows a short seating stroke. Each bolt meets its own ramp and returns past the detent under contact, then the spring completes the reset. No controller is required. The detent, travel, ramps, hinge offset and π rad limit are estimates. The fixed CEVIS mount limits the actual sweep. Selecting a door hinge or slider keeps that leaf and its catches together.

**O3 锁扣**　NASA 照片可见左三右二五处扣件。ESA 延时视频 01:44–01:46 拍到右门从左门上翻回，右上 T 形拨片沿门面移向中缝再返回。影像无法确认内部保持和复位结构。模型按原贴图定位，左右镜像，从上到下编号。逐个向中缝拨过 9 mm，松手后各扣独立保持在约 11 mm。任一锁舌未退都会挡门。关门时先松开拨片，再按压门板。门轴软限位允许少量压入，门框斜面将锁舌推过保持点，弹簧完成复锁。只把门角设为零不会触发复锁。双稳态弹簧、斜面、行程及门轴外偏 10 mm 均为仿真假设。选择门轴或任一滑扣会保留该扇门及其各扣，例如 `destiny_lab1o3_door_02_latch_1_slide`，抓点为 `destiny_lab1o3_door_02_latch_1_grasp`。

**Other T-tabs** — The O3 model also drives P6 and S6 (three doors and six catches each) and D6 (left, upper right and lower right with three, two and two catches). The splits and catch locations follow the source texture. All 11 doors and 24 catches use the same inferred holding and reset mechanism. The six D1/D2/D5 flaps are fixed. The handrails remain in their original positions.

**其他滑扣**　按 FBX 贴图定位。P6、S6 各三扇门、六个滑扣。D6 的门 01、02、03 分别为左大门、右上门、右下门，各有三、二、二个滑扣。共 11 扇门、24 个独立滑扣，保持与复锁沿用 O3 的仿真假设。未恢复后加的 23 套 U 形抓杆。

**S2 / MSG** — Three stowage drawers and a video drawer retain their original handles. The slides keep the estimated 230 mm stroke. The right middle drawer (04) contacts the fixed monitor arm at about 2.8 mm. The two grip sites are `_grasp` and `_other_grasp`. No handle release is simulated.

```bash
python scripts/load_model.py iss/modules/destiny/destiny.xml --names
python scripts/view.py --operations --keep-joints destiny:O3 destiny:P6
python scripts/view.py --module destiny --remove-joints destiny:O1 destiny:O2
```

`remove_joints` freezes a module or rack and `joints` keeps only the specified mechanisms. [Joint selection](../../../README.md#remove-joints-by-module-or-rack) · [按舱段或柜位删除关节](../../../README.zh-CN.md#按舱段或柜位删除关节)。预设编号随筛选结果重新排列。

**O5**　按 ISS E 的横缝和左右外缘凹槽，每列可辨出五个候选门区，最上方较窄。中央列的金属件可能与铰链有关。NASA 的 [RSR 机构说明](https://ntrs.nasa.gov/api/citations/20060028231/downloads/20060028231.pdf#page=5)描述了带锁结构门和内部装载的包袋或托盘。文中 90° 指锁扣转角。此处未确认具体构型、独立门数、门轴和开角，因此保留固定柜面。

**Compatibility** — Removed joint families are `destiny_lab1o5_bin_*`, `destiny_lab1p1_door_*`, `destiny_lab1s3_hatch_*`, `destiny_lab1s4_hatch_*`, and `destiny_lab1d{1,2,5}_hatch_*`. Resolve joints and sites by name after loading. The two original MSG slides retain their names and use the original side grips.

**EXPRESS drawers** retain all eight ISS E front panels, including Maritime Awareness (ER02 left), SAMS (ER01 left) and MUSES MDCS (ER06 right). Local UV patches replace the painted grips with plain areas of the same atlas. The [NASA ISIS drawer illustration](https://ntrs.nasa.gov/api/citations/20140011636/downloads/20140011636.pdf#page=6) shows locking handles, rails and a rear connector. Each simulated drawer has three passive slides and one equality. Pulling either handle moves both grips out 9 mm and raises both pins. Return ramps and a spring reseat them. The 360 mm nominal travel and linked release are simulation choices. The connector is visual only.

**EXPRESS 抽屉** 保留 ISS E 中八块原始前板，包括 ER02 左侧 Maritime Awareness、ER01 左侧 SAMS、ER06 右侧 MUSES MDCS 的设备贴图，局部调整 UV 去掉贴图上的静态把手，参考 [NASA ISIS 抽屉示意图](https://ntrs.nasa.gov/api/citations/20140011636/downloads/20140011636.pdf#page=6)补建锁柄、导轨和后部接口。每个抽屉有 3 个被动滑动关节和 1 条等式约束。拉动任一握柄，两侧握柄共同外移 9 mm，锁销同步抬起。推回时锁销沿斜面爬升，越过挡块后弹簧复位。360 mm 标称行程和双侧联动均为仿真假设。后部接口只有外形。

**BRIC-LED** on ER06 and ER07 has a full-width sliding front as shown in the [NASA storage tray photo](https://ntrs.nasa.gov/api/citations/20210024205/downloads/Current%20Plant-Microbe%20Hardware%20Capabilities%20Comp%209-27-22%20copy.pdf#page=8). Both side panels move with the grip and tray. The outer housing stays fixed. The protruding grip, divider dimensions and 280 mm stroke are simulation estimates. The model omits cabling. Each tray has one passive slide with no lock. The empty double bay on ER02 and the single bay above MERLIN on ER01 are open to the back plate at about 421 mm.

**BRIC-LED** 参考 [NASA 托盘照片](https://ntrs.nasa.gov/api/citations/20210024205/downloads/Current%20Plant-Microbe%20Hardware%20Capabilities%20Comp%209-27-22%20copy.pdf#page=8)。ER06 和 ER07 的整块前板连同两侧开关和接口一起抽出，外壳固定。原贴图中央的凹槽用于定位横把手。把手外伸量、隔板尺寸和 280 mm 行程为仿真估计，未建模线缆。每个托盘只有一个被动滑动关节，没有联动锁。ER02 左上双格及 ER01 的 MERLIN 上方单格开放至约 421 mm 深的背板。

| Position 位置 | Primary slide 主滑动关节 |
|---|---|
| ER02 left 左 | `destiny_express_02_maritime_awareness_slide` |
| ER01 left 左 | `destiny_express_01_sams_slide` |
| ER06 right 右 | `destiny_express_06_muses_mdcs_slide` |
| ER06 / ER07 L6 | `destiny_express_06_bric_led_tray_slide` / `destiny_express_07_bric_led_tray_slide` |

**CEVIS** stays fixed at its ISS E pose. Its [flight stowage rotation](https://ntrs.nasa.gov/api/citations/20160012791/downloads/20160012791.pdf#page=13) is omitted. With both handles extended, drawer 01 on ER07 first touches CEVIS at about 218 mm. Gripper clearance depends on the approach. Drawer 02 can extend fully.

**CEVIS** 保持 ISS E 原位，未模拟实物的旋转收纳。ER07 左抽屉 01 与右抽屉 02 的导轨限位相同。两侧握柄伸出时，左抽屉拉到约 218 mm 后首次接触车体。夹爪可能更早受阻。右抽屉可走满行程。

**P4 / ER11B** — [SSP 57000, Fig. F.3.1.2.4-1](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=199) shows the bottom hinge 0.34 in forward of the door. [Fig. F.3.1.2.4-2](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=200) labels two upper latches. The quarter-turn studs belong to the three removable covers. Each simulated door starts released and has two fixed knob approximations. Pinch an upper knob and follow the arc down to the 90° simulation limit. Push back along the same arc. [Section F.3.1.2.5](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=203) lists the knob (SDD39119020), stud (SDD39119023), base (SDD39119021) and latch handle (SDD39119025). The actual release sequence is unverified.

**P4 / ER11B**　每扇门两只上角锁扣，底部转轴位于门面前方约 8.64 mm。图中的四分之一转紧固件固定三片可拆盖板，不能据此确定门锁转角。假设门锁已释放，旋钮尺寸为估计。夹住靠中缝的上角旋钮，先向舱内拉，再沿圆弧向下翻至 90°，反向推回。左列可用 `destiny_express_11b_generic_locker_01_door_right_grasp`，右列可用 `destiny_express_11b_generic_locker_02_door_left_grasp`。两侧旋钮相邻，接近时注意收窄指距。未模拟解锁或复锁。

**MELFI** uses circular doors separated from the source rack. The model adds latches, stops, dividers and four trays per door. Turning the latch 120° clears a stop and lets the door fold down 90°. Each tray travels 280 mm on its rails. Select `destiny_melfi_tl_*` to retain the six joints of the top-left compartment.

**MELFI** 从原始机柜拆出圆门，参考[操作手册](https://www.ibiblio.org/apollo/Shuttle/Payload/STS-121%20MELFI%20User%20Manual.pdf#page=167)和 [NASA 冷藏设备资料](https://ntrs.nasa.gov/api/citations/20190001390/downloads/20190001390.pdf#page=326)补建锁柄、挡块、隔板和每门四个托盘。锁柄转动 120° 后凸轮让开挡块，门可向下翻转 90°。托盘可抽出 280 mm，始终留在导轨内。用 `destiny_melfi_tl_*` 一起保留左上圆舱的六个关节。

**Equipment contacts** — P3 uses a segmented CEVIS head strap, frame tubes and mounts. The pad next to ER11B locker 02 has about 5 mm of simulated compression allowance. P5 and S5 split the workstation into display casings, keyboards, consoles, supports and controls. S2 uses two screen hulls and five arm parts. Thin cables and individual keys are omitted. The MELFI frame follows four 183 mm radius openings with a 16-sided approximation and a recessed lip for door clearance.

**设备碰撞**　P3 的 CEVIS 头带按环分段，框架和安装座各自建模。靠近 P4 第 02 扇门的角垫碰撞向内缩约 5 mm，模拟软垫余量。P5、S5 分离屏壳、键盘、台面、支撑及控制器，S2 使用两个屏壳和五段支臂。未逐根模拟线缆或逐键建模。MELFI 外框围绕四个半径 183 mm 的开口用十六边形近似，门盖背后留翻转间隙。

**Contacts** use `_grasp` sites for handles and `_center` sites for rails. An external geom with masks `1/1` can contact 1,213 shapes. Another 112 serve internal interlocks. Keep bit 0 in the external `contype` and reserve bits 1–30 for mechanisms. Mass, inertia, friction, pivots and travel are estimates.

**接触与标注** 可抓取位置用 `_grasp` 标记，扶手中心如 `destiny_handrail_aft_029_center`。外部物体用 `1/1` 接触掩码，可接触 1,213 个碰撞件。另 112 个仅用于内部互锁。自定义掩码时保留外部 `contype` 的最低位，避开第 1–30 位（从 0 计）。质量、惯量、摩擦、转轴和行程均为仿真近似。

[Station](../../../README.md#modules) · [整站与舱段](../../../README.zh-CN.md#舱段) · [Connectors / 连接环](../../connectors/README.md) · [Checks / 机构检查](../../../scripts/checks/mechanisms.py)
