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
    parser.add_argument("--candidate", type=int, choices=(160, 190), default=190)
    args = parser.parse_args()
    metrics = json.loads((args.frames / "render.json").read_text())
    sheet = Image.new("RGB", (1280, 792), "#151c21")
    draw = ImageDraw.Draw(sheet)
    face, clean = font()
    for row, (view, distance) in enumerate((("forest", 62), ("ridge", 145))):
        clear = luminance(load(args.frames, f"{view}_0"))
        baseline = None
        for reach in (220, 190, 160):
            name = f"{view}_{reach}"
            rgb = load(args.frames, name)
            darkening = np.maximum(clear - luminance(rgb), 0)
            primitives = metrics[name]["primitives"]
            if reach == 220:
                baseline = darkening
                cost = primitives
                if not cost or not (baseline > 10).any():
                    raise ValueError(f"{view}: missing shadow counters or reference shadows")
            overlap = np.minimum(baseline, darkening).sum() / baseline.sum()
            print(f"{name}: {primitives} primitives ({primitives / cost:.1%}), retained darkening {overlap:.1%}")
            if args.sheet and reach in (220, args.candidate):
                x, y = (0 if reach == 220 else 640), row * 396
                label = f"Kamera {distance} m   /   Cienie {reach} m"
                draw.text((x + 12, y + 8), clean(label), font=face)
                tile = Image.fromarray(rgb.astype(np.uint8))
                tile.thumbnail((640, 360), Image.Resampling.LANCZOS)
                sheet.paste(tile, (x, y + 36))
    if args.sheet:
        sheet.save(args.sheet, quality=94)


if __name__ == "__main__":
    main()
