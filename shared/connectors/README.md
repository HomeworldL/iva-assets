# Connectors · ISS E

本地生成的 `connectors.xml` 源自 NASA ISS E 的 `Module_Connectors`，含 9 个原始网格，按材质拆为 9 个可视几何，共 576 个三角面。静态预览，接触关闭。

在单独加载和整站装配中，分组根节点均为 `connectors`。保留源层级，共 10 个显式 body。静态 geom 挂在对应的网格节点下。[语义索引](../../docs/iss-catalog.md)保留原名和父子关系。连接件组沿用整站原点，含 18 个透明端面 site。查看相机与照明由脚本控制。见[整站基线与验收](../../docs/iss-e.md)。

~~~powershell
python scripts/view_iss.py --module connectors
~~~
