"""Generate and calibrate all Alpenfront 1985 Iteration II PBR material recipes in assets/materials/.

All materials are 100% procedural/CC0-safe JSON recipes with physically-grounded roughness, metallic,
weave/grain/seam/weathering layers, and realistic 1985 military albedos (no plastic sheen, no uniform flat color).
"""
from __future__ import annotations

import json
from pathlib import Path

MAT_DIR = Path(__file__).resolve().parents[1] / "materials"


def _write(rec: dict) -> None:
    MAT_DIR.mkdir(parents=True, exist_ok=True)
    (MAT_DIR / f"{rec['id']}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    materials = [
        # --- Calibrated 1985 Military Uniform Textiles (cotton/NYCO, seams, field wear, dust) ---
        {
            "id": "alpen_us_m81_woodland",
            "source": "US Army 1985 M81 Woodland 50/50 NYCO BDU (calibrated matte albedo + elbow/knee field wear + panel stitching).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[46, 56, 40], [64, 78, 54], [84, 100, 70], [104, 120, 86], [126, 140, 104]],
                [[66, 56, 42], [88, 74, 56], [112, 94, 72], [134, 114, 88], [156, 134, 106]],
                [[30, 32, 30], [42, 46, 42], [58, 62, 56], [74, 78, 72], [92, 96, 88]],
                [[106, 98, 74], [132, 122, 92], [156, 146, 112], [176, 166, 130], [194, 184, 148]],
            ],
            "layers": [
                {"id": "woodland-brown", "primitive": "blotches", "size": 0.24, "coverage": 0.28, "variant": 1, "tone": 2},
                {"id": "woodland-tan", "primitive": "blotches", "size": 0.20, "coverage": 0.18, "variant": 3, "tone": 2},
                {"id": "woodland-black", "primitive": "blotches", "size": 0.16, "coverage": 0.16, "variant": 2, "tone": 1},
                {"id": "field-dust", "primitive": "blotches", "size": 0.34, "coverage": 0.14, "variant": 3, "tone": 1},
                {"id": "bdu-seams", "primitive": "cloth-seams", "size": 0.18, "coverage": 0.32, "tone": 1},
            ],
            "surface": {"roughness": 0.91, "metallic": 0.0, "pattern_scale_m": 0.025},
        },
        {
            "id": "alpen_vdv_afghanka",
            "source": "Soviet VDV 1985 M81/Afghanka sun-faded field cotton khaki-olive (recalibrated albedo + dust & stitched seams).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[94, 88, 62], [118, 110, 78], [142, 132, 94], [164, 154, 112], [186, 174, 132]],
                [[112, 104, 78], [136, 126, 96], [158, 148, 114], [178, 168, 132], [198, 188, 152]],
            ],
            "layers": [
                {"id": "sun-fade", "primitive": "blotches", "size": 0.32, "coverage": 0.26, "variant": 1, "tone": 2},
                {"id": "alpine-dust", "primitive": "blotches", "size": 0.24, "coverage": 0.16, "variant": 1, "tone": 3},
                {"id": "afghanka-seams", "primitive": "cloth-seams", "size": 0.18, "coverage": 0.30, "tone": 1},
            ],
            "surface": {"roughness": 0.92, "metallic": 0.0, "pattern_scale_m": 0.028},
        },
        {
            "id": "alpen_vdv_kzs_berezka",
            "source": "Soviet VDV 1985 KZS Berezka mesh oversuit (olive-green base + sun-bleached birch leaf patches + field wear).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[62, 74, 46], [82, 96, 60], [104, 120, 76], [126, 142, 94], [148, 164, 112]],
                [[138, 134, 96], [164, 158, 114], [188, 180, 134], [206, 198, 152], [220, 212, 168]],
            ],
            "layers": [
                {"id": "berezka-leaves", "primitive": "blotches", "size": 0.14, "coverage": 0.34, "variant": 1, "tone": 2},
                {"id": "mesh-wear", "primitive": "cloth-seams", "size": 0.16, "coverage": 0.28, "tone": 1},
            ],
            "surface": {"roughness": 0.94, "metallic": 0.0, "pattern_scale_m": 0.024},
        },
        # --- 1985 Military Vehicle & Aviation PBR Materials ---
        {
            "id": "alpen_us_carc_green",
            "source": "US Army 1985 CARC 383 Forest Green matte chemical-resistant paint with alpine road dust and edge wear.",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[48, 58, 42], [64, 77, 56], [80, 95, 70], [98, 114, 86], [116, 132, 102]],
                [[92, 86, 68], [114, 106, 84], [136, 126, 102], [156, 146, 120], [174, 164, 138]],
            ],
            "layers": [
                {"id": "road-dust", "primitive": "blotches", "size": 0.55, "coverage": 0.22, "variant": 1, "tone": 1},
                {"id": "panel-seams", "primitive": "cloth-seams", "size": 0.45, "coverage": 0.20, "tone": 0},
            ],
            "surface": {"roughness": 0.82, "metallic": 0.12, "pattern_scale_m": 0.08},
        },
        {
            "id": "alpen_su_4bo_green",
            "source": "Soviet 1985 4BO Protective Green armored/truck paint with field grime, mud mottling, and weld seams.",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[54, 62, 40], [72, 82, 54], [90, 102, 68], [110, 122, 84], [128, 140, 100]],
                [[96, 86, 64], [118, 106, 80], [140, 126, 98], [160, 146, 116], [178, 164, 134]],
            ],
            "layers": [
                {"id": "alpine-mud-dust", "primitive": "blotches", "size": 0.50, "coverage": 0.25, "variant": 1, "tone": 1},
                {"id": "armor-seams", "primitive": "cloth-seams", "size": 0.42, "coverage": 0.22, "tone": 0},
            ],
            "surface": {"roughness": 0.80, "metallic": 0.15, "pattern_scale_m": 0.08},
        },
        {
            "id": "alpen_heli_skin_us",
            "source": "US Army Aviation 1985 CARC dark olive drab riveted aluminum skin with turbine exhaust weathering.",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[40, 48, 36], [54, 64, 48], [68, 80, 60], [84, 96, 74], [102, 114, 90]],
                [[28, 30, 28], [40, 42, 40], [54, 56, 52], [68, 70, 66], [84, 86, 80]],
            ],
            "layers": [
                {"id": "exhaust-soot", "primitive": "blotches", "size": 0.65, "coverage": 0.18, "variant": 1, "tone": 1},
                {"id": "rivet-panels", "primitive": "cloth-seams", "size": 0.50, "coverage": 0.24, "tone": 0},
            ],
            "surface": {"roughness": 0.74, "metallic": 0.28, "pattern_scale_m": 0.10},
        },
        {
            "id": "alpen_heli_skin_su",
            "source": "Soviet VVS/VDV 1985 Mi-8/Mi-24 riveted aluminum skin with olive-khaki weathering and exhaust streaks.",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[52, 60, 40], [68, 78, 52], [86, 98, 66], [104, 118, 82], [122, 136, 98]],
                [[34, 36, 30], [48, 50, 42], [64, 66, 56], [80, 82, 70], [96, 98, 86]],
            ],
            "layers": [
                {"id": "turbine-streaks", "primitive": "blotches", "size": 0.65, "coverage": 0.20, "variant": 1, "tone": 1},
                {"id": "rivet-panels", "primitive": "cloth-seams", "size": 0.50, "coverage": 0.24, "tone": 0},
            ],
            "surface": {"roughness": 0.72, "metallic": 0.28, "pattern_scale_m": 0.10},
        },
        {
            "id": "alpen_canvas_weathered",
            "source": "Heavy military cotton duck canvas tarp (1985): matte olive-khaki with rain/dust streaks and bow ribs.",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[76, 72, 52], [96, 90, 66], [116, 110, 82], [136, 128, 98], [156, 148, 114]],
                [[94, 86, 66], [114, 106, 82], [134, 126, 98], [154, 144, 114], [172, 162, 130]],
            ],
            "layers": [
                {"id": "rain-dust", "primitive": "blotches", "size": 0.40, "coverage": 0.28, "variant": 1, "tone": 2},
                {"id": "canvas-seams", "primitive": "cloth-seams", "size": 0.35, "coverage": 0.32, "tone": 1},
            ],
            "surface": {"roughness": 0.94, "metallic": 0.0, "pattern_scale_m": 0.04},
        },
        {
            "id": "alpen_mud_splash",
            "source": "Alpine mud & road grime splatter for lower hulls, mudflaps, and track guards.",
            "family": "stone", "frame": "wall", "cloth": False,
            "ramps": [
                [[56, 48, 36], [74, 64, 48], [94, 82, 62], [114, 100, 76], [134, 118, 92]],
            ],
            "layers": [
                {"id": "dried-mud", "primitive": "blotches", "size": 0.22, "coverage": 0.42, "tone": 3},
            ],
            "surface": {"roughness": 0.93, "metallic": 0.0, "pattern_scale_m": 0.05},
        },
        {
            "id": "alpen_warning_yellow",
            "source": "Aviation rotor-tip high-visibility yellow warning stripe (weathered matte paint).",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[156, 130, 32], [188, 158, 40], [214, 182, 50], [232, 202, 68], [244, 218, 92]],
            ],
            "layers": [],
            "surface": {"roughness": 0.65, "metallic": 0.10, "pattern_scale_m": 0.06},
        },
        {
            "id": "alpen_gunmetal_worn",
            "source": "Parkerized/blued military steel with edge sheen for barrels, turrets, tow cables, and mechanical fittings.",
            "family": "metal", "frame": "wall", "cloth": False,
            "ramps": [
                [[32, 36, 36], [46, 50, 50], [62, 66, 66], [82, 86, 86], [106, 110, 110]],
            ],
            "layers": [
                {"id": "edge-wear", "primitive": "blotches", "size": 0.18, "coverage": 0.20, "tone": 3},
            ],
            "surface": {"roughness": 0.46, "metallic": 0.78, "pattern_scale_m": 0.04},
        },
    ]

    for rec in materials:
        _write(rec)
    print(f"Wrote {len(materials)} Iteration II calibrated PBR materials in {MAT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
