"""Mi-8T local-space atlas. R camouflage, G panel wear, B two-tone stencils."""
from math import cos, sin, pi

import numpy as np
from PIL import Image, ImageDraw

from forge_env import WWIII_ROOT, bootstrap
from mpx.materials import value_noise


def px(z, y):
    return round((8-z)*102.4), round((5-y)*102.4)


def bake():
    bootstrap()
    y,z = np.indices((512,2048),dtype=np.float32)
    y,z = 5-(y+.5)/102.4,8-(z+.5)/102.4
    cloud = value_noise(z,y,.61,86)
    wave = np.sin(z*1.93+y*1.1+cloud*4)
    paint = np.clip(.52+wave*.91+(cloud-.5)*2.8+(value_noise(z,y,2,48)-.5)*.49,0,1)
    grit = value_noise(z,y,43,9)
    soot = np.exp(-((y-3.72)/.28)**2 - abs(z-2.52)*.64) * (z<2.66)
    tone = 128+26*(grit-.5)+18*(value_noise(z,y*.26,19,4)-.5)-93*soot
    wear = Image.fromarray(tone.clip(0,255).astype('uint8'))
    d = ImageDraw.Draw(wear)
    for za,ya,zb,yb in [
        (5.495,1.16,5.495,3.2),(7.7,1.212,4.27,1.212),(5.31,2.994,-1.92,2.994),
        (4.146,1.6,-.61,1.6),(3.34,1.62,3.34,2.97),(1.0,1.62,1.,2.97),
        (-.37,1.09,-1.22,2.99),(-1.22,2.99,-2.62,2.842),
        (-1.77,2.77,-1.77,3.93),(-4.3,2.72,-4.3,3.89),(-7.73,2.71,-7.73,3.66),
        (-9.34,2.7,-9.34,3.71),(-9.67,3.129,-10.84,4.97),
        (.02,3.17,.02,4.42),(2.09,3.18,2.09,4.42),(4.53,3.24,4.53,4.07)]:
        a,b = px(za,ya),px(zb,yb)
        d.line((a,b),74)
        for u,v in np.linspace(a,b,int(np.linalg.norm(np.subtract(a,b))/7)):
            d.point((u+2,v+2),49)
            d.point((u+2,v+3),197)
    for z in (-1.544,-1.965):
        for i in range(4):
            d.line([px(z,2.57-i*.054),px(z-.251,2.57-i*.054)],56,2)
    rng = np.random.default_rng(82)
    for u,v in rng.uniform(px(5.4,1.55),px(4.21,1.28),(123,2)):
        d.point((u,v),int(rng.choice([59,217])))
    ink = Image.new("L",wear.size)
    d = ImageDraw.Draw(ink)
    for radius,colour in [(.413,114),(.364,255)]:
        d.polygon([px(-1.284+sin(i*pi/5)*r,2.199+cos(i*pi/5)*r)
                   for i in range(10) for r in [radius*(.4 if i%2 else 1)]],colour)
    u,v = px(-6.42,3.224)
    for colour,width in [(116,9),(255,5)]:
        for dy in (-20,-3):
            d.rounded_rectangle((u-34,v+dy,u-7,v+dy+23),8,outline=colour,width=width)
        d.line([(u+x,v+t) for x,t in [(6,-9),(6,-13),(11,-17),(26,-17),(31,-12),
                                      (31,-4),(6,15),(6,19),(32,19)]],colour,width,joint="curve")
    Image.merge("RGB",(Image.fromarray((paint*255).astype('uint8')),wear,ink)).save(
        WWIII_ROOT/"godot/materials/mi8_wear.png")


if __name__ == "__main__":
    bake()
