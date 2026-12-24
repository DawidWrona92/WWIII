"""M35A2 z brezentowym dachem kabiny i skrzynią pod plandeką. Odczyty z rysunku czterech rzutów (źródła i luki w us_m35.json)."""
import numpy as np
from surface import smooth
from truck import Truck

R = .505
WS = lambda u, v, w: np.array([u*(.80 - .01*v), 1.835 + .53*v, 1.485 - .03*v - w])
SIDE = lambda s: (lambda z, y, w: np.array([s*(.855 - .045*(y - 1.83)/.55 - .055*(z - .6)/.87 - w), y, z]))


class M35(Truck):
    RADIUS, WIDTH = R, .235
    NODES = {"hub_f_l": (.88, R, 2.22), "hub_f_r": (-.88, R, 2.22), "hub_m_l": (.88, R, -1.08), "hub_m_r": (-.88, R, -1.08), "hub_r_l": (.88, R, -2.30), "hub_r_r": (-.88, R, -2.30)}
    FLOOR, RAIL, DUST_TO = 1.285, 1.66, 1.4
    MATERIALS = {**Truck.MATERIALS, "paint": dict(color=(68, 75, 49), rough=.72, dust=.55), "wood": dict(color=(70, 74, 48), rough=.9, dust=.45), "canvas": dict(color=(84, 84, 58), rough=.97, dust=.3)}

    def cab(self):
        # maska: wąska z przodu, garb pośrodku
        rows = [self.across(z, w, 1.60, t, r, c) for z, w, t, r, c in ((3.055, .60, 1.655, .04, .02), (3.03, .645, 1.70, .07, .03), (2.95, .665, 1.735, .09, .035), (2.40, .70, 1.775, .10, .045), (1.80, .745, 1.812, .10, .055), (1.50, .775, 1.83, .10, .055))]
        out = [self.loft(rows, "paint")]
        body = [[(x, y, z) for x, y in ((-w, 1.05), (w, 1.05), (w, 1.62), (-w, 1.62))] for z, w in ((3.0, .635), (2.40, .69), (1.80, .735), (1.47, .765))]
        out.append(self.loft(body, "paint"))
        for z, w in ((1.80, .738),):
            out += self.both(self.tube([(w + .004, 1.06, z), (w + .004, 1.60, z)], .004, "seam", 4))
        out += self.both(self.tube([(.640, 1.60, 3.0), (.694, 1.60, 2.4), (.740, 1.60, 1.8), (.770, 1.60, 1.47)], .008, "seam", 4), self.box((.665, 1.50, 2.80), (.03, .03, .09), "black"), self.box((.742, 1.50, 1.90), (.03, .03, .09), "black"), self.box((.775, 1.45, 1.62), (.03, .22, .16), "black", bevel=.008))
        # błotniki: blacha wygięta w trapez, bok ze skrzelami
        line = [(2.90, 1.0), (2.70, 1.33), (2.55, 1.35), (1.82, 1.35), (1.74, 1.33), (1.44, 1.03), (1.42, .56)]
        prof = [np.array([(.64, y, z), (1.085, y, z), (1.095, y - .02, z), (1.095, y - .07, z), (1.075, y - .07, z), (1.07, y - .035, z), (.64, y - .035, z)]) if abs(y - .56) > .01 else np.array([(.64, y, z), (1.085, y, z), (1.095, y, z - .02), (1.095, y, z - .05), (1.075, y, z - .05), (1.07, y, z - .035), (.64, y, z - .035)]) for z, y in line]
        prof[5] = np.array([(.64, 1.03, 1.44), (1.085, 1.03, 1.44), (1.095, 1.01, 1.425), (1.095, .985, 1.385), (1.075, .985, 1.385), (1.07, 1.0, 1.405), (.64, 1.0, 1.405)])
        prof[0] = np.array([(.64, .985, 2.90), (1.085, .985, 2.90), (1.095, .985, 2.88), (1.095, .985, 2.84), (1.075, .985, 2.84), (1.07, .985, 2.865), (.64, .985, 2.865)])
        out += self.both(self.loft(prof, "paint"), self.plate([(2.86, 1.02), (2.68, 1.32), (1.80, 1.32), (1.50, 1.02)], .012, "paint", x=.70, bevel=.003))
        for k in range(9):
            out += self.both(self.box((.712, 1.19, 1.98 + .075*k), (.014, .13, .022), "black", bevel=.004))
        # kabina: ścianka pod szybą, drzwi, tył
        door = [(1.455, 1.09), (1.455, 1.825), (.625, 1.825), (.625, 1.09)]
        tilt = lambda m: self.lean(m)
        out += [tilt(m) for m in (self.plate([(1.49, 1.02), (1.49, 1.83), (.44, 1.83), (.44, 1.02)], .035, "paint", x=.795, bevel=.006), self.plate(door, .012, "paint", x=.816, bevel=.004), self.tube([(.819, y, z) for z, y in door + door[:1]], .005, "seam", 4), self.box((.83, 1.68, .69), (.02, .13, .03), "black", bevel=.005),
                                  *[self.box((.828, y, 1.475), (.03, .06, .06), "paint", bevel=.005) for y in (1.22, 1.72)])]
        out += [self.mirrored(self.copy(m)) for m in out[-6:]]
        out += [self.wall([(-.85, 1.02), (.85, 1.02), (.85, 1.83), (-.85, 1.83)], .45, .03, "paint"), self.wall([(-.80, 1.04), (.80, 1.04), (.80, 1.84), (-.80, 1.84)], 1.47, .04, "paint"), self.box((0, 1.03, .95), (1.55, .04, 1.05), "under")]
        out += self.both(self.box((.95, .76, 1.0), (.28, .44, .74), "paint", bevel=.02), self.box((.98, 1.0, 1.0), (.34, .025, .80), "paint"), self.box((1.095, .76, 1.0), (.012, .30, .55), "paint", bevel=.004))
        # szyba dwudzielna i drzwi z oknami
        for s in (1, -1):
            quad = lambda a, b, lo, hi: [(a, lo), (b, lo), (b, hi), (a, hi)]
            out += self.window(quad(0, 1, 0, 1), quad(.045, .93, .12, .90), lambda u, v, w: WS(s*u, v, w), .035, .03)
            out += self.window([(.61, 1.83), (1.455, 1.83), (1.43, 2.385), (.61, 2.385)], [(.665, 1.86), (1.41, 1.86), (1.395, 2.33), (.665, 2.33)], SIDE(s), .02, .02, rubber=.006)
        return out

    def lean(self, m):
        """Bok kabiny rozszerza się ku tyłowi."""
        v = m.vertices.copy()
        v[:, 0] += .055*(1.47 - v[:, 2])/.87
        m.vertices = v
        return m

    def copy(self, m):
        from forge.mesh import Mesh
        return Mesh(m.vertices.copy(), m.triangles.copy(), m.tri_material, m.tri_part, m.materials, m.parts)

    def roof(self):
        rows = [self.across(z, w, low, t, r, .05) for z, w, low, t, r in ((1.505, .80, 2.35, 2.40, .03), (1.48, .815, 2.345, 2.425, .05), (1.20, .83, 2.345, 2.455, .07), (.90, .84, 2.345, 2.505, .08), (.62, .85, 2.345, 2.545, .09), (.50, .85, 2.345, 2.49, .09), (.445, .845, 2.345, 2.41, .06))]
        out = [self.loft(rows, "canvas")]
        at = lambda u, v, w: np.array([u*(.87 - .03*(v - 1.8)/.6), v, .425 + w])
        out += self.window([(-1, 1.70), (1, 1.70), (1, 2.38), (-1, 2.38)], [(-.42, 1.98), (.42, 1.98), (.42, 2.24), (-.42, 2.24)], at, .012, .04, "canvas", .006)
        side = lambda z, y, w: np.array([.885 - .045*(y - 1.7)/.68 - w, y, z])
        out += self.both(self.frame([(.415, 1.70), (.63, 1.70), (.63, 2.38), (.415, 2.38)], [(.43, 1.72), (.615, 1.72), (.615, 2.36), (.43, 2.36)], side, .012, "canvas"), self.pane([(.43, 1.72), (.615, 1.72), (.615, 2.36), (.43, 2.36)], lambda z, y, w: side(z, y, w + .003), .006, "canvas"))
        return out

    def face(self):
        z = 3.02
        out = [self.wall(self.round_corners([(-.64, 1.04), (.64, 1.04), (.64, 1.60), (.60, 1.66), (-.60, 1.66), (-.64, 1.60)], .03), z, .05, "paint", .01), self.wall([(-.33, 1.09), (.33, 1.09), (.33, 1.635), (-.33, 1.635)], z + .028, .006, "black", .001)]
        for x in np.linspace(-.30, .30, 11):                                            # pionowe pręty osłony chłodnicy
            out.append(self.box((x, 1.36, z + .045), (.028, .56, .04), "paint", bevel=.008))
        out += [self.box((0, y, z + .04), (.72, .035, .045), "paint", bevel=.01) for y in (1.08, 1.64)]
        for s in (1, -1):
            out += [self.lathe([(0, 2.98), (.115, 3.02), (.125, 3.09), (.112, 3.10), (.10, 3.095), (0, 3.09)], "paint", (s*.49, 1.46, 0), "z", 24), self.lathe([(0, 3.08), (.098, 3.085), (.092, 3.105), (.05, 3.122), (0, 3.13)], "lamp", (s*.49, 1.46, 0), "z", 22),
                    self.lathe([(0, 3.02), (.055, 3.02), (.055, 3.075), (0, 3.08)], "black", (s*.49, 1.24, 0), "z", 14), self.lathe([(0, 3.075), (.042, 3.075), (.036, 3.09), (0, 3.095)], "lamp", (s*.49, 1.24, 0), "z", 14)]
            # pręty osłony lamp
            out += [self.tube([(s*x, 1.06, z + .02), (s*x, 1.08, z + .14), (s*x, 1.62, z + .14), (s*x, 1.64, z + .02)], .012, "paint", 6) for x in (.40, .58)] + [self.tube([(s*.37, y, z + .14), (s*.62, y, z + .14)], .010, "paint", 6) for y in (1.30, 1.60)]
            out += [self.box((s*.93, 1.40, 2.60), (.10, .09, .10), "paint", bevel=.02), self.lathe([(0, 2.645), (.042, 2.645), (.036, 2.665), (0, 2.67)], "amber", (s*.93, 1.41, 0), "z", 14)]
            out += [self.tube([(s*.86, 1.62, 1.46), (s*1.10, 1.80, 1.62), (s*1.16, 1.92, 1.64)], .012, "black", 6), self.tube([(s*.86, 2.10, 1.44), (s*1.14, 2.08, 1.62)], .010, "black", 6), self.box((s*1.17, 2.0, 1.64), (.17, .30, .03), "black", bevel=.012), self.box((s*1.17, 2.0, 1.622), (.15, .27, .004), "chrome", bevel=.001)]
            out += [self.box(WS(s*.45, .96, -.02), (.06, .05, .04), "black"), self.tube([WS(s*.45, .95, -.025), WS(s*.45 - .10, .60, -.03), WS(s*.45 - .20, .22, -.02)], .007, "black", 5)]
        # wyciągarka i zderzak wygięty ku tyłowi
        path = np.array([(1.21, 3.40), (1.05, 3.46), (.70, 3.56), (.45, 3.60), (0, 3.60)])
        path = np.vstack([path, path[-2::-1]*[-1, 1]])
        out.append(self.sweep(np.column_stack([path[:, 0], np.full(len(path), .985), path[:, 1]]), [(-.03, -.125), (.012, -.125), (.012, .125), (-.03, .125)], "paint"))
        out += [self.lathe([(0, -.30), (.13, -.30), (.13, -.275), (.085, -.27), (.09, 0), (.085, .27), (.13, .275), (.13, .30), (0, .30)], "black", (0, 1.0, 3.30), "x", 18), self.box((0, .93, 3.12), (.80, .12, .12), "under")] + self.both(self.box((.40, .92, 3.27), (.09, .22, .62), "paint", bevel=.01), self.box((.34, 1.0, 3.30), (.06, .26, .22), "paint", bevel=.03),
                         self.tube([(.40, .84, 3.62), (.40, .79, 3.68), (.40, .72, 3.67), (.40, .70, 3.62)], .018, "black", 7, 8))
        q = np.linspace(1.75, 2.90, 6)
        out += self.both(self.tube(np.column_stack([0*q + .16, np.interp(q, [1.5, 1.8, 2.4, 2.95], [1.829, 1.81, 1.773, 1.733]) - .008, q]), .008, "paint", 5)) + [self.box((.25, 1.80, 2.20), (.05, .05, .16), "black", bevel=.01)]
        return out + self.stack()

    def stack(self):
        x, z = -1.0, .36
        return [self.tube([(-.70, 1.30, 1.75), (-.98, 1.28, 1.70), (-1.0, 1.10, 1.45), (-1.0, 1.06, .60), (x, 1.14, z), (x, 2.42, z), (x - .03, 2.50, z - .05)], .042, "black", 10, 26), self.lathe([(.055, 1.35), (.085, 1.37), (.085, 2.20), (.055, 2.22), (.055, 1.35)], "black", (x, 0, z), "y", 16)]

    def cabin(self):
        out = [self.box((s*.40, 1.42, .90), (.56 if s > 0 else .70, .14, .48), "cloth", bevel=.04) for s in (1, -1)] + [self.box((s*.40, 1.74, .64), (.56 if s > 0 else .70, .52, .10), "cloth", (-7, 0, 0), .04) for s in (1, -1)]
        out += [self.box((0, 1.20, .90), (1.40, .30, .44), "under"), self.box((0, 1.72, 1.40), (1.50, .20, .08), "paint", bevel=.02), self.box((.42, 1.74, 1.355), (.44, .13, .012), "black", bevel=.003)]
        a = 2*np.pi*np.arange(19)/18
        ring = np.column_stack([.42 + .23*np.cos(a), 1.80 + .23*np.sin(a)*.70, 1.16 + .23*np.sin(a)*.71])
        return out + [self.tube(ring, .012, "black", 6), self.tube([(.42, 1.80, 1.16), (.42, 1.40, 1.44)], .02, "black", 7), self.tube([(.20, 1.80, 1.16), (.64, 1.80, 1.16)], .010, "black", 5)]

    def below(self):
        out = self.both(self.box((.43, .88, -.20), (.08, .22, 6.5), "under"), self.box((.88, .68, -2.98), (.55, .55, .015), "black", (4, 0, 0)))
        out += self.axle(2.22, R, .72, off=.12) + self.axle(-1.08, R, .60, long=.2, off=.10) + self.axle(-2.30, R, .60, long=.2, off=.10)
        for s in (1, -1):                                                               # wózek tylny na wspólnym resorze
            q = np.linspace(-.66, .66, 9)
            for k in range(4):
                out.append(self.sweep(np.column_stack([np.full(9, s*.46), .66 + .016*k - .06*(q/.66)**2, -1.69 + q*(1 - .16*k)])[::s], [(-.045, -.007), (.045, -.007), (.045, .007), (-.045, .007)], "under"))
            out += [self.lathe([(0, .38), (.09, .38), (.09, .56), (0, .57)] if s > 0 else [(0, -.38), (.09, -.38), (.09, -.56), (0, -.57)], "under", (0, .56, -1.69), "x", 14), self.box((s*.95, .98, -3.40), (.16, .12, .06), "black"), self.box((s*.98, .98, -3.435), (.07, .07, .012), "rear"), self.box((s*.90, .98, -3.435), (.05, .07, .012), "amber"),
                    self.box((s*.45, .88, -3.52), (.14, .16, .10), "under"), self.tube([(s*.45, .86, -3.56), (s*.45, .80, -3.62), (s*.45, .73, -3.60), (s*.45, .72, -3.55)], .018, "black", 7, 8)]
        out += [self.box((0, .78, .95), (.44, .36, .95), "under", bevel=.05), self.box((0, .66, -.15), (.36, .30, .42), "under", bevel=.05), self.lathe([(0, -2.1), (.04, -2.1), (.04, .55), (0, .55)], "under", (0, .60, -.2), "z", 8), self.box((0, .88, -3.44), (1.0, .20, .07), "under"),
                self.tube([(0, .86, -3.47), (0, .84, -3.56), (0, .90, -3.60), (0, .95, -3.56)], .028, "black", 8, 10), self.lathe([(0, -.42), (.20, -.42), (.22, -.39), (.22, .39), (.20, .42), (0, .42)], "paint", (.84, .78, .12), "z", 18)]
        out += [self.placed(m, (-.82, .60, -.05), (0, 0, 90)) for m in self.wheel(R, .22, .255, steel="paint", out=1, nuts=6, lugs=26)]
        return out

    def floor(self):
        return self.bed(.32, -3.50, 1.20, (.24, -.70, -1.62, -2.55, -3.44), slats=5, slat_top=2.24)

    def load(self):
        return self.tent(.30, -3.48, 1.135, 1.74, 2.72, (.24, -.70, -1.62, -2.55, -3.42), sag=.035)

    def parts(self):
        return dict(hull=self.cab() + self.roof() + self.face() + self.cabin() + self.below() + self.floor(), cargo_top=self.load(), **self.rolling(.255, dual="mr", nuts=8, lugs=28))
