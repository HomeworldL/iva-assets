"""Convert selected Destiny equipment to moving parts on the fixed cabin."""

import numpy as np
from builder.collisions.destiny.racks import DOOR_BAYS, EXPRESS_BAYS
from builder.collisions.destiny.source import PART
from builder.common.geometry import spans
from builder.common.mesh import RackMeshes
from builder.mechanisms.destiny import bric, doors, express, lockers, melfi, msg
from builder.mechanisms.destiny.config import BRIC_TRAYS, DEWARS, DRAWERS, express_rack

BASIS = {
    **dict.fromkeys(EXPRESS_BAYS, "source_drawer_inferred_slide"),
    **dict.fromkeys(DOOR_BAYS, "inferred_panel"),
    "S2": "inferred_panel",
    "P4": "inferred_locker_hinge",
    "S1": "inferred_dewar_mechanics",
}


def fit_panels(meshes, lab):
    """Move door and drawer faces, retaining the rest of each original skin."""
    mechanisms = []
    for label, bay in lab.bays.items():
        slot = lab.slots[label]
        key = label[-2:]
        body, local, sources = bay.body, bay.local, bay.sources
        meshes.root.find("asset").extend(bay.assets)
        slot["mechanism_basis"] = BASIS.get(key, "fixed")
        slot["mechanisms"] = [
            d for d in (*DRAWERS, *BRIC_TRAYS) if express_rack(d) in slot["equipment"]
        ]
        if key == "S1":
            slot["mechanisms"] = ["destiny_melfi_" + q + "_door" for q in DEWARS]
        if bay.doors or key == "S2":
            panels = doors.access_doors(bay.doors) if bay.doors else msg.drawers(body)
            for child, offset, cuts in panels:
                slot["mechanisms"].append(child.get("name"))
                mechanisms.append(child.get("name"))
                meshes.move_panel(child, sources, local, offset, cuts)
            if key == "S2":
                msg.handles(meshes, local)

        for src, t in sources.items():
            meshes.visual(
                body,
                src,
                t,
                local,
                original=meshes.original[src].get("name") if key == "S1" else None,
            )

    for name in lockers.locker_doors(meshes):
        lab.slots["LAB1P4"]["mechanisms"].append(name)
        mechanisms.append(name)
    return mechanisms


def build_destiny(root, directory, frames, ref, lab, rail_bodies, rail_assets):
    meshes = RackMeshes(root, directory, frames, ref)
    asset = root.find("asset")
    # Preserve the historical order of the generated mesh batches.
    generated = [*lab.assets(), *rail_assets]
    assert asset[-len(generated) :] == generated
    del asset[-len(generated) :]
    asset.extend(lab.materials)
    melfi.tray_meshes(asset)
    asset.extend(lab.strikes)
    express.linked_drawers(meshes)
    bric.bric_trays(meshes)
    for i in range(1, 7):
        section = root.find(f".//body[@name='destiny_racks_{i:03d}']")
        for geom in section.findall("geom"):
            meshes.detach(section, geom)
    asset.extend(lab.hulls)
    origin = frames["destiny"][:3, 3]
    keep, sheets, cut = melfi.split_s1(
        ref[PART], origin, lab.groups, lab.slots["LAB1S1"]
    )
    lab.bays["LAB1S1"].sources[PART] = np.concatenate((ref[PART][keep], cut))
    mechanisms = fit_panels(meshes, lab)
    asset.extend(rail_assets)
    moved = melfi.fit_dewars(meshes, origin, lab.groups)
    return lab.slots, {
        "source_geom": meshes.original[PART].get("name"),
        "remainder": spans(keep),
        "moving_source_faces": moved,
        "cut_source_faces": spans(sheets),
        "clipped_triangles": len(cut),
        "cabin": {
            "replaced": [g.get("name") for g in meshes.original.values()],
            "source_visuals": meshes.source_visuals,
            "mechanisms": mechanisms,
            "rail_bodies": rail_bodies,
        },
    }
