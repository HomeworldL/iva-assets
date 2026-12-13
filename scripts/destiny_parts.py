"""Shared dimensions, local frames and MJCF constructors for Destiny equipment."""

import xml.etree.ElementTree as ET

import numpy as np
from build_iss import fmt
from mjcf_defaults import VISUAL

ADD = ET.SubElement
ER = "destiny_express_07"
DRAWERS = {
    ER + "_drawer_01": 0.20,
    ER + "_drawer_02": 0.36,
    "destiny_express_01_drawer_02": 0.36,
    "destiny_express_02_drawer_01": 0.36,
    "destiny_express_06_drawer": 0.36,
}
S1 = "destiny_racks_001"
PART = "US_Lab_Int_Racks_001__0"
# With the observer facing S1, right = -X, up = +Z, out = +Y in Destiny.
AXES = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)


def frame(center, rotation=AXES):
    t = np.eye(4)
    t[:3, :3] = rotation
    t[:3, 3] = center
    return t


def bounds(t):
    return np.array([t.min((0, 1)), t.max((0, 1))])


def solid(body, tag, shape, pos, size, color, contact=None, **kwargs):
    """Emit a visual, a collision primitive, or both from one shape definition."""
    assert color is not None or contact is not None
    name = body.get("name") + "_" + tag
    attrs = dict(type=shape, size=fmt(np.atleast_1d(size)), **kwargs)
    if pos is not None:
        attrs["pos"] = fmt(pos)
    if color is not None:
        ADD(
            body,
            "geom",
            {"class": VISUAL},
            name=name + "_visual" if contact else name,
            material="destiny_ops_" + color,
            **attrs,
        )
    if contact is not None:
        ADD(body, "geom", {"class": contact}, name=name, **attrs)


def box(body, tag, pos, dims, color="alloy", contact=None, **kw):
    solid(body, tag, "box", pos, np.array(dims) * 0.5, color, contact, **kw)


def bar(body, tag, start, end, r, color="grip", contact=None):
    solid(body, tag, "capsule", None, r, color, contact, fromto=fmt([*start, *end]))


def point(body, tag, pos):
    ADD(
        body,
        "site",
        {"class": "iva_target"},
        name=body.get("name") + "_" + tag,
        pos=fmt(pos),
    )


def moving(
    body,
    kind,
    axis,
    limit,
    mass,
    com,
    inertia,
    *,
    joint_class,
    pivot=(0, 0, 0),
):
    ADD(body, "inertial", pos=fmt(com), mass=str(mass), diaginertia=fmt(inertia))
    return ADD(
        body,
        "joint",
        {"class": joint_class},
        name=body.get("name") + "_" + kind,
        type=kind,
        pos=fmt(pivot),
        axis=fmt(axis),
        range=fmt([0, limit]),
    )


def cuboid(mass, dims):
    d = np.square(dims)
    return mass * (d.sum() - d) / 12
