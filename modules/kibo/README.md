# Kibo · ISS E

本地生成的 `kibo.xml` 源自 NASA ISS E 的 `JPM`，41 个原始网格，95 个可视几何，共 27,789 个三角面。参考版关闭接触，`kibo_operations.xml` 使用零重力，含 124 个固定碰撞件。

本舱有 34 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 83–116，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module kibo
python scripts/view_iss.py --module kibo --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
