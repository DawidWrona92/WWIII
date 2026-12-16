"""Bake CH-47C panel joints, service stencils, exhaust soot and dust."""
import numpy as np
from PIL import Image, ImageDraw

from bake_blackhawk_wear import GLYPHS
from forge_env import WWIII_ROOT
from mpx.materials import value_noise

SIZE = (1536, 576)


def pixel(z, y):
    return round((8-z)*SIZE[0]/16), round((6-y)*SIZE[1]/6)


def stencil(pen, label, z, y, width, height):
    step = width/(len(label)*13-3)
    for i, char in enumerate(label):
        for stroke in GLYPHS[char]:
            row = [pixel(z+width/2-(13*i+x)*step, y+height/2-v*height/14) for x,v in stroke]
            pen.line(row, fill=246, width=max(2, round(height*13)), joint="curve")


def bake():
    panels = Image.new("L", SIZE, 128)
    pen = ImageDraw.Draw(panels)

    def seam(a, b):
        p, q = pixel(*a), pixel(*b)
        pen.line((p, q), fill=64)
        pen.line(((p[0]+1, p[1]+1), (q[0]+1, q[1]+1)), fill=154)
        for u,v in np.linspace(p, q, max(2, round(np.linalg.norm(np.subtract(p,q))/8))):
            pen.point((round(u)+2, round(v)+2), fill=52)
            pen.point((round(u)+2, round(v)+3), fill=167)

    for y in (1.59, 2.67, 3.19):
        seam((4.08,y),(-5.24,y))
    for z in (-5.58, -4.69, -3.49, -1.60, .51, 2.43, 4.09):
        seam((z,1.66),(z,3.30))
    for z in (-5.68, -4.72, -2.95, -.68, 1.63, 3.43, 4.35):
        seam((z, .98), (z, 1.54))
    for z in (-7.35, -6.60, -5.95):
        seam((z, 3.80), (z, 5.19))
    for z in (-4.65, -2.05, .69, 3.27):
        pen.ellipse([pixel(z+.070,1.58),pixel(z-.070,1.44)], outline=54, width=2)
    for z,y,width,height in ((-6.49,4.52,.38,.42),(-5.21,2.52,.55,.42),
                             (5.02,4.14,.55,.33), (4.39,3.17,.23,.14)):
        pen.rounded_rectangle((pixel(z+width/2,y+height/2),pixel(z-width/2,y-height/2)),
                              3, outline=61)

    y, z = np.indices(SIZE[::-1], dtype=np.float32)
    y = 6-(y+.5)*6/SIZE[1]
    z = 8-(z+.5)*16/SIZE[0]
    grain = np.random.default_rng(47).random(y.shape, dtype=np.float32)
    cloud = value_noise(z, y, 1.25, 16)
    streaks = value_noise(z, y*.20, 19, 84)
    grit = value_noise(z, y, 41, 12)
    aft = np.maximum(0, -z-6.45)
    soot = np.exp(-((y-3.38+.10*aft+.18*(cloud-.5))/(.26+.12*aft))**2)
    soot *= np.clip((-z-6.16)*2, 0, 1) * (.44+.22*grit)
    patina = np.asarray(panels)/255 + .20*(cloud-.5) + .13*(streaks-.5) + .07*(grain-.5) - soot*.59
    dust = np.clip((1.41-y+.28*(cloud-.5))*1.55,0,1)*(.35+.22*grit+.18*grain)
    threshold = np.exp(-((y-1.10)/.12)**2 - np.minimum(((z-4.9)/.44)**2,((z+6.6)/1.2)**2))
    patina += threshold*np.clip((grain+.61*grit-1.05)*.64,0,.37)

    marks = Image.new("L", SIZE)
    pen = ImageDraw.Draw(marks)
    stencil(pen, "UNITED STATES ARMY", -.45, 1.40, 3.41, .242)
    stencil(pen, "13187", -6.54, 4.78, .87, .225)
    for z,y in ((2.74,2.58),(-5.76,2.37),(5.09,2.43),(-4.20,1.61),(2.21,1.58)):
        pen.rectangle((pixel(z+.075,y+.016),pixel(z-.075,y-.016)), fill=196)
    ink = np.asarray(marks)/255*(.78+.22*grain)
    return Image.fromarray(np.uint8(255*np.clip(np.stack((patina,dust,ink),axis=2),0,1)))


if __name__ == "__main__":
    bake().save(WWIII_ROOT/"godot/materials/chinook_wear.png")
