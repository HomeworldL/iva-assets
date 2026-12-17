"""ISS E source names and local frames shared by extraction, compilation and checks."""

import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISS = ROOT / "iss"
REPORTS = ROOT / "reports"
STAGES = ("visual", "collisions", "handrails", "mechanisms")


def stage_root(stage):
    """Only a full build updates the published station."""
    if stage not in STAGES:
        raise ValueError(f"Unknown build stage {stage}")
    return ISS if stage == "mechanisms" else ROOT / "build" / stage


def source_reports(stage):
    root = REPORTS / "source"
    return root if stage == "mechanisms" else root / stage


SOURCE_DIR = ROOT / "raw/nasa/iss_e"
# Project calibration for this FBX revision, applied once after Blender import.
METERS_PER_IMPORT_UNIT = 0.1
FBX_SHA256 = "bb884b3f5fdae3fe6116bd2241b44e8efb2f804de8785840431f400ebfa09816"


def verify_digest(path, expected):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(
            f"Unexpected SHA-256 for {path}: {digest} (expected {expected})"
        )


def verified_source():
    files = sorted(SOURCE_DIR.glob("*.fbx"))
    if len(files) != 1:
        raise FileNotFoundError(
            f"Expected one NASA ISS E FBX in {SOURCE_DIR}, found {len(files)}. "
            "Run python scripts/download.py"
        )
    verify_digest(files[0], FBX_SHA256)
    return files[0]


# MJCF group root and directory name -> original FBX Model name.
GROUPS = {
    "destiny": "US_Lab",
    "unity": "Node1",
    "harmony": "Node2",
    "kibo": "JPM",
    "columbus": "Columbus",
    "tranquility": "Node3",
    "cupola": "Cupola",
    "airlock": "Airlock_Int_Sys",
    "jlp": "JLP",
    "pmm": "PMM",
    "bishop": "Bishop Empty",
    "beam": "BEAM_Empty",
    "connectors": "Module_Connectors",
}


def safe(name):
    return re.sub(r"[^a-zA-Z0-9_.-]", "_", name)


def directory(key, root=ISS):
    return root / key if key == "connectors" else root / "modules" / key


def model_path(key=None, root=ISS):
    return directory(key, root) / f"{key}.xml" if key else root / "interior.xml"


def xml_bytes(root):
    """Use the same encoding and CRLF as the published MJCF files."""
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8").replace(b"\n", b"\r\n") + b"\r\n"


# Viewer-only poses in the corresponding group frame, in metres.
VIEWS = {
    "destiny": [
        ("toward_harmony", (0.3, 0, 0), (1, 0, 0), (0, 0, 1)),
        ("toward_unity", (8.08, 0, 0), (-1, 0, 0), (0, 0, 1)),
        ("mid_lab", (4.2, 0, 0), (1, 0, 0), (0, 0, 1)),
    ],
    "unity": [("interior", (-1.12, 0.002674, 3.5e-05), (1, 0, 0), (0, 0, 1))],
    "harmony": [("interior", (-3.815285, -0.001745, 0.012632), (1, 0, 0), (0, 0, 1))],
    "kibo": [("interior", (-0.002285, 0.41746, 0.012875), (0, 1, 0), (0, 0, 1))],
    "columbus": [("interior", (-0.006522, -0.30633, 0.012632), (0, -1, 0), (0, 0, 1))],
    "tranquility": [("interior", (-0.219124, -3.40887, 1.3e-05), (0, 1, 0), (0, 0, 1))],
    "cupola": [("interior", (-0.099999, 0.0056, 0.158799), (0, 0, -1), (0, 1, 0))],
    "airlock": [("interior", (3.5e-05, -0.303758, 0.000876), (0, -1, 0), (0, 0, 1))],
    "jlp": [("interior", (-0.004581, 0.003686, 0.219564), (0, 0, 1), (0, 1, 0))],
    "pmm": [("interior", (0.380878, 0.00023, -9e-06), (1, 0, 0), (0, 0, 1))],
    "bishop": [("interior", (-0.000631, 0.081352, 0.000117), (0, 1, 0), (0, 0, 1))],
    "beam": [("interior", (-0.329117, 0.002842, -7.7e-05), (-1, 0, 0), (0, 0, 1))],
    "connectors": [("ring_002", (1.12, 3.38, 0), (1, 0, 0), (0, 0, 1))],
}
