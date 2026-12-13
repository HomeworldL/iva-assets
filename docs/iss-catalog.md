# ISS E 命名与实例标注

[构建与原点定义](iss-e.md) · [名称规则](../scripts/builder/catalog.py) · [扶手识别](../scripts/builder/handrails.py) · [验收](../scripts/checks/geometry.py)

[整站与单舱](../iss/README.md) 均包含接触几何，只有 [Destiny](../iss/modules/destiny/README.md) 含活动机构。加载时可以按任务冻结关节。

## 名称

内部节点及 geom 使用小写字母、数字和下划线，以组名开头。末级对象名优先沿用源含义。单材质 geom 以 `_visual` 结尾，多材质 geom 再加零起始的源材质槽编号。连接环采用 `connectors_ring_002` 这样的名称。整站根节点为 `iss_e`。已有舱段名称与端口 site 保持不变。

| 原名 | FBX 对应 body | 正式版查询 |
|---|---|---|
| `US_Lab` | `destiny` | `body("destiny")` |
| `US_Lab_Int_Metals_AFT` | `destiny_metals_aft` | `geom("destiny_metals_aft_visual")` |
| `EXPRESS_Racks_ATLAS_1_Base` | `destiny_express_01` | `geom("destiny_express_01_visual")` |
| `EXPRESS_Racks_ATLAS_1_Drawer_02` | `destiny_express_01_drawer_02` | `geom("destiny_express_01_drawer_02_visual")` |

MuJoCo 数值 ID 随加载范围及编译选项变化。按名称查找对象，按实例标签比较跨模型的分割结果。

整站分组根均位于 `iss_e` 下。读取舱段位姿请使用分组根，如 `destiny`。名称中的序号只用于区分同名对象。

## 扶手

[分离脚本](../scripts/builder/handrails.py) 在原始节点下增加 248 个独立静态 body。每个 body 坐标系以杆件中心为原点，+X 沿杆件长轴。visual 和透明中心 site 写入时均使用单位局部变换。视觉 geom 的 `user[0]` 为稳定实例 ID。背景为 0，Cupola 每根扶手的握杆和支座共用编号。248 个实例对应 258 个带标注的视觉 geom。碰撞件不参与分割。没有扶手的单舱可以没有自定义 geom 字段。

| 舱段 | 根数 | 整站实例 ID |
|---|---:|---:|
| [Destiny](../iss/modules/destiny/README.md) | 57 | 1–57 |
| Unity | 15 | 58–72 |
| Harmony | 10 | 73–82 |
| Kibo | 34 | 83–116 |
| Columbus | 37 | 117–153 |
| Tranquility | 14 | 154–167 |
| Airlock | 22 | 168–189 |
| JLP | 9 | 190–198 |
| PMM | 40 | 199–238 |
| Cupola | 10 | 239–248 |

238 根扶手的杆和支座来自同一材质槽。Cupola 其余 10 根的支座来自另一材质槽。BEAM 中 7 个候选件缺少成对支座，Bishop 未检出满足规则的杆件。

### 读取标注

~~~python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss/interior.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
name = "destiny_handrail_aft_001"
rail_id = int(model.geom(name + "_visual").user[0])
center = data.site(name + "_center").xpos
axis = data.site(name + "_center").xmat.reshape(3, 3)[:, 0]
size = 2 * model.geom(name + "_bar").size
~~~

合并静态 body 后，site 和 geom 仍可按名称读取。握杆长度为几何跨度，不代表手指净空。

### 识别和坐标规则

- 按材质槽将位置舍入至 1 µm，按共享顶点求连通分量。对至少 8 面的分量计算主轴包围尺寸，长度范围 95–2300 mm，宽 27–38 mm，厚 16–22 mm。
- 对两端各取轴向 1 mm 内的端部顶点。查找同一 geom 内中心距端部均值不超过 155 mm、最近顶点间距不超过 10 mm 的最近邻分量。要求两侧邻件不同且面数相同。此规则针对当前源模型，可能把框架识别为杆，也可能漏掉一体成型、跨材质、曲杆或非对称支座。

### 分割和查看

运行 `python scripts/segment_rails.py`，也可用 `--module cupola` 只导出一个舱段。单通道 `*_id.png` 像素值来自模型的 `geom_user`。关闭多重采样，避免混合相邻实例的颜色编码。Classic 渲染器可能跳过单通道贴图，PBR 外观请用 Filament 查看。

### 柜位

FBX 包含 12 组 EXPRESS 和 22 个机柜网格区段。区段可能跨越多个柜位。仅 [Destiny](../iss/modules/destiny/README.md) 进一步划分为 24 个物理位置。机构参数从关节、惯量和 site 读取，面索引和原始节点映射仅用于构建和验收。
