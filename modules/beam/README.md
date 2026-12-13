# BEAM · ISS E

本地生成的 `beam.xml` 源自 NASA ISS E 的 `BEAM_Empty`，1 个原始网格，1 个可视几何，共 53,247 个三角面。参考版关闭接触，`beam_operations.xml` 使用零重力，含 22 个固定碰撞件。

7 个带状候选保留在原网格，记录于 `handrails.json` 的 `review`，未分配刚性扶手 ID。

~~~sh
python scripts/view_iss.py --module beam
python scripts/view_iss.py --module beam --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
