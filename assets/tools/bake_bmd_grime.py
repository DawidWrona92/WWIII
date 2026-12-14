"""Bake the BMD-1 / BMD-1K dedicated 6.2 × 1.8 m RGB weathering & camo mask using Kuźnia materials.

Channels:
  R — alpine mud spray & lower-hull dust rising over the 5 road wheels, idler, and rear sprocket
  G — exhaust soot, oil streaks around engine grilles / hatches, and recess grime
  B — subtle two-tone field camo / 4BO sun-fade blotches (smooth, organic, non-tiling)
"""
from __future__ import annotations

import json
import numpy as np
from PIL import Image

from forge_env import ASSETS_ROOT, WWIII_ROOT, bootstrap
from mpx.materials import get_material, value_noise

OUTPUT = WWIII_ROOT / "godot/materials/bmd_grime.png"


def bake() -> Image.Image:
    bootstrap()
    # Road wheel + idler + rear drive sprocket Z coordinates for BMD-1 (5 road wheels: +1.56..-1.56, idler +2.26, drive -2.26)
    wheel_z = [2.26, 1.56, 0.78, 0.0, -0.78, -1.56, -2.26]
    vjson = ASSETS_ROOT / "out/vehicles/su_bmd1.vehicle.json"
    if vjson.exists():
        data = json.loads(vjson.read_text())
        if "wheels" in data and data["wheels"]:
            zs = [w["pos"][2] for w in data["wheels"] if w.get("side") == "l"]
            if zs:
                wheel_z = zs

    # 512 x 128 px covering z in [-3.1, +3.1] (6.2 m) and y in [0.0, 1.8] m
    h, w = 128, 512
    y = (np.arange(h, dtype=float)[:, None] + 0.5) / h * 1.80
    z = ((np.arange(w, dtype=float)[None, :] + 0.5) / w - 0.5) * 6.20
    yy, zz = np.broadcast_to(y, (h, w)), np.broadcast_to(z, (h, w))

    xyz = np.stack((np.zeros_like(zz), yy, zz), axis=-1).reshape(-1, 3)
    normals = np.broadcast_to([1.0, 0.0, 0.0], xyz.shape)
    mud = get_material("alpen_mud_splash")
    spots = mud.fn(xyz, normals, np.zeros(h * w), 1985, 42).reshape(h, w)
    grain = value_noise(zz, yy, 28, 42)
    streaks = value_noise(zz, yy * 0.32, 11, 1985)

    # Channel R: mud & dust spray rising above each road wheel + heavier splash at rear drive sprocket
    spray = np.maximum.reduce([np.exp(-((zz - wz) / 0.42) ** 2) for wz in wheel_z])
    rear_kick = np.exp(-((zz + 2.35) / 0.65) ** 2) * 0.32
    height = 0.72 + 0.28 * spray + rear_kick + 0.16 * (streaks - 0.5) + 0.12 * (grain - 0.5)
    dust = np.clip((height + 0.22 - yy) / 0.68, 0.0, 1.0)
    flecks = np.clip((grain - 0.66) * 3.8, 0.0, 1.0) * np.clip((height + 0.26 - yy) / 0.34, 0.0, 1.0)
    r_ch = np.clip(dust * (0.28 + 0.34 * spots + 0.24 * grain + 0.14 * streaks) + 0.48 * flecks, 0.0, 1.0)

    # Channel G: exhaust soot & oil streaks (rear engine deck z < -1.2, front glacis intake z ~ +1.85, turret ring z ~ +0.25)
    rear_soot = np.exp(-((zz + 1.95) / 0.68) ** 2) * np.clip((yy - 0.55) / 0.85, 0.0, 1.0)
    intake_soot = np.exp(-((zz - 1.85) / 0.45) ** 2) * np.clip((yy - 0.85) / 0.55, 0.0, 1.0)
    oil_streaks = np.clip((streaks - 0.52) * 2.4, 0.0, 1.0) * (0.45 + 0.55 * grain)
    g_ch = np.clip((0.65 * rear_soot + 0.45 * intake_soot + 0.32 * oil_streaks) * (0.55 + 0.45 * spots), 0.0, 1.0)

    # Channel B: soft 2-tone Soviet alpine field camouflage / paint mottling pattern
    camo_a = value_noise(zz * 0.48 + yy * 0.35, yy * 0.65 - zz * 0.22, 3, 1985)
    camo_b = value_noise(zz * 0.85 - yy * 0.40, yy * 0.90 + zz * 0.30, 5, 77)
    camo = np.clip((camo_a * 0.65 + camo_b * 0.35 - 0.44) * 3.2, 0.0, 1.0)
    b_ch = np.clip(camo, 0.0, 1.0)

    rgb = np.stack([r_ch, g_ch, b_ch], axis=-1)
    return Image.fromarray(np.rint(255.0 * rgb).astype(np.uint8), mode="RGB")


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bake().save(OUTPUT)
    print(f"wrote {OUTPUT}")
