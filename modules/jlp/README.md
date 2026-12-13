# JLP · ISS E

本地生成的 `jlp.xml` 源自 NASA ISS E 的 `JLP`，6 个原始网格，15 个可视几何，共 10,374 个三角面。参考版关闭接触，`jlp_operations.xml` 使用零重力，含 37 个固定碰撞件。

本舱有 9 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 190–198，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module jlp
python scripts/view_iss.py --module jlp --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
