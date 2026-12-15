#!/usr/bin/env python3
"""Turn a photo into coloured ASCII art and write a self-contained HTML page.

Usage:
    python3 ascii-art/generate.py [photo] [output.html] [--cols N]

Defaults: ascii-art/assets/photo.jpg -> ascii-art/index.html, 140 columns.

How it works:
  * The image is split into a grid of `cols` columns. Monospace characters are
    roughly twice as tall as they are wide, so each grid cell covers a region
    twice as tall as it is wide (rows = cols * height / width / 2).
  * Each cell is averaged (box filter) to get one RGB colour.
  * The cell's brightness picks a character from RAMP (sparse -> dense ink),
    so brighter areas use "heavier" glyphs on the dark page background.
  * The page stores the characters plus one hex colour per cell and draws
    them on a <canvas>; see TEMPLATE below for the renderer/animation.

Requires Pillow (pip install Pillow).
"""
import argparse
import json
from pathlib import Path

from PIL import Image

# Ordered from least to most "ink" so brighter cells look denser.
RAMP = "*%&$#@"
CHAR_ASPECT = 2.0  # character cell height / width

HERE = Path(__file__).resolve().parent


def luminance(r, g, b):
    """Perceived brightness 0..255 (Rec. 709 weights)."""
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def image_to_cells(path, cols):
    img = Image.open(path).convert("RGB")
    width, height = img.size
    rows = max(1, round(cols * height / width / CHAR_ASPECT))
    # BOX resampling averages every source pixel inside each cell.
    small = img.resize((cols, rows), Image.BOX)
    pixels = [small.getpixel((x, y)) for y in range(rows) for x in range(cols)]

    # Stretch brightness between the 2nd and 98th percentile so the whole
    # character ramp is used even for low-contrast photos.
    lum = [luminance(*p) for p in pixels]
    ordered = sorted(lum)
    lo = ordered[int(len(ordered) * 0.02)]
    hi = ordered[int(len(ordered) * 0.98)]
    span = max(hi - lo, 1)

    chars, colors = [], []
    for (r, g, b), l in zip(pixels, lum):
        t = min(max((l - lo) / span, 0.0), 1.0)
        chars.append(RAMP[min(int(t * len(RAMP)), len(RAMP) - 1)])
        colors.append(f"{r:02x}{g:02x}{b:02x}")
    return cols, rows, "".join(chars), "".join(colors)


TEMPLATE = Path(HERE / "template.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("photo", nargs="?", default=HERE / "assets" / "photo.jpg")
    parser.add_argument("output", nargs="?", default=HERE / "index.html")
    parser.add_argument("--cols", type=int, default=140)
    args = parser.parse_args()

    cols, rows, chars, colors = image_to_cells(args.photo, args.cols)
    data = json.dumps(
        {"cols": cols, "rows": rows, "ramp": RAMP, "chars": chars, "colors": colors},
        separators=(",", ":"),
    )
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__ART_DATA__*/null", data)
    Path(args.output).write_text(html, encoding="utf-8")
    print(f"wrote {args.output}: {cols}x{rows} cells")


if __name__ == "__main__":
    main()
