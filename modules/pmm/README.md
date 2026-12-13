# PMM · ISS E

本地生成的 `pmm.xml` 源自 NASA ISS E 的 `PMM`，11 个原始网格，60 个可视几何，共 23,355 个三角面。参考版关闭接触，`pmm_operations.xml` 使用零重力，含 182 个固定碰撞件。

本舱有 40 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 199–238，见本地生成的 `handrails.json`。机柜独立预览包含区段内的扶手几何。

~~~sh
python scripts/view_iss.py --module pmm
python scripts/view_iss.py --module pmm --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
