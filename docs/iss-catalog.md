# ISS E 静态装配与语义索引

[构建与原点定义](iss-e.md) · [名称规则](../scripts/catalog.py) · [扶手识别](../scripts/handrails.py) · [验收](../scripts/check_iss.py)

在仓库根目录运行 `python scripts/build_iss.py`。输入只有固定 SHA-256 的 NASA ISS E FBX，依赖与 Blender 版本见 [README](../README.md)。不读取旧版手工清单、Astrobee 或 ISS D。以下模型与 JSON 都在本地生成，不提交生成物。

## 使用哪份模型

| 文件 | 显式 body 数 | 用途 |
|---|---:|---|
| `iss_e.xml` | 570 | 正式装配，完整源层级和 248 个新增扶手子 body |
| `modules/<key>/<key>.xml`、`shared/connectors/connectors.xml` | Destiny 128，其他组 2–77 | 与整站中该分组使用同一子树，根节点平移回局部原点 |
| `build/iss_e/hierarchy.xml` | 322 | 只保留 FBX 原有 body，用于核对节点、骨骼和同级顺序 |
| `build/iss_e/racks/*.xml` | 各 1 | 独立检查指定机柜或区段，位姿使用所属舱段的局部坐标 |

MuJoCo 会另外添加 world。所有模型静态、无关节、无接触、无人工灯光。两套整站共享 594 个可视 geom、474,527 个三角面、38 个透明连接参考 site 和 248 个扶手中心 site。共拆分 25 个源材质槽，生成 258 个扶手网格和 22 个剩余网格。所有材质名称保持不变。单独复制 XML 时还需要保留其相对路径引用的共享资产。

## 名称与迁移

内部节点及 geom 使用小写字母、数字和下划线，以组名开头。末级对象名优先沿用源含义。单材质 geom 以 `_visual` 结尾，多材质 geom 再加零起始的源材质槽编号。连接环采用 `connectors_ring_002` 这样的名称。整站根节点为 `iss_e`。已有舱段名称与端口 site 保持不变。

| 原名 | FBX 对应 body / JSON 节点 | 正式版查询 |
|---|---|---|
| `US_Lab` | `destiny` | `body("destiny")` |
| `US_Lab_Int_Metals_AFT` | `destiny_metals_aft` | `geom("destiny_metals_aft_visual")` |
| `EXPRESS_Racks_ATLAS_1_Base` | `destiny_express_01` | `geom("destiny_express_01_visual")` |
| `EXPRESS_Racks_ATLAS_1_Drawer_02` | `destiny_express_01_drawer_02` | `geom("destiny_express_01_drawer_02_visual")` |

`iss_e.json` schema 4 中，`nodes` 以规范化的源节点名为键，保存原名、FBX ID、类型、父级、分组及源网格派生的全部可视 geom 名称。新增的扶手 body 没有 FBX ID。`modules[key].bodies` 给出正式模型中该组根以下的所有子 body 名及其直接父级。`geoms` 的 `node` 指向原始节点，`body` 指向正式版的实际所属 body，`mesh` 指向 OBJ 资源键。读取数值 ID 时应按名称查找，加载范围和编译设置都会影响编号。

从旧版迁移时，整站的分组根现在都在 `iss_e` 下。旧的 `destiny_cevis` 分成 `destiny_cevis_mount` 和其子节点 `destiny_cevis_bike`。`destiny_structure` 使用原始结构节点变换，舱段坐标应读取 `destiny`。6 号 EXPRESS 机柜的两个 POLAR 对象分别使用后缀 01、02，编号用于解决重名，未标注实物序列号。

## 扶手

[分离脚本](../scripts/rail_meshes.py) 在原始节点下增加 248 个独立静态 body。每个 body 坐标系以杆件中心为原点，+X 沿杆件长轴。visual 和透明中心 site 写入时均使用单位局部变换。未生成碰撞几何或关节。每个舱段的 `handrails.json`（schema 3）包含本舱的 `handrails` 和 `review`，全站的 `iss_e.json` 给出相同实例编号。

| 舱段 | 根数 | 整站实例 ID |
|---|---:|---:|
| [Destiny](../modules/destiny/README.md) | 57 | 1–57 |
| Unity | 15 | 58–72 |
| Harmony | 10 | 73–82 |
| Kibo | 34 | 83–116 |
| Columbus | 37 | 117–153 |
| Tranquility | 14 | 154–167 |
| Airlock | 22 | 168–189 |
| JLP | 9 | 190–198 |
| PMM | 40 | 199–238 |
| Cupola | 10 | 239–248 |

- 同一材质槽内识别出 238 根带成对支座的扶手。脚本先保留杆与两端主支座，再根据支座网格的面数和邻接距离匹配安装片。每个原始三角面恰好分配一次。Kibo Airlock、Columbus Starboard 和 Cupola Metal 各有一个材质槽全部分给扶手，未生成空的剩余 geom。相应的 `source_geom` 表示拆分前的名称。
- Cupola 的 10 根杆件来自 `cupola_metal`。端点 35 mm 内的支座顶点来自 `cupola_cabin`，按连通分量面数与唯一归属校验配对。杆和支座在同一个扶手 body 下各有一个 geom，共用实例 ID。读取全部视觉部件用 `geoms` 数组，兼容字段 `geom` 仅指主杆。源层级核对版中两种材质的几何分别归原节点。此项是项目几何识别，未经实物标定。
- `assembly_faces` 对应主网格的 `source_mesh`。Cupola 单独记录支座的 `mount_faces`，其网格名见 `supports[].source_mesh`。每个拆分 geom 都记录 `source_mesh` 和 `source_faces`，对应 `reference.npz` 的原始面序。
- BEAM 的 7 个带状候选缺少成对支座，保留在原网格和 `review`。Bishop 未检出满足当前规则的杆件。这些结果不能用于推断实物缺少扶手。

### 识别和坐标规则

- 按材质槽将位置舍入至 1 µm，按共享顶点求连通分量。对至少 8 面的分量计算主轴包围尺寸，长度范围 95–2300 mm，宽 27–38 mm，厚 16–22 mm。
- 对两端各取轴向 1 mm 内的端部顶点。查找同一 geom 内中心距端部均值不超过 155 mm、最近顶点间距不超过 10 mm 的最近邻分量。要求两侧邻件不同且面数相同。此规则针对当前源模型，可能把框架识别为杆，也可能漏掉一体成型、跨材质、曲杆或非对称支座。
- `center_m`、`endpoints_m`、`axes` 使用舱段坐标，`station_center_m` 使用原始整站坐标。三个轴分别按行存储，第一行为杆的长轴，第二行为截面宽轴，第三行为两者叉积。前两轴绝对值最大的分量取正。方向不代表机器人接近方向。长、宽、厚记录在 `dims_m`。端点之间的距离是网格轴向跨度，未扣除抓取间隙。
- `faces` 与 `supports[].faces` 分别记录杆件与最近的支座候选在拆分前对应材质槽中的面序号，用零起始、左闭右开的区间表示。同材质安装片另记于 `supports[].backing_faces`。编号按源网格、面序确定，属于此资源版本。用 `source_sha256` 核对输入。未定义抓取可行性标签。

### 分割和查看

运行 `python scripts/segment_rails.py` 生成 `build/iss_e/handrails.html`、`handrail-coverage.json` 和各舱的 `<key>_masks/`。可用 `--module cupola` 只导出指定舱段。原始标签为 8 位单通道 `*_id.png`，背景和其他几何为 0。使用 `instance_lut` 按当前模型的 geom 名重建实例映射，关闭离屏多重采样。逐根视角允许包含其他可见实例。示例图由 Classic 渲染，单通道金属贴图可能被跳过，PBR 外观请用 Filament 查看。

`view_iss.py` 在编译前记录分组原点和 geom 归属，再将全部静态 body 合并到 world。保留几何名称和 site。窗口按 `I` 隔离和恢复，用 `Tab` 和 `Shift+Tab` 切换舱段。`data.body(...)` 按名称查询适用于原始未合并模型，合并后读取 `data.site(rail["site"]).xpos`。

读取示例在仓库根目录运行。若整站随外部环境移动，使用运行时分组变换计算世界坐标。

~~~python
import json
from pathlib import Path

import mujoco
import numpy as np

catalog = json.loads(Path("iss_e.json").read_bytes())
rail = catalog["handrails"]["destiny_handrail_aft_029"]
model = mujoco.MjModel.from_xml_path("iss_e.xml")
data = mujoco.MjData(model)
mujoco.mj_forward(model, data)
module = data.body(rail["module"])
rotation = module.xmat.reshape(3, 3)
center_world = module.xpos + rotation @ rail["center_m"]
ends_world = np.asarray(rail["endpoints_m"]) @ rotation.T + module.xpos
print(center_world, ends_world, model.geom(rail["geom"]).id)
~~~

## 机柜边界

`racks` 区分原始 EXPRESS 基座及其子件（`express`）和原始命名可确认的区域（`rack_section`）。每项的 `members` 对应源节点，`geoms` 可在默认模型中直接查询，`drawers` 只指向源文件明确命名的抽屉，`xml` 是仓库相对路径。12 组 EXPRESS 对应 97 个节点，其中有 13 个抽屉面片。它们只有正面，尚未建立箱体、铰链、把手或滑动关节。

22 个区段按原网格边界独立导出，有的跨越多个柜位。排除名称中明确的 NoRack 与 LIGHTS。没有根据贴图猜测柜体边界。独立视图共享原网格和材质，整站不会重复加载独立视图。下游任务替换工位时可使用 `geoms` 列表确定要隐藏或替换的集合。

~~~powershell
python scripts/view_iss.py --rack destiny_express_01
python scripts/view_iss.py --rack destiny_racks_001
python scripts/check_iss.py --render
python scripts/bench_static.py
~~~

最后一项将各布局的 CPU 计时写入 `build/iss_e/static-benchmark.json`。正式 XML 关闭静态合并。测试脚本只在内存中开启 `fusestatic`，用 `fuse="false"` 指定要保留的节点，检查编译后的 body 和 site 数量及扶手中心位置。下游开启合并时，读取保留下来的 site 与 geom，避免依赖已合并的 body 名。

| 测试布局 | 含 world 的 body 数 | 用途 |
|---|---:|---|
| `full`、`full_repeat` | 571 | 正式版及重复测量 |
| `hierarchy` | 323 | 原始层级核对版 |
| `interactive` | 97 | 保留 13 个分组、34 个机柜或区段、13 个抽屉和 36 个舱口或门节点 |
| `modules` | 14 | 仅保留各组根 |
| `single` | 2 | 仅保留整站根 |
| `no_rail_sites` | 571 | 正式版移除 248 个扶手参考点 |
| `fused` | 1 | 查看器采用的全合并布局，只有 world |

每组预热 500 步，15 轮各 2,000 步。模型不包含机器人、接触和渲染。JSON 读取和模型编译不在计时区间内，实际训练速度需在任务环境中另测。
