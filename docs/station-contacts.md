# ISS E 舱内碰撞模型

从仓库根目录运行 `python scripts/build_iss.py`。已有完整的静态导出和 FBX 缓存时，可用 `python scripts/destiny.py` 重建所有操作版，再运行 `python scripts/check_destiny.py` 验收单舱与整站。

| 文件 | 用途 |
|---|---|
| `iss_e.xml`、各舱段同名 XML | 原始视觉参考，保留 FBX 层级，关闭碰撞 |
| `iss_e_operations.xml` | 12 个舱段、9 个连接环、1,530 个视觉件、1,602 个碰撞件。仅 Destiny 有 68 个被动关节 |
| `modules/<name>/<name>_operations.xml` | 含碰撞的单舱，局部原点与参考版相同 |
| `shared/connectors/connectors_operations.xml` | 9 个连接环，使用整站坐标 |

## 分舱覆盖

[构建脚本](../scripts/station_contacts.py) 使用米制舱段坐标。扶手列按杆件数统计，最后一列已包含扶手的所有碰撞件。

| 分组 | 扶手 | 主要接触面 | 碰撞件总数 |
|---|---:|---|---:|
| Destiny | 57 | [舱壁、柜位、可操作设备、互锁](../modules/destiny/README.md) | 638 |
| Unity | 15 | 轴向通道、分支、斜角、关闭的舱门 | 84 |
| Harmony | 10 | 节点舱、四个突出舱室、关闭的舱门 | 73 |
| Tranquility | 14 | 节点舱、COLBERT、卫生区隔板、关闭的舱门 | 84 |
| Kibo | 34 | 机柜外沿、转运区、固定实验气闸、JLP 接口 | 124 |
| Columbus | 37 | 机柜外沿、顶部设备和端壁 | 121 |
| Airlock | 22 | 设备区、转接段、乘员气闸及固定出舱口 | 92 |
| JLP | 9 | 入口、关闭的舱门、机柜外沿和端壁 | 37 |
| PMM | 40 | 机柜、空柜位凹室、收窄的端部 | 182 |
| Cupola | 10 | 入口、六面斜窗、中央窗、工作站 | 52 |
| BEAM | 0 | 入口、内衬、储物区和端壁 | 22 |
| Bishop | 0 | 入口、内壁和端壁 | 21 |
| Connectors | 0 | 每环八个平面围出圆角方形通孔 | 72 |
| **总计** | **248** | **744 个扶手碰撞件，858 个其他碰撞件** | **1602** |

每根已标注扶手沿用原有 body，包含一个 `_bar`、两个 `_support_0` 和 `_support_1` 接触件以及原有视觉件和 `_center` site。握杆使用标注尺寸，支座由原始面在扶手局部系中的包围盒生成。Cupola 的支座使用独立材质网格中的面。BEAM 和 Bishop 沿用当前标注结果，未添加未经识别的握杆。

原始 ISS E 未提供这些仿真碰撞体。新增的 963 个盒和 1 个圆柱按 FBX 剖面与接触需求近似，固定柜体合并为外轮廓，部分埋入框架的边缘有意重叠以封闭接缝。除 Destiny 外没有新增独立机柜机构、活动门、抽屉、关节或执行器。细小突出件、线缆、装饰和所有柜内空腔均未逐件拟合。只建模舱内接触，外侧表面不适用于舱外任务。

## 接口和通行

[接口索引](../scripts/frames.py) 的每个连接环本身可通过。整站装配还保留 FBX 中 10 个名称以 `_Closed` 结尾的舱门实体，包括同一接口同时给出收起和关闭姿态的情况。关闭状态是本版本对可见几何的处理，未核实真实飞行构型。

- 000–005 和 007 对应的通道在装配中开放。Tranquility 内部要绕开固定设备。
- 006 位于 Kibo 与 JLP 之间，两侧均有固定的关闭舱门。008 的一端没有配对舱段，Harmony 一侧有关闭的舱门。
- BEAM 和 Cupola 的候选接口可从 Tranquility 进入。Bishop 入口朝向 Tranquility 的关闭舱门。三处都没有独立的 FBX 连接环。

新增静态碰撞件使用 `iva_collision`，组号 3，透明，掩码为 `0/1`。使用默认掩码 `1/1` 的外部物体可与其接触。Destiny 的专用机构掩码与惯量定义保持不变。用名称解析接触对象，数字 ID 会随装配与静态合并改变。

操作版重力为零，步长 2 ms，空间站固定。只有 Destiny 的 68 个可动 body 定义了正质量与惯量。当前碰撞件采用 `condim=3`，滑动摩擦系数为 1，`solref="0.02 1"`。这些参数用于仿真，未经实物标定。

## 检查

~~~powershell
python scripts/view_iss.py --collisions
python scripts/view_iss.py --collisions --module cupola
python scripts/view_iss.py --collisions --operations
python scripts/bench_operations.py --station-contacts
~~~

碰撞视图中的橙色为扶手，青色为连接环，红色为标记关闭的舱门，绿色为运动部件，其余为蓝灰色。颜色只用于查看。按 I 隔离或恢复，Tab 和 Shift+Tab 切换分组，方向键切换视角，Home 返回全景。

[验证脚本](../scripts/check_contacts.py) 比较单舱与整站子树，核对原有视觉几何，使用半径 12 mm 的探头检查握杆和支座，半径 100 mm 的探头检查各环与五条通行路线。沿途按不超过 25 mm 的间隔采样，另用横向与斜向射线排查舱壁缺口。这些测试不能保证任意机器人姿态均可通行，也不能证明所有表面无缝。

性能测试在内存中从同一份整站操作版移除 Destiny 以外的碰撞体，对比前后五种工况的 CPU 步进时间。两版均折叠静态 body，排除渲染、机器人和策略。结果写入 `build/iss_e/station-contacts-benchmark.json`。
