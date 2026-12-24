"""Ferguson TE20 z rysunku w czterech rzutach (źródła w cars.json); piksele rysunku 1400 px: (u, v) boku i (x, v) przodu."""
import numpy as np
from car import Car
from replica_shell import skin

K = .0039


class Tractor(Car):
    MATERIALS = {**Car.MATERIALS, "paint": dict(color=(112, 114, 110), rough=.62, metal=.0, dust=.55), "rust": dict(color=(96, 62, 42), rough=.9, dust=.3)}
    CREASE = 32

    @staticmethod
    def p(u, v, x=0.):
        return (x, (372 - v)*K, (387 - u)*K)

    def wheel(self, u, r, x, w, rim, lugs):
        out = []
        for s in (1, -1):
            at, h, n = (s*x, r - (.018 if lugs else 0), (387 - u)*K), w/2, 16 if self.far else 34
            q = r - (.035 if lugs else 0)
            tyre = [(rim, -h*.7), (rim + .3*(q - rim), -h), (q*.95, -h*.96), (q, -h*.6), (q, h*.6), (q*.95, h*.96), (rim + .3*(q - rim), h), (rim, h*.7), (rim, -h*.7)]
            disc = [(0, s*h*.35), (rim*.30, s*h*.35), (rim*.36, s*h*.15), (rim*.80, s*h*.05), (rim*.92, s*h*.62), (rim*1.03, s*h*.72), (rim*1.03, -s*h*.7), (0, -s*h*.2)]
            out += [self.lathe(tyre, "tyre", at, "x", n), self.lathe(disc[::s], "paint", at, "x", n), self.lathe([(0, s*h*.75), (rim*.16, s*h*.7), (rim*.18, s*h*.3), (0, s*h*.3)][::s], "paint", at, "x", 12)]
            if self.far:
                continue
            if lugs:                                                                   # jodełka: po dwa ukośne klocki
                for k in range(21):
                    for d in (1, -1):
                        a = 2*np.pi*(k + (.5 if d > 0 else 0))/21
                        ring = lambda t, x0, up: [(at[0] + x0 + c*.0, at[1] + up*np.cos(t + c), at[2] + up*np.sin(t + c)) for c in (-.030, .030)]
                        a0, a1, xo = a, a + .20, d*h*.94
                        lo, hi = q - .012, q + .035
                        P = [*ring(a0, d*.004, lo), *ring(a0, d*.004, hi)[::-1]], [*ring(a1, xo, lo - .03), *ring(a1, xo, hi - .03)[::-1]]
                        rows = [r + r[:1] for r in P]
                        out.append(self.loft(rows if d > 0 else rows[::-1], "tyre"))
            else:
                out += [self.lathe([(q - .002, c - .012), (q + .010, c - .010), (q + .010, c + .010), (q - .002, c + .012)], "tyre", at, "x", 30) for c in (-h*.45, 0, h*.45)]
            out += [self.lathe([(0, s*.012), (.014, s*.012), (.014, 0), (0, 0)][::s], "steel", (at[0] + s*h*.38, at[1] + rim*.25*np.cos(t), at[2] + rim*.25*np.sin(t)), "x", 6) for t in np.arange(6)*np.pi/3]
        return out

    def hood(self):
        """Maska z zaokrąglonym czołem i osłona chłodnicy."""
        def row(u, w, top, side, low):
            h = np.array(self.half([(0, (372 - top)*K), (w*.62, (372 - top - 1)*K), (w, (372 - side)*K), (w, (372 - low)*K)], (.5, .35), 2 if self.far else 5))
            return [(x, y, (387 - u)*K) for x, y in np.vstack([h*[-1, 1], h[-2::-1]])] if h[0][0] > h[-1][0] else [(x, y, (387 - u)*K) for x, y in np.vstack([h[::-1]*[-1, 1], h[1:]])]
        rows = [row(16, .20, 62, 76, 90), row(18, .245, 53, 70, 90), row(23, .262, 46, 64, 90), row(33, .272, 42, 60, 91), row(60, .275, 41, 59, 91), row(200, .275, 41, 59, 95), row(336, .275, 41, 59, 97)]
        back = [[(x, y, z) for x, y, z in rows[-1]], [(x*.9, y - .02, z - .0) for x, y, z in rows[-1]]]
        rows.insert(0, [(0, (372 - 90)*K, (387 - 16)*K)]*len(rows[0]))
        m = skin(rows, "paint").mesh()
        m.fixed = False
        out = [m]
        front = lambda u0, u1, w, v0, v1, mat, b=.02: self.box((0, (372 - (v0 + v1)/2)*K, (387 - (u0 + u1)/2)*K), (2*w, (v1 - v0)*K, (u1 - u0)*K), mat, bevel=b)
        out += [front(16, 46, .25, 88, 262, "paint", .025), front(14.5, 17, .215, 94, 216, "dark", .004), front(338, 350, .22, 54, 160, "dark", .02), front(120, 336, .235, 88, 102, "paint", .01), front(336, 341, .262, 44, 100, "paint", .01)]
        if not self.far:
            out += [self.box((s*.118, (372 - v)*K, (387 - 14)*K), (.195, .014, .012), "paint", (18, 0, 0), .003) for s in (1, -1) for v in range(98, 214, 7)]
            out += [front(12, 17, .016, 92, 260, "paint", .006), front(13.5, 17, .055, 84, 92, "chrome", .004)]
        for s in (1, -1):                                                              # lampy przednie
            out += [self.lathe([(0, .0), (.066, 0), (.072, -.02), (.066, -.07), (.03, -.105), (0, -.11)][::-1], "paint", (s*.37, (372 - 122)*K, (387 - 46)*K), "z", 10 if self.far else 18), self.lathe([(0, .012), (.05, .008), (.064, .001), (0, .001)][::-1], "lens", (s*.37, (372 - 122)*K, (387 - 46)*K), "z", 10 if self.far else 18), self.tube([(s*.24, (372 - 124)*K, (387 - 55)*K), (s*.34, (372 - 124)*K, (387 - 58)*K)], .016, "paint", 6)]
        return out

    def engine(self):
        b = lambda x, u, v, sx, sv, su, m="paint", r=.015: self.box((x, (372 - v)*K, (387 - u)*K), (sx, sv*K, su*K), m, bevel=r)
        out = [b(0, 190, 190, .24, 130, 150), b(0, 190, 114, .20, 22, 140), b(0, 190, 262, .20, 30, 150, r=.03), b(0, 263, 200, .36, 145, 9, r=.03), b(0, 340, 215, .26, 105, 150, r=.03), b(0, 470, 210, .34, 110, 150, r=.04), b(0, 82, 165, .30, 120, 26, "dark"), b(0, 300, 122, .30, 60, 60, "paint", .03)]
        out += [self.tube([self.p(573, 218, -.62), self.p(573, 218, .62)], .085, "paint", 8 if self.far else 14), self.tube([self.p(108, 224, -.60), self.p(108, 224, .60)], .042, "paint", 6), b(0, 100, 224, .30, 30, 34)]
        for s in (1, -1):
            out += [self.tube([self.p(110, 208, s*.60), self.p(110, 288, s*.62)], .030, "paint", 6 if self.far else 10)]
        if self.far:
            return out
        for s in (1, -1):                                                              # drążki kierownicze i zastrzały osi
            out += [self.tube([self.p(118, 192, s*.55), self.p(340, 202, s*.19)], .013, "paint", 6), self.tube([self.p(118, 222, s*.55), self.p(300, 236, s*.17)], .017, "paint", 6), b(s*.19, 345, 178, .03, 70, 14), self.tube([self.p(352, 224, s*.20), self.p(410, 212, s*.30)], .010, "paint", 6), self.lathe([(0, .0), (.020, 0), (.020, .05), (0, .05)], "rubber", self.p(414, 214, s*.30), "x", 8)]
        out += [b(.16, 153, 156, .07, 42, 28, "steel"), b(.16, 185, 160, .06, 50, 24), self.lathe([(0, 0), (.03, .01), (.036, .06), (.02, .10), (0, .10)], "steel", self.p(235, 160, .17), "y", 14), self.lathe([(0, 0), (.022, .0), (.025, .06), (0, .07)], "lens", self.p(274, 122, .17), "y", 12)]
        out += [self.lathe([(0, .0), (.055, .0), (.055, .02), (.035, .024), (.055, .03), (.055, .05), (0, .05)], "dark", (0, (372 - 150)*K, (387 - 100)*K), "z", 16)]
        # wydech po prawej: kolektor, rura w dół i tłumik pod pomostem
        q = lambda u, v, x=-.20: self.p(774 - u, v - 511, x)
        out += [self.tube([q(648, 664), q(645, 640), q(560, 637), q(526, 650), q(523, 690), q(520, 750), q(505, 768), q(430, 769)], .020, "rust", 9), self.lathe([(.02, 0), (.042, .01), (.042, .27), (.02, .28)], "rust", self.p(774 - 425 + 72, 769 - 511, -.20), "z", 14)]
        return out + [b(-.17, 180, 140, .08, 24, 100, "rust")]

    def dress_(self):
        out = []
        n = 7 if self.far else 16
        for s in (1, -1):                                                              # błotniki: łuk nad kołem i wewnętrzna tarcza
            a = np.linspace(np.radians(8), np.radians(158), n)
            c = np.array([(372 - 200)*K, (387 - 573)*K])
            r = .632
            arc = [(c[0] + r*np.sin(t), c[1] + r*np.cos(t)) for t in a]
            sec = lambda y, z, t: [(s*.415, y - .02*np.sin(t), z - .02*np.cos(t)), (s*.435, y, z), (s*.555, y, z), (s*.575, y - .03*np.sin(t), z - .03*np.cos(t)), (s*.555, y - .008*np.sin(t), z - .008*np.cos(t)), (s*.435, y - .008*np.sin(t), z - .008*np.cos(t)), (s*.415, y - .02*np.sin(t), z - .02*np.cos(t))]
            rows = [sec(y, z, t) for (y, z), t in zip(arc, a)]
            out.append(self.loft(rows if s > 0 else rows[::-1], "paint"))
            low = c[0] + .632*np.sin(a[0])
            plate = [[(s*x, y, z) for y, z in arc + [(low - .02, arc[-1][1] + .12), (low - .02, arc[0][1] - .1)] + arc[:1]] for x in (.405, .418)]
            out.append(self.loft(plate if s < 0 else plate[::-1], "paint"))
        seat = [(0, .0), (.10, .005), (.19, .03), (.22, .075), (.225, .08), (.20, .045), (.10, .018), (0, .012)]
        out += [self.lathe(seat, "paint", self.p(500, 160), "y", 10 if self.far else 24), self.box(self.p(500, 172), (.06, .10, .06), "steel", bevel=.01)]
        # kierownica pochylona ku kierowcy, deska z zegarami
        c, tilt = np.array(self.p(380, 40)), np.radians(20)
        t = np.linspace(0, 2*np.pi, 13 if self.far else 29)
        ex, ez = np.array([1, 0, 0]), np.array([0, np.sin(tilt), np.cos(tilt)])
        out += [self.tube([c + .222*(np.cos(q)*ex + np.sin(q)*ez) for q in t], .013, "dark", 5 if self.far else 7), self.tube([c, self.p(358, 110)], .018, "steel", 6)]
        out += [self.tube([c + .21*(np.cos(q)*ex + np.sin(q)*ez), c + [0, -.03, 0]], .008, "steel", 5) for q in (.5, 2.6, 4.7)]
        # trzypunktowy zaczep z tyłu
        out.append(self.tube([self.p(752, 341, -.39), self.p(752, 341, .39)], .018, "steel", 6))
        for s in (1, -1):
            out += [self.tube([self.p(610, 270, s*.16), self.p(752, 341, s*.38)], .018, "paint", 6), self.tube([self.p(560, 175, s*.24), self.p(680, 300, s*.28)], .012, "steel", 6)]
        if self.far:
            return out
        for u, v, u2, v2, x in ((390, 162, 416, 78, 0),):
            out += [self.tube([self.p(u, v, x), self.p(u2, v2, x)], .009, "steel", 6), self.lathe([(0, -.016), (.013, -.01), (.016, 0), (.013, .01), (0, .016)], "dark", self.p(u2, v2, x), "y", 10)]
        out += [self.lathe([(0, .0), (.062, 0), (.066, -.02), (.05, -.06), (0, -.085)], "paint", self.p(598, 24, .42), "z", 16), self.lathe([(0, -.092), (.05, -.088), (.058, -.06), (0, -.06)][::-1], "lens", self.p(577, 24, .42), "z", 14), self.tube([self.p(590, 30, .42), self.p(580, 48, .43)], .010, "paint", 6)]
        out += [self.panelbox(-.45, 640, 72, "tail"), self.panelbox(.45, 640, 72, "tail"), self.box(self.p(712, 150, -.49), (.30, .10, .006), "plate", (0, 0, 0), .002)]
        return out

    def panelbox(self, x, u, v, m):
        return self.box(self.p(u + 22, v + 8, x), (.05, .06, .03), m, bevel=.01)

    def parts(self):
        return self.hood() + self.engine() + self.dress_() + self.wheel(573, .604, .69, .25, .40, True) + self.wheel(112, .382, .705, .115, .27, False)
