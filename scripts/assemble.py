"""Assemble the standalone ISS MJCFs without Blender, MuJoCo or the FBX."""

import argparse
import copy
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from station import GROUPS, ISS, directory, model_path, xml_bytes

LAYOUT = "assembly.json"


def save_layout(root, rows):
    text = ",\n  ".join(json.dumps(row) for row in rows)
    (root / LAYOUT).write_text(f"[\n  {text}\n]\n", encoding="utf-8", newline="\n")


def placements(root):
    """List order fixes both body order and the owner of shared textures."""
    rows = json.loads((root / LAYOUT).read_bytes())
    if not isinstance(rows, list) or any(
        not isinstance(row, dict)
        or set(row) != {"name", "pos", "quat"}
        or not all(isinstance(v, str) for v in row.values())
        for row in rows
    ):
        raise ValueError(f"Expected a list of name, pos and quat records in {LAYOUT}")
    if len(rows) != len(GROUPS) or {row["name"] for row in rows} != set(GROUPS):
        raise ValueError(f"Expected each ISS module and connectors once in {LAYOUT}")
    for row in rows:
        for field, size in (("pos", 3), ("quat", 4)):
            values = list(map(float, row[field].split()))
            if len(values) != size or not all(map(math.isfinite, values)):
                raise ValueError(f"Invalid {field} for {row['name']}")
            if field == "quat" and not math.isclose(math.hypot(*values), 1.0):
                raise ValueError(f"Expected a unit quaternion for {row['name']}")
    return rows


def signature(node):
    """Compare definitions independently of indentation and attribute order."""
    return node.attrib, [(c.tag, signature(c)) for c in node]


def merge_defaults(target, source):
    # The shared collision class has additional nested classes in Destiny.
    if target.attrib != source.attrib:
        raise ValueError("Conflicting default classes")
    for node in source:
        key = node.tag, node.get("class")
        existing = next((c for c in target if (c.tag, c.get("class")) == key), None)
        if existing is None:
            target.append(copy.deepcopy(node))
        elif node.tag == "default":
            merge_defaults(existing, node)
        elif signature(existing) != signature(node):
            raise ValueError(
                f"Conflicting defaults for {target.get('class')}/{node.tag}"
            )


def merge_assets(source, key, definitions, assets, additions):
    """Keep FBX assets first, then generated assets, in module order."""
    target = assets
    seen_mesh = False
    for element in source:
        # The source exporter writes all materials before its file meshes.
        # Inline hulls and any subsequent materials belong to the second pass.
        mesh = element.tag == "mesh"
        if (mesh and "file" not in element.attrib) or (seen_mesh and not mesh):
            target = additions
        seen_mesh |= mesh
        ident = element.tag, element.get("name")
        if ident in definitions:
            if mesh or definitions[ident] != signature(element):
                raise ValueError(f"Conflicting asset {ident} in {key}")
            continue
        definitions[ident] = signature(element)
        obj = copy.deepcopy(element)
        if "file" in obj.attrib:
            path = PureWindowsPath(obj.get("file"))
            if path.anchor or ".." in path.parts:
                raise ValueError(f"Non-local resource in {key}: {path}")
            obj.set("file", (directory(key, Path(".")) / path.as_posix()).as_posix())
        target.append(obj)


def assemble(layout, models):
    """Merge both raw visual models and finished modules in FBX order."""
    top = ET.Element("mujoco", model="iss_e")
    first = models[layout[0]["name"]]
    if (
        first.find("compiler") is None
        or first.find("compiler").get("angle") != "radian"
    ):
        raise ValueError("Expected an MJCF compiler with angle='radian'")
    for tag in ("compiler", "option"):
        if (element := first.find(tag)) is not None:
            top.append(copy.deepcopy(element))
    defaults = ET.SubElement(top, "default")
    asset = ET.SubElement(top, "asset")
    station = ET.SubElement(ET.SubElement(top, "worldbody"), "body", name="iss_e")
    sections = sorted(c.tag for c in top)
    definitions = {}
    additions = []
    for row in layout:
        key = row["name"]
        module = models[key]
        if (
            module.tag != "mujoco"
            or sorted(c.tag for c in module if c.tag != "equality") != sections
        ):
            raise ValueError(f"Unexpected MJCF sections in {key}")
        for tag in ("compiler", "option"):
            if top.find(tag) is not None and signature(module.find(tag)) != signature(
                top.find(tag)
            ):
                raise ValueError(f"Conflicting {tag} in {key}")
        merge_defaults(defaults, module.find("default"))
        merge_assets(module.find("asset"), key, definitions, asset, additions)
        world = module.find("worldbody")
        if len(world) != 1 or world[0].tag != "body" or world[0].get("name") != key:
            raise ValueError(f"Expected one root body named {key}")
        body = copy.deepcopy(world[0])
        if (
            body.get("pos", "0 0 0") != "0 0 0"
            or body.get("quat", "1 0 0 0") != "1 0 0 0"
            or body.attrib.keys() & {"euler", "axisangle", "xyaxes", "zaxis"}
        ):
            raise ValueError(f"Set the pose of {key} in {LAYOUT}, not its local root")
        body.attrib.update(row)
        station.append(body)
        for equality in module.findall("equality"):
            top.append(copy.deepcopy(equality))
    asset.extend(additions)
    return top


def from_modules(root):
    models = {key: ET.parse(model_path(key, root)).getroot() for key in GROUPS}
    if any(m.find("option") is None for m in models.values()):
        raise ValueError("Missing station simulation options")
    return assemble(placements(root), models)


def regenerate(root, *, check=False):
    path = model_path(None, root)
    data = xml_bytes(from_modules(root))
    if path.is_file() and path.read_bytes() == data:
        return
    if check:
        raise ValueError(
            f"{path} is missing or stale. Run python scripts/assemble.py {root}"
        )
    # Never truncate a working station on an invalid input or interrupted write.
    with TemporaryDirectory(dir=root) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(data)
        staged.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, nargs="?", default=ISS, help="ISS asset directory"
    )
    parser.add_argument(
        "--check", action="store_true", help="Check for drift without writing"
    )
    args = parser.parse_args()
    try:
        regenerate(args.directory, check=args.check)
    except (ET.ParseError, OSError, ValueError) as exc:
        parser.exit(1, f"Assembly failed: {exc}\n")
    print(
        f"Station matches {len(GROUPS)} standalone models: {model_path(None, args.directory)}"
    )


if __name__ == "__main__":
    main()
