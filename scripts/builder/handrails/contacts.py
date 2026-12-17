"""Convex grip and two-piece mount contacts, in each original handrail frame."""

import numpy as np
from builder.common.geometry import bounds, components, unpack
from builder.common.mjcf import COLLISION, add, fmt
from builder.common.shapes import primitive
from builder.handrails import airlock, jlp, kibo, unity
from builder.handrails.cupola import cupola_bracket

SEATS = unity.SEATS | airlock.SEATS | kibo.SEATS | jlp.SEATS


def bracket(rail, support, source, local):
    post = local(support["faces"], support.get("source_mesh", source))
    if not support["backing_faces"]:
        assert rail["module"] == "cupola"
        return cupola_bracket(post)
    base = local(support["backing_faces"], source)
    # A few PMM and Columbus ends were paired to the transition plate
    # rather than the post. Recover the narrow upright from the backing set.
    if len(post) == 18 and np.ptp(post[:, :, 1]) < 0.015:
        foot, upright = sorted(components(base), key=len)
        assert (len(foot), len(upright)) == (10, 18)
        post, base = base[upright], np.concatenate([post, base[foot]])
    return bounds(post), bounds(base), None


def fit_mount(rail, post, base, guides):
    axis = 1 + np.argmax(abs(base[:, 1:].mean(0)))
    end = int(base[:, axis].mean() > 0)
    base[1 - end, axis] = post[end, axis]
    axes = np.asarray(rail["axes"])
    foot = base.mean(0)
    foot[axis] = base[end, axis]
    p = rail["center_m"] + foot @ axes
    direction = axes[axis] * (2 * end - 1)
    hits = [g for g in guides if g.matches(p, direction)]
    if hits:
        assert len(hits) == 1, (rail["body"], hits)
        guide = hits[0]
        # The Harmony brackets lean slightly. Seat the shallow edge as
        # well when tilt across a foot exceeds the 10 micrometre tolerance.
        slope = abs(axes[:, guide.normal])
        slope[axis] = 0
        rise = slope @ (base[1] - base[0]) / 2
        depth = guide.depth
        if rise > 1e-5:
            depth += np.copysign(rise, depth)
        base[end, axis] += (depth - p[guide.normal]) / axes[axis, guide.normal]
        return
    # Direct mounts on the hatches and transfer ports. Extend only the foot,
    # never the grip. The Destiny bulkhead and stacked grips already meet.
    name = rail["body"]
    target = SEATS.get(name)
    if target:
        normal, depth = target
        base[end, axis] += (depth - p[normal]) / axes[axis, normal]


def add_handrails(bodies, index, ref, guides, asset):
    """Use only grip vertices for the MuJoCo hull, leaving finger clearance."""
    for name, body in bodies.items():
        rail = index["handrails"][name]
        source = rail["source_mesh"]
        axes = np.asarray(rail["axes"])

        def local(runs, key, axes=axes, origin=rail["station_center_m"]):
            pts = ref[key][unpack(runs), :, :3]
            return (pts - origin) @ axes.T

        grip = np.unique(local(rail["faces"], source).reshape(-1, 3), axis=0)
        hull = name + "_hull"
        add(asset, "mesh", name=hull, vertex=fmt(grip.ravel()))
        add(
            body,
            "geom",
            {"class": COLLISION},
            name=name + "_bar",
            type="mesh",
            mesh=hull,
        )
        tips = (grip[:, 0].min(), grip[:, 0].max())
        for j, support in enumerate(rail["supports"]):
            post, base, rotation = bracket(rail, support, source, local)
            if rail["module"] != "cupola":
                fit_mount(rail, post, base, guides)
            if support["end"] * (post[1 - j, 0] - tips[j]) > 0:
                post[1 - j, 0] = tips[j]
            primitive(body, f"support_{j}", post.mean(0), post[1] - post[0])
            center = base.mean(0)
            if rotation is not None:
                center = rotation @ center
            primitive(body, f"support_{j}_base", center, base[1] - base[0], rotation)
