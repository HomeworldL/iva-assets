# Connectors · ISS E

本地生成的 `connectors.xml` 源自 NASA ISS E 的 `Module_Connectors`，9 个原始网格，按材质拆为 9 个可视几何，共 576 个三角面。参考版关闭接触，`connectors_operations.xml` 使用零重力，含 72 个固定碰撞件。

连接件沿用整站原点。9 个环各有两个端面 site 和 8 块碰撞面板，环内保留通孔。

~~~sh
python scripts/view_iss.py --module connectors
python scripts/view_iss.py --module connectors --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
