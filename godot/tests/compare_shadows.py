"""Measure shadow coverage against the unshadowed frame from --shadow-test."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from compare_frames import font, load, luminance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--candidate", type=int, choices=(160, 190), help="Override the range selected by the game")
    args = parser.parse_args()
    metrics = json.loads((args.frames / "render.json").read_text())
    cameras = json.loads((args.frames / "cameras.json").read_text())
    views = (("forest", 62), ("transition", 82.5), ("middle", 100), ("ridge", 145))
    sheet = Image.new("RGB", (1280, len(views) * 396), "#151c21")
    draw = ImageDraw.Draw(sheet)
    face, clean = font()
    for row, (view, distance) in enumerate(views):
        selected = args.candidate or int(cameras[view]["preset_range"])
        if metrics[f"{view}_0"]["primitives"]:
            raise ValueError(f"{view}: reference still renders shadows")
        clear = luminance(load(args.frames, f"{view}_0"))
        baseline = None
        for reach in (220, 190, 160, "preset"):
            name = f"{view}_{reach}"
            rgb = load(args.frames, name)
            darkening = np.maximum(clear - luminance(rgb), 0)
            primitives = metrics[name]["primitives"]
            if not primitives:
                raise ValueError(f"{name}: missing shadow counters")
            if reach == 220:
                baseline = darkening
                cost = primitives
                if not (baseline > 10).any():
                    raise ValueError(f"{view}: missing reference shadows")
            overlap = np.minimum(baseline, darkening).sum() / baseline.sum()
            pixels = np.count_nonzero(darkening > 10)
            print(f"{name}: {primitives} primitives ({primitives / cost:.1%}), "
                  f"retained darkening {overlap:.1%}, {pixels} pixels darker by >10")
        if args.sheet:
            for column, reach in enumerate((220, selected)):
                x, y = column * 640, row * 396
                mode = "Po" if column else "Przed"
                label = f"{mode}   /   Kamera {distance} m   /   Cienie {reach} m"
                draw.text((x + 12, y + 8), clean(label), font=face)
                key = "preset" if column and not args.candidate else reach
                rgb = load(args.frames, f"{view}_{key}")
                tile = Image.fromarray(rgb.astype(np.uint8))
                tile.thumbnail((640, 360), Image.Resampling.LANCZOS)
                sheet.paste(tile, (x + (640 - tile.width) // 2, y + 36))
    if args.sheet:
        sheet.save(args.sheet, quality=94)


if __name__ == "__main__":
    main()
