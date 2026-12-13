# Kibo · ISS E

本地生成的 `kibo.xml` 源自 NASA ISS E 的 `JPM`，含 41 个原始网格，含 95 个可视几何，共 27,789 个三角面。静态预览，接触关闭。

在单独加载和整站装配中，分组根节点均为 `kibo`。保留源层级，共 77 个显式 body。[语义索引](../../docs/iss-catalog.md)保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

本舱有 34 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 83–116，见本地生成的 `handrails.json`。

~~~powershell
python scripts/view_iss.py --module kibo
python scripts/segment_rails.py --module kibo
~~~
