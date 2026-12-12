# BEAM · ISS E

本地生成的 `beam.xml` 源自 NASA ISS E 的 `BEAM_Empty`，含 1 个原始网格，按材质拆为 1 个可视几何，共 53,247 个三角面。静态预览，接触关闭。

在单独加载和整站装配中，分组根节点均为 `beam`。内部对象保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

~~~powershell
python scripts/view_iss.py --module beam
~~~
