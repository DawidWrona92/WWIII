"""Samochód osobowy lub furgon z przekrojów w decymetrach: `u` od przodu zderzaka do tyłu, `y` od ziemi, szerokości połówkowe w metrach."""
import copy

import numpy as np
from helicopter import Helicopter
from replica_shell import Shell, skin


class Car(Helicopter):
    CREASE, DUST_TO, TWO_SIDED = 24, .9, ("paint", "glass", "liner")
    LENGTH, SOFT = 40., (.3, .6, .22, .3)
    WHEELS, RADIUS, TRACK, TYRE = (7.8, 32.6), .30, .70, .175
    ARCH = (3.0, 3.55)                                                                 # wysokość środka i promień nadkola
    MATERIALS = {**Helicopter.MATERIALS, "paint": dict(color=(150, 60, 44), rough=.42, metal=.0, dust=.30), "glass": dict(color=(30, 38, 38), rough=.08, alpha=.46, dust=.06), "rubber": dict(color=(20, 20, 20), rough=.85, dust=.35),
                 "chrome": dict(color=(168, 168, 164), rough=.25, metal=.85, dust=.2), "rim": dict(color=(150, 150, 146), rough=.45, metal=.5, dust=.3), "lens": dict(color=(212, 216, 208), rough=.12, dust=.12), "amber": dict(color=(196, 96, 20), rough=.3, dust=.12),
                 "tail": dict(color=(140, 18, 16), rough=.3, dust=.15), "plate": dict(color=(206, 206, 198), rough=.6, dust=.25), "trim": dict(color=(74, 62, 50), rough=.95, dust=.1), "tyre": dict(color=(26, 26, 26), rough=.95, dust=.35), "dark": dict(color=(12, 12, 12), rough=.9, dust=.1)}

    def __init__(self, far=False, color=None, van=False):
        self.far, self.van = far, van
        if color:
            self.MATERIALS = {**self.MATERIALS, "paint": {**self.MATERIALS["paint"], "color": color}}
        if far:                                                                        # z daleka wszystko w jednej powierzchni
            self.TWO_SIDED = ()
            self.MATERIALS = {k: {**m, "rough": .6, "metal": 0., "alpha": 1.} for k, m in self.MATERIALS.items()}

    def z(self, u):
        return (self.LENGTH/2 - u)/10

    def at(self, u, y):
        return self.z(u), y/10

    # ---------------------------------------------------------------- nadwozie
    def shell(self):
        """ROWS: (u, spód, wsk próg, wsk środek, y środka, wsk pas, y pasa, wsk góra, y góry, wierzch, wygięcie w planie)."""
        rows = []
        for u, bot, ws, wm, ym, wb, yb, wt, yt, top, bow in self.ROWS:
            h = np.array(self.half([(0, bot/10), (ws, bot/10), (wm, ym/10), (wb, yb/10), (wt, yt/10), (0, top/10)], self.SOFT, 2 if self.far else 4))
            a, b = h[-2], h[-1]                                                        # dach i maska: kilka punktów w poprzek, lekko wypukłe
            mid = [(a[0]*(1 - t), a[1] + (b[1] - a[1])*(1 - (1 - t)**2)) for t in ((.5,) if self.far else (.3, .62))]
            low = [(h[1][0]*t, h[1][1]) for t in (.5,)]
            h = np.vstack([h[:1], low, h[1:-1], mid, h[-1:]])
            ring = np.vstack([h, h[-2:0:-1]*[-1, 1]])
            rows.append([(x, y, self.z(u + bow*(x/.75)**2)) for x, y in ring])
        cap = lambda r: [(0, (r[1] + r[9])/20, self.z(r[0]))]*len(rows[0])
        rows = [cap(self.ROWS[0])] + rows + [cap(self.ROWS[-1])]
        return skin(rows, "paint", close=True)

    def raw(self, shell, material=None):
        """Siatka bez gotowych normalnych: eksport zostawi ostre przetłoczenia."""
        m = shell.mesh(material)
        m.fixed = False
        return m

    def arches(self, shell, edge):
        out, (cy, r) = [], self.ARCH
        for u in self.WHEELS:
            c = np.array(self.at(u, cy))
            a = np.linspace(0, 2*np.pi, 14 if self.far else 26, endpoint=False)
            ring = [tuple(c + r/10*np.array([np.cos(t), np.sin(t)])) for t in a]
            for way, s in (("l", 1), ("r", -1)):
                shell.take(way, ring)
                if not self.far:
                    b = np.linspace(-.12, np.pi + .12, 20)
                    out.append(edge.line(way, [tuple(c + (r/10 + .008)*np.array([np.cos(t), np.sin(t)])) for t in b], .022, self.LIP, .006, .08))
                cup = [(0, .44), (r/10 + .03, .44), (r/10 + .03, self.TRACK + .02), (r/10 + .02, self.TRACK + .02), (r/10 + .02, .45), (0, .45)]
                m = self.lathe([(p, s*x) for p, x in cup][::s], "dark", (0, cy/10, self.z(u)), "x", 14 if self.far else 24)
                out.append(self.cut(m, (0, self.ROWS[len(self.ROWS)//2][1]/10 + .01, 0), (0, 1, 0)))
        return out
    LIP = "paint"

    def windows(self, shell, edge):
        out = []
        for way, poly, r in self.WINDOWS:
            poly = [((q[0], q[1]/10) if way in "fa" else self.at(*q)) for q in poly]
            poly = self.round_corners(poly, r, 2 if self.far else 4)
            for w in ("lr" if way == "s" else way):
                out.append(self.raw(shell.take(w, poly), "glass"))
                if not self.far:
                    out.append(edge.line(w, poly, self.SEAL, "rubber", .004, .10, True))
        return out
    SEAL = .030

    # ---------------------------------------------------------------- koła, zderzaki, lampy
    def cap(self, s, at, r):
        """Stalowa felga z kołpakiem; `s` = strona."""
        x = s*self.TYRE/2
        n = 12 if self.far else 24
        return [self.lathe([(p, x*q) for p, q in ((0, .98), (r*.34, .98), (r*.42, .82), (r*.84, .66), (r*.94, .90), (r*1.02, .92), (r*1.02, .5), (0, .5))][::s], "rim", at, "x", n)]

    def wheels(self):
        out, r = [], self.RADIUS
        for u in self.WHEELS:
            for s in (1, -1):
                at, h, q = (s*self.TRACK, r, self.z(u)), self.TYRE/2, r*.64
                tyre = [(q, -h*.8), (r*.78, -h), (r*.93, -h*.95), (r, -h*.72), (r, h*.72), (r*.93, h*.95), (r*.78, h), (q, h*.8), (q, -h*.8)]
                out += [self.lathe(tyre, "tyre", at, "x", 14 if self.far else 28)] + self.cap(s, at, q)
                if not self.far:
                    out += [self.lathe([(r + .001, k*h), (r + .001, k*h + .012)][::-1] + [(r - .012, k*h), (r + .001, k*h)], "dark", at, "x", 24) for k in ()]
        return out

    def bumper(self, front, y0, y1, w, reach, wrap, material, bow=.4, thick=.10, strip=None):
        """Zderzak: czoło w `reach` dm od przodu (albo tyłu), boki zawinięte na `wrap` dm."""
        side = 1 if front else -1
        end = 0. if front else self.LENGTH
        t = np.linspace(-1, 1, 5 if self.far else 9)
        path = [(x*w, end + side*(reach + bow*x*x)) for x in t]
        path = [(-w - .035, end + side*wrap)] + [(-w - .02, end + side*(reach + bow + .8))] + path + [(w + .02, end + side*(reach + bow + .8)), (w + .035, end + side*wrap)]
        def ring(d0, d1, a, b, m):
            rows = []
            for i, (x, u) in enumerate(path):
                p, q = np.array(path[max(i - 1, 0)]), np.array(path[min(i + 1, len(path) - 1)])
                way = np.array([q[0] - p[0], -(q[1] - p[1])/10])
                n = np.array([-way[1], way[0]])/np.linalg.norm(way)*side                 # na zewnątrz
                o = np.array([x, self.z(u)])
                f = lambda d, y: (o[0] - n[0]*d, y/10, o[1] - n[1]*d)
                rows.append([f(d1, a), f(d0 + .015, a), f(d0, a + .25*(b - a)), f(d0, b - .25*(b - a)), f(d0 + .015, b), f(d1, b), f(d1, a)])
            return self.loft(rows if front else rows[::-1], m)
        out = [ring(0, thick, y0, y1, material)]
        if strip and not self.far:
            out.append(ring(-.006, .03, y0 + .35*(y1 - y0), y0 + .65*(y1 - y0), strip))
        return out

    def lamp(self, s, x, y, u, r, ring="chrome", glass="lens"):
        n = 10 if self.far else 20
        return [self.lathe([(0, .02), (r*.55, .017), (r, .0), (r, -.05), (0, -.05)][::-1], glass, (s*x, y/10, self.z(u)), "z", n)] + ([] if self.far else [self.lathe([(r*.98, .008), (r*1.12, .004), (r*1.14, -.03), (r*.98, -.03), (r*.98, .008)][::-1], ring, (s*x, y/10, self.z(u)), "z", n)])

    def panel(self, edge, way, box, material, lift=.004, r=.012):
        """Łata w prostokącie (x0, x1, y0, y1) na przodzie/tyle albo (u0, u1, y0, y1) na boku."""
        x0, x1, y0, y1 = box
        q = [(x0, y0/10), (x1, y0/10), (x1, y1/10), (x0, y1/10)] if way in "fa" else [self.at(x0, y0), self.at(x1, y0), self.at(x1, y1), self.at(x0, y1)]
        return edge.patch(way, q if self.far else self.round_corners(q, r, 3), material, lift)

    def number(self, edge, way, y, text, s=1):
        """Tablica niemiecka 520 x 110 mm."""
        out = [self.panel(edge, way, (-.26, .26, y - .55, y + .55), "plate", .012)]
        return out if self.far else out + edge.text(way, text, (0, y/10), .072, "ink", stroke=.15, lift=.016)

    def plate(self, y, u, text):
        """Tablica na zderzaku: płytka przed czołem, litery jak na poszyciu."""
        z = self.z(u)
        out = [self.box((0, y/10, z), (.52, .11, .008), "plate", bevel=.002)]
        if self.far:
            return out
        q = np.array([(-.26, y/10 - .055, z), (.26, y/10 - .055, z), (.26, y/10 + .055, z), (-.26, y/10 + .055, z)])
        return out + Shell(q, [[0, 1, 2], [0, 2, 3]]).text("f", text, (0, y/10), .072, "ink", stroke=.15, lift=.006)

    def lines(self, edge, way, *paths, w=.007):
        return [] if self.far else [edge.line(q, [self.at(*p) for p in path], w) for path in paths for q in way]

    def handles(self, *at):
        out = []
        for u, y, x in at if not self.far else ():
            out += self.both(self.box((x + .012, y/10, self.z(u)), (.022, .022, .15), self.TRIM, bevel=.006))
        return out
    TRIM = "chrome"

    def mirror(self, u, y, x, sides=(1,), m="rubber"):
        out = []
        for s in sides if not self.far else ():
            out += [self.box((s*(x + .105), y/10, self.z(u)), (.17, .115, .07), m, (0, -s*12, 0), .02), self.box((s*(x + .105), y/10, self.z(u) - .037), (.14, .09, .004), "chrome", (0, -s*12, 0), .002), self.tube([(s*(x - .02), y/10 - .04, self.z(u) + .03), (s*(x + .05), y/10 - .02, self.z(u) + .01)], .012, m, 6)]
        return out

    # ---------------------------------------------------------------- wnętrze
    def inside_parts(self, front, rear, seat_y=4.6, w=.56, bench=True):
        """Podłoga, deska, kierownica, dwa fotele i tylna kanapa."""
        if self.far:
            return []
        lo, hi = self.ROWS[len(self.ROWS)//2][1]/10 + .06, self.CABIN
        out = [self.box((0, lo, self.z(sum(hi)/2)), (2*w + .10, .03, (hi[1] - hi[0])/10), "trim", bevel=.004), self.box((0, .80, self.z(front - 6.6)), (2*w + .10, .20, .30), "dark", bevel=.05)]
        for s in (1, -1):
            at = np.array([s*.33, seat_y/10, self.z(front)])
            out += [self.box(at, (.48, .14, .48), "trim", (4, 0, 0), .05), self.box(at + [0, .34, -.27], (.46, .56, .13), "trim", (-14, 0, 0), .05), self.box(at + [0, .70, -.36], (.24, .16, .09), "trim", (-14, 0, 0), .04), self.box(at + [0, -.14, 0], (.36, .16, .40), "dark", bevel=.02)]
        if bench:
            out += [self.box((0, seat_y/10 + .02, self.z(rear)), (2*w - .04, .16, .48), "trim", (4, 0, 0), .05), self.box((0, seat_y/10 + .34, self.z(rear) - .28), (2*w - .04, .54, .14), "trim", (-16, 0, 0), .05)]
        c = np.array([.33, .86, self.z(front - 4.0)])
        a = np.linspace(0, 2*np.pi, 17)
        rim = np.column_stack([.185*np.cos(a), .185*np.sin(a)*.90, .185*np.sin(a)*.44]) + c
        return out + [self.tube(rim, .013, "dark", 6), self.tube([c, c + [0, -.14, .28]], .018, "dark", 6), self.tube([c + [-.17, 0, 0], c, c + [.17, 0, 0]], .014, "dark", 5)]

    def parts(self):
        shell = self.shell()
        edge = copy.deepcopy(shell)
        out = self.arches(shell, edge) + self.windows(shell, edge) + self.wheels() + self.dress(edge)
        return out + [self.raw(shell)]
