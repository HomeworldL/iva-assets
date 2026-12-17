"""Legacy imports used by local gripper trials. New code uses builder.common.mjcf."""

from builder.common.mjcf import (  # noqa: F401
    COLLISION,
    VISUAL,
    add,
    check_defaults,
    export_obj,
    fmt,
    model,
    pose,
    rigid,
    save,
    write_defaults,
)
from builder.mechanisms.destiny.config import (  # noqa: F401
    DRAWERS,
    MSRR,
    MSRR_STANDOFF,
    MSRR_STROKE,
    PANEL_CATCHES,
    msrr_latches,
)
