#!/usr/bin/env python3
"""Generate deterministic weathered white stencil VDV flank & rear decals for BMD-1 (900) and BMD-1K (901)."""
from __future__ import annotations

import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parents[2] / "godot" / "materials"

# Crisp 5x7 military stencil digit bitmaps (Soviet tactical hull number style matching WARNO BMD-1)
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
    # Thin stencil bridge cuts for authentic spray-painted look
    mid_y = y0 + int(3.5 * cell)
    draw.rectangle([x0, mid_y - 1, x0 + 5 * cell, mid_y + 1], fill=(0, 0, 0, 0))


def _draw_vdv_stencil(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple) -> None:
    """Field-worn white stencil VDV parachute & flanking aircraft silhouette (matching WARNO BMD-1 flank)."""
    canopy_r = int(r * 0.62)
    # Parachute canopy dome (top half)
    draw.pieslice([cx - canopy_r, cy - int(r * 0.78), cx + canopy_r, cy + int(r * 0.34)], 185, 355, fill=color)
    # Shroud lines converging to suspension harness
    base_y = cy + int(r * 0.62)
    for dx in (-0.54, -0.27, 0.0, 0.27, 0.54):
        draw.line([cx + int(r * dx), cy - int(r * 0.18), cx, base_y], fill=color, width=3)
    # Two flanking stylized VDV aircraft / wings (swept out horizontally like on WARNO BMD-1)
    draw.polygon([
        (cx - int(r * 1.38), cy + int(r * 0.04)),
        (cx - int(r * 0.32), cy - int(r * 0.12)),
        (cx - int(r * 0.42), cy + int(r * 0.22)),
    ], fill=color)
    draw.polygon([
        (cx + int(r * 1.38), cy + int(r * 0.04)),
        (cx + int(r * 0.32), cy - int(r * 0.12)),
        (cx + int(r * 0.42), cy + int(r * 0.22)),
    ], fill=color)
    # Small diamond star at bottom
    draw.polygon([
        (cx, base_y - 6), (cx + 7, base_y + 2), (cx, base_y + 10), (cx - 7, base_y + 2),
    ], fill=color)


def _weather(img: Image.Image, seed: int, scratches: int = 240) -> Image.Image:
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    rng = random.Random(seed)
    w, h = img.size
    px = img.load()
    for _ in range(scratches):
        sx = rng.randint(8, w - 9)
        sy = rng.randint(6, h - 7)
        rad = rng.randint(2, 7)
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy <= rad * rad:
                    nx, ny = sx + dx, sy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        r, g, b, a = px[nx, ny]
                        if a > 0:
                            px[nx, ny] = (r, g, b, int(a * rng.uniform(0.18, 0.48)))
    return img


def make_flank_decal(number: str, out_path: Path, seed: int, command_bar: bool = False) -> None:
    w, h = 512, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    paint = (218, 216, 204, 215)

    # Rear-left of flank panel: white field stencil VDV parachute + wings (matching WARNO image_3)
    _draw_vdv_stencil(draw, cx=112, cy=66, r=36, color=paint)

    # Center-front of flank panel: weathered white Soviet tactical number ("900" / "901")
    cell = 11
    x = 228
    y = 26
    for ch in number:
        _draw_stencil_digit(draw, ch, x, y, cell, paint)
        x += 72

    if command_bar:
        draw.rectangle([226, 108, 434, 115], fill=(214, 210, 196, 205))

    img = _weather(img, seed, scratches=260)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path} ({w}x{h})")


def make_rear_decal(number: str, out_path: Path, seed: int) -> None:
    w, h = 256, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    paint = (205, 204, 192, 195)
    cell = 11
    x = 24
    y = 24
    for ch in number:
        _draw_stencil_digit(draw, ch, x, y, cell, paint)
        x += 72
    img = _weather(img, seed + 50, scratches=160)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path} ({w}x{h})")


def main() -> None:
    make_flank_decal("900", OUT_DIR / "vdv_bmd1_decal.png", seed=198501, command_bar=False)
    make_flank_decal("901", OUT_DIR / "vdv_bmd1k_decal.png", seed=198502, command_bar=True)
    make_rear_decal("900", OUT_DIR / "vdv_bmd1_rear.png", seed=198503)
    make_rear_decal("901", OUT_DIR / "vdv_bmd1k_rear.png", seed=198504)


if __name__ == "__main__":
    main()
