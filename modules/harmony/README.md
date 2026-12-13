# Harmony · ISS E

本地生成的 `harmony.xml` 源自 NASA ISS E 的 `Node2`，31 个原始网格，47 个可视几何，共 45,847 个三角面。源对象 Node2_Int_Rack.PRT 有两个退化三角面，保留原位置，6 个零法线角点使用备用方向。参考版关闭接触，`harmony_operations.xml` 使用零重力，含 73 个固定碰撞件。

本舱有 10 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 73–82，见本地生成的 `handrails.json`。

~~~sh
python scripts/view_iss.py --module harmony
python scripts/view_iss.py --module harmony --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
