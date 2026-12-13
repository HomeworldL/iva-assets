"""Cache NASA ISS E and restore the PNGs referenced by the tracked MJCF."""

import argparse
import mmap
import shutil
import struct
import tempfile
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from station import (
    FBX_SHA256,
    GROUPS,
    ISS,
    SOURCE_DIR,
    model_path,
    verified_source,
    verify_digest,
)

URL = (
    "https://assets.science.nasa.gov/content/dam/science/cds/3d/resources/model/"
    "international-space-station-(iss)-(e)-(internal)/"
    "International%20Space%20Station%20(ISS)%20(E)%20(internal).zip"
)
ZIP_SHA256 = "6511f7d40ce8527bcd4be75b1bb547ed366726de509e78c00e62e42e6675694e"
ZIP_SIZE = 305691278
CHUNK = 8 * 1024 * 1024
FBX_NAME = "International Space Station (ISS) (E) [internal].fbx"


def fetch_chunk(path, start):
    """Retry short or interrupted responses without restarting the whole archive."""
    end = min(start + CHUNK, ZIP_SIZE) - 1
    request = Request(URL, headers={"Range": f"bytes={start}-{end}"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=90) as src:
                if (
                    src.headers.get("Content-Range")
                    != f"bytes {start}-{end}/{ZIP_SIZE}"
                ):
                    raise ValueError("NASA archive size or range support changed")
                data = src.read(end - start + 1)
                if len(data) != end - start + 1:
                    raise OSError(f"Incomplete download at byte {start}")
            break
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    # Each worker has its own file offset and writes a disjoint range.
    with path.open("r+b") as stream:
        stream.seek(start)
        stream.write(data)


def download(path):
    print(f"Downloading {URL}", flush=True)
    path.touch()
    starts = range(0, ZIP_SIZE, CHUNK)
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(fetch_chunk, path, start) for start in starts]
        try:
            for i, future in enumerate(as_completed(pending), 1):
                future.result()
                print(f"Received {i}/{len(starts)} chunks", flush=True)
        finally:
            for future in pending:
                future.cancel()


def install(archive=None):
    """Reuse a verified FBX. Otherwise stage and verify both files before publishing."""
    if archive is None and any(SOURCE_DIR.glob("*.fbx")):
        return verified_source()
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    cache = SOURCE_DIR / "ISS_E.zip"
    with tempfile.TemporaryDirectory(dir=SOURCE_DIR) as folder:
        staging = Path(folder)
        if archive is None:
            archive = cache
            if not cache.exists():
                archive = staging / cache.name
                download(archive)
        verify_digest(archive, ZIP_SHA256)
        if any(SOURCE_DIR.glob("*.fbx")):
            return verified_source()
        fbx = staging / FBX_NAME
        with ZipFile(archive) as z, z.open(FBX_NAME) as src, fbx.open("wb") as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
        verify_digest(fbx, FBX_SHA256)
        if archive.parent == staging:
            archive.replace(cache)
        fbx.replace(SOURCE_DIR / FBX_NAME)
    return SOURCE_DIR / FBX_NAME


def embedded_pngs(data):
    """Read only Objects/Video in the SHA-256 pinned binary FBX 7400."""
    header = struct.Struct("<IIIB")  # End offset, property count/size, name size.

    def nodes(pos, end):
        while pos + header.size < end:
            stop, _, size, length = header.unpack_from(data, pos)
            if not stop:
                break
            pos += header.size
            yield data[pos : pos + length], pos + length, pos + length + size, stop
            pos = stop

    # 23-byte magic and 4-byte version precede the top-level nodes.
    for name, _, start, end in nodes(27, len(data)):
        if name != b"Objects":
            continue
        for kind, _, children, stop in nodes(start, end):
            if kind != b"Video":
                continue
            fields = {key: pos for key, pos, _, _ in nodes(children, stop)}
            if b"Content" not in fields:
                continue
            # String and raw properties have a type byte and a 32-bit length.
            path = fields[b"RelativeFilename"]
            n = struct.unpack_from("<I", data, path + 1)[0]
            filename = data[path + 5 : path + 5 + n].decode().replace("\\", "/")
            content = fields[b"Content"]
            size = struct.unpack_from("<I", data, content + 1)[0]
            yield Path(filename).name, slice(content + 5, content + 5 + size)


def restore_textures(fbx):
    # Standalone models also list copies that the station deduplicates.
    targets = set()
    for key in (*GROUPS, None):
        xml = model_path(key)
        assets = ET.parse(xml).find("asset")
        for mesh in assets.findall("mesh[@file]"):
            path = xml.parent / mesh.get("file")
            if not path.is_file():
                raise FileNotFoundError(f"Missing tracked mesh: {path}")
        for tex in assets.findall("texture[@file]"):
            dest = xml.parent / tex.get("file")
            if dest.parent.name != "textures" or dest.suffix != ".png":
                raise ValueError(f"Unexpected texture path in {xml}: {dest}")
            if not dest.resolve().is_relative_to(ISS.resolve()):
                raise ValueError(f"Texture path outside iss/: {dest}")
            targets.add(dest)

    changed = 0
    with (
        fbx.open("rb") as stream,
        mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data,
        tempfile.TemporaryDirectory(dir=ISS.parent, prefix=".iss-") as tmp,
    ):
        images = dict(embedded_pngs(data))
        missing = {p.name for p in targets} - images.keys()
        if missing:
            raise ValueError(f"Textures missing from NASA ISS E: {sorted(missing)}")
        for dest in sorted(targets):
            png = data[images[dest.name]]
            if dest.is_file() and dest.read_bytes() == png:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            staged = Path(tmp) / dest.name
            staged.write_bytes(png)
            staged.replace(dest)
            changed += 1
    print(f"Verified {len(targets)} textures ({changed} written). Ready: {model_path()}")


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
    except (OSError, HTTPException, ValueError, BadZipFile, KeyError, ET.ParseError) as exc:
        parser.exit(1, f"ISS E installation failed: {exc}\n")


if __name__ == "__main__":
    main()
