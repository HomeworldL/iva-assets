"""End rims and corner strips."""

from itertools import product

import numpy as np
from builder.common.mjcf import COLLISION, fmt
from builder.common.mjcf import add as ADD
from builder.common.parts import proxy


def shell(module, asset):
    # Eight convex sectors per end. The open octagonal bore follows each
    # interface site. A solid convex hull of a bulkhead would close that bore.
    for port, sign in (("unity", 1), ("harmony", -1)):
        center = np.fromstring(
            module.find(f"site[@name='destiny_port_{port}']").get("pos"), sep=" "
        )
        length = 1.03 if sign == 1 else 0.94
        for i in range(8):
            name = f"destiny_{port}_rim_{i}"

            def ring(x, r, s, i=i, sign=sign):
                yz = [
                    (r, s),
                    (s, r),
                    (-s, r),
                    (-r, s),
                    (-r, -s),
                    (-s, -r),
                    (s, -r),
                    (r, -s),
                ]
                return [[sign * x, *yz[k % 8]] for k in (i, i + 1)]

            pts = (
                ring(0, 0.635, 0.420)
                + ring(length, 0.720, 0.48)
                + ring(0, 1.23, 1.10)
                + ring(length, 1.23, 1.10)
            )
            ADD(asset, "mesh", name=name, vertex=fmt(np.ravel(pts)))
            ADD(
                module,
                "geom",
                {"class": COLLISION},
                name=name,
                type="mesh",
                mesh=name,
                pos=fmt(center),
            )
    # Four longitudinal corner strips join all four banks of rack fronts.
    for j, (y, z) in enumerate(product((1, -1), repeat=2)):
        proxy(module, f"corner_{j}", [4.24, 1.106 * y, 1.106 * z], [6.52, 0.13, 0.13])
