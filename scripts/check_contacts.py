"""Probe the assembled static cabin proxies and check the standalone exports."""

import copy
import xml.etree.ElementTree as ET
from itertools import pairwise

import mujoco as mj
import numpy as np
from frames import RINGS
from mjcf_defaults import COLLISION, VISUAL, check_defaults
from station import GROUPS, ROOT, model_path, reference_path

# Points inside each hull in module coordinates. Branch passages are tested
# separately; these sections should be enclosed on all sides.
SECTIONS = {
    "unity": (0, [-2.24, -1.12, 1.12]),
    "harmony": (0, [-3.96, -3.01, -1.8, 1.05]),
    "tranquility": (1, [-4, -3.1, -2.1, -1.4, 1.2]),
    "kibo": (1, [0.65, 1.79, 3.45, 5.12, 6.53]),
    "columbus": (1, [-0.5, -1.7, -3.51, -4.88]),
    "airlock": (1, [-0.23, -1.2, -2.32, -3.16, -4.82]),
    "jlp": (2, [0.52, 1.72, 2.63]),
    "pmm": (0, [0.48, 1.72, 2.83, 3.85, 4.99, 5.72]),
    "beam": (0, [-0.27, -0.81, -1.88, -3.45]),
    "bishop": (1, [0.17, 0.83, 1.35]),
    "cupola": (2, [-0.23, -0.53, -0.87, -1.11]),
}


def canonical(element):
    return ET.canonicalize(ET.tostring(element), strip_text=True)


def verify_ids(model, index, module=None):
    expected = {
        g: rail["instance_id"]
        for rail in index["handrails"].values()
        if module is None or rail["module"] == module
        for g in rail["geoms"]
    }
    assert model.nuser_geom == int(bool(expected))
    if expected:
        assert {
            model.geom(i).name: value
            for i, value in enumerate(model.geom_user[:, 0])
            if value
        } == expected


def verify_modules(xml, model, index):
    """The operations variants must be additive and assemble without pose changes."""
    names = set()
    for key in GROUPS:
        if key == "destiny":
            continue
        path = model_path(key)
        tree = ET.parse(path)
        check_defaults(tree)
        source = ET.parse(reference_path(key))
        body = tree.find("worldbody/body")
        assembled = xml.find(f"worldbody/body/body[@name='{key}']")
        original = copy.deepcopy(body)
        for parent in original.iter("body"):
            for g in parent.findall("geom"):
                if g.get("class") != VISUAL:
                    assert g.get("class") == COLLISION
                    names.add(g.get("name"))
                    parent.remove(g)

        assert canonical(original) == canonical(source.find("worldbody/body")), key
        local = mj.MjModel.from_xml_path(path.relative_to(ROOT).as_posix())
        verify_ids(local, index, key)
        assert local.njnt == local.nv == local.nu == 0
        assert not local.opt.gravity.any() and local.opt.timestep == 0.002
        assert not (local.ncam or local.nlight)
        assert np.all(local.geom_contype == 0)
        assert np.array_equal(local.geom_conaffinity == 1, local.geom_group == 3)
        assert np.all(local.geom_rgba[local.geom_group == 3, 3] == 0)
        assert local.ngeom == len(body.findall(".//geom"))
        origin = np.array(index["modules"][key]["origin_m"])
        assert np.allclose(np.fromstring(assembled.get("pos"), sep=" "), origin)
        body.set("pos", assembled.get("pos"))
        assert canonical(body) == canonical(assembled), key
        del local
    ids = np.flatnonzero(model.geom_contype | model.geom_conaffinity)
    assert names == {
        model.geom(i).name for i in ids if not model.geom(i).name.startswith("destiny_")
    }
    assert len(names) == 964
    return len(names)


def probe_model(xml, radius, mass=1.0):
    """Compile a contact-only copy with a free sphere of known mass and radius."""
    root = copy.deepcopy(xml.getroot())
    root.find("compiler").set("fusestatic", "true")
    for body in root.iter("body"):
        for geom in body.findall("geom"):
            if geom.get("class") == VISUAL:
                body.remove(geom)
    meshes = {g.get("mesh") for g in root.find("worldbody").iter("geom")}
    asset = root.find("asset")
    for item in list(asset):
        if item.tag != "mesh" or item.get("name") not in meshes:
            asset.remove(item)
    probe = ET.SubElement(root.find("worldbody"), "body", name="probe")
    ET.SubElement(probe, "freejoint")
    inertia = 0.4 * mass * radius**2
    ET.SubElement(
        probe,
        "inertial",
        pos="0 0 0",
        mass=str(mass),
        diaginertia=" ".join([str(inertia)] * 3),
    )
    ET.SubElement(probe, "geom", name="probe", type="sphere", size=str(radius))
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    gid = m.geom("probe").id

    def touch(p):
        d.body("probe").xfrc_applied[:] = 0
        d.qpos[-7:-4] = p
        mj.mj_forward(m, d)
        return {
            m.geom(i).name
            for c in d.contact
            if gid in c.geom
            for i in c.geom
            if i != gid
        }

    return m, d, touch


def verify_rails(xml, model, index):
    m, d, touch = probe_model(xml, 0.012)
    assert len(index["handrails"]) == 248
    for name, rail in index["handrails"].items():
        p = np.array(rail["station_center_m"])
        assert np.linalg.norm(p - d.site(name + "_center").xpos) < 1e-6
        for suffix in ("bar", "support_0", "support_1"):
            n = name + "_" + suffix
            assert model.geom(n).bodyid[0] == model.body(name).id
            assert n in touch(d.geom(n).xpos.copy()), n
        assert touch(p) == {name + "_bar"}, (name, touch(p))
        axis = np.array(rail["axes"][0])
        for fraction in np.linspace(-0.36, 0.36, 9):
            hits = touch(p + fraction * rail["dims_m"][0] * axis)
            assert name + "_bar" in hits and all("_handrail_" in n for n in hits), (
                name,
                hits,
            )

    # A free sphere must retain velocity in a clear zero-gravity corridor.
    start = np.array(index["modules"]["unity"]["origin_m"])
    mj.mj_resetData(m, d)
    d.qpos[-7:-4] = start
    d.qvel[-6] = 0.1
    mj.mj_step(m, d, nstep=1000)
    assert np.allclose(d.qpos[-7:-4] - start, [0.2, 0, 0], atol=1e-10)
    assert np.allclose(d.qvel[-6:-3], [0.1, 0, 0]) and not d.warning.number.any()


def verify_enclosure(touch, origins, ray):
    """Sample walls and connector bores, then probe the seams with oblique rays."""
    rays = 0
    interiors = [origins[k] for k in ("unity", "harmony", "tranquility")]
    interiors.extend(
        origins["kibo"] + np.array([[0, 7.8, 0.3], [0, 7.62, 1.24], [1.06, 9.15, 0.12]])
    )
    for key, (axis, samples) in SECTIONS.items():
        for coord in samples:
            p = origins[key] + coord * np.eye(3)[axis]
            interiors.append(p)
            assert not touch(p), (key, coord, touch(p))
            for angle in np.arange(32) * np.pi / 16:
                vec = np.roll([0.0, np.cos(angle), np.sin(angle)], axis)
                dist, name = ray(p, vec)
                assert 0.1 < dist < 2.35 and name.startswith(key + "_"), (
                    key,
                    coord,
                    angle,
                    dist,
                    name,
                )
                rays += 1
    _, rings, ring_touch = probe_model(ET.parse(model_path("connectors")), 0.1)
    for i in range(len(RINGS)):
        prefix = f"connectors_ring_{i:03}"
        a, b = [rings.site(prefix + "_" + side).xpos.copy() for side in ("neg", "pos")]
        center = (a + b) / 2
        # 008 is an open stub outside a shut Harmony hatch.
        if RINGS[i][0] is not None:
            interiors.append(center)
        axis = np.argmax(abs(a - b))
        for p in np.linspace(a, b, 10):
            assert not ring_touch(p), (prefix, p, ring_touch(p))
        for angle in np.arange(32) * np.pi / 16:
            vec = np.roll([0.0, np.cos(angle), np.sin(angle)], axis)
            dist, name = ray(center, vec)
            assert 0.62 < dist < 0.81 and name.startswith(prefix + "_rim_"), (
                i,
                angle,
                dist,
                name,
            )
            rays += 1

    # Oblique rays catch gaps at cross-branches, changes of section and rings.
    directions = np.random.default_rng(5).normal(size=(5500, 3))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    for p in interiors:
        for direction in directions:
            assert ray(p, direction)[0] >= 0, (p, direction)

    return rays, len(interiors) * len(directions)


def verify_routes(touch):
    """Paths in station metres, offset around the fixed COLBERT and WHC."""
    routes = [
        [(0, 3.377, 0), (15.055, 3.377, 0)],
        [(0, -3.54, 0), (0, 5.44, 0), (-0.38, 6.1, 0), (-0.38, 9.31, 0), (0, 9.81, 0)],
        [(-5.08, 9.81, 0), (7.8, 9.81, 0)],
        [(0, 9.81, 0), (0, 9.81, -2.92)],
        [(15.055, -3.85, 0), (15.055, 13.45, 0)],
    ]
    samples = 0
    for path in routes:
        for a, b in pairwise(path):
            for p in np.linspace(
                a, b, 1 + int(np.ceil(np.linalg.norm(np.subtract(a, b)) / 0.025))
            ):
                assert not touch(p), (p, touch(p))
                samples += 1
    return samples


def verify_closed_hatches(xml, model, d, touch, origins, ray):
    closed = [
        g.get("name").removesuffix("_visual")
        for g in xml.find("worldbody").iter("geom")
        if g.get("name").endswith("_closed_visual")
    ]
    assert len(closed) == 10
    for n in closed:
        assert model.geom(n + "_collision").bodyid[0] == model.body(n).id
        assert n + "_collision" in touch(d.geom(n + "_collision").xpos.copy()), n
    for key, axis, sign in (
        ("kibo", 2, 1),
        ("jlp", 2, -1),
        ("tranquility", 1, 1),
        ("harmony", 2, -1),
    ):
        start = origins[key].copy()
        if key == "kibo":
            start[1] += 7.624
        if key == "jlp":
            start[2] += 0.65
        dist, name = ray(start, np.eye(3)[axis] * sign)
        assert 0 < dist < 2 and name.endswith("_closed_collision"), (key, dist, name)


def verify_station(xml, model, index):
    count = verify_modules(xml, model, index)
    verify_rails(xml, model, index)
    origins = {k: np.array(r["origin_m"]) for k, r in index["modules"].items()}
    m, d, touch = probe_model(xml, 0.1)
    # Ray queries skip fully transparent surfaces. Only the probe copy changes.
    m.geom_rgba[m.geom_group == 3, 3] = 1
    group = np.array([0, 0, 0, 1, 0, 0], dtype=np.uint8)

    geom = np.zeros(1, dtype=np.int32)

    def ray(p, vec):
        dist = mj.mj_ray(m, d, p, vec, group, 1, -1, geom)
        return dist, m.geom(geom[0]).name if dist >= 0 else None

    rays, oblique = verify_enclosure(touch, origins, ray)
    samples = verify_routes(touch)
    verify_closed_hatches(xml, model, d, touch, origins, ray)
    print(
        f"PASS: {count} static geoms outside Destiny, 248 bars, 496 mounts, "
        f"{rays} wall/ring rays, {oblique} oblique rays, {samples} transit samples",
        flush=True,
    )
