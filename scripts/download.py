"""Cache NASA ISS E and restore the PNGs referenced by the tracked MJCF."""

import argparse
import xml.etree.ElementTree as ET
from http.client import HTTPException
from pathlib import Path
from zipfile import BadZipFile

from builder.source.download import install, restore_textures
from station import ISS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Use an existing NASA ZIP offline")
    args = parser.parse_args()
    try:
        path = install(args.archive)
        print(f"Verified {path}")
        if not any(ISS.rglob("*.xml")):
            print("No MJCF found. Run python scripts/build.py to rebuild with Blender.")
        else:
            restore_textures(path)
    except (
        OSError,
        HTTPException,
        ValueError,
        BadZipFile,
        KeyError,
        ET.ParseError,
    ) as exc:
        parser.exit(1, f"ISS E installation failed: {exc}\n")


if __name__ == "__main__":
    main()
