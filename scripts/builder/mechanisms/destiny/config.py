"""Shared equipment names, stroke lengths, panel dimensions and catch settings."""

ER = "destiny_express_07"
# Shared simulated slide length. Equipment in front can limit usable travel.
DRAWERS = dict.fromkeys(
    (
        ER + "_drawer_01",
        ER + "_drawer_02",
        "destiny_express_01_drawer_02",
        "destiny_express_02_drawer_01",
        "destiny_express_06_drawer",
        "destiny_express_02_maritime_awareness",
        "destiny_express_01_sams",
        "destiny_express_06_muses_mdcs",
    ),
    0.36,
)
BRIC_TRAYS = ("destiny_express_06_bric_led_tray", ER + "_bric_led_tray")
# Full front bounds in the FBX frame. Only the four housing walls stay put.
BRIC_RECT = (-0.240829, 0.240829, -0.134625, 0.134625)


def express_rack(name):
    return "_".join(name.split("_")[:3])


# O3 offsets (m) in the rack front frame, measured from the five catch
# patches on USLab_Racks_02. The left and right doors are asymmetric.
MSRR = {
    "destiny_lab1o3_door_01": (-0.444, (0.585, 0.05775, -0.400)),
    "destiny_lab1o3_door_02": (0.458, (0.46925, -0.516)),
}


# Free edge X and catch heights in the original rack frame (metres).
PANEL_CATCHES = {
    **MSRR,
    "destiny_lab1p6_door_01": (-0.484, (0.676, 0.085, -0.541)),
    "destiny_lab1p6_door_02": (0.456, (0.676, -0.209)),
    "destiny_lab1p6_door_03": (0.456, (-0.577,)),
    "destiny_lab1s6_door_01": (-0.467, (0.210, -0.676)),
    "destiny_lab1s6_door_02": (0.473, (0.542, -0.083, -0.676)),
    "destiny_lab1s6_door_03": (-0.467, (0.578,)),
    "destiny_lab1d6_door_01": (-0.460, (0.494, -0.149, -0.802)),
    "destiny_lab1d6_door_02": (0.444, (0.494, 0.280)),
    "destiny_lab1d6_door_03": (0.444, (-0.1945, -0.802)),
}

MSG_OBSTRUCTED = "destiny_lab1s2_bin_04"


# Estimate from T-tab travel relative to the face plate in ESA 2202_024
# at 01:45. The hinge stand-off lets the leaves fold face to face.
MSRR_STROKE = 0.011
MSRR_STANDOFF = 0.010
# Two stable positions with an unstable point near the retracted end.
# MuJoCo uses F = -(k1*x + k2*x² + k3*x³) for a slide.
MSRR_TRIP = 0.009
MSRR_K = 900.0
MSRR_SPRING = (
    MSRR_K,
    -MSRR_K * (1 / MSRR_TRIP + 1 / MSRR_STROKE),
    MSRR_K / (MSRR_TRIP * MSRR_STROKE),
)


def msrr_latches(door):
    return [f"{door}_latch_{i}" for i in range(1, len(PANEL_CATCHES[door][1]) + 1)]


DEWARS = ("tl", "tr", "bl", "br")

EXPRESS_PINS = (("left", -0.213), ("right", 0.214))
BOLT_Y, BOLT_RADIUS = 0.015, 0.003


def catches(name):
    """Shared mounting positions for the moving tabs and fixed strikes."""
    edge, heights = PANEL_CATCHES[name]
    for index, (latch, height) in enumerate(
        zip(msrr_latches(name), heights, strict=True), 1
    ):
        yield index, latch, (edge, 0, height)


# Bounds are in rack-local metres. Keep MSG 01/02 at their
# original addresses (middle and bottom left). Rack +Z points down on S2.
MSG_FRONTS = (
    (0.0055, 0.484, 0.266, 0.442),
    (0.0055, 0.484, 0.444, 0.620),
    (0.0055, 0.484, 0.088, 0.265),
    (-0.478, 0.0025, 0.266, 0.442),
)
