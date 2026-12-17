"""Select passive ISS mechanisms at load time without altering the asset on disk."""

import argparse
from fnmatch import fnmatchcase
from pathlib import Path

import mujoco as mj

# These equipment bodies are siblings of the bay shell in the ISS E export.
# Resolve both roots so a bay also includes its separately named hardware.
_EQUIPMENT = {
    "o1": "destiny_express_02",
    "o2": "destiny_express_01",
    "o4": "destiny_express_06",
    "p2": "destiny_express_07",
    "p4": "destiny_express_11b",
    "s1": "destiny_melfi",
    "d3": "destiny_worf_camera_mount",
}


def _scopes(spec):
    """Index module and rack subtrees before static fusion, including fixed bays."""
    station = spec.body("iss_e")
    modules = (station if station is not None else spec.worldbody).bodies
    roots = {body.name: body.name for body in modules}
    if "destiny" in roots:
        for body in spec.bodies:
            if body.name.startswith("destiny_lab1") and len(body.name) == 14:
                bay = body.name[-2:]
                roots[body.name] = "destiny:" + bay
                if bay in _EQUIPMENT:
                    roots[_EQUIPMENT[bay]] = "destiny:" + bay
    scopes = {key: set() for key in roots.values()}
    for joint in spec.joints:
        body = joint.parent
        while body.name != "world":
            if body.name in roots:
                scopes[roots[body.name]].add(joint.name)
            body = body.parent
    return scopes


def joint_inventory(path):
    """Map each module and module:bay selector to its joint names, without compiling."""
    return {
        key: sorted(names)
        for key, names in _scopes(mj.MjSpec.from_file(str(path))).items()
    }


def _select(spec, selectors):
    scopes = _scopes(spec)
    names = {j.name for j in spec.joints}
    selected = set()
    for selector in [selectors] if isinstance(selectors, str) else selectors:
        key = selector.lower()
        if key == "all":
            selected.update(names)
        elif key in scopes:
            selected.update(scopes[key])
        elif ":" in key:
            raise ValueError(
                f"Unknown ISS rack {selector!r}. Use a module and bay such as destiny:O3"
            )
        else:
            matches = {name for name in names if fnmatchcase(name, selector)}
            if not matches:
                raise ValueError(f"No ISS module, rack or joint matches {selector!r}")
            selected.update(matches)
    return selected


def prepare_model(path, joints=None, *, remove_joints=None, fuse=True):
    """Keep `joints` or remove `remove_joints` from the model in memory.

    Each accepts a string or a list of scopes (all, destiny, destiny:O3)
    or shell patterns for joint names. Fixed bays are valid empty selections.
    An EXPRESS drawer or a hinged panel with T-tabs is selected as one unit.
    """
    if remove_joints is not None and joints is not None:
        raise ValueError("Specify either joints or remove_joints")
    spec = mj.MjSpec.from_file(str(Path(path)))
    spec.compiler.fusestatic = fuse
    removing = remove_joints is not None
    if not removing and (joints is None or joints == "all"):
        return spec
    selected = _select(spec, remove_joints if removing else joints)
    groups = {}
    for joint in spec.joints:
        if joint.name.startswith("destiny_lab1") and "_latch_" in joint.name:
            panel = joint.parent.parent
            groups.setdefault(panel.name, {panel.name + "_hinge"}).add(joint.name)
    links = []
    for link in spec.equalities:
        if link.name.startswith("destiny_express_") and link.name.endswith("_link"):
            drawer = link.name.removesuffix("_link")
            groups[drawer] = {drawer + "_slide", link.name1, link.name2}
            links.append(link)
    for group in groups.values():
        if selected & group:
            selected.update(group)
    discard = selected if removing else {j.name for j in spec.joints} - selected
    for link in links:
        if link.name1 in discard:
            spec.delete(link)
    for joint in list(spec.joints):
        if joint.name not in discard:
            continue
        body = joint.parent
        if len(body.joints) != 1 or joint.type not in (
            mj.mjtJoint.mjJNT_SLIDE,
            mj.mjtJoint.mjJNT_HINGE,
        ):
            raise ValueError(f"Expected one passive slide or hinge on {body.name}")
        spec.delete(joint)
        body.mass = 0
        body.inertia[:] = 0
    return spec


def load_model(path, joints=None, *, remove_joints=None, fuse=True):
    """Compile a complete or selectively frozen ISS model."""
    return prepare_model(path, joints, remove_joints=remove_joints, fuse=fuse).compile()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="List ISS joint scopes and counts without loading textures."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=Path(__file__).resolve().parents[1] / "iss/interior.xml",
    )
    parser.add_argument(
        "--names", action="store_true", help="include the joints in each rack"
    )
    args = parser.parse_args()
    for scope, names in sorted(joint_inventory(args.path).items()):
        print(f"{scope:20} {len(names):3}")
        if args.names and ":" in scope:
            for name in names:
                print("    " + name)
