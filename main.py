"""Deterministic hand-in for the Eight Arms, One Ramen Pot make.fun entry.

The artwork (`artwork.jpg` beside this file, 1024x1024) was created with an
image-generation model using the prompt in `PROMPT.md`, which the competition
rules explicitly allow. The gate accepts a whole PNG or JPEG of at most 1 MiB
at `/output/entry.png`; a quality-90 JPEG keeps the illustration's warm detail
at roughly a third of that budget, where a lossless PNG of the same picture
would overflow it. This stdlib-only program validates the JPEG frame header
and exact 1024x1024 dimensions, then copies the bytes unchanged to
`$MAKEFUN_OUTPUT_DIR/entry.png` (defaulting to `/output`). No network, no
randomness, no clock: two runs produce byte-identical output.

The picture itself: a fiercely focused octopus in a hachimaki headband, all
eight arms working at once (noodles, ladle, bowl, egg, scallions, fan,
ticket, taste-test), serving cat, rabbit, tanuki and mouse customers under
paper lanterns in a warm night kitchen.
"""

from __future__ import annotations

import os
import struct
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # the gate's 1 MiB ceiling
# Start-of-frame markers that carry dimensions (baseline/extended/progressive).
SOF_MARKERS = {0xC0, 0xC1, 0xC2}


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Walk JPEG segments to the start-of-frame and read (width, height)."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("Invalid JPEG signature")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"Expected marker at byte {pos}")
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        if marker == 0xD9:  # end of image before any frame: not a picture
            break
        segment_len = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        pos += 2 + segment_len
    raise ValueError("No JPEG start-of-frame segment found")


def main() -> None:
    src = Path(__file__).resolve().parent / "artwork.jpg"
    data = src.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"Artwork is {len(data)} bytes, over the 1 MiB gate")
    # A truncated picture must never reach the judge.
    if data[-2:] != b"\xff\xd9":
        raise ValueError("Missing JPEG end-of-image marker")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"Expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, got {width}x{height}"
        )

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
