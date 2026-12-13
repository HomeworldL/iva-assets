"""Select passive ISS mechanisms at load time without altering the asset on disk."""

from fnmatch import fnmatchcase
from pathlib import Path

import mujoco as mj


def prepare_model(path, joints=None, *, fuse=True):
    """Keep all joints by default, none for [], or names matching shell patterns.

    Removed ISS hinges and slides stay at their authored reference pose. Select
    a complete interlocked mechanism together, e.g. destiny_melfi_tl_*.
    """
    spec = mj.MjSpec.from_file(str(Path(path)))
    spec.compiler.fusestatic = fuse
    if joints is None or joints == "all":
        return spec
    patterns = [joints] if isinstance(joints, str) else list(joints)
    keep = set()
    for pattern in patterns:
        matches = {j.name for j in spec.joints if fnmatchcase(j.name, pattern)}
        if not matches:
            raise ValueError(f"No ISS joint matches {pattern!r}")
        keep.update(matches)
    for joint in list(spec.joints):
        if joint.name in keep:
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


def load_model(path, joints=None, *, fuse=True):
    """Compile a complete or selectively frozen ISS model."""
    return prepare_model(path, joints, fuse=fuse).compile()
