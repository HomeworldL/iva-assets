# Destiny · ISS E 的 US_Lab 舱段

本地生成的 `destiny.xml` 源自 NASA ISS E 的 `US_Lab`，含 66 个原始网格和 5 个空节点，按材质拆为 80 个可视几何，共 67,138 个三角面。

在单独加载和整站装配中，分组根节点均为 `destiny`。内部对象保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

~~~powershell
python scripts/view_iss.py --module destiny
~~~
