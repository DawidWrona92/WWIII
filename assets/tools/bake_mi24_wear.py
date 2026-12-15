"""Mi-24D hull atlas. R camouflage, G panel wear and exhaust, B markings."""
from math import sin, cos, pi

import numpy as np
from PIL import Image, ImageDraw

from forge_env import WWIII_ROOT, bootstrap
from mpx.materials import value_noise


def px(z, y):
    return round((8-z)*102.4), round((5-y)*102.4)


def bake():
    bootstrap()
    y, z = np.indices((512, 2048), dtype=np.float32)
    y = 5-(y+.5)/102.4
    z = 8-(z+.5)/102.4
    cloud = value_noise(z, y, .69, 24)
    patches = .55*cloud + .15*value_noise(z,y,1.9,19) + .3*(.5+.5*np.sin(2.5*z+2*y+cloud*4))
    camo = np.clip((patches-.5)*27+.5, 0, 1)
    grain = value_noise(z,y,47,17)
    soot = np.exp(-((y-3.34)/.275)**2) * np.where(z<2.1, np.exp((z-2.1)*.77), 0)
    tone = 128+23*(grain-.5)+14*(value_noise(z,y*.3,17,13)-.5)-91*soot
    wear = Image.fromarray(tone.clip(0,255).astype('uint8'))
    d = ImageDraw.Draw(wear)
    for za, ya, zb, yb in [
        (7.5,1.38,3.52,1.38),(5.5,2.2,5.25,1.38),(3.8,2.58,3.8,1.38),
        (3.55,2.62,-1.45,2.62),(-1.43,.93,-1.43,3.35),
        (-3.4,1.5,-3.4,3.16),(-6.48,1.88,-6.48,3),(-8.31,2.08,-8.31,3),
        (-8.55,2.81,-10.05,4.87)]:
        a,b = px(za,ya),px(zb,yb)
        d.line([a,b],85)
        for x,v in np.linspace(a,b,int(np.linalg.norm(np.subtract(a,b))/7)):
            d.point((x+2,v+2),55)
            d.point((x+2,v+3),201)
    rng = np.random.default_rng(24)
    for x,v in rng.uniform(px(3.35,1.22),px(1.76,.81),(120,2)):
        d.point((x,v),int(rng.choice([55,220])))
    ink = Image.new("L",wear.size)
    d = ImageDraw.Draw(ink)
    for radius, colour in [(.51,120),(.455,255)]:
        d.polygon([px(-2.22+sin(i*pi/5)*r,2.18+cos(i*pi/5)*r)
                   for i in range(10) for r in [radius*(.4 if i%2 else 1)]],colour)
    x,v = px(-5.8,2.45)
    for width,colour in [(10,120),(6,255)]:
        d.rounded_rectangle((x-34,v-21,x-4,v+21),9,outline=colour,width=width)
        for top in (v-21,v-4):
            d.arc((x,top,x+32,top+25),-142,142,colour,width)
    # Hand drawn Cyrillic stencil on the tail band.
    x,v = px(-7.58,2.616)
    d.rectangle((x-84,v-12,x+84,v+12),255)
    for i,letter in enumerate("ОПАСНО"):
        l,t = x-45+i*16,v-8
        if letter in "ОС":
            d.arc((l,t,l+12,t+16),35 if letter=="С" else 0,325 if letter=="С" else 360,90,3)
        elif letter=="А":
            d.line([(l,t+16),(l+6,t),(l+12,t+16)],90,3)
            d.line((l+3,t+11,l+9,t+11),90,3)
        else:
            for a in (l,l+12):
                d.line((a,t,a,t+16),90,3)
            b = t if letter=="П" else v
            d.line((l,b,l+12,b),90,3)
    Image.merge("RGB",(Image.fromarray((camo*255).astype('uint8')),wear,ink)).save(
        WWIII_ROOT/"godot/materials/mi24_wear.png")


if __name__ == "__main__":
    bake()
