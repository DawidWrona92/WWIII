"""Check repeatability and lay out Waldpass frames using the Forge shader review tools."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Skills/modern-pixel/tools"))
from check_shaders_godot import eroded, font, load, luminance

VIEWS = {"village": "Wieś", "forest": "Skraj lasu", "squad": "Drużyna i transport"}
TRUCK = {"truck_sun": "Lakier w słońcu", "truck_shade": "Cień domu", "truck_rts": "Widok RTS"}
LIGHTING = {"shade": "Drużyna w cieniu", "linde": "Elewacja w słońcu", "forest": "Skraj lasu"}
HOUSES = {"linde": "Haus an der Linde", "pass": "Passmeisterhaus", "roofs": "Dachy z góry"}
SHOULDER = {"bend": "Zakręt z bliska", "bend_above": "Zakręt z góry", "forest": "Droga gruntowa"}
MEADOW = {"field": "Łąka z bliska", "overhead": "Łąka z góry", "forest": "Leśna droga"}


def meadow_measure(key, rgb):
    # Fixed crops within the field and the foreground of the forest road.
    x, y, w, h = {
        "field": (0.28, 0.11, 0.44, 0.20),
        "overhead": (0.40, 0.55, 0.24, 0.13),
        "forest": (0.35, 0.44, 0.38, 0.50),
    }[key]
    height, width = rgb.shape[:2]
    region = rgb[int(y * height):int((y + h) * height), int(x * width):int((x + w) * width)]
    light = luminance(region)
    if key == "forest":
        # A proxy for bright blue reflections, including any other cool pixels in this crop.
        cool = (region[:, :, 2] > region[:, :, 0] + 12) & (light > 65)
        return f"cool highlights {cool.sum()} px"
    low, middle, high = np.percentile(light, [10, 50, 90])
    return f"luminance p10/50/90 {low:.1f}/{middle:.1f}/{high:.1f}"


def bend_measure(rgb):
    # Centre strip of the close view, from the carriageway to the grass.
    height, width = rgb.shape[:2]
    light = luminance(rgb[:, int(width * 0.45):int(width * 0.55)])
    bands = ((0.54, 0.60), (0.68, 0.74), (0.82, 0.88))
    return "/".join(f"{light[int(height * a):int(height * b)].mean():.1f}" for a, b in bands)


def lighting_measure(key, rgb):
    # Fixed regions in the three --lighting views. The sunlit patch excludes windows.
    regions = {
        "shade": {"group": (.285, .38, .72, .66), "ground": (.76, .50, .88, .66)},
        "linde": {"plaster": (.348, .67, .371, .724), "front": (.51, .79, .56, .825)},
        "forest": {"trees": (.10, .19, .40, .43)},
    }
    light = luminance(rgb)
    h, w = light.shape
    values = []
    for name, (left, top, right, bottom) in regions[key].items():
        patch = light[int(top * h):int(bottom * h), int(left * w):int(right * w)]
        low, mid, high = np.percentile(patch, (10, 50, 90))
        values.append(f"{name} p10/50/90 {low:.1f}/{mid:.1f}/{high:.1f}")
    values.append(f"frame Y<5 {(light < 5).mean():.2%}, Y>250 {(light > 250).mean():.2%}")
    return ", ".join(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--sheet", type=Path)
    parser.add_argument("--repeat", action="store_true", help="Require matching images for two runs of the same version")
    args = parser.parse_args()
    dirs = (args.before, args.after)
    reports = [json.loads((d / "cameras.json").read_text()) for d in dirs]
    views = next((v for v in (VIEWS, MEADOW, SHOULDER, HOUSES, LIGHTING, TRUCK) if set(v) == set(reports[0])), None)
    if reports[0] != reports[1] or views is None:
        sys.exit("Camera or ground projection changed")
    sheet = Image.new("RGB", (1280, 3 * 396), "#151c21")
    draw = ImageDraw.Draw(sheet)
    face, clean = font()
    failed = []
    for row, (key, title) in enumerate(views.items()):
        a, b = [load(d, key) for d in dirs]
        if a.shape != b.shape or min(luminance(a).std(), luminance(b).std()) < 2:
            sys.exit(f"{key}: size mismatch or empty frame")
        if views is LIGHTING:
            print(f"{key} A: {lighting_measure(key, a)}")
            print(f"{key} B: {lighting_measure(key, b)}")
        if views is MEADOW:
            print(f"{key}: {meadow_measure(key, a)} -> {meadow_measure(key, b)}")
        if key == "bend":
            print(f"asphalt/verge/grass luminance: {bend_measure(a)} -> {bend_measure(b)}")
        delta = np.abs(luminance(a) - luminance(b))
        changed = (eroded(delta) > 10).mean()
        print(f"{key}: mean abs luminance delta {delta.mean():.3f}/255, changed areas {changed:.2%}")
        if args.repeat and (changed > .01 or delta.mean() > 2):
            failed.append(key)
        for col, rgb in enumerate((a, b)):
            label = ("A", "B")[col] if args.repeat else ("PRZED", "PO")[col]
            x, y = col * 640, row * 396
            draw.text((x + 12, y + 8), clean(f"{label}   /   {title}"), font=face, fill="white")
            tile = Image.fromarray(rgb.astype(np.uint8))
            tile.thumbnail((640, 360), Image.Resampling.LANCZOS)
            sheet.paste(tile, (x, y + 36))
    if args.sheet:
        sheet.save(args.sheet)
    if failed:
        sys.exit(f"Non-repeatable views: {failed}")


if __name__ == "__main__":
    main()
