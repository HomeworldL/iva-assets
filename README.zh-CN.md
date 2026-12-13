<h1 align="center"><img src="docs/media/iva-assets.svg" width="100%" alt="IVA Assets · 国际空间站舱内机器人仿真资产"></h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#舱段">舱段</a> ·
  <a href="#destiny-机构演示">机构演示</a> ·
  <a href="#项目集成">项目集成</a> ·
  <a href="#验证">验证</a> ·
  <a href="#许可与来源">许可与来源</a>
</p>

[![MuJoCo 中的 ISS E 舱内装配全景](docs/media/station.webp)](docs/media/station.webp)

**IVA Assets** 将 [NASA ISS E 舱内模型](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) 转换为 MuJoCo 场景，供导航、抓取和移动操作研究使用。你可以在 **12 个舱段**之间规划路线，定位 **248 根扶手**，或操作 Destiny 的 **68 个被动关节**。机器人和任务逻辑由下游项目提供。

## 快速开始

安装 Conda 和 Blender 4.5 LTS，将 Blender 加入 PATH，或把环境变量 `BLENDER_EXE` 指向可执行文件。以下命令在仓库根目录运行。已测试 Blender 4.5.12、Python 3.12 和 MuJoCo 4.1.0。

```sh
conda env create -f environment.yml
conda activate iva
python scripts/download.py
python scripts/build.py
python scripts/view.py
```

[下载脚本](scripts/download.py)校验 SHA-256，将 NASA 文件缓存在 `raw/nasa/iss_e/`。已有压缩包时，可将下载命令换成 `python scripts/download.py --archive /path/to/ISS_E.zip`。仓库提供构建脚本和文档，源数据、生成模型与报告保留在本地。

拖动鼠标左键旋转、右键平移、中键缩放。按 **Home** 回到全景。在整站视图中，按 **I** 单独显示当前舱段，用 **Tab** 或 **Shift+Tab** 前后切换。

```sh
python scripts/view.py --module cupola --collisions
python scripts/view.py --operations
python scripts/segment_rails.py
```

在[机构预览](iss/modules/destiny/README.md)中，按 **Space** 逐步展开，按 **Backspace** 逆序收回。运行分割脚本后，打开 `reports/handrails.html` 查看扶手实例掩码。分割预览可能省略部分纹理通道，材质效果请在 Filament 查看器中确认。

## 舱段

点击舱名查看接口、扶手和碰撞说明，点击图片查看大图。

| [Destiny](iss/modules/destiny/README.md) | [Kibo](iss/modules/kibo/README.md) | [Columbus](iss/modules/columbus/README.md) |
|:---:|:---:|:---:|
| [![从 Destiny 过道看向 Harmony](docs/media/modules/destiny.webp)](docs/media/modules/destiny.webp) | [![Kibo 过道两侧的蓝色扶手](docs/media/modules/kibo.webp)](docs/media/modules/kibo.webp) | [![Columbus 中央过道与设备柜](docs/media/modules/columbus.webp)](docs/media/modules/columbus.webp) |

| [Unity](iss/modules/unity/README.md) | [Harmony](iss/modules/harmony/README.md) | [Tranquility](iss/modules/tranquility/README.md) |
|:---:|:---:|:---:|
| [![Unity 的轴向通道与侧舱口](docs/media/modules/unity.webp)](docs/media/modules/unity.webp) | [![Harmony 乘员舱室](docs/media/modules/harmony.webp)](docs/media/modules/harmony.webp) | [![Tranquility 固定设备旁的通道](docs/media/modules/tranquility.webp)](docs/media/modules/tranquility.webp) |

| [JLP](iss/modules/jlp/README.md) | [PMM](iss/modules/pmm/README.md) | [BEAM](iss/modules/beam/README.md) |
|:---:|:---:|:---:|
| [![JLP 内的储物架](docs/media/modules/jlp.webp)](docs/media/modules/jlp.webp) | [![PMM 的机柜与收窄的端部](docs/media/modules/pmm.webp)](docs/media/modules/pmm.webp) | [![BEAM 内衬和软管](docs/media/modules/beam.webp)](docs/media/modules/beam.webp) |

| [Cupola](iss/modules/cupola/README.md) | [Airlock](iss/modules/airlock/README.md) | [Bishop](iss/modules/bishop/README.md) |
|:---:|:---:|:---:|
| [![Cupola 中央窗与六面斜窗](docs/media/modules/cupola.webp)](docs/media/modules/cupola.webp) | [![乘员气闸与关闭的出舱口](docs/media/modules/airlock.webp)](docs/media/modules/airlock.webp) | [![Bishop 圆形端壁](docs/media/modules/bishop.webp)](docs/media/modules/bishop.webp) |

### Destiny 机构演示

| EXPRESS 07 · 抽屉伸缩 | MELFI · 解锁、翻门、抽拉托盘 |
|:---:|:---:|
| [![ER07 抽屉拉出与收回](docs/media/er07.webp)](docs/media/er07.webp) | [![MELFI 转动锁柄、翻开圆门、抽出托盘](docs/media/melfi.webp)](docs/media/melfi.webp) |

动图按预设位姿展示关节运动。[Destiny 说明](iss/modules/destiny/README.md)列出了操作按键、行程、限位和接触互锁的实现方式。

### 通行示意图

![Kibo 与 JLP 之间以及 Bishop 入口均有关闭舱门，008 环未配对](docs/media/passages.svg)

**Kibo 与 JLP 之间**及 **Tranquility 通往 Bishop 的入口**均有固定关闭的舱门。**008** 环在 Harmony 一侧关闭。三条虚线表示没有独立连接环的推定接口。实际净空还取决于机器人尺寸。模型仅覆盖舱内，环号和坐标系见[连接环说明](iss/connectors/README.md)。

## 项目集成

整站入口是 `iss/interior.xml`，单舱入口是 `iss/modules/<name>/<name>.xml`。在本地使用时，保留完整的 `iss/` 或单个舱段目录，保持网格、纹理与 XML 的相对路径。直接加载无需安装项目专属 Python 包或读取额外的 JSON 索引。

```python
import mujoco as mj

model = mj.MjModel.from_xml_path("iss/interior.xml")
data = mj.MjData(model)
mj.mj_forward(model, data)
print(data.site("destiny_handrail_aft_029_center").xpos)
```

- **坐标与时间**　空间站固定，重力为零，步长 2 ms，长度单位为米。装配时只平移舱段根节点，各舱坐标轴与整站平行。
- **扶手**　整站 `model.geom_user[:, 0]` 保存实例 ID 1–248，零表示未标注。每根扶手有一个 `_center` 中心点、一个握杆碰撞体和两个支座碰撞体。Cupola 每根扶手的两个视觉件共用一个 ID。
- **接触**　整站有 1,530 个视觉件和 1,602 个碰撞件。外部物体碰撞件可使用 `contype="1" conaffinity="1"`。碰撞形状、限位与惯性参数均为仿真近似。

可选的[加载脚本](scripts/load_model.py)会把未选中的关节固定在初始位姿，并在内存中合并静态刚体。下面的示例只保留 EXPRESS 07 右抽屉的滑动关节。

```python
from scripts.load_model import load_model

model = load_model("iss/interior.xml", joints=["destiny_express_07_drawer_02_slide"])
```

| `joints` 参数 | 保留的活动关节 |
|---|---|
| `[]` | 全部固定，适合导航 |
| `["destiny_express_07_drawer_02_slide"]` | 一个抽屉 |
| `["destiny_melfi_tl_*"]` | MELFI 左上圆舱的门、锁柄与四个托盘，共六个关节 |
| 省略 | 全部 68 个被动关节 |

互锁机构应成组保留。合并后可按名称查询 geom 和 site。需要保留原始 body 名称时传入 `fuse=False`。

在其他项目中执行 `git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets`，即可用子模块固定版本。进入该目录后按上文步骤构建。

## 验证

执行 `python scripts/check.py` 检查本地构建，也可用 `python scripts/check.py ../export/iss` 检查复制后的模型。检查覆盖整站与 13 个独立模型，无需 Blender 或 FBX。

| 构建命令 | 本地输出 |
|---|---|
| `python scripts/build.py --render` | 在 `reports/renders/` 中生成 15 张 Filament 渲染图 |
| `python scripts/build.py --keep-intermediate` | 在 `reports/source/` 中保留源对象映射和机柜检查数据。随后可运行 `python scripts/view.py --rack destiny_express_01`。 |

## 许可与来源

[MIT 许可](LICENSE)覆盖贡献者原创的代码、配置、文档文字、通行图和仿真定义。分发副本或实质性部分时，请保留版权及许可声明。具体范围和例外见 [NOTICE](NOTICE)。

[ISS E 几何与纹理](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/)由 NASA 提供。NASA 和第三方材料、渲染图、动图及 IVA 系列标识均在 MIT 授权范围之外。分发构建后的模型或复用媒体前，应核对 [NASA 媒体使用指南](https://www.nasa.gov/nasa-brand-center/images-and-media/)及相关第三方条款。下游项目可以直接调用脚本，在本地下载并构建。

全景图仅为展示增加了补光。本项目独立开发，不代表 NASA，也不暗示 NASA 的认可。

---

<p align="center">
  <a href="docs/media/iva.png"><img src="docs/media/iva.png" width="96" alt="抓住扶手的 IVA 系列吉祥物"></a><br>
  <strong>IVA Robotics</strong> · <a href="docs/media/iva.svg">系列图标</a> · <a href="docs/media/iva.png">吉祥物</a>
</p>
