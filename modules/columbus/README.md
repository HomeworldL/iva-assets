# Columbus · ISS E

本地生成的 `columbus.xml` 源自 NASA ISS E 的 `Columbus`，含 38 个原始网格，含 88 个可视几何，共 25,470 个三角面。静态预览，接触关闭。源对象 Columbus_Patches 的两个三角面有 6 个零法线角点，用各面几何法线补齐。

在单独加载和整站装配中，分组根节点均为 `columbus`。保留源层级，共 77 个显式 body。[语义索引](../../docs/iss-catalog.md)保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

本舱有 37 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 117–153，见本地生成的 `handrails.json`。

~~~powershell
python scripts/view_iss.py --module columbus
python scripts/segment_rails.py --module columbus
~~~
