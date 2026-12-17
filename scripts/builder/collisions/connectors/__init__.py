"""Connectors fixed contacts."""

import numpy as np
from builder.common.shapes import BASIS, primitive
from builder.source.frames import RINGS
from scipy.spatial.transform import Rotation


def build(cabin):
    """Fit eight tangent planes to each rounded-square FBX ring in its body frame."""
    module, ref = cabin.body, cabin.ref
    for i in range(len(RINGS)):
        body = module.find(f"body[@name='connectors_ring_{i:03}']")
        xyz = ref[f"Module_Connect.{i:03}__0"][:, :, :3].reshape(-1, 3)
        center = (xyz.min(0) + xyz.max(0)) / 2
        span = np.ptp(xyz, axis=0)
        axis = span.argmin()
        rot = Rotation.from_quat(
            np.roll(np.fromstring(body.get("quat"), sep=" "), -1)
        ).as_matrix()
        origin = np.fromstring(body.get("pos"), sep=" ")
        normal = BASIS[axis]
        for j in range(8):
            a = j * np.pi / 4
            radial = BASIS[(axis + 1) % 3] * np.cos(a) + BASIS[(axis + 2) % 3] * np.sin(
                a
            )
            radius = np.max((xyz - center) @ radial)
            frame = np.column_stack((radial, np.cross(normal, radial), normal))
            primitive(
                body,
                f"rim_{j}",
                rot.T @ (center - origin + (radius + 0.15) * radial),
                [0.30, 0.78 if j % 2 else 1.34, span[axis] + 0.008],
                rot.T @ frame,
            )
