"""Dispatch moving hardware by module. Share the contact and joint classes with MJCF."""

from builder.mechanisms.destiny.defaults import JOINTS as JOINTS
from builder.mechanisms.destiny.defaults import MECHANISM_MASKS as MECHANISM_MASKS


def build_mechanisms(models, stage, frames, arrays, fixed, rails, rail_assets):
    # Only Destiny has moving equipment. Import it after the common MJCF helpers.
    from builder.mechanisms.destiny.build import build_destiny
    from station import directory

    return build_destiny(
        models["destiny"],
        directory("destiny", stage),
        frames["destiny"],
        arrays,
        fixed.mounts["destiny"],
        list(rails["destiny"]),
        rail_assets["destiny"],
    )
