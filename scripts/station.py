"""ISS E source names and local frames shared by extraction, compilation and checks."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build/iss_e"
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
            "Run python scripts/download_iss.py"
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


def directory(key):
    return ROOT / ("shared" if key == "connectors" else "modules") / key


def model_path(key=None):
    return directory(key) / f"{key}.xml" if key else ROOT / "iss_e.xml"


def operations_path(key=None):
    path = model_path(key)
    return path.with_stem(path.stem + "_operations")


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
