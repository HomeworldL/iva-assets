# Unity · ISS E

本地生成的 `unity.xml` 源自 NASA ISS E 的 `Node1`，16 个原始网格，33 个可视几何，共 52,877 个三角面。参考版关闭接触，`unity_operations.xml` 使用零重力，含 84 个固定碰撞件。

本舱有 15 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 58–72，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module unity
python scripts/view_iss.py --module unity --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
