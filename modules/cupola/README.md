# Cupola · ISS E

本地生成的 `cupola.xml` 源自 NASA ISS E 的 `Cupola`，11 个原始网格，30 个可视几何，共 31,102 个三角面。保留 22 个静态骨骼坐标系和玻璃的源透明度。窗盖保持 FBX 初始姿态，未建立活动铰链。参考版关闭接触，`cupola_operations.xml` 使用零重力，含 52 个固定碰撞件。

本舱有 10 个独立扶手 body 和对应的透明中心 site。整站实例 ID 为 239–248，见本地生成的 `handrails.json`。每根的金属杆和舱壁支座分用两个 visual geom，共用一个实例 ID。

~~~sh
python scripts/view_iss.py --module cupola
python scripts/view_iss.py --module cupola --collisions
~~~

[坐标与接口](../../docs/iss-e.md) · [碰撞覆盖](../../docs/station-contacts.md) · [语义索引](../../docs/iss-catalog.md)
