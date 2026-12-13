# Columbus · ISS E

本地生成的 `columbus.xml` 源自 NASA ISS E 的 `Columbus`，38 个原始网格，88 个可视几何，共 25,470 个三角面。源对象 Columbus_Patches 的两个三角面有 6 个零法线角点，用各面几何法线补齐。参考版关闭接触，`columbus_operations.xml` 使用零重力，含 121 个固定碰撞件。

本舱有 37 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 117–153，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module columbus
python scripts/view_iss.py --module columbus --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
