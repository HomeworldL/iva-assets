"""MJCF constructors for articulated parts and their grasp points."""

import numpy as np
from builder.common.mjcf import add as ADD
from builder.common.mjcf import fmt
from builder.common.parts import solid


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
        range=f"0 {limit}",
    )


def cuboid(mass, dims):
    d = np.square(dims)
    return mass * (d.sum() - d) / 12


def panel_body(body, rect, offset=0):
    x0, x1, z0, z1 = rect
    center = np.array([(x0 + x1) / 2, offset, (z0 + z1) / 2])
    body.set("pos", fmt(center))
    return center, x1 - x0, z1 - z0
