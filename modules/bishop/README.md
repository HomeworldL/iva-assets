# Bishop · ISS E

本地生成的 `bishop.xml` 源自 NASA ISS E 的 `Bishop Empty`，2 个原始网格，2 个可视几何，共 57,278 个三角面。参考版关闭接触，`bishop_operations.xml` 使用零重力，含 21 个固定碰撞件。

当前识别规则未检出具备成对支座的扶手。

~~~sh
python scripts/view_iss.py --module bishop
python scripts/view_iss.py --module bishop --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
