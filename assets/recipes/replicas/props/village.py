"""Wystrój budynków Waldpass w stylu wsi górnobawarskiej: rynny, płatwie, gąsiory, opaski i szprosy okien, skrzynki z kwiatami, anteny, detale kościoła, szkoły i gospody.

Bryły, otwory, zniszczenia i siatka widoczności zostają z wypieku; ten moduł czyta z gotowych GLB położenie ścian, okien i dachu i dobudowuje resztę (źródła w village.json).
"""
import json
from pathlib import Path
import re
import struct

import numpy as np
from helicopter import Helicopter

BAKED = Path(__file__).resolve().parents[4]/"godot/waldpass/baked"
WORLD = json.loads((BAKED/"world.json").read_text(encoding="utf-8"))


def boxes(asset):
    """{węzeł: [(materiał, dolny róg, górny róg)]} w układzie budynku."""
    data = (BAKED/"models"/WORLD["assets"][asset]["filename"]).read_bytes()
    g = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    out = {}

    def walk(i, M):
        q = g["nodes"][i]
        T = np.array(q["matrix"], float).reshape(4, 4).T if "matrix" in q else np.eye(4)
        if "rotation" in q:
            x, y, z, w = q["rotation"]
            T[:3, :3] = [[1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)], [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)], [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]]
        if "translation" in q:
            T[:3, 3] = q["translation"]
        M = M @ T
        for p in g["meshes"][q["mesh"]]["primitives"] if "mesh" in q else ():
            a = g["accessors"][p["attributes"]["POSITION"]]
            c = np.array([[(a["min"], a["max"])[n >> k & 1][k] for k in range(3)] + [1] for n in range(8)]) @ M.T
            out.setdefault(q["name"].replace("asset_lod0_", ""), []).append((g["materials"][p["material"]]["name"], c[:, :3].min(0), c[:, :3].max(0)))
        for k in q.get("children", []):
            walk(k, M)
    for r in g["scenes"][0]["nodes"]:
        walk(r, np.eye(4))
    return out


class House(Helicopter):
    CREASE, DUST_TO, TWO_SIDED = 30, .5, ()
    LOOK = dict(rough=.8, metal=0.)
    MATERIALS = {k: dict(color=c, dust=d, **dict(rough=.8, metal=0.)) for k, c, d in (
        ("zinc", (118, 122, 122), .25), ("beam", (74, 50, 34), .15), ("tile", (112, 58, 42), .1), ("flash", (96, 104, 98), .1), ("lime", (188, 182, 166), .3), ("ochre", (164, 134, 84), .3), ("grey", (140, 138, 130), .3),
        ("white", (176, 174, 164), .15), ("stone", (128, 124, 112), .3), ("box", (86, 58, 38), .1), ("leaf", (56, 74, 38), .0), ("bloom", (150, 40, 34), .0), ("bloom2", (172, 96, 104), .0), ("iron", (38, 38, 38), .1), ("soot", (34, 30, 28), 0.),
        ("green", (58, 78, 62), .2), ("gold", (164, 128, 56), .0), ("dial", (28, 34, 44), .0), ("plank", (96, 72, 50), .35), ("post", (186, 140, 22), .2), ("glass", (62, 78, 84), .1), ("log", (128, 100, 68), .1), ("cut", (164, 136, 96), .0), ("red", (112, 34, 30), .2), ("blue", (40, 58, 84), .2), ("black", (22, 22, 22), .3), ("chrome", (150, 150, 146), .2))}

    def __init__(self, asset):
        self.asset, self.kit = asset, asset.rsplit("_", 1)[0]
        self.no = int(asset.rsplit("_", 1)[1])
        self.b = b = boxes(asset)
        walls = [v[0] for k, v in b.items() if k.startswith("wall_")]
        lo, hi = np.min([w[1] for w in walls], 0), np.max([w[2] for w in walls], 0)
        self.w, self.d, self.top = (hi[0] - lo[0])/2, (hi[2] - lo[2])/2, hi[1]
        self.roof = b["roof_0"][0]
        self.rx, self.rz, self.ridge = self.roof[2][0], self.roof[2][2], self.roof[2][1]
        self.slope = (self.ridge - self.roof[1][1] - .05)/self.rx
        self.tiled = self.roof[0].startswith("roof_")
        self.dice = np.random.default_rng(sum(map(ord, asset)))
        self.signed = any("sign" in q for q in WORLD["buildings"] if q["asset"] == asset)
        self.band = {"church": "ochre", "school": "ochre", "inn": "ochre", "hall": "grey", "office": "grey"}.get(self.kit, ("lime", "ochre", "grey", "lime")[self.no % 4])

    # ---------------------------------------------------------------- klocki
    def brick(self, lo, hi, m):
        from forge.mesh import Mesh
        a, b = np.minimum(lo, hi), np.maximum(lo, hi)
        v = np.array([[(a, b)[n >> k & 1][k] for k in range(3)] for n in range(8)])
        t = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4], [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]])
        z = np.zeros(12, int)
        return Mesh(v, t, z, z.copy(), [m], ["body"])

    def spot(self, f, u, y, out):
        """Punkt przy ścianie: f = f/a/l/r, u wzdłuż ściany, out na zewnątrz od tynku."""
        return {"f": (u, y, self.d + out), "a": (u, y, -self.d - out), "l": (self.w + out, y, u), "r": (-self.w - out, y, u)}[f]

    def slab(self, f, u0, u1, y0, y1, o0, o1, m):
        return self.brick(self.spot(f, u0, y0, o0), self.spot(f, u1, y1, o1), m)

    def border(self, f, u0, u1, y0, y1, w, out, m, back=0.):
        """Opaska wokół prostokąta."""
        return [self.slab(f, u0 - w, u1 + w, y1, y1 + w, back, out, m), self.slab(f, u0 - w, u1 + w, y0 - w, y0, back, out, m), self.slab(f, u0 - w, u0, y0, y1, back, out, m), self.slab(f, u1, u1 + w, y0, y1, back, out, m)]

    def y_roof(self, x):
        return self.ridge - self.slope*abs(x)

    # ---------------------------------------------------------------- dach
    def gutters(self):
        out, x, y, z = [], self.rx + .05, self.y_roof(self.rx) - .10, self.rz - .02
        for s in (1, -1):
            out.append(self.tube([(s*x, y, -z), (s*x, y, z)], .062, "zinc", 7))
            for q in ((1, -1) if self.d > 6.5 else (s,)):
                c = q*(self.d - .16)
                wall = s*(self.w + .075)
                out += [self.tube([(s*x, y - .02, c), (s*x, y - .14, c), (wall, min(y - .5, self.top - .25), c), (wall, .42, c), (wall + s*.16, .26, c)], .042, "zinc", 6)]
                out += [self.brick((wall - s*.08, h, c - .055), (wall + s*.05, h + .03, c + .055), "zinc") for h in (1.1, 2.9) if h < self.top - .6]
        return out

    def ridge_tiles(self):
        if not self.tiled:
            return [self.loft([[(x, self.ridge + y, z) for x, y in ((-.17, -.17*self.slope + .012), (0, .035), (.17, -.17*self.slope + .012), (0, -.05), (-.17, -.17*self.slope + .012))][::-1] for z in (-self.rz, self.rz)], "flash")]
        out, n = [], int(2*self.rz/.42)
        t = np.linspace(-.15, np.pi + .15, 6)
        for k in range(n):
            z0 = -self.rz + 2*self.rz*k/n
            z1 = z0 + 2*self.rz/n + .03
            ring = lambda r, z: [(r*np.cos(a), self.ridge - .035 + r*np.sin(a), z) for a in t] + [(r*np.cos(t[0]), self.ridge - .035 + r*np.sin(t[0]), z)]
            out.append(self.loft([ring(.105, z0), ring(.12, z1)], "tile"))
        return out

    def snow_guard(self):
        out, x = [], self.rx*.80
        for s in (1, -1):
            y, z = self.y_roof(x), self.rz - .35
            out += [self.tube([(s*x, y + h, -z), (s*x, y + h, z)], .016, "iron", 4) for h in (.10, .19)]
            out += [self.brick((s*x - .012, y - .03, c - .012), (s*x + .012, y + .21, c + .012), "iron") for c in np.arange(-z, z + .1, 1.5)]
        return out

    def purlins(self):
        """Końce płatwi i ozdobna rama pod szczytem."""
        over = self.rz - self.d
        out = []
        if over < .28:
            return out
        for q in (1, -1):
            for x in (0, self.w*.5, -self.w*.5, self.w - .12, -self.w + .12):
                y = self.y_roof(x) - (.24 if x else .30)
                out += [self.brick((x - .085, y - .22, q*(self.d - .02)), (x + .085, y, q*(self.rz - .10)), "beam"), self.brick((x - .06, y - .29, q*(self.d - .02)), (x + .06, y - .22, q*(self.d + over*.55)), "beam")]
            if over > .5:                                                              # ściąg, wieszak i miecze
                h = min(1.5, self.slope*self.w*.42)
                x, z, y = h/self.slope, q*(self.rz - .16), self.ridge - .22 - h
                out += [self.brick((-x - .05, y - .07, z - .05), (x + .05, y + .07, z + .05), "beam"), self.brick((-.06, y - .35, z - .06), (.06, self.ridge - .2, z + .06), "beam")]
                out += [self.tube([(s*x*.62, y, z), (s*.04, y + h*.62, z)], .05, "beam", 4) for s in (1, -1)]
        return out

    def chimney(self):
        if "chimney" not in self.b:
            return []
        lo, hi = self.b["chimney_cap"][0][1:]
        x, z, y = (lo[0] + hi[0])/2, (lo[2] + hi[2])/2, hi[1]
        out = [self.lathe([(0, .02), (.10, .02), (.10, .26), (.13, .27), (.13, 0)][::-1], "tile" if k else "soot", (x + dx, y, z), "y", 9) for k, dx in enumerate((-.2, .2))]
        base = self.b["chimney"][0]
        y0 = self.y_roof(base[2][0])
        out.append(self.brick((base[1][0] - .05, y0 - .05, base[1][2] - .05), (base[2][0] + .05, y0 + .16, base[2][2] + .05), "zinc"))
        return out + self.aerial(x, z + .42, lo[1] - .9)

    def aerial(self, x, z, y):
        """Antena telewizyjna z lat 70.: maszt, dwa pasma."""
        if self.kit == "farm" and self.no == 1:
            return []
        a = self.dice.uniform(0, 2*np.pi)
        d, e = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
        top = y + 3.0
        out = [self.tube([(x, y, z), (x, top, z)], .020, "zinc", 5)]
        for h, long, n, w in ((top - .08, 1.5, 8, .16), (top - .75, 1.3, 4, .58)):
            c = np.array([x, h, z])
            out.append(self.tube([c - d*long*.45, c + d*long*.55], .012, "zinc", 4))
            out += [self.tube([c + d*long*(k/(n - 1) - .45) - e*w*(1.15 - .3*k/n), c + d*long*(k/(n - 1) - .45) + e*w*(1.15 - .3*k/n)], .006, "zinc", 3) for k in range(n)]
        return out

    # ---------------------------------------------------------------- ściany
    def openings(self):
        """(ściana, u0, u1, y0, y1, okiennice, drewniana ściana, głębokość szyby)."""
        for name, parts in self.b.items():
            m = re.match(r"wframe_(\d+)_", name)
            if not m:
                continue
            lo, hi = parts[0][1], parts[0][2]
            thin = 0 if hi[0] - lo[0] < hi[2] - lo[2] else 2
            f = ("l" if lo[0] > 0 else "r") if thin == 0 else ("f" if lo[2] > 0 else "a")
            u = 2 if thin == 0 else 0
            glass = self.b[name.replace("wframe", "win")][0]
            pane = max(abs(glass[1][thin]), abs(glass[2][thin])) - (self.w if thin == 0 else self.d)
            yield f, lo[u], hi[u], lo[1], hi[1], len(parts) > 1, self.b[f"wall_{m[1]}"][0][0].startswith("wood"), pane, glass

    def windows(self):
        out = []
        for f, u0, u1, y0, y1, shutters, timber, pane, glass in self.openings():
            k = 2 if f in "lr" else 0
            g0, g1, h0, h1, c = glass[1][k], glass[2][k], glass[1][1], glass[2][1], (u0 + u1)/2
            bar = lambda a, b, p, q: self.slab(f, a, b, p, q, pane - .01, pane + .035, "white")
            out += [bar(c - .035, c + .035, h0, h1), bar(g0, g1, h0 + (h1 - h0)*.66, h0 + (h1 - h0)*.66 + .05), bar(g0, g0 + .045, h0, h1), bar(g1 - .045, g1, h0, h1), bar(g0, g1, h1 - .045, h1), bar(g0, g1, h0, h0 + .045)]
            out.append(self.slab(f, u0 - .04, u1 + .04, y0 - .05, y0 + .02, 0, .20, "stone" if not timber else "beam"))
            if self.kit == "church":
                out += self.arch(f, c, u0, u1, y0, y1)
            elif not timber and not shutters:
                out += self.border(f, u0, u1, y0, y1, .13, .016, self.band)
            elif not timber:
                out.append(self.slab(f, u0 - .55, u1 + .55, y1 + .02, y1 + .13, 0, .016, self.band))
            if self.kit in ("house", "cottage", "inn", "farm", "shop") and y0 > 2.5 and f in "fl" and not (f == "f" and "balcony_floor" in self.b and y0 < 5) and self.dice.random() < .75:
                out += self.flowers(f, c, y0 - .02, .92, .13)
        return out

    def arch(self, f, c, u0, u1, y0, y1):
        """Opaska z łukiem nad prostokątnym otworem i ślepy tympanon."""
        r = (u1 - u0)/2
        a = np.linspace(0, np.pi, 11)
        out = [self.slab(f, u0 - .16, u0, y0 - .16, y1, 0, .02, self.band), self.slab(f, u1, u1 + .16, y0 - .16, y1, 0, .02, self.band), self.slab(f, u0, u1, y0 - .16, y0 - .05, 0, .02, self.band)]
        for t0, t1 in zip(a[:-1], a[1:]):
            q = [(c + R*np.cos(t), y1 + R*np.sin(t)) for R, t in ((r, t0), (r + .16, t0), (r + .16, t1), (r, t1))]
            out += [self.prism(f, q, .02, self.band), self.prism(f, [(c, y1), q[0], q[3]], .012, "grey")]
        return out + [self.slab(f, c - .02, c + .02, y1, y1 + r, .012, .03, "white")]

    def prism(self, f, poly, out, m):
        """Płaska płytka o dowolnym wypukłym obrysie."""
        p = np.array(poly)
        if np.sum(p[:, 0]*np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1)*p[:, 1]) < 0:
            p = p[::-1]
        if f in "al":
            p = p[::-1]
        rows = [[self.spot(f, u, y, o) for u, y in [*p, p[0]]] for o in (0., out)]
        return self.loft(rows, m)

    def flowers(self, f, c, y, w, out):
        """Skrzynka z pelargoniami."""
        got = [self.slab(f, c - w/2, c + w/2, y - .16, y + .02, out, out + .19, "box")]
        kind = "bloom" if self.dice.random() < .7 else "bloom2"
        for k in range(int(w/.105)):
            u = c - w/2 + .06 + k*.105
            for m, r, dy, do in (("leaf", self.dice.uniform(.07, .11), .05, .08), (kind, self.dice.uniform(.035, .06), self.dice.uniform(-.06, .17), self.dice.uniform(.12, .22))):
                p = np.array(self.spot(f, u + self.dice.uniform(-.03, .03), y + dy, out + do))
                got.append(self.gem(p, r, m))
        return got

    def gem(self, p, r, m):
        from forge.mesh import Mesh
        v = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])*[r, r*.8, r] + p
        t = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        z = np.zeros(8, int)
        return Mesh(v, t, z, z.copy(), [m], ["body"])

    def balcony(self):
        if "balcony_rail" not in self.b:
            return []
        lo, hi = self.b["balcony_rail"][0][1:]
        out, n = [], max(2, int((hi[0] - lo[0])/1.9))
        for k in range(n):
            if self.dice.random() < .8:
                out += self.flowers("f", lo[0] + (hi[0] - lo[0])*(k + .5)/n, hi[1] + .02, 1.25, hi[2] - self.d)
        floor = self.b["balcony_floor"][0]                                             # wsporniki pod balkonem
        for x in np.linspace(floor[1][0] + .2, floor[2][0] - .2, max(3, n + 1)):
            if abs(x) > .85:
                y = floor[1][1]
                out += [self.brick((x - .06, y - .16, self.d - .02), (x + .06, y, floor[2][2] - .05), "beam"), self.tube([(x, y - .62, self.d + .02), (x, y - .12, self.d + .62)], .05, "beam", 4)]
        return out

    def corners(self, high=None):
        """Malowane narożniki i gzymsy."""
        out, h, k = [], .34, 0
        y = .36
        while y + h < (high or min(self.top - .1, self.y_roof(self.w) - .28)):
            w = .46 if k % 2 else .30
            for f, e in (("f", self.w), ("a", self.w), ("l", self.d), ("r", self.d)):
                q = w if f in "fa" else .76 - w
                out += [self.slab(f, s*(e + .016), s*(e - q), y, y + h - .03, 0, .016, self.band) for s in (1, -1)]
            y, k = y + h, k + 1
        return out

    def belt(self, y, h=.13, o=.05):
        low = min(y, self.y_roof(self.w) - .30 - h)                                    # boczne gzymsy muszą się zmieścić pod okapem
        wide = min(self.w, (self.ridge - y - h - .24)/self.slope - o)                    # a szczytowe skończyć przed połacią
        return [self.slab(f, -e - o, e + o, q, q + h, 0, o, self.band) for f, e, q in (("f", wide, y), ("a", wide, y), ("l", self.d, low), ("r", self.d, low))]

    def shut(self, f, c, y, w=1.0, h=1.25, m="green"):
        """Zamknięte okiennice na strychu."""
        out = self.border(f, c - w/2, c + w/2, y, y + h, .11, .016, self.band)
        for s in (1, -1):
            out += [self.slab(f, c + s*.012, c + s*w/2, y, y + h, 0, .045, m)] + [self.slab(f, c + s*.05, c + s*(w/2 - .04), y + h*k, y + h*k + .07, .045, .065, m) for k in (.14, .80)]
        return out

    def canopy(self):
        """Daszek na zastrzałach nad drzwiami wejściowymi."""
        lo, hi = self.b["doorframe_1"][0][1:]
        c, w, y, z = (lo[0] + hi[0])/2, 1.35, 3.02, self.d
        out = [self.loft([[(c + s*w, y - .06, z + .0), (c + s*w, y - .22, z + 1.15), (c + s*w, y - .16, z + 1.17), (c + s*w, y + .16, z), (c + s*w, y - .06, z)] for s in (-1, 1)], "tile")]
        for s in (1, -1):
            x = c + s*(w - .12)
            out += [self.brick((x - .05, y - .75, z), (x + .05, y, z + .10), "beam"), self.tube([(x, y - .70, z + .06), (x, y - .22, z + .95)], .045, "beam", 4), self.brick((x - .05, y - .27, z + .05), (x + .05, y - .17, z + 1.05), "beam")]
        return out

    def dial(self, f, c, y, r, out):
        """Tarcza zegara: kreski godzin i dwie wskazówki."""
        a = np.linspace(0, 2*np.pi, 21)[:-1]
        got = [self.prism(f, [(c + (r + .07)*np.cos(t), y + (r + .07)*np.sin(t)) for t in a], out, "gold"), self.prism(f, [(c + r*np.cos(t), y + r*np.sin(t)) for t in a], out + .012, "dial")]
        def hand(t, r0, r1, w):
            d, e = np.array([np.sin(t), np.cos(t)]), np.array([np.cos(t), -np.sin(t)])
            return self.prism(f, [d*r0 + e*w + [c, y], d*r1 + e*w + [c, y], d*r1 - e*w + [c, y], d*r0 - e*w + [c, y]], out + .022, "gold")
        return got + [hand(t, r*.78, r*.94, .02) for t in np.arange(12)*np.pi/6] + [hand(np.radians(162), -.08, r*.50, .028), hand(np.radians(144), -.10, r*.82, .020)]   # 5:24, świt ostrzału

    def gate(self, f, c, w, h):
        """Wrota stodoły na zawiasach pasowych."""
        out = []
        for s in (1, -1):
            u = lambda t: c + s*(.015 + t*(w/2 - .015))
            out += [self.slab(f, u(k/5) + s*.008, u((k + 1)/5) - s*.008, .25, .25 + h, 0, .05, "plank") for k in range(5)]
            out += [self.slab(f, u(.04), u(.96), .25 + h*q, .25 + h*q + .13, .05, .085, "beam") for q in (.12, .80)]
            a, b = np.array(self.spot(f, u(.08), .25 + h*.18, .065)), np.array(self.spot(f, u(.92), .25 + h*.82, .065))
            out += [self.tube([a, b], .055, "beam", 4), self.slab(f, u(.45), u(1.03), .25 + h*.84, .25 + h*.84 + .035, .085, .095, "iron")]
        return out + self.border(f, c - w/2, c + w/2, .25, .25 + h, .14, .07, "beam")

    # ---------------------------------------------------------------- drobiazgi przy ścianach
    def bicycle(self, f, u, m, s=1):
        """Rower damski lub męski oparty o ścianę."""
        q = lambda a, y: np.array(self.spot(f, u + s*a, y, .34 - .24*y))
        out, r = [], .335
        t = np.linspace(0, 2*np.pi, 19)
        for c in (-.52, .52):
            out += [self.tube([q(c + r*np.cos(a), r + r*np.sin(a)) for a in t], .017, "black", 5)] + [self.tube([q(c + .32*np.cos(a), r + .32*np.sin(a)), q(c - .32*np.cos(a), r - .32*np.sin(a))], .003, "chrome", 3) for a in np.arange(5)*np.pi/5]
        crank, seat, head, low = (-.06, .29), (-.22, .80), (.33, .84), (.36, .72)
        for a, b, w in (((-.52, r), crank, .010), ((-.52, r), seat, .009), (crank, seat, .014), (crank, low, .015), ((-.19, .72), head, .014) if m != "red" else ((-.14, .52), low, .014), (low, (.52, r), .012), (head, low, .017), (seat, (-.24, .92), .012), (head, (.31, .98), .012)):
            out.append(self.tube([q(*a), q(*b)], w, "chrome" if b in ((-.24, .92), (.31, .98)) else m, 5))
        bar = q(.31, .98)
        n = np.array(self.spot(f, 0, 0, 1.)) - np.array(self.spot(f, 0, 0, 0.))
        out += [self.tube([bar - n*.24 + (q(-.14, 0) - q(0, 0)), bar - n*.14, bar + n*.14, bar + n*.24 + (q(-.14, 0) - q(0, 0))], .011, "chrome", 5), self.gem(q(-.25, .95), .12, "black")]
        return out + [self.tube([q(-.86, .60), q(-.34, .62)], .010, "black", 4), self.gem(q(.44, .82), .055, "chrome")]

    def mailbox(self, f, u):
        """Żółta skrzynka Bundespost."""
        return [self.slab(f, u - .22, u + .22, 1.02, 1.62, 0, .22, "post"), self.slab(f, u - .24, u + .24, 1.62, 1.66, 0, .25, "post"), self.slab(f, u - .17, u + .17, 1.50, 1.545, .22, .235, "black"), self.slab(f, u - .13, u + .13, 1.16, 1.36, .22, .228, "white"), self.slab(f, u - .10, u + .10, 1.40, 1.455, .22, .229, "black")]

    def phone_box(self, f, u, o=.35):
        """Żółta budka telefoniczna: słupki, szyby, cokół, aparat."""
        a, b, c, d = u - .46, u + .46, o, o + .92
        out = [self.slab(f, a - .03, b + .03, .0, .12, c - .03, d + .03, "grey"), self.slab(f, a - .02, b + .02, 2.12, 2.36, c - .02, d + .02, "post"), self.slab(f, a + .08, b - .08, 2.17, 2.31, d + .02, d + .03, "black")]
        for x in (a, b - .06):
            for z in (c, d - .06):
                out.append(self.slab(f, x, x + .06, .12, 2.12, z, z + .06, "post"))
        for y in (.12, .74, 1.42):
            out += [self.slab(f, a, b, y, y + .05, z, z + .05, "post") for z in (c, d - .05)] + [self.slab(f, x, x + .05, y, y + .05, c, d, "post") for x in (a, b - .05)]
        out += [self.slab(f, a + .02, b - .02, .15, .74, c + .02, c + .03, "post"), self.slab(f, a + .02, b - .02, .2, 2.12, c + .02, c + .03, "glass"), self.slab(f, a + .02, a + .03, .2, 2.12, c, d, "glass"), self.slab(f, b - .03, b - .02, .2, 2.12, c, d, "glass")]
        return out + [self.slab(f, u - .16, u + .16, 1.05, 1.62, c + .05, c + .24, "iron")]

    def firewood(self, f, u0, u1, h=1.25):
        """Polana ułożone pod okapem, czołami na zewnątrz."""
        out = [self.slab(f, u0, u1, .06, h - .06, .06, .40, "log")]
        for i, y in enumerate(np.arange(.12, h, .135)):
            for u in np.arange(u0 + .07 + (i % 2)*.07, u1 - .03, .14):
                r = self.dice.uniform(.055, .072)
                a = self.dice.uniform(0, 2) + np.arange(5)*2*np.pi/5
                p = [(u + r*np.cos(t), y + r*np.sin(t)) for t in a]
                out.append(self.prism(f, p, .44 + self.dice.uniform(-.02, .04), "cut" if self.dice.random() < .7 else "log"))
        return out + [self.slab(f, u, u + .07, 0, h + .12, .10, .17, "beam") for u in (u0 - .07, u1)]

    def bench(self, f, u):
        out = [self.slab(f, u - .75, u + .75, .43, .47, .12, .46, "plank"), self.slab(f, u - .75, u + .75, .66, .84, .06, .09, "plank")]
        return out + [self.slab(f, u + s*.55 - .04, u + s*.55 + .04, 0, .43, .14, .44, "beam") for s in (1, -1)] + [self.slab(f, u + s*.55 - .04, u + s*.55 + .04, .3, .86, .03, .07, "beam") for s in (1, -1)]

    def belongings(self):
        """Co stoi przy której ścianie; wolne miejsca liczone od narożników, drzwi są na środku frontu."""
        w, d, no = self.w, self.d, self.no
        kit = self.kit
        if kit == "shop":
            return self.mailbox("f", 1.45) + self.bicycle("f", -1.9, "blue") + self.phone_box("f", w - .7)
        if kit == "inn":
            return self.bench("f", -1.9) + self.bench("f", 4.9) + self.bicycle("l", .6, "red")
        if kit == "school":
            return self.bicycle("f", 5.2, "blue") + self.bicycle("f", 6.1, "red", -1) + self.bicycle("f", 7.4, "green") + self.bench("f", -2.4)
        if kit == "office":
            return self.mailbox("f", 1.6)
        if kit == "farm":
            return self.firewood("r", -d + 1.0, -d + 3.6) + self.bench("f", (-1.7, 1.75, -1.8)[no]) + (self.bicycle("l", 0, "green") if no == 1 else [])
        if kit == "cottage":
            return self.firewood(("l", "r", "l", "r")[no], -.9, .75, 1.1) + (self.bicycle("f", w - 1.0, "red") if no == 1 else self.bench("f", 1.6) if no in (0, 3) else [])
        if kit == "house":
            return [self.bicycle("f", w - 1.1, "blue"), self.firewood("r", d*.02 - .7, d*.02 + 1.2), self.bench("f", -1.75), self.bicycle("l", 1.6, "red") + self.bench("f", 1.75)][no]
        return []

    # ---------------------------------------------------------------- całość
    def church(self):
        t = self.b["tower"][0]
        self_w, self_d = self.w, self.d
        out = self.corners() + self.belt(self.top - .16, .16, .07)
        lo, hi = self.b["doorframe_1"][0][1:]
        out += self.arch("f", (lo[0] + hi[0])/2, lo[0], hi[0], .2, hi[1])
        c, r = 0., .62                                                                 # malowana rozeta wokół okna strychu
        g = self.b[[k for k in self.b if k.startswith("gwinf_0_") and self.b[k][0][1][2] > 0][0]][0]
        y = (g[1][1] + g[2][1])/2
        a = np.linspace(0, 2*np.pi, 21)
        out += [self.prism("f", [(R*np.cos(q), y + R*np.sin(q)) for R, q in ((r, p0), (r + .15, p0), (r + .15, p1), (r, p1))], .02, self.band) for p0, p1 in zip(a[:-1], a[1:])]
        # wieża: zegary po bokach, żaluzje dzwonnicy z łukiem, narożniki i kula pod krzyżem
        mid = (t[1] + t[2])/2
        half = (t[2] - t[1])/2
        self.w, self.d = half[0], half[2]
        base = self.ridge + .15
        high = t[2][1]
        lou = self.b["louver_1"][0]
        lc = (lou[1][1] + lou[2][1])/2
        up = []
        for f in "lr" if lou[2][0] - lou[1][0] > lou[2][2] - lou[1][2] else "fa":      # zegary tam, gdzie nie ma dzwonnicy
            up += self.dial(f, 0, high - .92, .62, .03)
        for f in "fa" if lou[2][0] - lou[1][0] > lou[2][2] - lou[1][2] else "lr":
            up += [self.slab(f, -.34, .34, lc - .6 + k*.15, lc - .6 + k*.15 + .10, 0, .06, "beam") for k in range(8)]
        self.band, keep = "lime", self.band
        yy, k = base, 0
        while yy < high - .3:
            q = .36 if k % 2 else .24
            up += [self.slab(f, s*(e + .012), s*(e - q), yy, yy + .27, 0, .014, "ochre") for f, e in (("f", self.w), ("a", self.w), ("l", self.d), ("r", self.d)) for s in (1, -1)]
            yy, k = yy + .3, k + 1
        self.band = keep
        self.w, self.d = self_w, self_d
        out += [self.placed(m, (mid[0], 0, mid[2])) for m in up]
        top = self.b["cross_upright"][0]
        return out + [self.lathe([(0, -.17), (.10, -.14), (.165, -.05), (.165, .05), (.10, .14), (0, .17)], "gold", ((top[1][0] + top[2][0])/2, top[1][1] + .06, (top[1][2] + top[2][2])/2), "y", 12)]

    def parts(self):
        kit = self.kit
        out = self.gutters() + self.ridge_tiles() + self.windows()
        if kit in ("house", "cottage", "farm", "inn", "shop", "school", "hall", "office"):
            out += self.purlins() + self.chimney() + self.balcony()
        if self.tiled and kit not in ("church", "barn"):
            out += self.snow_guard()
        if kit in ("inn", "school", "hall", "shop"):
            out += self.corners() + self.belt(self.top - .02)
        if kit in ("school", "hall", "inn"):
            out += self.belt(self.b["wall_5"][0][1][1] - .06) if kit != "inn" else []
            for f in "fa" if kit != "inn" else "":
                for x in (-.36, -.16, .16, .36):
                    out += self.shut(f, x*self.w, self.top + .55 + (1.6 if abs(x) < .2 else 0), m="green" if kit == "school" else "beam")
        out += self.belongings()
        if kit in ("school", "hall", "office") and not self.signed:
            out += self.canopy()
        if kit == "school":
            out += self.dial("f", 0, self.top + 4.6 if self.ridge - self.top > 6 else self.top + 1.5, .55, .03)
        if kit == "church":
            out += self.church()
        if kit == "barn":
            out += self.purlins() + self.gate("a", 0, 3.4, 3.1) + self.gate("l", self.d*.35, 3.2, 2.9)
        return out


def make(asset):
    return lambda far: None if far else House(asset)


PROPS = {f"{a}__wystroj": make(a) for a in sorted({b["asset"] for b in WORLD["buildings"]})}
