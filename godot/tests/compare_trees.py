"""Measure four orientations per linden LOD from tree_views.gd, optionally showing one."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from compare_frames import font, load, luminance

ANGLES = (0, 45, 90, 135)
LEVELS = {"near": "3D", "mid": "Karty", "lod": "Atlas"}


def measure(rgb):
    mask = np.max(np.abs(rgb - rgb[0, 0]), axis=-1) > 12
    if not mask.any() or mask[[0, -1]].any() or mask[:, [0, -1]].any():
        raise ValueError("Empty or clipped tree")
    return luminance(rgb)[mask].mean(), mask.sum()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--angle", type=int, choices=ANGLES, default=0)
    args = parser.parse_args()
    sheet = Image.new("RGB", (1200, 730), "#151c21")
    draw = ImageDraw.Draw(sheet)
    face, clean = font()
    for row, (key, season) in enumerate((("tree6", "Lato"), ("tree7", "Jesień"))):
        for version, directory in enumerate((args.before, args.after)):
            values = np.empty((len(LEVELS), len(ANGLES), 2))
            for col, (level, title) in enumerate(LEVELS.items()):
                for index, angle in enumerate(ANGLES):
                    name = f"{key}_{level}_{angle:03d}"
                    rgb = load(directory, name)
                    values[col, index] = measure(rgb)
                    if args.sheet and angle == args.angle:
                        x, y = 600 * version + 200 * col, 365 * row
                        label = ("PRZED", "PO")[version]
                        draw.text((x + 8, y + 9), clean(f"{season} · {label} · {title}"), font=face)
                        tile = Image.fromarray(rgb.astype(np.uint8))
                        side = tile.height
                        tile = tile.crop((side * 0.2, 0, side * 0.8, side))
                        tile.thumbnail((198, 330), Image.Resampling.LANCZOS)
                        sheet.paste(tile, (x, y + 35))
            light, area = values.transpose(2, 0, 1)
            spread = np.ptp(light, axis=0)
            print(directory, key, "mean brightness", light.mean(axis=1).round(1),
                  "mean area (px)", area.mean(axis=1).round(),
                  "max brightness gap %.1f at %d°" % (spread.max(), ANGLES[spread.argmax()]))
    if args.sheet:
        sheet.save(args.sheet, quality=94)


if __name__ == "__main__":
    main()
