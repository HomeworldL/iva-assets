"""Simplified static interior contacts for the pinned ISS E mesh, in metres."""

import xml.etree.ElementTree as ET

import numpy as np
from builder.common.mjcf import COLLISION, fmt, pose

X, Y, Z = range(3)
BASIS = np.eye(3)


def primitive(body, tag, pos, dims, rotation=None, kind="box"):
    assert np.min(dims) > 0, (tag, dims)
    attrs = {"pos": fmt(pos)}
    if rotation is not None:
        tf = np.eye(4)
        tf[:3, 3] = pos
        tf[:3, :3] = rotation
        attrs = pose(tf)
    ET.SubElement(
        body,
        "geom",
        {"class": COLLISION},
        name=f"{body.get('name')}_{tag}",
        type=kind,
        size=fmt(np.asarray(dims) * 0.5),
        **attrs,
    )


def block(body, tag, x, y, z):
    """Axis-aligned box from three intervals in the module frame."""
    lo, hi = np.sort([x, y, z], axis=1).T
    primitive(body, tag, (lo + hi) / 2, hi - lo)
