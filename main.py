#!/usr/bin/env python3
"""Entry for "One Image: A Friendly Robot Trying to Bake Bread".

The artwork is pre-rendered and shipped beside this file as art.png:
a tiny earnest kitchen robot, dusted in flour with its chef hat askew,
proudly presenting a hilariously lopsided sourdough loaf -- one side
ballooned huge, the other drooping flat. This program simply copies
that image to /output/entry.png for the judge. Standard library only.
"""

import hashlib
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "art.png")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # gate: at most 1 MiB


def validate_art(path):
    """Check the shipped art really is a 1024x1024 PNG within the gate.

    Parses the PNG signature and IHDR chunk from raw bytes (no image
    library in the grader) so a corrupt or wrong-sized asset fails
    loudly here instead of silently scoring zero.
    """
    size = os.path.getsize(path)
    if size == 0 or size > MAX_BYTES:
        raise ValueError(f"art.png is {size} bytes, gate allows 1..{MAX_BYTES}")
    with open(path, "rb") as fh:
        header = fh.read(33)
    if len(header) < 33 or not header.startswith(PNG_SIGNATURE):
        raise ValueError("art.png does not start with the PNG signature")
    ihdr_len, ihdr_type = struct.unpack(">I4s", header[8:16])
    if ihdr_type != b"IHDR" or ihdr_len < 13:
        raise ValueError("art.png first chunk is not a valid IHDR")
    width, height = struct.unpack(">II", header[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"art.png is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return size


def output_path():
    """Grader provides /output; fall back to ./output for local runs."""
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        return "/output/entry.png"
    return os.path.join(HERE, "output", "entry.png")


def main():
    if not os.path.isfile(ART):
        print(f"error: missing artwork file {ART}", file=sys.stderr)
        return 1
    try:
        size = validate_art(ART)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    dest = output_path()
    dest_dir = os.path.dirname(dest)
    # Create the output directory if needed, but never chmod it: in the
    # grader /output is a root-owned mount point and chmod would fail.
    os.makedirs(dest_dir, exist_ok=True)
    with open(ART, "rb") as fh:
        payload = fh.read()
    # Atomic write: stage beside the destination, fix permissions on the
    # staged file (mkstemp defaults to 0600, unreadable by the grader's
    # user), then rename into place so entry.png is never half-written.
    fd, staged = tempfile.mkstemp(dir=dest_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(staged, 0o644)
        os.replace(staged, dest)
    except BaseException:
        if os.path.exists(staged):
            os.unlink(staged)
        raise
    # Read back and confirm the judge will see exactly the shipped art.
    with open(dest, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(payload).digest():
        print("error: written entry.png differs from art.png", file=sys.stderr)
        return 1
    print(f"wrote {dest} ({size} bytes, {EXPECTED_WIDTH}x{EXPECTED_HEIGHT} PNG)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
