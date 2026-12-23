"""Rysuje atlas roślin łąki `meadow.png` (4 x 2 pola, przezroczyste tło).

Pola od lewego górnego: trawa zielona, trawa sucha z wiechami, szczaw rudy, zioła szerokolistne,
białe baldachy, żółte jaskry, ostrożeń i chaber, tymotka. Uruchomienie: python3 make_meadow.py
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

CELL, OVER = 512, 3
N = CELL * OVER


class Plot:
    def __init__(self, seed):
        self.image = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.pen = ImageDraw.Draw(self.image)
        self.dice = random.Random(seed)

    def at(self, x, y):
        return x * N, (1.0 - y) * N

    def shade(self, colour, light):
        return tuple(max(0, min(255, int(c * light))) for c in colour) + (255,)

    def ribbon(self, path, width, low, high, light=1.0, tip=0.12):
        """Zwężająca się wstęga wzdłuż punktów, barwa od `low` do `high`, nerw po środku."""
        left, right = [], []
        for i, (x, y) in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            size = math.hypot(dx, dy) or 1.0
            t = i / (len(path) - 1)
            half = width * 0.5 * (1.0 - (1.0 - tip) * t ** 1.6)
            left.append((x - dy / size * half, y + dx / size * half))
            right.append((x + dy / size * half, y - dx / size * half))
        for i in range(len(path) - 1):
            t = i / (len(path) - 1)
            colour = [low[k] + (high[k] - low[k]) * t for k in range(3)]
            for edge, tone in ((left, 1.10), (right, 0.86)):
                corners = [path[i], edge[i], edge[i + 1], path[i + 1]]
                self.pen.polygon([self.at(*p) for p in corners], fill=self.shade(colour, light * tone))

    def curve(self, x, tall, bend, start=0.0, steps=14):
        return [(x + bend * (i / steps) ** 2.1, start + tall * (i / steps) * (1.0 - 0.35 * abs(bend) * (i / steps) ** 2)) for i in range(steps + 1)]

    def leaf(self, x, y, angle, length, wide, colour, light):
        dx, dy = math.cos(angle), math.sin(angle)
        for side in (1, -1):
            row = [(x + dx * length * t - dy * side * wide * math.sin(math.pi * t ** 0.8), y + dy * length * t + dx * side * wide * math.sin(math.pi * t ** 0.8) - 0.18 * length * t * t)
                for t in (i / 9 for i in range(10))]
            self.pen.polygon([self.at(*p) for p in row], fill=self.shade(colour, light * (1.08 if side > 0 else 0.84)))

    def dot(self, x, y, r, colour, light=1.0):
        a, b = self.at(x, y)
        self.pen.ellipse([a - r * N, b - r * N, a + r * N, b + r * N], fill=self.shade(colour, light))

    def blades(self, count, tall, low, high, wide=0.011, bend=0.22, spread=0.36):
        r = self.dice
        for _ in range(count):
            x = 0.5 + r.uniform(-spread, spread)
            lean = (x - 0.5) * 0.35 + r.gauss(0.0, bend * 0.5)
            lean = max(0.03 - x, min(0.97 - x, lean))
            self.ribbon(self.curve(x, r.uniform(tall * 0.35, tall), lean), wide * r.uniform(0.6, 1.25), low, high, r.uniform(0.68, 1.15))


GREEN, OLIVE = (74, 92, 34), (134, 146, 62)
STRAW, PALE = (120, 106, 56), (172, 150, 90)
RUST, BARK = (118, 76, 46), (96, 80, 48)


def green(p):
    p.blades(95, 0.86, GREEN, OLIVE)
    p.blades(16, 0.80, STRAW, PALE, 0.008)


def dry(p):
    p.blades(45, 0.60, (92, 98, 42), STRAW)
    r = p.dice
    for _ in range(20):
        x = 0.5 + r.uniform(-0.33, 0.33)
        stem = p.curve(x, r.uniform(0.66, 0.93), max(0.06 - x, min(0.94 - x, r.gauss((x - 0.5) * 0.3, 0.07))))
        light = r.uniform(0.75, 1.1)
        p.ribbon(stem, 0.006, STRAW, PALE, light, 0.6)
        for x1, y1 in stem[9:]:                                  # wiecha: krótkie gałązki z kłoskami
            for _ in range(6):
                side, reach, y = r.choice((-1, 1)), r.uniform(0.004, 0.026), y1 + r.uniform(-0.03, 0.03)
                p.ribbon([(x1, y), (x1 + side * reach, y + reach * 1.6)], 0.003, PALE, PALE, light, 0.8)
                for k in (0.6, 0.8, 1.0):
                    p.dot(x1 + side * reach * k, y + reach * 1.6 * k, r.uniform(0.0025, 0.0045), (160, 126, 74), light * r.uniform(0.75, 1.2))


def sorrel(p):
    p.blades(42, 0.52, GREEN, STRAW)
    r = p.dice
    for _ in range(9):
        x = 0.5 + r.uniform(-0.30, 0.30)
        stem = p.curve(x, r.uniform(0.62, 0.92), r.uniform(-0.09, 0.09))
        light = r.uniform(0.72, 1.12)
        p.ribbon(stem, 0.011, BARK, RUST, light, 0.4)
        twigs = [stem[6:]]
        for i in (6, 8, 10):
            side = r.choice((-1, 1))
            twigs.append([(stem[i][0] + side * 0.075 * t, stem[i][1] + 0.17 * t) for t in (0, 0.25, 0.5, 0.75, 1.0)])
        for twig in twigs:
            p.ribbon(twig, 0.006, BARK, RUST, light, 0.6)
            for (x1, y1), (x2, y2) in zip(twig, twig[1:]):
                for _ in range(9):
                    t = r.random()
                    p.dot(x1 + (x2 - x1) * t + r.gauss(0, 0.009), y1 + (y2 - y1) * t, r.uniform(0.004, 0.009), RUST, light * r.uniform(0.7, 1.35))


def herbs(p):
    p.blades(34, 0.52, GREEN, OLIVE)
    r = p.dice
    for _ in range(9):
        x = 0.5 + r.uniform(-0.28, 0.28)
        stem = p.curve(x, r.uniform(0.40, 0.80), r.uniform(-0.10, 0.10))
        p.ribbon(stem, 0.011, (74, 84, 38), (98, 112, 48), 0.9, 0.5)
        for i in range(1, 15, 1):
            side = -1 if i % 2 else 1
            angle = math.pi / 2 - side * r.uniform(0.6, 1.15)
            length = (0.17 - 0.008 * i) * r.uniform(0.8, 1.15)
            old = r.random() < 0.14
            p.leaf(*stem[i], angle, length, length * 0.17, (150, 118, 54) if old else (76, 100, 40), r.uniform(0.7, 1.2))


def umbels(p):
    p.blades(52, 0.58, GREEN, OLIVE)
    r = p.dice
    for _ in range(9):
        x = 0.5 + r.uniform(-0.30, 0.30)
        stem = p.curve(x, r.uniform(0.52, 0.86), r.uniform(-0.09, 0.09))
        p.ribbon(stem, 0.007, (76, 90, 40), (112, 122, 60), 0.95, 0.7)
        for i in (3, 5, 7):
            for side in (-1, 1):
                p.leaf(*stem[i], math.pi / 2 - side * 0.9, 0.085, 0.009, (82, 104, 44), r.uniform(0.8, 1.1))
        top_x, top_y = stem[-1]
        wide = r.uniform(0.035, 0.062)
        for k in range(-3, 4):
            p.ribbon([(top_x, top_y - 0.035), (top_x + wide * k / 3, top_y)], 0.004, (112, 122, 60), (140, 146, 84), 1.0, 0.8)
        for _ in range(46):
            a = r.uniform(-1, 1)
            p.dot(top_x + wide * a, top_y + 0.013 * (1 - a * a) + r.gauss(0, 0.005), r.uniform(0.004, 0.008), (226, 224, 208), r.uniform(0.8, 1.06))


def buttercups(p):
    p.blades(66, 0.60, GREEN, OLIVE)
    r = p.dice
    for _ in range(15):
        x = 0.5 + r.uniform(-0.34, 0.34)
        stem = p.curve(x, r.uniform(0.42, 0.76), r.uniform(-0.08, 0.08))
        p.ribbon(stem, 0.005, (76, 90, 40), (112, 126, 56), 1.0, 0.8)
        x1, y1 = stem[-1]
        for k in range(5):
            a = TAU * k / 5 + r.random()
            p.dot(x1 + 0.010 * math.cos(a), y1 + 0.007 * math.sin(a), 0.0085, (222, 178, 40), r.uniform(0.82, 1.08))
        p.dot(x1, y1, 0.005, (170, 118, 28))


def thistle(p):
    p.blades(48, 0.55, GREEN, STRAW)
    r = p.dice
    for _ in range(8):
        x = 0.5 + r.uniform(-0.30, 0.30)
        stem = p.curve(x, r.uniform(0.55, 0.88), r.uniform(-0.08, 0.08))
        p.ribbon(stem, 0.008, (80, 88, 50), (112, 116, 70), 0.95, 0.7)
        for i in range(2, 12, 2):
            for side in (-1, 1):
                p.leaf(*stem[i], math.pi / 2 - side * r.uniform(0.7, 1.1), 0.10 - 0.005 * i, 0.012, (88, 104, 62), r.uniform(0.75, 1.1))
        for x1, y1 in (stem[-1], (stem[10][0] + r.choice((-1, 1)) * 0.05, stem[10][1] + 0.05)):
            p.ribbon([stem[10], (x1, y1)], 0.005, (100, 106, 60), (100, 106, 60), 1.0, 1.0)
            p.dot(x1, y1, 0.013, (86, 92, 56))
            for k in range(9):
                a = math.pi * (0.15 + 0.7 * k / 8)
                p.ribbon([(x1, y1 + 0.006), (x1 + 0.026 * math.cos(a), y1 + 0.006 + 0.026 * math.sin(a))], 0.006, (128, 72, 120), (166, 104, 156), r.uniform(0.85, 1.1), 0.7)


def timothy(p):
    p.blades(60, 0.66, GREEN, OLIVE)
    r = p.dice
    for _ in range(22):
        x = 0.5 + r.uniform(-0.35, 0.35)
        stem = p.curve(x, r.uniform(0.60, 0.94), max(0.05 - x, min(0.95 - x, r.gauss((x - 0.5) * 0.25, 0.06))))
        light = r.uniform(0.75, 1.12)
        p.ribbon(stem, 0.005, OLIVE, STRAW, light, 0.8)
        head = r.choice(((156, 136, 78), (136, 134, 70), (150, 112, 62)))
        for (x1, y1), (x2, y2) in zip(stem[11:], stem[12:]):
            for k in range(7):
                p.dot(x1 + (x2 - x1) * k / 7 + r.gauss(0, 0.0025), y1 + (y2 - y1) * k / 7, 0.0075, head, light * r.uniform(0.75, 1.2))


TAU = math.tau
PLANTS = [green, dry, sorrel, herbs, umbels, buttercups, thistle, timothy]


def spread_colour(image):
    """Pole w docelowej wielkości, z barwą rozlaną pod przezroczyste tło, żeby mipmapy nie ciemniały na krawędziach."""
    rgba = np.asarray(image, dtype=np.float32)
    alpha = rgba[..., 3:] / 255.0

    def resized(layers, *sizes):
        out = []
        for k in range(layers.shape[2]):
            layer = Image.fromarray(layers[..., k])
            for size in sizes:
                layer = layer.resize((size, size), Image.BOX if size < layer.size[0] else Image.BILINEAR)
            out.append(np.asarray(layer))
        return np.stack(out, -1)

    cover = resized(alpha, CELL)
    colour = resized(rgba[..., :3] * alpha, CELL)
    base = np.broadcast_to(colour.sum((0, 1)) / cover.sum(), colour.shape).copy()
    for size in (16, 64, 128):
        weight = resized(cover, size, CELL)
        base = np.where(weight > 0.004, resized(colour, size, CELL) / np.maximum(weight, 1e-4), base)
    filled = np.where(cover > 0.02, colour / np.maximum(cover, 1e-4), base)
    return Image.fromarray(np.concatenate([filled, cover * 255.0], -1).clip(0, 255).astype(np.uint8))


def main():
    atlas = Image.new("RGBA", (CELL * 4, CELL * 2))
    for i, plant in enumerate(PLANTS):
        plot = Plot(1985 + i)
        plant(plot)
        atlas.paste(spread_colour(plot.image), (CELL * (i % 4), CELL * (i // 4)))
    atlas.save(Path(__file__).with_name("meadow.png"), optimize=True)


if __name__ == "__main__":
    main()
