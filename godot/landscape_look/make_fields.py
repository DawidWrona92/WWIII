"""Rysuje atlas upraw `fields.png` (5 x 2 pola): zboże, trawa na siano, kukurydza, ziemniaki, ściernisko; niżej drugie warianty.

Każde pole ma średnią barwę dawnych modeli z Kuźni, więc łan z bliska pasuje do łanu malowanego w gruncie z daleka.
Uruchomienie: python3 make_fields.py
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from make_meadow import CELL, GREEN, OLIVE, PALE, STRAW, Plot, spread_colour

EAR = (176, 144, 82)
MEAN = {"grain": (128, 108, 62), "hay": (102, 102, 56), "maize": (80, 88, 41), "potatoes": (80, 87, 41), "stubble": (114, 102, 72)}


def grain(p, variant):
    r = p.dice
    p.blades(40, 0.62, STRAW, PALE, 0.007, 0.10, 0.48)
    if variant:
        p.blades(14, 0.80, GREEN, OLIVE, 0.007, 0.12, 0.46)
    for _ in range(58):
        x = r.uniform(0.02, 0.98)
        stem = p.curve(x, r.uniform(0.70, 0.93), max(0.02 - x, min(0.98 - x, r.gauss(0.02, 0.035))))
        light = r.uniform(0.66, 1.14)
        p.ribbon(stem, 0.005, STRAW, PALE, light, 0.7)
        droop = r.uniform(0.012, 0.040) * r.choice((-1, 1, 1))
        x1, y1 = stem[-1]
        ear = [(x1 + droop * t * t, y1 + 0.075 * t - 0.6 * abs(droop) * t * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        p.ribbon(ear, 0.013, EAR, EAR, light, 0.5)
        for x2, y2 in ear:                                       # ości
            for side in (-1, 1):
                p.ribbon([(x2, y2), (x2 + side * 0.010 + droop * 0.3, y2 + 0.035)], 0.002, PALE, PALE, light, 0.6)


def hay(p, variant):
    r = p.dice
    p.blades(110, 0.88, GREEN, OLIVE, 0.008, 0.16, 0.47)
    p.blades(36, 0.90, STRAW, PALE, 0.006, 0.14, 0.47)
    for _ in range(26 if variant else 14):
        x = r.uniform(0.04, 0.96)
        stem = p.curve(x, r.uniform(0.70, 0.96), max(0.03 - x, min(0.97 - x, r.gauss(0.0, 0.05))))
        light = r.uniform(0.75, 1.1)
        p.ribbon(stem, 0.004, OLIVE, PALE, light, 0.8)
        for x1, y1 in stem[10:]:
            for _ in range(7):
                p.dot(x1 + r.gauss(0, 0.006), y1 + r.uniform(-0.03, 0.02), r.uniform(0.003, 0.005), (150, 122, 76), light * r.uniform(0.75, 1.2))


def maize(p, variant):
    r = p.dice
    for x0 in (0.17, 0.50, 0.83):
        x = x0 + r.uniform(-0.05, 0.05)
        tall = r.uniform(0.76, 0.86)
        stalk = p.curve(x, tall, r.uniform(-0.02, 0.02))
        p.ribbon(stalk, 0.017, (92, 102, 48), (112, 116, 56), 0.9, 0.45)
        for i in range(2, 14):
            side = -1 if i % 2 else 1
            x1, y1 = stalk[i]
            reach, rise = r.uniform(0.15, 0.27) * (1.15 - i * 0.03), r.uniform(0.06, 0.13)
            leaf = [(max(0.004, min(0.996, x1 + side * reach * t)), max(0.0, y1 + rise * math.sin(math.pi * t * 0.92) * (1.35 - t) - 0.10 * t ** 3)) for t in (k / 10 for k in range(11))]
            old = i < 5 or r.random() < (0.25 if variant else 0.10)
            low, high = ((128, 104, 56), (162, 136, 78)) if old else ((58, 80, 34), (98, 118, 50))
            p.ribbon(leaf, 0.026, low, high, r.uniform(0.66, 1.18), 0.06)
        x1, y1 = stalk[-1]
        for k in range(-3, 4):                                   # wiecha
            p.ribbon([(x1, y1), (x1 + k * 0.008, y1 + 0.06), (x1 + k * 0.019, y1 + 0.115 - abs(k) * 0.012)], 0.005, (150, 128, 72), (176, 146, 88), r.uniform(0.8, 1.1), 0.7)
        x2, y2 = stalk[7]
        side = r.choice((-1, 1))
        p.ribbon([(x2, y2), (x2 + side * 0.016, y2 + 0.045), (x2 + side * 0.026, y2 + 0.095)], 0.030, (112, 122, 60), (164, 146, 84), 1.0, 0.35)


def potatoes(p, variant):
    r = p.dice
    for x0 in (0.18, 0.50, 0.82):
        for _ in range(15):
            aim = r.uniform(-1.15, 1.15)
            length = r.uniform(0.45, 0.88) * (1.0 - 0.25 * abs(aim))
            x = x0 + r.uniform(-0.05, 0.05)
            stem = [(max(0.03, min(0.97, x + math.sin(aim) * 0.24 * t)), length * t - 0.10 * abs(aim) * t * t) for t in (k / 8 for k in range(9))]
            light = r.uniform(0.62, 1.16)
            p.ribbon(stem, 0.010, (78, 88, 42), (96, 110, 50), light, 0.6)
            for i in range(2, 9):
                for side in (-1, 1):
                    old = r.random() < (0.22 if variant else 0.07)
                    size = r.uniform(0.045, 0.075)
                    p.leaf(*stem[i], math.pi / 2 - side * r.uniform(0.5, 1.4), size, size * 0.34, (156, 132, 58) if old else (74, 98, 40), light * r.uniform(0.8, 1.2))


def stubble(p, variant):
    r = p.dice
    for _ in range(80):
        x = r.uniform(0.01, 0.99)
        tall = r.uniform(0.45, 0.92)
        lean = max(0.005 - x, min(0.995 - x, r.gauss(0, 0.012)))
        p.ribbon([(x, 0), (x + lean * 0.5, tall * 0.5), (x + lean, tall)], 0.007, STRAW, PALE, r.uniform(0.6, 1.2), 0.95)
    for _ in range(26 if variant else 14):                       # luźna słoma
        x, y, reach = r.uniform(0.02, 0.85), r.uniform(0.04, 0.35), r.uniform(0.05, 0.14)
        p.ribbon([(x, y), (x + reach, y + r.uniform(-0.04, 0.30))], 0.020, PALE, PALE, r.uniform(0.7, 1.1), 0.9)


def main():
    crops = [grain, hay, maize, potatoes, stubble]
    atlas = Image.new("RGBA", (CELL * len(crops), CELL * 2))
    for column, crop in enumerate(crops):
        for variant in (0, 1):
            plot = Plot(1985 + column * 7 + variant)
            crop(plot, variant)
            cell = np.asarray(spread_colour(plot.image)).astype(np.float64)
            linear, cover = (cell[..., :3] / 255.0) ** 2.2, cell[..., 3:] / 255.0
            mean = (linear * cover).sum((0, 1)) / cover.sum()
            linear *= (np.array(MEAN[crop.__name__]) / 255.0) ** 2.2 / mean
            cell[..., :3] = np.clip(linear, 0, 1) ** (1 / 2.2) * 255.0
            atlas.paste(Image.fromarray(cell.astype(np.uint8)), (CELL * column, CELL * variant))
    atlas.save(Path(__file__).with_name("fields.png"), optimize=True)


if __name__ == "__main__":
    main()
