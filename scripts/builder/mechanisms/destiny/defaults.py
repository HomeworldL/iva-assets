"""Contact bit allocation and passive joint defaults across equipment families."""

from builder.mechanisms.destiny.config import DEWARS, DRAWERS, MSRR_SPRING

# Bit 0 accepts external objects. Each Dewar has separate bits for the hidden
# interlock and for contact between its door hardware and its own trays.
MECHANISM_MASKS = {}
for i, quadrant in enumerate(DEWARS):
    lock = 2 << (2 * i)
    door = lock << 1
    prefix = f"iva_melfi_{quadrant}_"
    MECHANISM_MASKS[prefix + "door"] = {"contype": str(door)}
    MECHANISM_MASKS[prefix + "tray"] = {"conaffinity": str(1 | door)}
    MECHANISM_MASKS[prefix + "cam"] = {"contype": str(lock), "conaffinity": "0"}
    MECHANISM_MASKS[prefix + "keeper"] = {"conaffinity": str(lock)}

# One bit per pin/keeper pair, starting above the MELFI bits.
for i, drawer in enumerate(DRAWERS):
    for j, side in enumerate(("left", "right")):
        offset = 9 + 2 * i + j
        bit = str(1 << (offset + (offset >= 19)))  # Preserve the CEVIS bit.
        prefix = f"iva_{drawer.removeprefix('destiny_')}_{side}_"
        contact = {
            "friction": ".08 .001 .0001",
            "solref": ".004 1",
            "solimp": ".98 .999 .001",
        }
        MECHANISM_MASKS[prefix + "pin"] = dict(contact, contype=bit, conaffinity="0")
        MECHANISM_MASKS[prefix + "keeper"] = dict(contact, conaffinity=bit)

# Leave bit 0 available for a robot even when CEVIS blocks ER07.
cevis_bit = 1 << 19
MECHANISM_MASKS["iva_cevis"] = {"conaffinity": str(1 | cevis_bit)}
for kind in ("drawer", "panel"):
    MECHANISM_MASKS["iva_cevis_" + kind] = {"contype": str(cevis_bit)}

# Reuse contact bits across spatially separated panels. Each moving
# bolt has a unique bit on its own leaf, and can only reach its own strike.
for index in range(1, 4):
    bit = str(1 << (25 + index))
    MECHANISM_MASKS[f"iva_catch_{index}_bolt"] = {
        "contype": bit,
        "conaffinity": "0",
        "priority": "1",
        "friction": ".03 .001 .0001",
        "solref": ".004 1",
        "solimp": ".98 .999 .001",
    }
    MECHANISM_MASKS[f"iva_catch_{index}_keeper"] = {"conaffinity": bit}

MECHANISM_MASKS["iva_msg_drawer"] = {"contype": str(1 << 29)}
MECHANISM_MASKS["iva_msg_stop"] = {"conaffinity": str(1 | (1 << 29))}


def joint(damping, friction):
    return {
        "limited": "true",
        "solreflimit": ".006 1",
        "damping": str(damping),
        "frictionloss": str(friction),
    }


JOINTS = {
    "iva_drawer": joint(9, 2),
    "iva_express_release": {
        "limited": "true",
        "stiffness": "140",
        "damping": "5",
        "solreflimit": ".004 1",
    },
    # Only the driving slide has stops. The equality carries the follower.
    "iva_express_follower": {"limited": "false", "damping": "1"},
    "iva_bin": joint(5, 1.1),
    "iva_msrr_latch": dict(joint(4.0, 0.02), stiffness=" ".join(map(str, MSRR_SPRING))),
    # A compliant closing stop permits a small seating stroke under pressure.
    "iva_msrr_door": dict(
        joint(0.38, 0.08), solreflimit=".055 1", solimplimit=".08 .8 .006"
    ),
    "iva_locker": joint(0.38, 0.08),
    "iva_melfi_door": joint(0.27, 0.09),
    "iva_melfi_latch": joint(0.06, 0.025),
    "iva_melfi_tray": joint(3, 1),
}
