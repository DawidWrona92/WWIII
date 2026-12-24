"""Jednoosiowa przyczepa gospodarcza w obrysie z mapy (1,6 x 3,2 m bez dyszla): rama z ceownika, burty z desek, okucia, ładunek."""
import numpy as np
from car import Car


class Trailer(Car):
    MATERIALS = {**Car.MATERIALS, "frame": dict(color=(96, 44, 34), rough=.7, dust=.4), "board": dict(color=(112, 94, 70), rough=.9, dust=.3), "board2": dict(color=(94, 78, 58), rough=.9, dust=.3), "board3": dict(color=(126, 110, 86), rough=.9, dust=.3),
                 "iron": dict(color=(52, 50, 48), rough=.6, dust=.3), "bark": dict(color=(70, 56, 44), rough=.95), "bark2": dict(color=(88, 74, 60), rough=.95), "cut": dict(color=(176, 146, 102), rough=.9), "straw": dict(color=(168, 142, 78), rough=.95), "straw2": dict(color=(150, 126, 68), rough=.95), "twine": dict(color=(60, 84, 112), rough=.8)}
    CREASE = 32

    def __init__(self, far=False, load="logs"):
        super().__init__(far)
        self.load, self.dice = load, np.random.default_rng(7)

    def plank(self, at, size, i, turn=(0, 0, 0)):
        return self.box(at, size, ("board", "board2", "board3")[i % 3], turn, .0 if self.far else .006)

    def wheel(self, s):
        at, n, h, r = (s*.70, .335, 0), 14 if self.far else 30, .075, .325
        tyre = [(.20, -h*.7), (.23, -h), (.30, -h*.96), (r, -h*.6), (r, h*.6), (.30, h*.96), (.23, h), (.20, h*.7), (.20, -h*.7)]
        disc = [(0, s*h*.5), (.05, s*h*.5), (.07, s*h*.1), (.15, s*h*.0), (.18, s*h*.55), (.205, s*h*.7), (.205, -s*h*.7), (0, -s*h*.2)]
        out = [self.lathe(tyre, "tyre", at, "x", n), self.lathe(disc[::s], "frame", at, "x", n)]
        if not self.far:
            out += [self.lathe([(r - .002, c - .010), (r + .008, c - .008), (r + .008, c + .008), (r - .002, c + .010)], "tyre", at, "x", n) for c in (-.034, 0, .034)]
            out += [self.lathe([(0, s*.012), (.011, s*.012), (.011, 0), (0, 0)][::s], "iron", (at[0] + s*.012, at[1] + .10*np.cos(t), at[2] + .10*np.sin(t)), "x", 6) for t in np.arange(5)*2*np.pi/5]
        return out

    def frame(self):
        b = lambda at, size, m="frame", turn=(0, 0, 0): self.box(at, size, m, turn, .0 if self.far else .004)
        out = [b((s*.42, .53, 0), (.05, .10, 2.44)) for s in (1, -1)] + [b((0, .53, z), (1.36, .08, .05)) for z in (-1.2, -.4, .4, 1.2)]
        out += [self.tube([(-.68, .335, 0), (.68, .335, 0)], .030, "iron", 8)] + [b((s*.42, .42, 0), (.06, .16, .14), "iron") for s in (1, -1)]
        for s in (1, -1):                                                              # dyszel w literę A i błotniki
            out.append(self.tube([(s*.42, .52, 1.1), (s*.05, .47, 2.02)], .032, "frame", 6 if self.far else 8))
            a = np.linspace(np.radians(15), np.radians(165), 6 if self.far else 13)
            row = lambda q: [(x, .335 + .385*np.sin(q)*k, .385*np.cos(q)*k) for x, k in ((s*.60, 1), (s*.795, 1), (s*.80, .96), (s*.795, .985), (s*.60, .985), (s*.60, 1))]
            rows = [row(q) for q in a]
            out.append(self.loft(rows if s > 0 else rows[::-1], "iron"))
        t = np.linspace(0, 2*np.pi, 9 if self.far else 17)
        out += [b((0, .47, 2.05), (.12, .07, .14)), self.tube([(.055*np.cos(q), .47, 2.17 + .055*np.sin(q)) for q in t], .016, "iron", 6)]
        out += [self.tube([(.0, .50, 1.86), (0, .03, 1.90)], .022, "iron", 8), b((0, .02, 1.90), (.16, .02, .16), "iron")]
        if not self.far:
            out += [self.tube([(.02, .52, 1.88), (.02, .62, 1.88), (.10, .62, 1.88)], .008, "iron", 5), self.tube([(s*.1, .49, 1.95) if s else (0, .40, 2.0) for s in (1, 0, -1)], .006, "iron", 4)]
            for s in (1, -1):
                tri = [(s*.55 + .075*np.cos(q), .50 + .075*np.sin(q)) for q in np.radians([90, 210, 330, 450])]
                out += [self.loft([[(x, y, z) for x, y in tri] for z in (-1.245, -1.232)], "tail"), self.box((s*.36, .50, -1.24), (.10, .06, .03), "tail", (0, 0, 0), .006)]
            out.append(self.box((0, .50, -1.24), (.34, .12, .006), "plate", (0, 0, 0), .002))
        return out

    def body(self):
        out = []
        n = 4 if self.far else 9
        w = 1.40/n
        out += [self.plank((-.70 + w*(i + .5), .595, 0), (w - .008, .035, 2.46), i) for i in range(n)]
        for s in (1, -1):                                                              # burty boczne po dwie deski, kłonice i okucia
            out += [self.plank((s*.715, .70 + .165*k, 0), (.030, .155, 2.44), i + k) for i, k in ((s + 1, 0), (s + 2, 1))]
            out += [self.box((s*.742, .80, z), (.030, .50, .05), "iron", (0, 0, 0), .0 if self.far else .004) for z in (-1.05, 0, 1.05)]
            if self.load == "logs":
                out += [self.box((s*.742, 1.16, z), (.035, .34, .05), "board2", (0, 0, 0), .0 if self.far else .006) for z in (-1.05, 1.05)]
        for z in (1.235,):
            out += [self.plank((0, .70 + .165*k, z), (1.44, .155, .030), k + 1) for k in (0, 1)]
        out += [self.plank((0, .51 - .165*k + .02, -1.262), (1.40, .155, .028), k) for k in (0,)] if self.load == "straw" else [self.plank((0, .70 + .165*k, -1.235), (1.44, .155, .030), k) for k in (0, 1)]
        if self.far:
            return out
        for s in (1, -1):                                                              # zatrzaski i śruby okuć
            for z in (1.18, -1.18):
                out += [self.box((s*.738, .86, z), (.022, .05, .10), "iron", (0, 0, 0), .006), self.tube([(s*.752, .86, z), (s*.768, .80, z)], .008, "iron", 5)]
            out += [self.lathe([(0, s*.010), (.010, s*.008), (.012, 0), (0, 0)][::s], "iron", (s*.757, y, z), "x", 6) for z in (-1.05, 0, 1.05) for y in (.66, .74, .83, .91)]
        return out

    def logs(self):
        """Dłużyca i wałki w trzech warstwach między kłonicami."""
        out, sides = [], 7 if self.far else 13
        rows = [(-.55, -.27, .0, .28, .55), (-.42, -.14, .15, .43), (-.28, .02, .30)]
        for k, row in enumerate(rows):
            for x in row:
                r = self.dice.uniform(.115, .140)
                y, z0, z1 = .745 + .225*k, -1.17 - self.dice.uniform(0, .22)*(k > 0), 1.17 - self.dice.uniform(0, .25)
                bend = self.dice.uniform(-.015, .015, 2)
                ring = lambda z, c, q: [(x + c[0] + q*np.cos(a)*(1 + .05*np.sin(3*a + x*9)), y + c[1] + q*np.sin(a), z) for a in np.linspace(0, 2*np.pi, sides)]
                body = [ring(z0, (0, 0), r), ring((z0 + z1)/2, bend, r*.97), ring(z1, (0, 0), r*.92)]
                m = "bark" if self.dice.random() < .6 else "bark2"
                out.append(self.loft(body[::-1], m))
                for z, q, w in ((z0 - .002, r*.97, -1), (z1 + .002, r*.89, 1)):
                    out.append(self.lathe([(0, w*.004), (q, w*.004), (q, 0), (0, 0)][::w], "cut", (x, y, z), "z", sides - 1))
        if not self.far:                                                               # łańcuch przez ładunek
            for z in (-.55, .55):
                out.append(self.tube([(-.745, .90, z), (-.60, 1.05, z), (-.40, 1.33, z), (.0, 1.36, z), (.42, 1.34, z), (.60, 1.05, z), (.745, .90, z)], .011, "iron", 5))
        return out

    def straw(self):
        """Kostki słomy, jedna spadła przy opuszczonej klapie."""
        out = []
        lay = [(x, .73, z, 0) for x in (-.46, 0, .46) for z in (-.76, .04, .80)] + [(x, 1.03, z, 1) for x in (-.36, .36) for z in (-.44, .02, .48, .94)] + [(-.12, 1.32, .5, 0)]
        for x, y, z, across in lay:
            size = (.44, .29, .78) if not across else (.70, .29, .44)
            turn = tuple(self.dice.uniform(-3, 3, 3)*(.4, 1, .4))
            out.append(self.box((x, y, z), size, "straw" if self.dice.random() < .6 else "straw2", turn, .0 if self.far else .022))
            if not self.far:
                for d in (-.13, .13):
                    a, b, c = (q/2 - .004 for q in size)
                    ring = [(d*(1.6 if across else 1), v*b, u*c) for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))] if not across else [(u*a, v*b, d) for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))]
                    q = np.radians(turn[1])
                    out.append(self.tube([(x + px*np.cos(q) + pz*np.sin(q), y + py, z - px*np.sin(q) + pz*np.cos(q)) for px, py, pz in ring], .005, "twine", 4))
        return out

    def parts(self):
        return self.wheel(1) + self.wheel(-1) + self.frame() + self.body() + (self.logs() if self.load == "logs" else self.straw())


PROPS = {"timber_trailer": lambda far: Trailer(far), "timber_trailer__2": lambda far: Trailer(far, "straw")}
