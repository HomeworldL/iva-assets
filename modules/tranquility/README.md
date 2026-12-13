# Tranquility · ISS E

本地生成的 `tranquility.xml` 源自 NASA ISS E 的 `Node3`，含 22 个原始网格，含 40 个可视几何，共 46,685 个三角面。静态预览，接触关闭。

在单独加载和整站装配中，分组根节点均为 `tranquility`。保留源层级，共 38 个显式 body。[语义索引](../../docs/iss-catalog.md)保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

本舱有 14 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 154–167，见本地生成的 `handrails.json`。

~~~powershell
python scripts/view_iss.py --module tranquility
python scripts/segment_rails.py --module tranquility
~~~
