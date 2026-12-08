#!/usr/bin/env python3
"""Render multi-frame close-up QC contact strips for animated ground vehicles (Alpenfront 1985)."""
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

OUT_DIR = ROOT / "assets" / "out" / "vehicles" / "anim_qc"

# (vehicle_id, clip_name, sample_times, yaw_deg, pitch_deg, caption)
STRIPS = [
    ("su_bmd1", "fire", [0.00, 0.05, 0.24, 0.60, 1.25], 55.0, 22.0,
     "BMD-1: FIRE (73mm recoil + muzzle flash + damped hull rock + whip-antenna sway)"),
    ("su_bmd1", "smoke_grenade", [0.00, 0.16, 0.42, 0.72, 1.05], 45.0, 26.0,
     "BMD-1: SMOKE GRENADE (ballistic canisters launch L/R + hull micro-rock)"),
    ("su_bmd1", "turret_rotate", [0.00, 1.20, 2.40, 4.20, 5.40], 45.0, 28.0,
     "BMD-1: TURRET ROTATE (azimuth traverse +-45 deg + gun elevation)"),
    ("su_bmd1", "destroy", [0.00, 0.18, 0.42, 0.80, 1.60], 48.0, 25.0,
     "BMD-1: DESTROY (blast heave + suspension collapse + turret blow-off tilt)"),
    ("us_m35", "drive", [0.00, 0.12, 0.35, 0.75, 1.25], 62.0, 20.0,
     "M35A2 6x6: DRIVE (black diesel startup exhaust puff + rear squat + wheel spin)"),
    ("us_m35", "turn", [0.00, 0.32, 0.85, 1.45, 1.85], 32.0, 22.0,
     "M35A2 6x6: TURN (pre-turn brake dive + front wheel steer + outward body roll)"),
    ("us_m151", "brake", [0.00, 0.24, 0.52, 0.78, 1.20], 68.0, 18.0,
     "M151A2 MUTT: BRAKE (deep nose dive + spring rebound + whip-antenna lash)"),
    ("vdv_d30", "fire", [0.00, 0.04, 0.18, 0.45, 1.10], 65.0, 20.0,
     "D-30 122mm: FIRE (0.78m long recoil + muzzle flash + carriage kick)"),
]


def load_local_vehicle(vid: str):
    return build_vehicle(f"assets/recipes/vehicles/{vid}.json")


def render_strip(vid: str, clip: str, times: list[float], yaw: float, pitch: float, caption: str) -> pathlib.Path:
    from alpen_geometry import HIGHRES_REALISM_STYLE
    from mpx.mesh import box, translate
    from mpx.scene import SceneObject

    veh = load_local_vehicle(vid)
    lo, hi = veh.bounds()
    center = (float((lo[0] + hi[0]) * 0.5), float((lo[1] + hi[1]) * 0.5), float((lo[2] + hi[2]) * 0.5))
    dims = [hi[i] - lo[i] for i in range(3)]
    max_span = max(float(dims[0]), float(dims[2]), float(dims[1]) * 1.35, 1.0)
    W, H = 320, 240
    ppm = 0.68 * min(W, H) / max_span
    cam = OrthoCamera(yaw, pitch, ppm, (W, H), center)

    frames: list[Image.Image] = []
    for t in times:
        pose = veh.pose_at(clip, t)
        scene = veh.scene(pose)
        scene.add(SceneObject("ground", box((60, 0.2, 60), "ground", origin="bottom"), translate(0, -0.2, 0), semantic="ground"))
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
    for vid, clip, times, yaw, pitch, caption in STRIPS:
        p = render_strip(vid, clip, times, yaw, pitch, caption)
        print(f"Rendered {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
