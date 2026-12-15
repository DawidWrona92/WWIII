"""Bake the transport UH-60 finish in model space. R paint, G dust, B stencils."""
from math import dist

import numpy as np
from PIL import Image, ImageDraw

from forge_env import WWIII_ROOT, bootstrap
from mpx.materials import value_noise

SIZE = (2048, 512)


def pixel(z, y):
    return round((7-z)*SIZE[0]/18), round((4.5-y)*SIZE[1]/4.5)


# Compact, original block lettering. No runtime fonts or decal geometry.
GLYPHS = {
    "A": "0e11111f111111", "D": "1e11111111111e", "E": "1f10101e10101f",
    "I": "1f04040404041f", "M": "111b1515111111", "N": "11191915131311",
    "R": "1e11111e141211", "S": "0f10100e01011e", "T": "1f040404040404",
    "U": "1111111111110e", "Y": "11110a04040404", " ": "00000000000000",
    "1": "040c040404040e", "2": "0e11010204081f", "3": "1e01010e01011e",
    "8": "0e11110e11110e", "7": "1f010204080808",
}


def stencil(draw, text, z, y, width, height):
    dx = width/(len(text)*6-1)
    dy = height/7
    for i, char in enumerate(text):
        for row, bits in enumerate(bytes.fromhex(GLYPHS[char])):
            for col in range(5):
                if bits & (16 >> col):
                    u = z+width/2-(6*i+col)*dx
                    v = y+height/2-row*dy
                    draw.rectangle([pixel(u, v), pixel(u-dx, v-dy)], fill=255)


def bake():
    bootstrap()
    rng = np.random.default_rng(1985)
    y, z = np.indices(SIZE[::-1], dtype=np.float32)
    y = 4.5-(y+.5)*4.5/SIZE[1]
    z = 7-(z+.5)*18/SIZE[0]
    grain = rng.random(y.shape, dtype=np.float32)
    mottling = value_noise(z, y, 4, 60)
    streaks = value_noise(z, y*.28, 22, 85)
    grit = value_noise(z, y, 49, 25)

    # Sheet joins, raised lips and paired fastener highlights baked once.
    panels = Image.new("L", SIZE, 128)
    pen = ImageDraw.Draw(panels)

    def seam(a, b):
        p, q = pixel(*a), pixel(*b)
        pen.line([p, q], fill=61)
        pen.line([(p[0]+1, p[1]+1), (q[0]+1, q[1]+1)], fill=162)
        for t in np.arange(0, 1, 7/dist(p, q)):
            u, v = (round(k+t*(l-k)) for k, l in zip(p, q))
            pen.point((u+3, v+3), fill=27)
            pen.point((u+3, v+4), fill=207)

    for x in [6.12, 5.19, 3.86, 3.46, 2.37, 1.93, .61, -.76, -1.31, -2.35,
              -3.72, -4.98, -6.34, -7.51]:
        seam((x, .86), (x, 2.67))
    for h in [1.13, 1.81, 2.53]:
        seam((5.15, h), (-1.35, h))
    seam((6.83, 1.35), (5.17, 1.35))
    seam((-1.29, 1.16), (-7.68, 1.15))
    seam((-1.35, 2.56), (-7.64, 1.51))
    seam((-7.79, 1.6), (-9.72, 3.71))
    seam((-8.27, 1.66), (-10.23, 3.82))
    seam((-9.31, 3.49), (-10.37, 3.61))
    for x in [-1.52, -.53, .78, 1.27, 2.56, 3.7]:
        seam((x, 2.66), (x, 3.38))
    paint = np.asarray(panels)/255 + .09*(grain-.5) + .11*(mottling-.5) + .051*(streaks-.5)
    # Exhaust trails follow the sloping upper boom, fading towards the tail.
    aft = np.maximum(0, -z-1.66)
    soot = np.exp(-((y-2.64+.198*aft+.09*(grit-.5))/(.23+.039*aft))**2)
    soot *= np.clip((-z-1.48)*4, 0, 1)*np.exp(-.44*aft)
    paint -= soot*(.31+.15*grain)
    dust = np.clip((1.41-y+.34*(mottling-.5)) * 1.35, 0, 1)
    dust *= (.11+.29*grit+.2*grain) * np.clip((z+10)*.24, .24, 1)
    # Localised scuffs on the threshold, handles and leading edge.
    for u, v, w, h in [(.6, 1.22, 1.2, .055), (1.71, 1.69, .18, .09),
                       (4.11, 1.67, .21, .08), (4.1, 1.15, .55, .074),
                       (6.43, 1.44, .35, .18), (1.1, 2.56, 1.3, .04)]:
        wear = np.exp(-((z-u)/w)**2-((y-v)/h)**2)
        paint += wear*np.clip((grain+.65*grit-1.03)*1.5, 0, .56)
    marks = Image.new("L", SIZE)
    draw = ImageDraw.Draw(marks)
    stencil(draw, "UNITED STATES ARMY", -4.42, 1.395, 2.89, .178)
    stencil(draw, "23187", -8.91, 2.34, .57, .146)
    # Door index stripe and small service labels, kept off the glass.
    for u, v, w, h in [(2.19, 1.64, .06, .17), (3.67, 1.76, .12, .031),
                       (4.125, 1.775, .16, .026), (1.73, 1.605, .16, .032)]:
        draw.rectangle([pixel(u+w/2, v+h/2), pixel(u-w/2, v-h/2)], fill=225)
    ink = np.asarray(marks)/255*(.78+.22*grain)
    return Image.fromarray(np.uint8(255*np.clip(np.stack([paint, dust, ink], axis=2), 0, 1)))


if __name__ == "__main__":
    bake().save(WWIII_ROOT / "godot/materials/uh60_wear.png")
