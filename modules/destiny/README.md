# Destiny · FBX 层级与扶手实例

从仓库根目录运行 `python scripts/build_iss.py`，由固定版本的 NASA ISS E FBX 生成 `destiny.xml`、`handrails.json` 和 `assets/`。模型保留 66 个原始网格对象对应的 67,138 个三角面、UV、法线及材质，按材质槽和扶手分为 137 个可视 geom。未添加关节、碰撞、光源或相机。

## 层级

单舱有 128 个显式 body，包括原始 66 个网格节点和 5 个空节点，以及项目新增的 57 个扶手。MuJoCo 另加 world。保留 `destiny` 的局部原点和两个连接口 site。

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

| 部位 | 语义名称 | 实例 ID |
|---|---|---:|
| 背景与其他几何 | 其余像素 | 0 |
| 后部 | `destiny_handrail_aft_001` 至 `_030` | 1–30 |
| 前部 | `destiny_handrail_fwd_001` 至 `_027` | 31–57 |

`handrails.json` schema 3 中的 `body` 对应独立扶手，`parent` 对应源节点。分割使用 `instance_id`。本版编号沿用固定 FBX 的语义名称顺序。MuJoCo 编译时分配的 geom 数字 ID 在整站与单舱之间会改变。索引同时收录于 `iss_e.json`，整站 248 个编号互不重复。

每套扶手使用一个 OBJ。脚本从同一材质槽提取杆件和两端支座，再根据源连通分量包围盒中心距离分配邻接安装片。标准支座使用 50 mm 搜索半径，入口的 232 面支座使用 80 mm。检查安装片面数和唯一归属，要求原网格所有三角面恰好出现一次。特殊支座直接沿用 FBX 形状。几何判定属于本项目对模型的标注，未校准实物。编号只覆盖本版识别到的 57 根。

例如实例 29 使用以下名称。

| 类型 | 名称 |
|---|---|
| 语义 ID 和 mesh | `destiny_handrail_aft_029` |
| 视觉 geom | `destiny_handrail_aft_029_visual` |
| 透明 site | `destiny_handrail_aft_029_center` |
| 扶手 body | `destiny_handrail_aft_029` |
| 父 body | `destiny_metals_aft` |

site 放在杆件包围盒中心，局部 +X 沿杆件长轴，+Y 沿截面宽轴，+Z 由叉积确定。该坐标系不预设机器人抓握姿态。JSON 的 `axes` 按行存储三个轴，对应 MuJoCo 的 `site_xmat` 转置。长度单位为米。网格文件局部坐标与 site 一致，MuJoCo 加载 mesh 后可能重新居中，因此任务坐标优先读取 site。

## 查看和导出

~~~powershell
conda activate iva
python scripts/view_iss.py --module destiny
python scripts/segment_destiny.py
~~~

[分割脚本](../../scripts/segment_rails.py) 使用 MuJoCo Classic 的物体编号和类型生成单通道、8 位无损 PNG。输出在 `build/iss_e/destiny_masks/`。以 `_id.png` 为训练标签，`_overlay.png` 仅用于查看。五组示例分别保存彩色图、标签图和叠加图。`instances/` 保存逐根定向检查的标签图，仍包含同一视角内其他可见的扶手。`coverage.json` 记录相机位置和目标扶手可见像素数。Classic 可能跳过单通道金属贴图，检查 PBR 外观使用 Filament Viewer。

分割导出会在创建 Classic 渲染器前关闭离屏多重采样，避免边缘像素混合不同实例的编号。该设置只作用于脚本内的模型，MJCF 不保存渲染设置。

从其他任务调用时，将 `scripts/` 加入模块搜索路径，使用同一模型创建 LUT。对每个相机帧调用一次 `instance_mask`。

~~~python
import json
from pathlib import Path
from segment_destiny import instance_lut, instance_mask
import mujoco

rails = json.loads(Path("modules/destiny/handrails.json").read_bytes())["handrails"]
lut = instance_lut(model, rails)
model.vis.quality.offsamples = 0
with mujoco.Renderer(model) as renderer:
    renderer.enable_segmentation_rendering()
    renderer.update_scene(data, camera=cam)
    labels = instance_mask(renderer.render(), lut)
rail_29 = labels == 29
~~~

[整站构建与验收](../../docs/iss-e.md) · [语义索引](../../docs/iss-catalog.md)
