"""Build the Destiny rack mechanisms and cabin contacts beside the visual models."""

import copy
import json
import os
import xml.etree.ElementTree as ET
from itertools import product

import numpy as np
from build_iss import export_obj, fmt, pose, rigid, save
from catalog import CATALOG
from handrails import components, spans
from mjcf_defaults import COLLISION, DEWARS, VISUAL
from station import CACHE, FBX_SHA256, ROOT, directory, model_path

DIR = directory("destiny")
MODULE = DIR / "destiny_operations.xml"
STATION = ROOT / "iss_e_operations.xml"
MANIFEST = DIR / "racks.json"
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
PIVOT = np.array([-0.004, 0.194, 0.002])
ADD = ET.SubElement

# Tray-local positions and full dimensions shared by visuals and contact hull.
INSULATION_POS = (0, 0, -0.102)
BED = ([0.08, 0.012, -0.342], [0.148, 0.009, 0.456])
RIB = ([0.012, 0.08, -0.342], [0.009, 0.148, 0.456])
COMPARTMENTS = [
    ([0.065, 0.065, -0.161 - j * 0.089], [0.096, 0.096, 0.082]) for j in range(5)
]


def frame(center, rotation=AXES):
    t = np.eye(4)
    t[:3, :3] = rotation
    t[:3, 3] = center
    return t


def bounds(t):
    return np.array([t.min((0, 1)), t.max((0, 1))])


def positions(index, ref, origin):
    """Index source triangles without adding rigid frames or changing FBX parents."""
    slots = {}
    for i in range(1, 7):
        name = f"destiny_racks_{i:03d}"
        for letter in "OPDS":
            slots[f"LAB1{letter}{i}"] = {
                "section": name,
                "source_faces": {},
                "equipment": [],
                "triangles": 0,
            }
        for g in index["nodes"][name]["geoms"]:
            mesh = index["geoms"][g]["mesh"]
            t = ref[mesh][:, :, :3] - origin
            y, z = t[:, :, 1], t[:, :, 2]
            labels = np.where(
                abs(y) > abs(z), np.where(y > 0, "P", "S"), np.where(z > 0, "O", "D")
            )
            assert (labels == labels[:, :1]).all()
            for letter in np.unique(labels):
                ids = np.flatnonzero(labels[:, 0] == letter)
                rec = slots[f"LAB1{letter}{i}"]
                rec["source_faces"][mesh] = spans(ids)
                rec["triangles"] += len(ids)
    assert len(slots) == 24 and sum(s["triangles"] for s in slots.values()) == 12268
    for name in index["racks"]:
        if not name.startswith("destiny_express_"):
            continue
        base = index["nodes"][name]["geoms"][0]
        center = bounds(ref[index["geoms"][base]["mesh"]][:, :, :3]).mean(0) - origin
        x, y, z = center
        assert max(y, z) > 0
        letter = "P" if y > z else "O"
        ids = [k for k in slots if k[4] == letter]

        def dx(k, x=x):
            pts = [ref[s][:, :, :3] for s in slots[k]["source_faces"]]
            return abs(bounds(np.concatenate(pts)).mean(0)[0] - origin[0] - x)

        loc = min(ids, key=dx)
        assert dx(loc) < 0.10
        slots[loc]["equipment"].append(name)
    slots["LAB1D3"]["equipment"].append("destiny_worf_camera_mount")
    slots["LAB1S1"]["equipment"].append("destiny_melfi")
    assert slots["LAB1P2"]["equipment"] == [ER]
    return slots


def opening(a, center):
    """Subtract a convex 40-sided opening, interpolating UVs/normals on both skins."""
    result = []
    poly = list(a)
    for theta in np.arange(40) * (2 * np.pi / 40):
        normal = np.array([np.cos(theta), 0, np.sin(theta)])
        outer, inner = [], []
        for i, x in enumerate(poly):
            y = poly[i - 1]
            u = (x[:3] - center) @ normal - 0.183
            v = (y[:3] - center) @ normal - 0.183
            if (u >= 0) != (v >= 0):
                p = x + (y - x) * u / (u - v)
                inner.append(p)
                outer.append(p)
            (outer if u >= 0 else inner).append(x)
        if len(outer) >= 3:
            for i in range(2, len(outer)):
                p, q, r = outer[0], outer[i - 1], outer[i]
                if np.linalg.norm(np.cross(q[:3] - p[:3], r[:3] - p[:3])) > 1e-10:
                    result.append([p, q, r])
        poly = inner
        if len(poly) < 3:
            break
    return result


def split_s1(raw, origin):
    """Locate repeated connected parts in the pinned FBX, in visual reading order."""
    t = raw[:, :, :3] - origin
    cc = [(ids, bounds(t[ids]).mean(0)) for ids in components(t)]
    lids = sorted(
        [(ids, q) for ids, q in cc if len(ids) == 97 and q[1] < -1],
        key=lambda pair: (-round(pair[1][2], 2), -pair[1][0]),
    )
    assert len(lids) == 4
    used = np.zeros(len(raw), int)
    groups = []
    for ids, q in lids:
        center = q.copy()
        center[1] = t[ids, :, 1].max()

        def pick(n, offset, center=center):
            target = center + AXES @ offset
            matches = [
                f for f, c in cc if len(f) == n and np.linalg.norm(c - target) < 0.012
            ]
            assert len(matches) == 1
            return matches[0]

        door = np.sort(
            np.concatenate(
                [
                    ids,
                    pick(34, [0, 0, 0]),
                    pick(19, [0.153, -0.165, -0.006]),
                    pick(19, [-0.165, -0.165, -0.006]),
                ]
            )
        )
        handle = pick(34, [0.056, 0.16, -0.003])
        used[door] += 1
        used[handle] += 1
        groups.append((center, door, handle))
    # The two backing sheets, one full-rack and four individual front plates.
    fixed = t.max(1) - t.min(1)
    backing = (fixed[:, 1] < 1e-5) & (fixed[:, 0] > 0.40) & (fixed[:, 2] > 0.40)
    backing &= (t[:, 0, 1] < -1.109) & (t[:, 0, 1] > -1.117)
    sheets = []
    for i in np.flatnonzero(backing):
        pts = t[i][:, [0, 2]]
        if any(
            np.all(pts.max(0) > c[[0, 2]] - 0.18)
            and np.all(pts.min(0) < c[[0, 2]] + 0.18)
            for c, _, _ in groups
        ):
            sheets.append(i)
    assert len(sheets) == 14, sheets
    used[sheets] += 1
    assert used.max() == 1
    keep = np.flatnonzero(used == 0)
    # Bound intermediate tessellation by limiting cuts to nearby triangles.
    pending = list(raw[sheets])
    for c, _, _ in groups:
        newer = []
        for poly in pending:
            q = np.array(poly)[:, [0, 2]] - (c + origin)[[0, 2]]
            if (q.max(0) < -0.185).any() or (q.min(0) > 0.185).any():
                newer.append(poly)
            else:
                newer.extend(opening(poly, c + origin))
        pending = newer
    cut = np.array(pending)
    cut[:, :, 3:6] /= np.linalg.norm(cut[:, :, 3:6], axis=2, keepdims=True)
    return groups, keep, np.array(sheets), cut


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


def express(root):
    # Frames coincide with the existing FBX panel centres. Local -Y faces the cabin.
    for name, stroke in DRAWERS.items():
        body = root.find(f".//body[@name='{name}']")
        mass = 26 * 0.45359237
        moving(
            body,
            "slide",
            [0, -1, 0],
            stroke,
            mass,
            [0, 0.284, 0],
            cuboid(mass, [0.424, 0.608, 0.171]),
            joint_class="iva_drawer",
        )
        # Original textured quad remains the only visible front surface.
        box(
            body,
            "faceplate",
            [0, 0.0012, 0],
            [0.478, 0.002, 0.215],
            "enamel",
            COLLISION,
        )
        box(body, "enclosure", [0, 0.307, 0], [0.422, 0.606, 0.165], contact=COLLISION)
        box(body, "lid", [0, 0.304, 0.0838], [0.41, 0.589, 0.002], "enamel")
        for row in range(4):
            for col in range(3):
                box(
                    body,
                    f"lid_inset_{row}_{col}",
                    [(col - 1) * 0.132, 0.087 + row * 0.144, 0.085],
                    [0.122, 0.131, 0.0006],
                    "panel",
                )
        for side, x in [("left", -0.201), ("right", 0.201)]:
            sign = np.sign(x)
            box(
                body,
                side + "_slide",
                [sign * 0.217, 0.302, 0],
                [0.012, 0.589, 0.022],
                "steel",
            )
            box(
                body,
                side + "_track",
                [sign * 0.224, 0.307, 0],
                [0.003, 0.574, 0.009],
                "alloy",
            )
            for k, z in enumerate([-0.064, 0.064]):
                box(
                    body,
                    f"{side}_latch_{k}",
                    [x, -0.005, z],
                    [0.032, 0.011, 0.034],
                    "steel",
                )
                bar(
                    body,
                    f"{side}_post_{k}",
                    [x, -0.009, z],
                    [x, -0.056, z],
                    0.0085,
                    "alloy",
                    COLLISION,
                )
            bar(
                body,
                side + "_handle",
                [x, -0.056, -0.064],
                [x, -0.056, 0.064],
                0.010,
                contact=COLLISION,
            )
            point(body, side + "_grasp", [x, -0.056, 0])
        for j in range(6):
            box(
                body,
                f"vent_{j}",
                [-0.093, 0.611, (j - 2.5) * 0.013],
                [0.134, 0.002, 0.006],
                "grip",
            )
        for j, x in enumerate([0.052, 0.132]):
            box(body, f"socket_{j}", [x, 0.614, 0], [0.062, 0.008, 0.038], "steel")
            box(body, f"insert_{j}", [x, 0.619, 0], [0.048, 0.004, 0.021], "grip")
    for rack_name in dict.fromkeys(n.split("_drawer")[0] for n in DRAWERS):
        rack = root.find(f".//body[@name='{rack_name}']")
        for j, x in enumerate([-0.472, 0, 0.472]):
            box(
                rack,
                f"guide_{j}",
                [x, 0.312, -0.735967],
                [0.008, 0.589, 0.034],
                "steel",
            )
        box(rack, "drawer_back", [0, 0.643, -0.735967], [0.942, 0.008, 0.19], "panel")


def tray_meshes(asset):
    # Convex quarter-circle insulation block. The two flat sides clear the guides.
    from scipy.spatial import ConvexHull

    a = np.linspace(0.04, np.pi / 2 - 0.04, 19)
    points = [[0.006, 0.006], *np.column_stack([0.169 * np.cos(a), 0.169 * np.sin(a)])]
    v = np.array([[x, y, z] for z in [-0.012, 0.012] for x, y in points])
    faces = ConvexHull(v).simplices.copy()
    for tri in faces:
        p, q, r = v[tri]
        if np.cross(q - p, r - p) @ (p - v.mean(0)) < 0:
            tri[1], tri[2] = tri[2], tri[1]
    ADD(
        asset,
        "mesh",
        name="destiny_melfi_insulation",
        vertex=fmt(v.ravel()),
        face=" ".join(map(str, faces.ravel())),
    )
    # MuJoCo builds the convex hull from these vertices once for all 16 trays.
    # Excluding the strap and tabs leaves the finger opening unobstructed.
    corners = np.array(list(product((-0.5, 0.5), repeat=3)))
    points = [v + INSULATION_POS]
    for center, dims in (BED, RIB, *COMPARTMENTS):
        points.append(center + corners * dims)
    ADD(
        asset,
        "mesh",
        name="destiny_melfi_tray_hull",
        vertex=fmt(np.vstack(points).ravel()),
    )


def tray(parent, label, angle, prefix):
    contact = prefix + "tray"
    name = parent.get("name") + "_tray_" + label
    b = ADD(parent, "body", name=name, euler=fmt([0, 0, angle]))
    moving(
        b,
        "slide",
        [0, 0, 1],
        0.28,
        1.25,
        [0.071, 0.071, -0.308],
        cuboid(1.25, [0.14, 0.14, 0.48]),
        joint_class="iva_melfi_tray",
    )
    ADD(
        b,
        "geom",
        {"class": VISUAL},
        name=name + "_insulation",
        type="mesh",
        mesh="destiny_melfi_insulation",
        pos=fmt(INSULATION_POS),
        material="destiny_ops_enamel",
    )
    box(b, "bed", *BED, "alloy")
    box(b, "rib", *RIB, "steel")
    for j, (center, dims) in enumerate(COMPARTMENTS):
        box(
            b,
            f"compartment_{j}",
            center,
            dims,
            "panel" if j % 2 else "enamel",
        )
        box(
            b,
            f"band_{j}",
            [0.066, 0.114, -0.161 - j * 0.089],
            [0.098, 0.003, 0.01],
            "strap",
        )
    box(b, "pull", [0.068, 0.068, -0.038], [0.091, 0.016, 0.009], "strap", contact)
    for k, x in enumerate([0.026, 0.110]):
        box(b, f"tab_{k}", [x, 0.068, -0.065], [0.007, 0.016, 0.054], "strap", contact)
        box(b, f"bracket_{k}", [x, 0.068, -0.087], [0.019, 0.034, 0.006], "steel")
    ADD(
        b,
        "geom",
        {"class": contact},
        name=name + "_hull",
        type="mesh",
        mesh="destiny_melfi_tray_hull",
    )
    point(b, "grasp", [0.068, 0.068, -0.038])


def dewar(parent, center, suffix):
    name = "destiny_melfi_" + suffix
    prefix = f"iva_melfi_{suffix}_"
    door_contact = prefix + "door"
    base = ADD(parent, "body", name=name, **pose(frame(center)))
    # The joint axis is parallel to the two lower hinge features.
    door = ADD(base, "body", name=name + "_door")
    moving(
        door,
        "hinge",
        [1, 0, 0],
        90,
        3,
        [0, 0, -0.013],
        [0.036, 0.036, 0.071],
        pivot=[0, -0.215, 0.012],
        joint_class="iva_melfi_door",
    )
    solid(
        door,
        "lining",
        "cylinder",
        [0, 0, -0.017],
        [0.208, 0.0105],
        "enamel",
        door_contact,
    )
    solid(door, "seal", "cylinder", [0, 0, -0.0277], [0.194, 0.001], "grip")
    solid(door, "pad", "cylinder", [0, 0, -0.029], [0.178, 0.001], "panel")
    bar(
        door,
        "pin",
        [-0.191, -0.215, 0.012],
        [0.191, -0.215, 0.012],
        0.006,
        "alloy",
    )
    point(door, "edge", [0, 0.209, 0])

    latch = ADD(door, "body", name=name + "_latch", pos=fmt(PIVOT))
    moving(
        latch,
        "hinge",
        [0, 0, -1],
        120,
        0.16,
        [0.056, -0.032, 0.017],
        [0.00015, 0.00035, 0.0004],
        joint_class="iva_melfi_latch",
    )
    solid(
        latch, "hub", "cylinder", [0, 0, 0.012], [0.014, 0.018], "steel", door_contact
    )
    bar(
        latch, "grip", [0, 0, 0.03], [0.12, -0.06928, 0.03], 0.008, "grip", door_contact
    )
    bar(
        latch,
        "post",
        [0.12, -0.06928, 0],
        [0.12, -0.06928, 0.03],
        0.006,
        "alloy",
        door_contact,
    )
    point(latch, "grasp", [0.07, -0.0404, 0.03])
    # One small contact pair emulates the bayonet interlock. It has its own
    # mask, isolated from the visible hardware and from robot contacts.
    solid(
        latch,
        "cam",
        "sphere",
        [0.118, -0.068, -0.023],
        0.004,
        None,
        contact=prefix + "cam",
    )
    box(
        base,
        "keeper",
        [0.016, 0.095, -0.012],
        [0.26, 0.125, 0.007],
        None,
        contact=prefix + "keeper",
    )

    # Keep the volume behind the cutouts open. The fixed rails support the
    # four trays, which are siblings of the door rather than descendants.
    solid(base, "back", "cylinder", [0, 0, -0.586], [0.182, 0.005], "steel")
    for i in range(24):
        a = i * np.pi / 12
        box(
            base,
            f"liner_{i:02}",
            [0.186 * np.cos(a), 0.186 * np.sin(a), -0.302],
            [0.005, 0.049, 0.566],
            "steel",
            euler=fmt([0, 0, i * 15]),
        )
    for j, dims in enumerate([[0.36, 0.006, 0.538], [0.006, 0.36, 0.538]]):
        box(base, f"divider_{j}", [0, 0, -0.312], dims, "alloy", COLLISION)
    for label, angle in [("tl", 90), ("tr", 0), ("bl", 180), ("br", 270)]:
        tray(base, label, angle, prefix)
    return door, latch


def build():
    from destiny_cabin import build_cabin

    os.chdir(ROOT)
    index = json.loads(CATALOG.read_bytes())
    assert index["source_sha256"] == FBX_SHA256
    origin = np.array(index["modules"]["destiny"]["origin_m"])
    with np.load(CACHE / "reference.npz") as ref:
        slots = positions(index, ref, origin)
        raw = ref[PART]
    groups, keep, sheets, cut = split_s1(raw, origin)
    root = ET.parse(model_path("destiny")).getroot()
    asset = root.find("asset")
    original_assets = set(asset)
    for tag, rgb, metal in [
        ("grip", (0.09, 0.14, 0.19), 0.16),
        ("steel", (0.30, 0.36, 0.4), 0.65),
        ("enamel", (0.82, 0.84, 0.82), 0.16),
        ("alloy", (0.59, 0.64, 0.68), 0.64),
        ("panel", (0.58, 0.63, 0.64), 0.18),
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
    tray_meshes(asset)
    express(root)
    section = root.find(f".//body[@name='{S1}']")
    # The section retains the original FBX frame, not the Destiny frame.
    scene = json.loads((CACHE / "source.json").read_bytes())
    source = index["nodes"][S1]["source"]
    parent_frame = rigid(scene["groups"]["destiny"]["objects"][source]["world"])
    middle = np.mean([center for center, _, _ in groups], axis=0)
    local = np.linalg.inv(parent_frame) @ frame(origin + middle, np.eye(3))
    melfi = ADD(section, "body", name="destiny_melfi", **pose(local))
    geom = section.find(f"geom[@mesh='{PART}']")

    def mesh(name, a, transform):
        file = export_obj(name, a, transform, DIR)
        ADD(asset, "mesh", name=name, file=file, inertia="shell")
        return name

    with np.load(CACHE / "reference.npz") as ref:
        cabin = build_cabin(
            root, slots, index, scene, ref, origin, mesh, keep, cut, groups
        )
    keep = np.intersect1d(keep, cabin.pop("s1_indices"))
    moved = {}
    for suffix, (center, door_ids, latch_ids) in zip(DEWARS, groups, strict=True):
        door, latch = dewar(melfi, center - middle, suffix)
        for owner, ids, off in [
            (door, door_ids, np.zeros(3)),
            (latch, latch_ids, PIVOT),
        ]:
            part = owner.get("name") + "_source"
            tf = frame(center + origin + AXES @ off)
            ADD(
                owner,
                "geom",
                {"class": VISUAL},
                name=part + "_visual",
                type="mesh",
                mesh=mesh(part, raw[ids], tf),
                material=geom.get("material"),
            )
            moved[part] = spans(ids)
    station = ET.parse(model_path()).getroot()
    sa = station.find("asset")
    for item in original_assets - set(asset):
        sa.remove(sa.find(f"mesh[@name='{item.get('name')}']"))
    for item in asset:
        if item in original_assets:
            continue
        obj = copy.deepcopy(item)
        if "file" in obj.attrib:
            obj.set("file", "modules/destiny/" + obj.get("file"))
        sa.append(obj)
    parent = station.find("worldbody/body")
    sub = parent.find("body[@name='destiny']")
    pos = list(parent).index(sub)
    dst = copy.deepcopy(root.find("worldbody/body"))
    dst.set("pos", sub.get("pos"))
    parent.remove(sub)
    parent.insert(pos, dst)
    for xml, path in [(root, MODULE), (station, STATION)]:
        xml.set("model", xml.get("model") + "_operations")
        xml.insert(1, ET.Element("option", gravity="0 0 0"))
        save(xml, path)
    added = {
        g.get("name"): g
        for g in root.find("worldbody").iter("geom")
        if g.get("name") not in index["geoms"]
    }
    contacts = [name for name, g in added.items() if g.get("class") != VISUAL]
    manifest = {
        "fbx_sha256": FBX_SHA256,
        "frame": "destiny",
        "units": "m",
        "indexing": "Source triangle runs within each mesh, zero-based, half-open. Positions are inferred. Equipment lists separate related bodies, not children of the section.",
        "slots": slots,
        "operations": {
            "module": MODULE.name,
            "station": STATION.name,
            "original": "destiny.xml",
            "source_mesh": PART,
            "source_geom": geom.get("name"),
            "remainder": spans(keep),
            "moving_source_faces": moved,
            "cut_source_faces": spans(sheets),
            "clipped_triangles": len(cut),
            "cabin": cabin,
            "source_drawer_geoms": [name + "_visual" for name in DRAWERS],
            "source_moving_geoms": [name + "_visual" for name in moved]
            + cabin["moving_visuals"],
            "inferred_geoms": [
                name
                for name in added
                if name not in cabin["source_visuals"]
                and not name.endswith("_source_visual")
            ],
            "contact_geoms": contacts,
            "contact_only": contacts,  # Keep the original manifest key for readers.
            "paired_visuals": {
                name: name + "_visual" for name in contacts if name + "_visual" in added
            },
            "quadrants": "tl/tr/bl/br as viewed from aisle, not flight IDs",
            "inferred": "Added geometry, contact, sites, mass distribution, axes and slide ranges are proxies. See modules/destiny/README.md.",
            "references": {
                "dewar_angles_deg": {
                    "latch": 120,
                    "door": 90,
                    "manual": "MELFI-MA-03000-0435-MMT 04, 6.9.1",
                },
                "drawer_reference": "NASA NTRS 20140011636 p.6, ISIS powered drawer, 26 lb empty",
                "trays_reference": "NASA NTRS 20190001390 H.5.6.2.1, four removable trays per Dewar",
            },
            "joints": {
                j.get("name"): {
                    "type": j.get("type"),
                    "range": list(map(float, j.get("range").split())),
                    "unit": "degrees" if j.get("type") == "hinge" else "m",
                }
                for j in root.find("worldbody").iter("joint")
            },
        },
    }
    MANIFEST.write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(
        "Built",
        MODULE.name,
        STATION.name,
        len(manifest["operations"]["joints"]),
        "joints",
        flush=True,
    )


if __name__ == "__main__":
    build()
