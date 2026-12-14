"""Bake the cargo truck's shared 8 × 2 m side projection using Kuźnia materials."""
import json

import numpy as np
from PIL import Image

from forge_env import ASSETS_ROOT, WWIII_ROOT, bootstrap
from mpx.materials import get_material, value_noise

OUTPUT = WWIII_ROOT / "godot/materials/truck_grime.png"


def bake():
    bootstrap()
    wheels = json.loads((ASSETS_ROOT / "out/vehicles/us_m35.vehicle.json").read_text())["wheels"]
    # Pixel centres, 64 samples per metre. The first row is at ground level.
    h, w = 128, 512
    y, z = (np.indices((h, w), dtype=float) + 0.5) / 64
    z -= 4.0
    xyz = np.stack((np.zeros_like(z), y, z), axis=-1).reshape(-1, 3)
    normals = np.broadcast_to([1.0, 0.0, 0.0], xyz.shape)
    mud = get_material("alpen_mud_splash")
    spots = mud.fn(xyz, normals, np.zeros(h * w), 1985, 35).reshape(h, w)
    grain = value_noise(z, y, 34, 35)
    streaks = value_noise(z, y * 0.38, 9, 1985)
    # The upper limit of the spray varies along the body and rises above each wheel.
    spray = np.maximum.reduce([np.exp(-((z - wheel["pos"][2] + 0.15) / 0.60) ** 2)
                               for wheel in wheels if wheel["side"] == "l"])
    height = 1.28 + 0.31 * spray + 0.19 * (streaks - 0.5) + 0.14 * (grain - 0.5)
    dust = np.clip((height + 0.18 - y) / 0.77, 0, 1)
    flecks = np.clip((grain - 0.69) * 4, 0, 1) * np.clip((height + 0.20 - y) / 0.32, 0, 1)
    coverage = dust * (0.25 + 0.33 * spots + 0.28 * grain + 0.14 * streaks) + 0.45 * flecks
    return Image.fromarray(np.rint(255 * np.clip(coverage, 0, 1)).astype(np.uint8))


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bake().save(OUTPUT)
