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
            "source": "US Army 1985 M81 Woodland 50/50 NYCO BDU (vivid daylight olive/brown/tan/black + field wear + seams).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[58, 72, 46], [78, 96, 62], [100, 120, 78], [120, 140, 94], [142, 160, 114]],
                [[78, 62, 44], [102, 82, 58], [126, 102, 74], [148, 122, 92], [168, 142, 112]],
                [[34, 36, 34], [48, 52, 48], [64, 68, 62], [82, 86, 80], [102, 106, 98]],
                [[124, 116, 86], [150, 140, 104], [174, 164, 124], [194, 184, 144], [212, 202, 164]],
            ],
            "layers": [
                {"id": "woodland-brown", "primitive": "blotches", "size": 0.22, "coverage": 0.30, "variant": 1, "tone": 2},
                {"id": "woodland-tan", "primitive": "blotches", "size": 0.18, "coverage": 0.20, "variant": 3, "tone": 2},
                {"id": "woodland-black", "primitive": "blotches", "size": 0.14, "coverage": 0.15, "variant": 2, "tone": 1},
                {"id": "bdu-seams", "primitive": "cloth-seams", "size": 0.18, "coverage": 0.28, "tone": 1},
            ],
            "surface": {"roughness": 0.90, "metallic": 0.0, "pattern_scale_m": 0.026},
        },
        {
            "id": "alpen_vdv_afghanka",
            "source": "Soviet VDV 1985 M81/Afghanka warm sandy olive-khaki cotton uniform (authentic solid field khaki + subtle seams).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[106, 98, 66], [134, 124, 84], [158, 148, 102], [180, 170, 120], [202, 192, 142]],
            ],
            "layers": [
                {"id": "field-wear", "primitive": "blotches", "size": 0.30, "coverage": 0.16, "tone": 1},
                {"id": "afghanka-seams", "primitive": "cloth-seams", "size": 0.18, "coverage": 0.26, "tone": 1},
            ],
            "surface": {"roughness": 0.91, "metallic": 0.0, "pattern_scale_m": 0.028},
        },
        {
            "id": "alpen_vdv_kzs_berezka",
            "source": "Soviet VDV 1985 KZS Berezka mesh oversuit (vivid olive-green base + sun-bleached birch leaf patches).",
            "family": "textile", "frame": "wall", "cloth": True,
            "ramps": [
                [[74, 90, 54], [96, 114, 68], [118, 138, 84], [140, 160, 102], [162, 180, 122]],
                [[154, 148, 104], [178, 172, 124], [200, 194, 144], [218, 212, 164], [232, 226, 182]],
            ],
            "layers": [
                {"id": "berezka-leaves", "primitive": "blotches", "size": 0.14, "coverage": 0.34, "variant": 1, "tone": 2},
                {"id": "mesh-wear", "primitive": "cloth-seams", "size": 0.16, "coverage": 0.26, "tone": 1},
            ],
            "surface": {"roughness": 0.93, "metallic": 0.0, "pattern_scale_m": 0.024},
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
