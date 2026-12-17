"""Preserve the aft and forward metal-bank numbering of the laboratory."""


def bank(node):
    return (
        "_" + node.split("_")[-1]
        if node in ("destiny_metals_aft", "destiny_metals_fwd")
        else ""
    )
