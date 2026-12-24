"""Rysuje atlas gałązek `twigs.png` (4 x 2 pola): dwie gałązki liściaste, świerk z góry i z boku, jeżyna, młode pędy,
młody świerk, krzew.

Barwy są znormalizowane: średnia pola wynosi MEAN w świetle liniowym, a właściwy kolor nadaje wierzchołek siatki.
Uruchomienie: python3 make_twigs.py
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from make_meadow import CELL, Plot, spread_colour

MEAN = 0.22
LEAF, LIGHT, OLD = (96, 124, 56), (128, 150, 72), (168, 140, 62)
WOOD, TWIG = (92, 74, 54), (112, 90, 62)
NEEDLE, YOUNG = (62, 92, 52), (98, 128, 66)


def keep(x, y, low=0.02, high=0.98):
    return max(low, min(high, x)), max(low, min(high, y))


def leaf(p, x, y, aim, size, colours, wide=0.34):
    r = p.dice
    tip = keep(x + math.cos(aim) * size, y + math.sin(aim) * size, 0.03, 0.97)
    if math.hypot(tip[0] - x, tip[1] - y) > size * 0.5:
        p.leaf(x, y, aim, size * 0.92, size * wide, r.choice(colours), r.uniform(0.55, 1.30))


def spray(p, sparse):
    """Gałązka liściasta: rozchodzi się ze środka, brzeg ma postrzępiony."""
    r = p.dice
    arms = 9 if sparse else 12
    for layer in range(2):                                       # ciemniejsze liście w głębi, jaśniejsze na wierzchu
        for arm in range(arms):
            aim = math.tau * (arm + r.uniform(-0.35, 0.35)) / arms
            reach = r.uniform(0.26, 0.44) * (0.85 if layer == 0 else 1.0)
            bend = r.uniform(-0.5, 0.5)
            path = [keep(0.5 + math.cos(aim + bend * t) * reach * t, 0.5 + math.sin(aim + bend * t) * reach * t) for t in (k / 7 for k in range(8))]
            p.ribbon(path, 0.010, WOOD, TWIG, 0.8, 0.3)
            for i in range(1, 8):
                for _ in range(2 if sparse else 3):
                    colours = [LEAF, LEAF, (78, 104, 48)] if layer == 0 else [LEAF, LIGHT, LIGHT, OLD if r.random() < 0.25 else LEAF]
                    leaf(p, path[i][0] + r.gauss(0, 0.018), path[i][1] + r.gauss(0, 0.018), aim + bend + r.uniform(-1.5, 1.5), r.uniform(0.050, 0.085), colours)


def broad(p):
    spray(p, False)


def broad_sparse(p):
    spray(p, True)


def needles(p, path, length, light, both=True, down=False):
    r = p.dice
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        for k in range(5):
            t = k / 5
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            along = math.atan2(y2 - y1, x2 - x1)
            for side in ((-1, 1) if both else (1,)):
                aim = along + side * r.uniform(0.55, 1.0)
                size = length * r.uniform(0.7, 1.2)
                p.ribbon([keep(x, y, 0.004, 0.996), keep(x + math.cos(aim) * size, y + math.sin(aim) * size, 0.004, 0.996)], 0.0075, NEEDLE, YOUNG if r.random() < 0.5 else NEEDLE, light * r.uniform(0.65, 1.25), 0.4)


def bough(p):
    """Gałąź świerka z góry: nasada na dole, odrosty na boki."""
    r = p.dice
    axis = [(0.5 + 0.02 * math.sin(k * 0.9), k / 12 * 0.95) for k in range(13)]
    for i in range(1, 12):
        for side in (-1, 1):
            reach = (0.42 * (1.0 - (i / 12.5) ** 1.5) + 0.05) * r.uniform(0.78, 1.08) * min(1.0, 0.45 + i * 0.2)
            aim = math.pi / 2 - side * r.uniform(0.80, 1.05)
            x, y = axis[i]
            shoot = [keep(x + math.cos(aim) * reach * t, y + math.sin(aim) * reach * t - 0.05 * t * t, 0.01, 0.985) for t in (k / 5 for k in range(6))]
            p.ribbon(shoot, 0.008, WOOD, TWIG, 0.7, 0.4)
            needles(p, shoot, 0.040, r.uniform(0.7, 1.15))
            if reach > 0.16:
                for t in (2, 3, 4):
                    x2, y2 = shoot[t]
                    aim2 = aim + r.choice((-1, 1)) * 0.75
                    small = [keep(x2 + math.cos(aim2) * 0.10 * q, y2 + math.sin(aim2) * 0.10 * q) for q in (0, 0.33, 0.66, 1.0)]
                    needles(p, small, 0.030, r.uniform(0.8, 1.25))
    p.ribbon(axis, 0.016, WOOD, TWIG, 0.8, 0.3)
    needles(p, axis, 0.045, 1.0)


def curtain(p):
    """Ta sama gałąź z boku: oś przy lewej krawędzi, od niej zwisają gałązki."""
    r = p.dice
    axis = [(0.14, k / 14 * 0.96) for k in range(15)]
    for i in range(1, 15):
        for _ in range(3):
            x, y = 0.14, (i + r.uniform(-0.5, 0.5)) / 14 * 0.94
            drop = (0.72 * math.sin(math.pi * min(1.0, 0.18 + i / 16)) + 0.06) * r.uniform(0.45, 1.05)
            hang = [keep(x + drop * t, y + 0.05 * t * r.uniform(0.6, 1.4), 0.01, 0.985) for t in (k / 6 for k in range(7))]
            needles(p, hang, 0.030, r.uniform(0.6, 1.2))
    p.ribbon(axis, 0.020, WOOD, TWIG, 0.9, 0.4)
    needles(p, axis, 0.045, 1.0)


def bramble(p):
    r = p.dice
    for layer in range(2):
        for _ in range(15):
            x, reach, tall = r.uniform(0.12, 0.88), r.uniform(-0.42, 0.42), r.uniform(0.45, 0.88) * (0.9 if layer == 0 else 1.0)
            cane = [keep(x + reach * t * t, tall * math.sin(math.pi * 0.62 * t) / math.sin(math.pi * 0.5)) for t in (k / 12 for k in range(13))]
            p.ribbon(cane, 0.009, (108, 66, 58), (122, 92, 58), 0.9, 0.4)
            for i in range(2, 13):
                aim = r.uniform(0, math.tau)
                for turn in (-0.85, 0.0, 0.85):                  # liść jeżyny ma trzy listki
                    leaf(p, *cane[i], aim + turn, r.uniform(0.055, 0.085), [LEAF, LIGHT, LEAF, (148, 84, 48) if r.random() < 0.3 else LEAF] if layer else [LEAF, (70, 94, 44)], 0.40)
                if layer and r.random() < 0.16:
                    for _ in range(4):
                        p.dot(cane[i][0] + r.gauss(0, 0.010), cane[i][1] - 0.02 + r.gauss(0, 0.010), 0.007, (46, 28, 44))


def shoots(p):
    """Młode drzewka liściaste: kilka prostych pędów w liściach od dołu do góry."""
    r = p.dice
    for x in (0.16, 0.33, 0.50, 0.66, 0.84):
        x += r.uniform(-0.04, 0.04)
        stem = p.curve(x, r.uniform(0.66, 0.95), r.uniform(-0.07, 0.07))
        p.ribbon(stem, 0.012, WOOD, TWIG, 1.0, 0.3)
        for i in range(2, 15):
            reach = 0.15 * math.sin(math.pi * min(1.0, 0.22 + i / 17)) * r.uniform(0.8, 1.2)
            for side in (-1, 1):
                aim = math.pi / 2 - side * r.uniform(0.6, 1.1)
                twig = [keep(stem[i][0] + math.cos(aim) * reach * t, stem[i][1] + math.sin(aim) * reach * t) for t in (0, 0.33, 0.66, 1.0)]
                p.ribbon(twig, 0.005, TWIG, TWIG, 0.9, 0.5)
                for x1, y1 in twig[1:]:
                    for _ in range(2):
                        leaf(p, x1, y1, aim + r.uniform(-1.2, 1.2), r.uniform(0.045, 0.070), [LEAF, LIGHT, LEAF, OLD if r.random() < 0.3 else LIGHT], 0.36)


def young_spruce(p):
    r = p.dice
    trunk = [(0.5, k / 20 * 0.96) for k in range(21)]
    p.ribbon(trunk, 0.022, WOOD, TWIG, 0.8, 0.2)
    for i in range(1, 20):
        reach = 0.44 * (1.0 - i / 20.5) ** 0.85 + 0.02
        for side in (-1, 1):
            for _ in range(2):
                far = reach * r.uniform(0.70, 1.05)
                y0 = trunk[i][1] + r.uniform(-0.02, 0.02)
                arm = [keep(0.5 + side * far * t, y0 - 0.10 * reach * math.sin(math.pi * t * 0.9) * 2.0 + 0.05 * t) for t in (k / 6 for k in range(7))]
                p.ribbon(arm, 0.007, WOOD, TWIG, 0.7, 0.4)
                needles(p, arm, 0.034, r.uniform(0.62, 1.22))
    needles(p, trunk[14:], 0.030, 1.1)


def shrub(p):
    r = p.dice
    for layer in range(2):
        for _ in range(17):
            aim = r.uniform(-1.05, 1.05)
            reach = r.uniform(0.48, 0.90) * (1.0 - 0.22 * abs(aim))
            stem = [keep(0.5 + 0.12 * aim + math.sin(aim) * reach * 0.52 * t, reach * math.cos(aim * 0.6) * t) for t in (k / 8 for k in range(9))]
            p.ribbon(stem, 0.010, WOOD, TWIG, 0.8, 0.4)
            for i in range(1, 9):
                for _ in range(4):
                    leaf(p, stem[i][0] + r.gauss(0, 0.02), stem[i][1] + r.gauss(0, 0.02), r.uniform(0, math.tau), r.uniform(0.045, 0.075), [LEAF, LIGHT, OLD if r.random() < 0.25 else LEAF] if layer else [(70, 94, 44)], 0.38)


def main():
    twigs = [broad, broad_sparse, bough, curtain, bramble, shoots, young_spruce, shrub]
    atlas = Image.new("RGBA", (CELL * 4, CELL * 2))
    for index, twig in enumerate(twigs):
        plot = Plot(2100 + index)
        twig(plot)
        cell = np.asarray(spread_colour(plot.image)).astype(np.float64)
        linear, cover = (cell[..., :3] / 255.0) ** 2.2, cell[..., 3:] / 255.0
        linear *= MEAN / ((linear * cover).sum((0, 1)) / cover.sum())
        cell[..., :3] = np.clip(linear, 0, 1) ** (1 / 2.2) * 255.0
        atlas.paste(Image.fromarray(cell.astype(np.uint8)), (CELL * (index % 4), CELL * (index // 4)))
        print(twig.__name__, "pokrycie", round(float(cover.mean()), 2))
    atlas.save(Path(__file__).with_name("twigs.png"), optimize=True)


if __name__ == "__main__":
    main()
