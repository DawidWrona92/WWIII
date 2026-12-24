"""GAZ-66: kabina z rysunku wymiarowego (bok, góra, przód, tył), skrzynia z plandeką albo buda KUNG (źródła i luki w su_gaz.json)."""
import numpy as np
from truck import Truck

R = .533
WS = lambda u, v, w: np.array([u*(.845 - .03*v), 1.70 + .61*v, 2.235 - .15*v - w])                                    # szyba przednia, u = -1..1
VENT = lambda s: (lambda u, v, w: np.array([s*((.845 - .03*v)*(1 - u) + (1.045 - .035*v)*u - .6*w), 1.70 + .61*v, (2.235 - .15*v)*(1 - u) + (2.045 - .115*v)*u - .6*w]))
SIDE = lambda s: (lambda z, y, w: np.array([s*(1.045 - .035*(y - 1.70)/.61 - w), y, z]))
BACK = lambda u, v, w: np.array([u*(1.045 - .035*max(0., (v - 1.70)/.61)), v, 1.028 + w])


class Gaz(Truck):
    RADIUS, WIDTH = R, .30
    NODES = {"hub_f_l": (.90, R, 1.72), "hub_f_r": (-.90, R, 1.72), "hub_r_l": (.875, R, -1.58), "hub_r_r": (-.875, R, -1.58)}
    FLOOR, RAIL, DUST_TO = 1.14, 1.64, 1.4

    def cab(self):
        out = []
        side = [(1.028, .95), (1.028, 1.70), (2.30, 1.70), (2.30, 1.0), (2.15, 1.10), (1.94, 1.18), (1.49, 1.165), (1.27, 1.08), (1.17, .95)]
        out += self.both(self.plate(side, .045, "paint", x=1.03, bevel=.012))
        nose = []
        for y, zf, w in ((.945, 2.55, 1.045), (1.20, 2.565, 1.053), (1.50, 2.562, 1.055), (1.555, 2.56, 1.055), (1.565, 2.575, 1.068), (1.585, 2.575, 1.068), (1.595, 2.553, 1.053), (1.64, 2.53, 1.048), (1.685, 2.46, 1.03), (1.705, 2.34, 1.00)):
            p = self.round_corners([(-w, 2.22), (w, 2.22), (w, zf), (-w, zf)], (.01, .01, .24, .24), 7)
            nose.append([(x, y, z) for x, z in p])
        out.append(self.loft(nose, "paint"))
        # błotnik: wargi nadkola
        line = [(2.27, .95), (2.15, 1.105), (1.94, 1.185), (1.49, 1.17), (1.27, 1.085), (1.16, .95)]
        out += self.both(self.tube([(1.055, y, z) for z, y in line], .022, "paint", 7))
        out += [self.box((0, 1.0, 1.55), (1.92, .06, 1.05), "under"), self.box((0, 1.32, 1.70), (.80, .60, 1.05), "under", bevel=.06)] + self.both(self.box((.70, 1.22, 1.72), (.60, .03, 1.02), "under"))
        # góra kabiny: dwie szyby, boczne wywietrzniki, drzwi, tył
        for s in (1, -1):
            quad = lambda a, b, lo, hi: [(a, lo), (b, lo), (b, hi), (a, hi)]
            o, i = quad(0, 1, 0, 1), quad(.03, .955, .12, .90)
            out += self.window(o, i, lambda u, v, w: WS(s*u, v, w), .035, .05)
            out += self.window(quad(0, 1, 0, 1), quad(.26, .80, .13, .89), VENT(s), .03, .05)
            out += self.window([(1.028, 1.70), (2.045, 1.70), (1.93, 2.31), (1.028, 2.31)], [(1.39, 1.775), (1.985, 1.775), (1.895, 2.225), (1.39, 2.225)], SIDE(s), .03, .05)
            out += self.window([(0, 1.70), (s, 1.70), (s, 2.31), (0, 2.31)], [(s*.05, 1.90), (s*.80, 1.90), (s*.80, 2.22), (s*.05, 2.22)], BACK, .03, .05)
            out.append(self.tube([SIDE(s)(1.76, 1.78, .01), SIDE(s)(1.76, 2.22, .01)], .010, "black", 5))
        out += [self.wall([(-1.045, .96), (1.045, .96), (1.045, 1.71), (-1.045, 1.71)], 1.03, .03, "paint")]
        roof = [self.across(z, w, 2.285, t, .09, .06) for z, w, t in ((1.0, .985, 2.345), (1.03, 1.0, 2.395), (1.16, 1.005, 2.425), (1.5, 1.005, 2.445), (1.85, 1.0, 2.43), (2.0, .985, 2.39), (2.085, .955, 2.32))]
        out.append(self.loft(roof, "paint"))
        rim = np.vstack([self.round_corners([(-1.018, 1.005), (1.018, 1.005), (1.018, 2.11), (-1.018, 2.11)], (.05, .05, .16, .16), 6)])
        out.append(self.tube([(x, 2.298, z) for x, z in np.vstack([rim, rim[:1]])], .014, "paint", 5))
        # drzwi: szczeliny, klamka, zawiasy, przetłoczenie
        door = [(1.325, 2.26), (1.325, 1.17), (1.49, 1.19), (1.92, 1.205), (2.04, 1.25), (2.04, 1.70)]
        out += self.both(self.tube([(SIDE(1)(z, max(y, 1.70), 0)[0] + .001 if y > 1.70 else 1.0535, y, z) for z, y in door], .005, "seam", 4), self.box((1.058, 1.655, 1.40), (.02, .035, .14), "black", bevel=.005),
                         self.plate(self.round_corners([(1.38, 1.30), (1.99, 1.30), (1.99, 1.52), (1.38, 1.52)], .05).tolist(), .012, "paint", x=1.050, bevel=.005), *[self.box((1.06, y, 2.055), (.025, .08, .05), "paint", bevel=.006) for y in (1.36, 1.60)])
        return out

    def face(self):
        out = []
        for k in range(13):
            x = (k - 6)*.0765
            e = self.round_corners([(x - .024, 1.055), (x + .024, 1.055), (x + .024, 1.515), (x - .024, 1.515)], .023)
            out += [self.wall(e, 2.566, .008, "black", .001), self.tube([(u, v, 2.569) for u, v in np.vstack([e, e[:1]])], .006, "paint", 4)]
        trap = [(-.575, 1.54), (.575, 1.54), (.60, 1.01), (-.60, 1.01), (-.575, 1.54)]
        out.append(self.tube([(x, y, 2.568) for x, y in trap], .010, "paint", 5))
        for s in (1, -1):
            out += [self.lathe([(0, 2.40), (.135, 2.42), (.140, 2.545), (.128, 2.56), (.112, 2.555), (0, 2.55)], "paint", (s*.85, 1.065, 0), "z", 26), self.lathe([(0, 2.54), (.112, 2.545), (.105, 2.565), (.06, 2.585), (0, 2.592)], "lamp", (s*.85, 1.065, 0), "z", 24),
                    self.placed(self.lathe([(0, 0), (.052, 0), (.050, .02), (.03, .035), (0, .038)], "amber", (0, 0, 0), "z", 16), (s*.905, 1.33, 2.515), (0, s*30, 0)), self.tube([(s*.42, .93, 2.62), (s*.42, .99, 2.63), (s*.42, 1.0, 2.67), (s*.42, .95, 2.69)], .018, "black", 7, 7)]
            # lusterko na dwóch prętach i lampka na słupku
            out += [self.tube([(s*1.03, 1.80, 2.13), (s*1.17, 1.84, 2.20), (s*1.20, 2.0, 2.20), (s*1.17, 2.17, 2.18), (s*1.0, 2.20, 2.05)], .010, "black", 6), self.box((s*1.20, 2.0, 2.18), (.15, .26, .04), "black", (0, s*-8, 0), .02), self.box((s*1.20, 2.0, 2.158), (.13, .23, .004), "chrome", (0, s*-8, 0), .001)]
            out += [self.box(WS(s*.45, .07, -.012), (.06, .05, .04), "black"), self.tube([WS(s*.45, .07, -.02), WS(s*.45 - .22, .32, -.03), WS(s*.45 - .5, .50, -.022)], .008, "black", 5)]
        out += [self.lathe([(0, -.05), (.05, -.045), (.085, .01), (.09, .03), (0, .034)], "black", (1.10, 1.82, 2.28), "z", 16), self.lathe([(0, .03), (.078, .034), (.05, .046), (0, .05)], "lamp", (1.10, 1.82, 2.28), "z", 16)]
        out += [self.box((0, .795, 2.68), (2.32, .165, .09), "paint", bevel=.02)] + self.both(self.box((.42, .80, 2.50), (.10, .14, .36), "under"), self.box((1.0, .94, 1.12), (.16, .03, .22), "under"), self.box((1.02, .70, 1.15), (.12, .02, .24), "under"), self.box((1.05, .82, 1.15), (.012, .26, .03), "under"))
        return out

    def cabin(self):
        out = [self.box((0, 1.42, 1.65), (.74, .50, 1.10), "cloth", bevel=.10), self.box((0, 1.70, 2.17), (1.72, .14, .14), "paint", bevel=.04), self.box((.52, 1.74, 2.10), (.44, .11, .012), "black", bevel=.003)]
        for s in (1, -1):
            out += [self.box((s*.66, 1.40, 1.42), (.46, .13, .46), "cloth", bevel=.04), self.box((s*.66, 1.72, 1.19), (.46, .56, .10), "cloth", (-7, 0, 0), .04)]
        a = 2*np.pi*np.arange(19)/18
        ring = np.column_stack([.62 + .22*np.cos(a), 1.79 + .22*np.sin(a)*.55, 1.88 + .22*np.sin(a)*.84])
        return out + [self.tube(ring, .012, "black", 6), self.tube([(.62, 1.79, 1.88), (.62, 1.45, 2.18)], .02, "black", 7), self.tube([(.41, 1.79, 1.88), (.83, 1.79, 1.88)], .010, "black", 5)]

    def below(self):
        out = self.both(self.box((.42, .83, -.18), (.08, .19, 5.35), "under"), self.lathe([(0, -.35), (.13, -.35), (.15, -.32), (.15, .32), (.13, .35), (0, .35)], "under", (.78, .80, -.20), "z", 16), self.box((.875, .72, -2.32), (.36, .45, .015), "black", (5, 0, 0)))
        out += self.axle(1.72, R, .74, off=.18) + self.axle(-1.58, R, .72) + [self.box((0, .74, .55), (.40, .34, .80), "under", bevel=.05), self.lathe([(0, -1.3), (.04, -1.3), (.04, .35), (0, .35)], "under", (0, .62, -.20), "z", 8), self.box((0, .80, -2.72), (1.1, .16, .08), "under"),
                self.tube([(0, .80, -2.76), (0, .77, -2.86), (0, .83, -2.90), (0, .88, -2.86)], .028, "black", 8, 10), self.lathe([(0, -.32), (.09, -.32), (.10, -.28), (.10, .28), (.09, .32), (0, .32)], "under", (-.10, .55, -.50), "z", 14)]
        for s in (1, -1):
            out += [self.box((s*.92, .94, -2.74), (.20, .10, .05), "black"), self.box((s*.95, .94, -2.77), (.08, .07, .015), "rear"), self.box((s*.87, .94, -2.77), (.06, .07, .015), "amber")]
        return out

    def rack(self):
        """Za kabiną: koło zapasowe po prawej, skrzynka i filtr po lewej."""
        z = .80
        out = [self.placed(m, (-.42, 1.44, z), (0, 0, 0)) for m in ()] + [self.placed(m, (-.45, 1.50, z), (0, 90, 0)) for m in self.wheel(R, .28, .235, steel="paint", out=1, nuts=6)]
        out += [self.box((.62, 1.38, z), (.66, .72, .26), "paint", bevel=.03), self.box((.62, 1.36, z), (.48, .52, .275), "paint", bevel=.03), self.box((0, .97, z), (2.05, .07, .32), "under"), self.tube([(.30, 1.0, z), (.30, 2.0, z), (.24, 2.06, z), (-1.12, 2.06, z), (-1.16, 2.0, z), (-1.16, 1.0, z)], .022, "paint", 7)]
        return out

    def load(self):
        return self.tent(.56, -2.72, 1.045, 1.72, 2.60, (.50, -.28, -1.08, -1.88, -2.66))

    def parts(self):
        return dict(hull=self.cab() + self.face() + self.cabin() + self.below() + self.rack() + self.floor(), cargo_top=self.load(), **self.rolling(.235, nuts=6))

    def floor(self):
        return self.bed(.60, -2.75, 1.115, (.50, -.28, -1.08, -1.88, -2.66), slats=3, slat_top=2.0)
