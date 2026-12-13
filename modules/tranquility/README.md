# Tranquility · ISS E

本地生成的 `tranquility.xml` 源自 NASA ISS E 的 `Node3`，22 个原始网格，40 个可视几何，共 46,685 个三角面。参考版关闭接触，`tranquility_operations.xml` 使用零重力，含 84 个固定碰撞件。

本舱有 14 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 154–167，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module tranquility
python scripts/view_iss.py --module tranquility --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
