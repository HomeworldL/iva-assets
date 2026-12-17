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

**IVA Assets** 将 [NASA ISS E 舱内模型](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/) 转换为 MuJoCo 场景，供导航、抓取和移动操作研究使用。你可以在 **12 个舱段**之间规划路线，定位 **248 根扶手**，或操作 Destiny 的 **97 个被动关节**。机器人和任务逻辑由下游项目提供。

## 快速开始

仓库包含整站、12 个舱段和 9 个连接环的 MJCF 及 OBJ 网格。扶手和机柜活动件已拆分。在仓库根目录运行以下命令即可补齐贴图，这一步只需 Python 3.12 标准库。

```sh
python scripts/download.py
```

[下载脚本](scripts/download.py)获取 NASA ISS E 压缩包，用 SHA-256 校验压缩包和 FBX，将源文件缓存在 `raw/nasa/iss_e/`。已有官网压缩包时，可离线运行 `python scripts/download.py --archive /path/to/ISS_E.zip`。

脚本会用 FBX 内嵌的原始 PNG 补齐缺失贴图，并**覆盖已修改的贴图**。内容一致的贴图、XML 和 OBJ 保持不变。

完成后即可用 MuJoCo 4.1.0 [加载整站模型](#项目集成) `iss/interior.xml`。只有重新构建几何时才需要 Blender。

### 查看与验收

查看器和物理检查使用项目环境。

```sh
conda env create -f environment.yml
conda activate iva
python scripts/check.py --exact
python scripts/view.py
```

拖动鼠标左键旋转、右键平移、中键缩放。按 **Home** 回到全景。在整站视图中，按 **I** 单独显示当前舱段，用 **Tab** 或 **Shift+Tab** 前后切换。

按 **V** 只看视觉模型（默认），**C** 只看碰撞体，**B** 等比例叠加两层。切换时保持当前相机和舱段。启动时可任选 `--visual`、`--collisions`、`--overlay`（别名 `--叠加`）。整站、单舱和机构预览均支持切换，`--rack` 仅提供视觉模型。

```sh
python scripts/view.py --module destiny --overlay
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
- **角度单位**　所有 MJCF 均声明 `<compiler angle="radian">`。合并到弧度制机器人场景时，直接使用 `euler` 和铰链关节的 `range`，无需再次换算。滑动关节行程以米为单位。
- **扶手**　整站 `model.geom_user[:, 0]` 保存实例 ID 1–248，零表示未标注。每根扶手有一个 `_center` 中心点、一根握杆和两个支座。所有 `_bar` 均采用原握杆顶点生成的凸包。每个支座由两个盒体组成，如 `_support_0` 和 `_support_0_base`。MuJoCo 编译时会重设网格局部坐标，定位握杆请用中心 site。Cupola 每根扶手的两个视觉件共用一个 ID。
- **安装结构**　槽形导轨用两条轨唇近似，Kibo 采用实心凸条。叠加视图中，橙色表示扶手，青色表示机柜导轨。端框、斜支座和 Cupola 窗框支座按局部结构拟合。
- **接触**　整站有 1,869 个视觉件和 3,117 个碰撞件。外部物体碰撞件可使用 `contype="1" conaffinity="1"`。碰撞形状、限位与惯性参数均为仿真近似。

### 按舱段或柜位删除关节

[加载脚本](scripts/load_model.py)只修改内存中的模型。用 `remove_joints` 删除指定范围，或用 `joints` 只保留指定范围。两者任选其一。被删除的机构固定在初始位姿，保留视觉、碰撞和 site。默认合并静态刚体。若需保留原 body 名称，可传入 `fuse=False`。

```python
from scripts.load_model import load_model

path = "iss/interior.xml"
model = load_model(path, remove_joints=["destiny:O1", "destiny:O3"])
# 还剩 84 个关节和 6 条联动约束
```

| 参数 | 整站剩余关节 | 剩余联动约束 |
|---|---:|---:|
| 省略 | 97 | 8 |
| `remove_joints="all"` 或 `joints=[]` | 0 | 0 |
| `remove_joints="destiny"` | 0 | 0 |
| `remove_joints="destiny:O3"` | 90 | 8 |
| `joints="destiny:O3"` | 7 | 0 |
| `joints=["destiny:O1", "destiny:P6"]` | 15 | 2 |
| `joints="destiny_express_07_drawer_02_slide"` | 3 | 1 |
| `joints="destiny_lab1o3_door_01_hinge"` | 4 | 0 |
| `joints="destiny_melfi_tl_*"` | 6 | 0 |

所有活动关节目前都在 Destiny。舱名和柜位不区分大小写，整站和单舱均用 `destiny:O1` 这样的写法。O5、O6 等固定柜位可以选中，删除时不会改变关节数。不存在的柜位会报错。下表为按柜位删除时一并删除的关节数。

| Destiny | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| O 舱顶 | 6 | 6 | 7 | 7 | 0 | 0 |
| P 左舷 | 0 | 7 | 0 | 8 | 0 | 9 |
| D 舱底 | 0 | 0 | 0 | 0 | 0 | 10 |
| S 右舷 | 24 | 4 | 0 | 0 | 0 | 9 |

原有关节名和通配符仍可用。选中同一扇门的任一滑扣或门轴时，该门整组处理。EXPRESS 抽屉的滑轨、锁柄、锁销和等式约束一起处理。按名称选择 MELFI 时请使用整组通配符。下游在编译前拼装机器人可使用相同参数调用 `prepare_model`。

```bash
python scripts/load_model.py --names
python scripts/view.py --remove-joints all
python scripts/view.py --module destiny --remove-joints destiny:O1 destiny:O3
python scripts/view.py --operations --keep-joints destiny:P6
```

在其他项目中用 Git 子模块固定版本，可直接从父项目运行下载脚本。

```sh
git submodule add https://github.com/HomeworldL/iva-assets.git assets/iva_assets
python assets/iva_assets/scripts/download.py
```

在父项目中加载 `assets/iva_assets/iss/interior.xml` 即可使用整站模型。

## 验证

执行 `python scripts/check.py` 检查本地构建，也可用 `python scripts/check.py ../export/iss` 检查包含 `assembly.json` 的副本。脚本先检查装配一致性，再用 MuJoCo 验证整站与 13 个独立模型，无需 Blender 或 FBX。加上 `--exact` 后，还会根据固定的 SHA-256 清单核对全部 14 个 XML、664 个 OBJ 和 151 个 PNG。

### 从单舱 XML 装配整站

[装配脚本](scripts/assemble.py)读取 12 个舱的 XML、`iss/connectors/connectors.xml` 和 [assembly.json](iss/assembly.json)，只更新 `iss/interior.xml`。这一步只需 Python 标准库。下游仍直接加载整站 XML，无需读取 JSON。

```sh
python scripts/assemble.py
python scripts/assemble.py --check
```

单舱根节点保持局部原点。整站顺序和位姿由 `assembly.json` 指定，`pos` 单位为米，`quat` 顺序为 `w x y z`。修改单舱 XML 或位姿后重新装配。`--check` 在内存中重建并逐字节比较，发现差异时返回非零状态，保留现有文件。两条命令都可追加资产目录，例如 `python scripts/assemble.py --check ../export/iss`。

### 从原始 FBX 重建

仅在开发资产或复现实验时使用。先运行 `python scripts/download.py` 缓存 NASA 源文件，激活上面的 Conda 环境。将 Blender 4.5 LTS 加入 PATH，或将 `BLENDER_EXE` 指向可执行文件。基准环境为 Blender 4.5.12、Python 3.12.16 和 MuJoCo 4.1.0。

[构建脚本](scripts/build.py)每次从缓存的 FBX 开始，在指定阶段停止。每次只输出所选阶段，包含独立的单舱模型、连接环、网格、贴图、装配位姿和整站 XML。前三个阶段没有关节，保存在 Git 忽略的 `build/` 目录。

| 构建命令 | 结果 | 整站入口 |
|---|---|---|
| `python scripts/build.py --stage visual` | 原始视觉，扶手未拆分，无碰撞 | `build/visual/interior.xml` |
| `python scripts/build.py --stage collisions` | 加入各舱静态碰撞、固定设备、导轨和关闭面 | `build/collisions/interior.xml` |
| `python scripts/build.py --stage handrails` | 拆分扶手，加入握杆、支座碰撞和抓取点 | `build/handrails/interior.xml` |
| `python scripts/build.py --stage mechanisms` | 用活动件替换关闭面，加入关节、联动和锁止 | `iss/interior.xml` |

静态阶段用 37 个关闭面覆盖 Destiny 的抽屉、柜门和圆盖。完整构建会检查替换前后的形状、尺寸和零位姿。查看中间结果时，给查看器传入相同的阶段名。省略 `--module destiny` 可查看整站。

```sh
python scripts/view.py --stage visual --module destiny
python scripts/view.py --stage collisions --module destiny --collisions
python scripts/view.py --stage handrails --module destiny --overlay
python scripts/assemble.py --check build/handrails
```

省略 `--stage` 默认构建完整模型，会覆盖 `iss/` 下的 XML、OBJ、贴图和 `assembly.json`。要保留修改，请将改动写入对应的[构建模块](scripts/builder/README.md)。

```sh
python scripts/build.py
python scripts/check.py --exact
git diff --stat -- iss/
```

| 构建命令 | 本地输出 |
|---|---|
| `python scripts/build.py --render` | 在 `reports/renders/` 中生成 15 张 Filament 渲染图 |
| `python scripts/build.py --keep-intermediate` | 在 `reports/source/` 中保留源对象映射和机柜检查数据。随后可运行 `python scripts/view.py --rack destiny_express_01`。 |

中间阶段使用 `--keep-intermediate` 时，检查数据保存在 `reports/source/<stage>/`，查看机柜时也要传入相同的 `--stage`。

## 许可与来源

[MIT 许可](LICENSE)覆盖贡献者原创的代码、配置、文档文字、通行图和仿真定义。分发副本或实质性部分时，请保留版权及许可声明。具体范围和例外见 [NOTICE](NOTICE)。

[ISS E 几何与纹理](https://science.nasa.gov/3d-resources/international-space-station-iss-e-internal/)由 NASA 提供。NASA 和第三方材料、渲染图、动图及 IVA 系列标识均在 MIT 授权范围之外。分发构建后的模型或复用媒体前，应核对 [NASA 媒体使用指南](https://www.nasa.gov/nasa-brand-center/images-and-media/)及相关第三方条款。

全景图仅为展示增加了补光。本项目独立开发，不代表 NASA，也不暗示 NASA 的认可。

---

<p align="center">
  <a href="docs/media/iva.png"><img src="docs/media/iva.png" width="96" alt="抓住扶手的 IVA 系列吉祥物"></a><br>
  <strong>IVA Robotics</strong> · <a href="docs/media/iva.svg">系列图标</a> · <a href="docs/media/iva.png">吉祥物</a>
</p>
