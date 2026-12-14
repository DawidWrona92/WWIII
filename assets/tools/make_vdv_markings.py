#!/usr/bin/env python3
"""Generate deterministic weathered VDV tactical flank decals for BMD-1 (900) and BMD-1K (901)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parents[2] / "godot" / "materials"

# Crisp 5x7 military stencil digit bitmaps (Soviet tactical hull number style)
DIGITS: dict[str, list[str]] = {
    "0": [
        " 111 ",
        "11 11",
        "11 11",
        "11 11",
        "11 11",
        "11 11",
        " 111 ",
    ],
    "1": [
        "  11 ",
        " 111 ",
        "1 11 ",
        "  11 ",
        "  11 ",
        "  11 ",
        "11111",
    ],
    "9": [
        " 111 ",
        "11 11",
        "11 11",
        " 1111",
        "   11",
        "11 11",
        " 111 ",
    ],
}


def _draw_stencil_digit(draw: ImageDraw.ImageDraw, ch: str, x0: int, y0: int, cell: int, color: tuple) -> None:
    rows = DIGITS[ch]
    for ry, row in enumerate(rows):
        for rx, c in enumerate(row):
            if c == "1":
                draw.rectangle([x0 + rx * cell, y0 + ry * cell, x0 + (rx + 1) * cell - 1, y0 + (ry + 1) * cell - 1], fill=color)
    # Thin stencil bridge cuts for authentic Soviet spray-stencil look
    mid_y = y0 + int(3.5 * cell)
    draw.rectangle([x0, mid_y - 1, x0 + 5 * cell, mid_y + 1], fill=(0, 0, 0, 0))


def _draw_vdv_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    # Classic Soviet VDV parachute & wings emblem (subdued field-worn blue/gold/white)
    sky = (62, 138, 206, 232)
    gold = (224, 198, 92, 238)
    white = (232, 230, 218, 240)
    # Subdued blue shield circle background
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=sky, outline=white, width=4)
    # Parachute canopy dome (top half)
    canopy_r = int(r * 0.62)
    draw.pieslice([cx - canopy_r, cy - int(r * 0.72), cx + canopy_r, cy + int(r * 0.44)], 180, 360, fill=white)
    # Shroud lines converging to suspension point
    base_y = cy + int(r * 0.54)
    for dx in (-0.52, -0.26, 0.0, 0.26, 0.52):
        draw.line([cx + int(r * dx), cy - int(r * 0.14), cx, base_y], fill=white, width=2)
    # Stylized golden aircraft wings flanking the chute
    draw.polygon([
        (cx - int(r * 0.82), cy + int(r * 0.10)),
        (cx - int(r * 0.22), cy - int(r * 0.04)),
        (cx - int(r * 0.28), cy + int(r * 0.22)),
    ], fill=gold)
    draw.polygon([
        (cx + int(r * 0.82), cy + int(r * 0.10)),
        (cx + int(r * 0.22), cy - int(r * 0.04)),
        (cx + int(r * 0.28), cy + int(r * 0.22)),
    ], fill=gold)
    # Small red star at bottom apex
    draw.ellipse([cx - 5, base_y - 3, cx + 5, base_y + 7], fill=(198, 48, 42, 240))


def make_decal(number: str, out_path: Path, seed: int, command_bar: bool = False) -> None:
    w, h = 512, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Left side (closer to front of hull): VDV parachute emblem
    _draw_vdv_emblem(draw, cx=98, cy=64, r=42)

    # Center-right: weathered white Soviet tactical number (e.g. "900" / "901")
    paint = (232, 229, 214, 236)
    cell = 11
    x = 188
    y = 26
    for ch in number:
        _draw_stencil_digit(draw, ch, x, y, cell, paint)
        x += 72

    if command_bar:
        # Thin tactical command underline under number for BMD-1K
        draw.rectangle([186, 108, 392, 116], fill=(228, 224, 208, 224))

    # Slight softening + deterministic field wear / chipping on alpha channel
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    rng = random.Random(seed)
    px = img.load()
    for _ in range(180):
        sx = rng.randint(20, w - 20)
        sy = rng.randint(10, h - 10)
        rad = rng.randint(2, 6)
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy <= rad * rad:
                    nx, ny = sx + dx, sy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        r, g, b, a = px[nx, ny]
                        if a > 0:
                            px[nx, ny] = (r, g, b, int(a * 0.35))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path} ({w}x{h})")


def main() -> None:
    make_decal("900", OUT_DIR / "vdv_bmd1_decal.png", seed=198501, command_bar=False)
    make_decal("901", OUT_DIR / "vdv_bmd1k_decal.png", seed=198502, command_bar=True)


if __name__ == "__main__":
    main()
