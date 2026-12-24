"""Bake the Kiowa's panel joints, service stencils, patina and dust."""
from math import dist

import numpy as np
from PIL import Image, ImageDraw

from bake_blackhawk_wear import GLYPHS
from forge_env import WWIII_ROOT
from mpx.materials import value_noise

WIDTH, HEIGHT = 1280, 384
KIOWA_GLYPHS = {**GLYPHS, "6": [
    [(8,2),(5,1),(2,3),(1,7),(1,11),(3,13),(7,13),(9,11),(9,8),(7,7),(3,7)],
]}


def pixel(z, y):
    return round((4.6-z)*WIDTH/10.8), round((3.2-y)*HEIGHT/3.2)


def stencil(pen, label, z, y, width, height):
    step = width/(len(label)*13-3)
    for i, char in enumerate(label):
        for stroke in KIOWA_GLYPHS[char]:
            pts = [pixel(z+width/2-(13*i+x)*step, y+height/2-v*height/14) for x,v in stroke]
            pen.line(pts, fill=248, width=max(2,round(height*18)), joint="curve")


def bake():
    panels = Image.new("L", (WIDTH, HEIGHT), 128)
    pen = ImageDraw.Draw(panels)

    def seam(a, b):
        p,q = pixel(*a),pixel(*b)
        pen.line((p,q), fill=70)
        pen.line(((p[0]+1,p[1]+1),(q[0]+1,q[1]+1)), fill=154)
        for u,v in np.linspace(p,q,max(2,round(dist(p,q)/7))):
            pen.point((round(u)+2,round(v)+2), fill=64)
            pen.point((round(u)+2,round(v)+3), fill=178)

    for za,y,zb in ((3.80,.936,2.52),(2.58,2.143,.60),(2.04,.879,.58),
                     (.52,1.66,-1.47),(1.88,2.495,.99),(-1.55,1.835,-5.27),
                     (-1.64,1.978,-5.25),(-.67,2.654,.84)):
        seam((za,y),(zb,y))
    for z,bottom,top in ((2.67,.88,2.12),(.63,.91,2.15),(.41,.84,2.13),
                         (-.249,.91,2.145),(-1.458,1.493,2.152),(-2.31,1.71,1.97),
                         (-3.82,1.771,1.957),(-5.09,1.79,1.926)):
        seam((z,bottom),(z,top))
    for z,y,width,height in ((.188,1.705,.35,.404),(-.425,1.747,.42,.338),
                             (1.581,.955,.24,.209),(-2.44,1.877,.436,.115)):
        pen.rounded_rectangle((pixel(z+width/2,y+height/2),pixel(z-width/2,y-height/2)),
                              3,outline=64)
    for a,b in (
        ((-.82,2.602),(-1.48,2.123)), ((1.098,2.482),(1.008,2.628)),
        ((-.73,2.369),(.93,2.377)), ((-5.339,1.918),(-5.628,2.433)),
        ((-5.272,1.840),(-5.597,1.327)), ((-5.440,1.798),(-5.77,1.299)),
    ):
        seam(a,b)
    pen.ellipse((pixel(.10,1.505),pixel(-.075,1.33)),outline=68,width=2)
    pen.ellipse((pixel(.071,1.475),pixel(-.042,1.364)),outline=164)

    y,z = np.indices((HEIGHT,WIDTH),dtype=np.float32)
    y,z = 3.2-(y+.5)*3.2/HEIGHT,4.6-(z+.5)*10.8/WIDTH
    grain = np.random.default_rng(1285).random(y.shape,dtype=np.float32)
    cloud = value_noise(z,y,2.3,25)
    grime = value_noise(z,y,18,37)
    streaks = value_noise(z,y*.225,21,54)
    drop = np.maximum(0,-z-.54)
    soot = np.exp(-((y-2.688+.359*drop+.127*(cloud-.5))/(.157+.084*drop))**2)
    soot *= np.clip((-z-.40)*4,0,1)*np.exp(-.72*drop)
    patina = np.asarray(panels)/255 + .20*(cloud-.5) + .061*(streaks-.5) + .054*(grain-.5)
    patina -= soot*(.235+.22*grime)
    dust = np.clip((1.07-y+.355*(cloud-.5))*1.55,0,1)*(.27+.36*grime+.24*grain)
    for z0,y0,w,h in ((2.45,.84,.28,.108),(.84,1.407,.21,.062),(1.94,1.41,.24,.068),
                       (.06,1.407,.16,.075),(-.75,2.434,.42,.094),(3.68,1.175,.30,.053),
                       (-5.58,1.864,.22,.115),(-1.68,2.02,.37,.075)):
        abrasion = np.exp(-((z-z0)/w)**2-((y-y0)/h)**2)
        patina += abrasion*np.clip((grain+.81*grime-1.11)*1.44,0,.49)

    marks = Image.new("L",(WIDTH,HEIGHT))
    pen = ImageDraw.Draw(marks)
    stencil(pen,"UNITED STATES ARMY",-2.28,1.870,2.14,.111)
    stencil(pen,"16827",1.886,2.396,.477,.139)
    for z0,y0 in ((.343,1.392),(2.108,1.393),(1.871,1.137),(-.612,1.879)):
        for dy in (0,.021,.042):
            pen.line((pixel(z0+.074,y0+dy),pixel(z0-.074,y0+dy)),fill=173)
    ink = np.asarray(marks)/255*(.78+.22*grain)
    return Image.fromarray(np.uint8(255*np.clip(np.stack((patina,dust,ink),axis=-1),0,1)))


if __name__ == "__main__":
    bake().save(WWIII_ROOT/"godot/materials/kiowa_wear.png")
