"""Download the pinned NASA ISS E archive and verify the FBX used by the builder."""

import argparse
import shutil
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from station import FBX_SHA256, SOURCE_DIR, verified_source, verify_digest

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Use an existing NASA ZIP offline")
    args = parser.parse_args()
    try:
        path = install(args.archive)
    except (OSError, HTTPException, ValueError, BadZipFile, KeyError) as exc:
        parser.exit(1, f"ISS E source unavailable: {exc}\n")
    print(f"Verified {path}")


if __name__ == "__main__":
    main()
