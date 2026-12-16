"""Bake the Cobra's in-game olive finish, dirt and original stencil layout."""
from math import dist

import numpy as np
from PIL import Image, ImageDraw

from bake_blackhawk_wear import GLYPHS
from forge_env import WWIII_ROOT
from mpx.materials import value_noise

WIDTH, HEIGHT = 1536, 480


def pixel(z, y):
    return round((7-z)*WIDTH/15), round((4.25-y)*HEIGHT/4.25)


def stencil(pen, label, z, y, width, height):
    step = width/(len(label)*13-3)
    for i, char in enumerate(label):
        for stroke in GLYPHS[char]:
            pts = [pixel(z+width/2-(13*i+x)*step, y+height/2-v*height/14) for x,v in stroke]
            pen.line(pts, fill=248, width=max(2,round(height*16)), joint="curve")


def bake():
    panels = Image.new("L", (WIDTH, HEIGHT), 128)
    pen = ImageDraw.Draw(panels)

    def seam(a, b, rivets=True):
        p,q = pixel(*a),pixel(*b)
        pen.line((p,q), fill=71)
        pen.line(((p[0]+1,p[1]+1),(q[0]+1,q[1]+1)), fill=154)
        if rivets:
            for u,v in np.linspace(p,q,max(2,round(dist(p,q)/7))):
                pen.point((round(u)+2,round(v)+2), fill=60)
                pen.point((round(u)+2,round(v)+3), fill=174)

    for za,y,zb in ((5.70,1.51,4.27),(4.34,1.31,1.74),(3.48,1.95,1.64),(1.72,1.54,-1.23),
                     (1.42,2.14,-1.42),(.76,2.85,-.83),(-2.39,1.50,-6.50),(-2.71,1.68,-6.05)):
        seam((za,y),(zb,y))
    for z,bottom,top in ((5.10,1.20,1.53),(4.08,1.01,1.83),(3.34,.88,2.00),(1.58,.86,2.17),
                         (.68,.85,2.88),(-.49,.89,2.81),(-1.41,1.01,2.44),(-2.60,1.32,1.79),
                         (-4.2,1.37,1.76),(-5.65,1.41,1.73)):
        seam((z,bottom),(z,top))
    for a,b in (
        ((1.64,2.85),(1.39,3.151)), ((1.39,3.151),(.46,3.151)),
        ((.46,3.151),(.15,3.037)), ((-1.83,2.47),(-1.48,2.71)),
        ((-1.48,2.71),(-.27,2.71)), ((5.52,1.63),(6.16,1.51)),
    ):
        seam(a,b)
    seam((-6.19,1.72),(-7.09,2.64))
    seam((-6.78,1.79),(-7.51,3.15))
    for z,y,width,height in ((4.34,1.59,.48,.28),(2.62,1.28,.58,.40),
                             (.44,1.29,.50,.40),(-.91,2.71,.47,.29),(-5.45,1.55,.33,.15)):
        pen.rounded_rectangle((pixel(z+width/2,y+height/2),pixel(z-width/2,y-height/2)),
                              3,outline=63)

    y,z = np.indices((HEIGHT,WIDTH),dtype=np.float32)
    y,z = 4.25-(y+.5)*4.25/HEIGHT,7-(z+.5)*15/WIDTH
    grain = np.random.default_rng(1285).random(y.shape,dtype=np.float32)
    cloud = value_noise(z,y,2.2,15)
    grime = value_noise(z,y,21,23)
    streaks = value_noise(z,y*.28,24,57)
    aft = np.clip(-z-1.6,0,3.5)
    soot = np.exp(-((y-2.37+.24*aft+.14*(cloud-.5))/(.27+.11*aft))**2)
    soot *= np.clip((-z-1.3)*2.8,0,1)*np.exp(-.32*aft)
    patina = np.asarray(panels)/255 + .215*(cloud-.5) + .046*(grain-.5)
    runoffs = np.exp(-((y-1.82)/.45)**2) + .52*np.exp(-((y-2.37)/.34)**2)
    patina += (.031+.092*np.clip(runoffs,0,1))*(streaks-.5)
    patina -= soot*(.33+.29*grime)
    dust = np.clip((1.16-y+.40*(cloud-.5))*1.72,0,1) * (.22+.38*grime+.19*grain)
    for z0,y0,w,h in ((4.10,1.88,.6,.069),(2.67,1.93,.77,.067),
                       (.19,3.12,.42,.055),(-1.5,2.46,.38,.16),(5.86,1.74,.34,.075)):
        wear = np.exp(-((z-z0)/w)**2-((y-y0)/h)**2)
        patina += wear*np.clip((grain+.81*grime-1.14)*1.52,0,.51)

    marks = Image.new("L",(WIDTH,HEIGHT))
    pen = ImageDraw.Draw(marks)
    stencil(pen,"UNITED STATES ARMY",-4.16,1.557,2.60,.159)
    stencil(pen,"22783",-7.30,2.995,.493,.144)
    # Small service blocks and a triangle next to the front canopy.
    for z0,y0 in ((4.25,1.69),(2.51,1.71),(3.48,1.29),(1.29,1.32),(-.46,2.32)):
        for dy in (0,.021,.042):
            pen.line((pixel(z0+.074,y0+dy),pixel(z0-.074,y0+dy)),fill=173)
    pen.polygon([pixel(4.62,1.715),pixel(4.49,1.715),pixel(4.554,1.572)],outline=222)
    ink = np.asarray(marks)/255*(.78+.22*grain)
    return Image.fromarray(np.uint8(255*np.clip(np.stack((patina,dust,ink),axis=-1),0,1)))


if __name__ == "__main__":
    bake().save(WWIII_ROOT/"godot/materials/cobra_wear.png")
