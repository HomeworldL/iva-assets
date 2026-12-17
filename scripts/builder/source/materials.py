"""Export the original FBX material slots and texture maps."""

import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from builder.common.mjcf import (
    add,
    fmt,
)


def make_materials(asset, scene, module, used, textures_dir):
    textures = {}
    roles = (
        ("Base Color", "rgb", 3),
        ("Emission Color", "emissive", 3),
        ("Normal", "normal", 3),
        ("Metallic", "metallic", 1),
    )
    for name, maps in scene["materials"].items():
        if name not in used:
            continue
        mat = ET.Element(
            "material",
            name=name,
            metallic="1" if "Metallic" in maps else "0",
            roughness=f"{maps['roughness']:.7g}",
        )
        if "Base Color" not in maps:
            mat.set("rgba", fmt([*maps["rgba"][:3], maps["opacity"]]))
        for field, role, channels in roles:
            if field not in maps:
                continue
            filename = maps[field]
            identifier = Path(filename).stem
            if maps.get("Alpha") == filename:
                channels = 4
            if identifier not in textures:
                dest = module / "textures" / filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(textures_dir / filename, dest)
                add(
                    asset,
                    "texture",
                    type="2d",
                    name=identifier,
                    file=dest.relative_to(module).as_posix(),
                    nchannel=str(channels),
                )
                textures[identifier] = (filename, channels)
            assert textures[identifier] == (filename, channels)
            add(mat, "layer", role=role, texture=identifier)
        asset.append(mat)
