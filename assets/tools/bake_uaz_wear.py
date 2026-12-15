"""Bake dirt, chipped paint and cloth grain for the UAZ in a single RGB map."""
import numpy as np
from PIL import Image, ImageDraw

from forge_env import WWIII_ROOT, bootstrap
from mpx.materials import get_material, value_noise


def bake():
    bootstrap()
    n = 256
    y, z = (np.indices((n, n)) + .5) / 128
    xyz = np.stack((z * 0, y, z), axis=-1).reshape(-1, 3)
    mud = get_material("alpen_mud_splash").fn(
        xyz, np.broadcast_to([1., 0., 0.], xyz.shape), np.zeros(n*n), 1985, 469
    ).reshape(n, n)
    grit = value_noise(z, y, 52, 469)
    stains = value_noise(z, y*.31, 12, 86)
    dirt = .33*mud + .31*stains + .36*grit
    chips = np.clip((grit + .4*stains - .99)*5, 0, 1)
    scratches = Image.fromarray(np.uint8(chips*255))
    draw = ImageDraw.Draw(scratches)
    rng = np.random.default_rng(469)
    for x, v in rng.integers(0, n, size=(100, 2)):
        draw.line((x, v, x+rng.integers(2, 12), v+rng.integers(-3, 4)), fill=int(rng.integers(105, 240)))
    grain = .5*grit + .3*stains + .2*value_noise(z, y, 4, 17)
    return Image.merge("RGB", (Image.fromarray(np.uint8(255*dirt.clip(0, 1))), scratches,
                               Image.fromarray(np.uint8(255*grain.clip(0, 1)))))


if __name__ == "__main__":
    bake().save(WWIII_ROOT / "godot/materials/uaz_wear.png")
