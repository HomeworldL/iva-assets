# BEAM · ISS E

本地生成的 `beam.xml` 源自 NASA ISS E 的 `BEAM_Empty`，含 1 个原始网格，按材质拆为 1 个可视几何，共 53,247 个三角面。静态预览，接触关闭。

PBR 模型保留原始对象名和父级，使用整站米制坐标。查看相机与照明由脚本控制，资产中没有额外光源、相机或 site。见[整站基线与验收](../../docs/iss-e.md)。

~~~powershell
python scripts/view_iss.py --module beam
~~~
