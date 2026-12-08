#!/usr/bin/env python3
"""Render multi-frame close-up QC contact strips for animated helicopters (Alpenfront 1985)."""
from __future__ import annotations

import pathlib
import sys
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets" / "tools"))

from forge_env import bootstrap, build_vehicle  # noqa: E402

bootstrap()
from mpx.camera import OrthoCamera  # noqa: E402
from mpx.render import render_scene  # noqa: E402

OUT_DIR = ROOT / "assets" / "out" / "vehicles" / "anim_qc_heli"

# (heli_id, clip_name, sample_times, yaw_deg, pitch_deg, zoom_mul, caption)
STRIPS = [
    ("us_ah1s", "fire_cannon", [0.00, 0.24, 0.44, 0.82, 1.45], 32.0, 22.0, 0.72,
     "AH-1S COBRA: FIRE CANNON (independent M197 20mm Gatling slew +42 deg + barrel spin + flash)"),
    ("us_ah1s", "fire_rocket", [0.00, 0.22, 0.50, 0.88, 1.30], 78.0, 14.0, 0.44,
     "AH-1S COBRA: FIRE ROCKET (Phase 1 straight booster burn -> Phase 2 ballistic gravity drop)"),
    ("us_ah1s", "fire_atgm", [0.00, 0.35, 0.75, 1.25, 1.80], 24.0, 32.0, 0.40,
     "AH-1S COBRA: FIRE ATGM TOW (Phase 1 straight booster -> Phase 2 active off-axis guided steering)"),
    ("su_mi24", "fire_cannon", [0.00, 0.24, 0.44, 0.82, 1.45], 28.0, 20.0, 0.72,
     "Mi-24D HIND: FIRE CANNON (independent YakB-12.7 4-barrel Gatling slew + flash)"),
    ("su_mi24", "damaged_flight", [0.00, 0.45, 0.95, 1.45, 1.90], 40.0, 24.0, 0.68,
     "Mi-24D HIND: DAMAGED FLIGHT (crooked crabbing yaw +16 deg + wing-low roll + dark smoke)"),
    ("su_mi24", "crash", [0.00, 0.42, 0.78, 1.25, 2.00], 46.0, 24.0, 0.62,
     "Mi-24D HIND: CRASH (nose-first impact -> bounce & roll onto side -> snapped rotor)"),
    ("us_uh60", "takeoff", [0.00, 0.90, 1.50, 2.20, 2.95], 54.0, 20.0, 0.62,
     "UH-60A BLACK HAWK: TAKEOFF (rotor spool-up -> ground-effect wobble -> climb-out)"),
    ("us_ch47c", "fly_sideways", [0.00, 0.40, 0.80, 1.20, 1.55], 24.0, 22.0, 0.66,
     "CH-47C CHINOOK: FLY SIDEWAYS (counter-rotating tandem rotors + lateral cyclic roll bank)"),
]


def render_strip(vid: str, clip: str, times: list[float], yaw: float, pitch: float, zoom_mul: float, caption: str) -> pathlib.Path:
    from alpen_geometry import HIGHRES_REALISM_STYLE
    from mpx.mesh import box, translate
    from mpx.scene import SceneObject

    veh = build_vehicle(f"assets/recipes/vehicles/{vid}.json")
    lo, hi = veh.bounds()
    center = (float((lo[0] + hi[0]) * 0.5), float((lo[1] + hi[1]) * 0.5), float((lo[2] + hi[2]) * 0.5))
    dims = [hi[i] - lo[i] for i in range(3)]
    max_span = max(float(dims[0]), float(dims[2]), float(dims[1]) * 1.35, 1.0)
    W, H = 340, 240
    ppm = zoom_mul * min(W, H) / max_span
    cam = OrthoCamera(yaw, pitch, ppm, (W, H), center)

    frames: list[Image.Image] = []
    for t in times:
        pose = veh.pose_at(clip, t)
        scene = veh.scene(pose)
        scene.add(SceneObject("ground", box((120, 0.2, 120), "ground", origin="bottom"), translate(0, -0.2, 0), semantic="ground"))
        img = render_scene(scene, cam, HIGHRES_REALISM_STYLE, "day", seed=1).image().convert("RGB")
        draw = ImageDraw.Draw(img)
        draw.rectangle([6, H - 24, 82, H - 5], fill=(24, 28, 34))
        draw.text((12, H - 20), f"t={t:.2f}s", fill=(245, 248, 252))
        frames.append(img)

    header_h = 30
    sheet = Image.new("RGB", (W * len(frames), H + header_h), (28, 32, 38))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), caption, fill=(240, 244, 248))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * W, header_h))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"{vid}_{clip}_strip.png"
    sheet.save(out_path)
    return out_path


def main() -> None:
    for vid, clip, times, yaw, pitch, zoom_mul, caption in STRIPS:
        p = render_strip(vid, clip, times, yaw, pitch, zoom_mul, caption)
        print(f"Rendered {p.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
