"""Bake the transport UH-60 finish in model space. R paint, G dust, B stencils."""
from math import dist

import numpy as np
from PIL import Image, ImageDraw

from forge_env import WWIII_ROOT, bootstrap
from mpx.materials import value_noise

SIZE = (2048, 512)


def pixel(z, y):
    return round((7-z)*SIZE[0]/18), round((4.5-y)*SIZE[1]/4.5)


# Original stencil strokes on a 10 by 14 grid. Gaps hold the counters in place.
GLYPHS = {
    "A": [[(1, 13), (4.5, 1), (5.5, 1), (9, 13)], [(3, 9), (7, 9)]],
    "D": [[(1, 1), (1, 13)], [(2, 1), (7, 1), (9, 3), (9, 6)],
          [(9, 8), (9, 11), (7, 13), (2, 13)]],
    "E": [[(9, 1), (1, 1), (1, 13), (9, 13)], [(1, 7), (7, 7)]],
    "I": [[(5, 1), (5, 13)]],
    "M": [[(1, 13), (1, 1), (5, 9), (9, 1), (9, 13)]],
    "N": [[(1, 13), (1, 1), (9, 13), (9, 1)]],
    "R": [[(1, 13), (1, 1), (7, 1), (9, 3), (9, 5), (7, 7), (4, 7), (9, 13)]],
    "S": [[(9, 3), (7, 1), (3, 1), (1, 3), (1, 5), (9, 9), (9, 11), (7, 13), (3, 13), (1, 11)]],
    "T": [[(1, 1), (9, 1)], [(5, 1), (5, 13)]],
    "U": [[(1, 1), (1, 11), (3, 13), (7, 13), (9, 11), (9, 1)]],
    "Y": [[(1, 1), (5, 7), (9, 1)], [(5, 7), (5, 13)]],
    " ": [],
    "1": [[(2, 4), (6, 1), (6, 13)], [(2, 13), (9, 13)]],
    "2": [[(1, 4), (1, 3), (3, 1), (7, 1), (9, 3), (9, 5), (1, 12), (1, 13), (9, 13)]],
    "3": [[(1, 2), (3, 1), (7, 1), (9, 3), (9, 5), (7, 7), (9, 9), (9, 11),
           (7, 13), (3, 13), (1, 12)], [(4, 7), (7, 7)]],
    "8": [[(4, 1), (2, 1), (1, 3), (1, 5), (3, 7), (7, 7), (9, 5), (9, 3), (8, 1), (6, 1)],
          [(3, 7), (1, 9), (1, 11), (2, 13), (4, 13)], [(7, 7), (9, 9), (9, 11), (8, 13), (6, 13)]],
    "7": [[(1, 1), (9, 1), (3, 13)]],
}


def stencil(draw, text, z, y, width, height):
    dx = width/(len(text)*13-3)
    dy = height/14
    stroke = round(height*SIZE[1]/4.5*2.35/14)
    for i, char in enumerate(text):
        for path in GLYPHS[char]:
            pts = [pixel(z+width/2-(13*i+x)*dx, y+height/2-v*dy) for x, v in path]
            draw.line(pts, fill=255, width=stroke, joint="curve")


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
    for x, h, width, height in [(3.40, 1.27, .91, .44), (1.90, 1.28, 2.6, .48),
                                 (-1.43, 1.25, .79, .58), (4.99, 1.21, 1.06, .58)]:
        pen.rounded_rectangle([pixel(x, h+height), pixel(x-width, h)], radius=4, outline=77)
    for x, h in [(-2.01, 1.61), (-6.43, 1.32), (3.15, 1.52)]:
        pen.ellipse([pixel(x+.078, h+.078), pixel(x-.078, h-.078)], outline=48, width=2)
        pen.ellipse([pixel(x+.055, h+.055), pixel(x-.055, h-.055)], outline=159)
    seam((6.83, 1.35), (5.17, 1.35))
    seam((-1.29, 1.16), (-7.68, 1.15))
    seam((-1.35, 2.56), (-7.64, 1.51))
    seam((-7.79, 1.6), (-9.72, 3.71))
    seam((-8.27, 1.66), (-10.23, 3.82))
    seam((-9.31, 3.49), (-10.37, 3.61))
    seam((-9.70, 3.42), (-10.02, 3.42))
    for x in [-1.52, -.53, .78, 1.27, 2.56, 3.7]:
        seam((x, 2.66), (x, 3.38))
    paint = np.asarray(panels)/255 + .09*(grain-.5) + .11*(mottling-.5) + .051*(streaks-.5)
    # Exhaust trails follow the sloping upper boom, fading towards the tail.
    aft = np.maximum(0, -z-1.66)
    soot = np.exp(-((y-2.56+.198*aft+.09*(grit-.5))/(.23+.039*aft))**2)
    soot *= np.clip((-z-1.48)*4, 0, 1)*np.exp(-.44*aft)
    paint -= soot*(.42+.15*grain)
    dust = np.clip((1.47-y+.34*(mottling-.5)) * 1.35, 0, 1)
    dust *= (.14+.34*grit+.25*grain) * np.clip((z+10)*.24, .24, 1)
    # Localised scuffs on the threshold, handles and leading edge.
    for u, v, w, h in [(.6, 1.22, 1.2, .055), (1.71, 1.69, .18, .09),
                       (4.11, 1.67, .21, .08), (4.1, 1.15, .55, .074),
                       (6.34, 1.39, .23, .065), (1.1, 2.56, 1.3, .04)]:
        wear = np.exp(-((z-u)/w)**2-((y-v)/h)**2)
        paint += wear*np.clip((grain+.65*grit-1.03)*1.5, 0, .56)
    marks = Image.new("L", SIZE)
    draw = ImageDraw.Draw(marks)
    stencil(draw, "UNITED STATES ARMY", -4.42, 1.395, 2.62, .189)
    stencil(draw, "23187", -8.91, 2.34, .56, .158)
    stencil(draw, "22381", .20, 4.20, .56, .158)
    stencil(draw, "21873", 1.20, 4.20, .56, .158)
    # Small directional paint marks beside the cabin entry.
    draw.polygon([pixel(z0, y0) for z0, y0 in [(2.69, 1.745), (2.43, 1.745),
                 (2.43, 1.78), (2.33, 1.72), (2.43, 1.66), (2.43, 1.695), (2.69, 1.695)]], fill=205)
    # Door index stripe and small service labels, kept off the glass.
    for u, v, w, h in [(2.19, 1.64, .06, .17), (3.67, 1.76, .12, .031),
                       (4.125, 1.775, .16, .026), (1.73, 1.605, .16, .032)]:
        draw.rectangle([pixel(u+w/2, v+h/2), pixel(u-w/2, v-h/2)], fill=225)
    ink = np.asarray(marks)/255*(.78+.22*grain)
    return Image.fromarray(np.uint8(255*np.clip(np.stack([paint, dust, ink], axis=2), 0, 1)))


if __name__ == "__main__":
    bake().save(WWIII_ROOT / "godot/materials/uh60_wear.png")
