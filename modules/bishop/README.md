# Bishop · ISS E

本地生成的 `bishop.xml` 源自 NASA ISS E 的 `Bishop Empty`，含 2 个原始网格，含 2 个可视几何，共 57,278 个三角面。静态预览，接触关闭。

在单独加载和整站装配中，分组根节点均为 `bishop`。保留源层级，共 3 个显式 body。[语义索引](../../docs/iss-catalog.md)保留原名和父子关系。单独加载时使用舱段局部原点，整站装配时由根节点平移复位。接口 site 完全透明。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

当前识别规则未检出具备成对支座的扶手。

~~~powershell
python scripts/view_iss.py --module bishop
~~~
