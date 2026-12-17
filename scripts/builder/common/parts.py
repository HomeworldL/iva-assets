"""Shape, frame and material helpers shared by fixed and moving equipment."""

import numpy as np
from builder.common.mjcf import COLLISION, VISUAL, fmt
from builder.common.mjcf import add as ADD


def frame(center, rotation):
    t = np.eye(4)
    t[:3, :3] = rotation
    t[:3, 3] = center
    return t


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


def proxy(body, tag, pos, dims, **kw):
    assert np.min(dims) > 0, (tag, dims)
    box(body, tag, pos, dims, None, COLLISION, **kw)


def add_materials(asset):
    for tag, rgb, metal in [
        ("grip", (0.09, 0.14, 0.19), 0.16),
        ("steel", (0.30, 0.36, 0.4), 0.65),
        ("enamel", (0.82, 0.84, 0.82), 0.16),
        ("alloy", (0.59, 0.64, 0.68), 0.64),
        ("panel", (0.58, 0.63, 0.64), 0.18),
        ("latch", (0.90, 0.86, 0.72), 0.37),
        ("index", (0.97, 0.25, 0.04), 0.37),
        ("strap", (0.11, 0.41, 0.6), 0),
    ]:
        ADD(
            asset,
            "material",
            name="destiny_ops_" + tag,
            rgba=fmt([*rgb, 1]),
            metallic=str(metal),
            roughness=".43",
        )
