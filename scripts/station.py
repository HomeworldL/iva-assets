"""ISS E source names and local frames shared by extraction, compilation and checks."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build/iss_e"
# Project calibration for this FBX revision, applied once after Blender import.
METERS_PER_IMPORT_UNIT = 0.1
FBX_SHA256 = "bb884b3f5fdae3fe6116bd2241b44e8efb2f804de8785840431f400ebfa09816"


def verified_source():
    folder = ROOT / "raw/nasa/iss_e"
    files = sorted(folder.glob("*.fbx"))
    if len(files) != 1:
        raise FileNotFoundError(
            f"Expected one extracted NASA ISS E FBX in {folder}, found {len(files)}"
        )
    with files[0].open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != FBX_SHA256:
        raise ValueError(f"Unexpected source SHA-256 for {files[0]}: {digest}")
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


# Viewer-only presets in station metres, with unit forward and up vectors.
VIEWS = {
    "destiny": [
        ("toward_harmony", (2.440413, 3.378481, -0.000034), (1, 0, 0), (0, 0, 1)),
        ("toward_unity", (10.220413, 3.378481, -0.000034), (-1, 0, 0), (0, 0, 1)),
        ("mid_lab", (6.340413, 3.378481, -0.000034), (1, 0, 0), (0, 0, 1)),
    ],
    "unity": [("interior", (-1.12, 3.38, 0), (1, 0, 0), (0, 0, 1))],
    "harmony": [("interior", (11.24, 3.38, 0), (1, 0, 0), (0, 0, 1))],
    "kibo": [("interior", (15.05, 5.92, 0), (0, 1, 0), (0, 0, 1))],
    "columbus": [("interior", (15.05, 0.95, 0), (0, -1, 0), (0, 0, 1))],
    "tranquility": [("interior", (-0.22, 6.4, 0), (0, 1, 0), (0, 0, 1))],
    "cupola": [("interior", (-0.1, 9.81, -1.67), (0, 0, -1), (0, 1, 0))],
    "airlock": [("interior", (0, 0.95, 0), (0, -1, 0), (0, 0, 1))],
    "jlp": [("interior", (15.05, 13.13, 2.32), (0, 0, 1), (0, 1, 0))],
    "pmm": [("interior", (2.5, 9.81, 0), (1, 0, 0), (0, 0, 1))],
    "bishop": [("interior", (0, 11.66, 0), (0, 1, 0), (0, 0, 1))],
    "beam": [("interior", (-2.1, 9.81, 0), (-1, 0, 0), (0, 0, 1))],
    "connectors": [("ring_002", (1.12, 3.38, 0), (1, 0, 0), (0, 0, 1))],
}
