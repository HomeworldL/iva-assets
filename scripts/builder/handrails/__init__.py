"""Split only affected FBX owners, then fit the rails in their new body frames."""

from assemble import assemble
from builder.handrails.contacts import add_handrails
from builder.handrails.identify import identify
from builder.handrails.split import add_rail_bodies, rail_frame, split_rails
from builder.source.export import export_visuals


def separate(work, models, frames, scene, arrays, index, rack_visuals, layout):
    pieces = identify(index, arrays)
    rails, changed = split_rails(arrays, index, pieces)
    for key, group in rails.items():
        instances = {
            name: (rail["instance_id"], rail_frame(rail))
            for name, rail in group.items()
        }
        export_visuals(
            work,
            models[key],
            frames[key],
            scene,
            arrays,
            index,
            rack_visuals,
            changed=changed[key],
            instances=instances,
        )

    # The assembler already copies the hierarchy. Reparent the local parts
    # only after taking this independent copy of their original FBX owners.
    hierarchy = assemble(layout, models)
    bodies = {}
    for module in hierarchy.find("worldbody/body"):
        key = module.get("name")
        if key in rails:
            bodies[key] = add_rail_bodies(
                models[key].find("worldbody/body"), module, rails[key], index
            )
    return hierarchy, bodies


def fit(models, bodies, index, arrays, guides):
    meshes = {}
    for key, group in bodies.items():
        asset = models[key].find("asset")
        start = len(asset)
        add_handrails(group, index, arrays, guides[key], asset)
        meshes[key] = asset[start:]
    return meshes
