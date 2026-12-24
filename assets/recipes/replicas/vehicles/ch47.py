"""CH-47C z fabrycznego rysunku ogólnego Boeing 145X1001 (CH-47D): bok, góra, przód; silniki T55-L-11 i metalowe łopaty jak w CH-47C (luki w us_ch47c.json)."""
import copy

import numpy as np
from helicopter import Helicopter

K = .007069                                                                            # 466,69 cala między osiami wirników = 1677 px
Z = lambda u: 5.1 + (278 - u)*K
Y = lambda v: (945 - v)*K
C = lambda u, v: (Z(u), Y(v))
F = lambda u, v: ((536 - u)*.004188, 1.767 + (1183 - v)*.004188)                       # przód -> (x, y)
FRONT, REAR = (0, Y(337), Z(278)), (0, Y(141), Z(1955))
RAMP = (0, .95, Z(1700))


class Chinook(Helicopter):
    NODES = {"rotor_front": FRONT, "rotor_rear": REAR, "cargo_ramp": RAMP, "damage_smoke_puff": (1.3, 3.5, Z(1900)),
             "hub_main_l": (1.60, .32, Z(842)), "hub_main_r": (-1.60, .32, Z(842)), "hub_tail_l": (1.60, .32, Z(1810)), "hub_tail_r": (-1.60, .32, Z(1810))}
    RADIUS, WIDTH = .32, .22
    RADII = {}
    KEEP = ("damage_smoke_puff",)
    MATERIALS = {**Helicopter.MATERIALS, "paint": dict(color=(66, 70, 50), rough=.8, dust=.2), "deck": dict(color=(70, 74, 64), rough=.9, dust=.3)}

    def fuselage(self):
        def S(u, bot, top, w, soft=1.):
            b, t = Y(bot), Y(top)
            return (Z(u), (0, b), (w*.97, b), (w, b + .45*(t - b)), (w*.94, t), (0, t))
        rows = [S(46, 745, 700, .50), S(60, 762, 685, .68), S(100, 795, 663, .88), S(133, 810, 649, .97), S(165, 822, 592, 1.03), S(190, 829, 552, 1.08), S(215, 833, 528, 1.12), S(260, 840, 508, 1.18), S(340, 846, 498, 1.28), S(430, 849, 497, 1.34), S(540, 850, 497, 1.37), S(1700, 850, 501, 1.37),
                S(1770, 841, 503, 1.37), S(1860, 817, 506, 1.37), S(1960, 775, 512, 1.36), S(2060, 725, 523, 1.28), S(2130, 680, 536, 1.12), S(2180, 636, 549, .88), S(2215, 598, 562, .50)]
        u = [46, 53, 60, 78, 100, 116, 133, 149, 165, 178, 190, 202, 215, 237, 260, 300, 340, 385, 430, 485] + list(np.linspace(540, 1700, 15)) + [1735, 1770, 1815, 1860, 1910, 1960, 2010, 2060, 2095, 2130, 2155, 2180, 2200, 2215]
        return self.body(rows, [Z(q) for q in u], (.62, .9, .82), tip=(0, Y(722), Z(40)), tail=(0, Y(578), Z(2228)))

    def pylon_front(self):
        def S(u, top, w):
            t = Y(top)
            return (Z(u), (0, 2.70), (w, 2.70), (w*.90, 3.1 + (t - 3.1)*.45), (w*.99, t - .02), (0, t))
        rows = [S(212, 402, .30), S(228, 398, .43), S(270, 384, .56), S(350, 362, .58), S(450, 369, .47), S(520, 385, .30), S(541, 391, .20)]
        return self.body(rows, [Z(q) for q in (212, 219, 228, 247, 270, 310, 350, 400, 450, 487, 520, 541)], (.1, .9, .35), tip=(0, Y(425), Z(204)), tail=(0, Y(420), Z(545)))

    def pylon_rear(self):
        def S(u, top, w):
            t = Y(top)
            return (Z(u), (0, 2.65), (w*1.06, 2.65), (w*.92, 3.1 + (t - 3.1)*.5), (w, t - .04), (0, t))
        rows = [S(1562, 476, .16), S(1590, 436, .23), S(1612, 380, .28), S(1628, 312, .32), S(1650, 256, .36), S(1700, 233, .42), S(1800, 217, .50), S(1885, 204, .54), S(1960, 190, .55), S(2065, 171, .46), S(2140, 183, .30), S(2196, 201, .13)]
        return self.body(rows, [Z(q) for q in (1562, 1576, 1590, 1602, 1612, 1620, 1628, 1638, 1650, 1672, 1700, 1750, 1800, 1842, 1885, 1922, 1960, 2010, 2065, 2105, 2140, 2170, 2196)], (.1, .9, .5), tip=(0, Y(490), Z(1550)), tail=(0, Y(330), Z(2212)))

    # ---------------------------------------------------------------- szyby i otwory
    def glaze(self, shell, edge):
        out = []
        r = lambda *p: self.round_corners(p, .05, 4)
        def cut(way, poly, m="paint", w=.032):
            out.append(shell.take(way, poly).mesh("glass", -.004))
            out.append(edge.line(way, poly, w, m, .007, .08, True))
        f = lambda *p: r(*(F(*q) for q in p))
        cut("f", f((482, 978), (590, 978), (590, 1100), (482, 1100)))
        for m in (lambda u: u, lambda u: 1072 - u):
            cut("f", f(*[(m(u), v) for u, v in ((606, 976), (728, 976), (758, 1108), (606, 1098))]))
            cut("t", r(*[((536 - m(u))*.004188, z) for u, z in ((640, Z(196)), (735, Z(204)), (720, Z(236)), (662, Z(262)))]))
            chin = lambda *q: [F(m(u), v) for u, v in q]                               # wklęsły zarys: trzy wypukłe kawałki
            for q in (((600, 1310), (690, 1246), (695, 1340), (600, 1362)), ((690, 1246), (728, 1186), (752, 1285), (695, 1340)), ((728, 1186), (738, 1132), (764, 1132), (768, 1220), (752, 1285))):
                out.append(shell.take("f", chin(*q)).mesh("glass", -.004))
            out.append(edge.line("f", chin((600, 1310), (690, 1246), (728, 1186), (738, 1132), (764, 1132), (768, 1220), (752, 1285), (695, 1340), (600, 1362)), .032, "paint", .007, .08, True))
        for way in "lr":
            cut(way, r(C(228, 574), C(273, 574), C(295, 628), C(274, 656), C(200, 654)))
            cut(way, r(C(190, 667), C(268, 667), C(243, 753), C(158, 753)))
            for u in (460, 753, 1040, 1330, 1620):
                c = np.array(C(u, 647))
                cut(way, [tuple(c + .255*np.array([np.cos(a), np.sin(a)])) for a in 2*np.pi*np.arange(16)/16], "black", .034)
        return out

    def seams(self, e, a, b):
        out = []
        for way in "lr":
            door = [(396, 567), (525, 567), (525, 806), (396, 806)] if way == "r" else [(403, 602), (518, 602), (518, 691), (403, 691)]
            out.append(e.line(way, self.round_corners([C(*p) for p in door], .10, 4), .014, closed=True))
            for u in (330, 600, 780, 960, 1140, 1320, 1500, 1700):
                out.append(e.line(way, [C(u, 510), C(u, 690)], .009))
            out += [e.line(way, [C(330, 560), C(1700, 560)], .008), e.line(way, [C(1700, 690), C(2030, 690)], .010), e.line(way, [C(1880, 520), C(1880, 690)], .008)]
            out += [a.line(way, [C(470, 380), C(470, 494)], .009), a.line(way, [C(240, 400), C(236, 492)], .009), b.line(way, [C(1699, 240), C(1699, 490)], .009), b.line(way, [C(1887, 212), C(1887, 345), C(2033, 345), C(2033, 195)], .009), b.line(way, [C(1700, 445), C(2190, 445)], .009)]
            out += [b.patch(way, [C(1740 + 16*k, 330), C(1748 + 16*k, 330), C(1748 + 16*k, 290), C(1740 + 16*k, 290)], "soot") for k in range(3)]
        out += [b.patch("f", [(-.16, 4.72), (.16, 4.72), (.16, 4.86), (-.16, 4.86)], "soot")]
        return out

    # ---------------------------------------------------------------- na zewnątrz
    def pods(self):
        """Boczne gondole paliwowe; wewnętrzna ściana chowa się w burcie."""
        out = []
        for s in (1, -1):
            rows = []
            for u, x, b in ((578, 1.33, 850), (600, 1.45, 850), (640, 1.62, 850), (690, 1.78, 850), (760, 1.87, 850), (1200, 1.88, 850), (1740, 1.87, 850), (1800, 1.82, 842), (1870, 1.66, 822), (1925, 1.48, 805), (1950, 1.38, 800)):
                h = self.half([(1.20, Y(b)), (x, Y(b)), (x, Y(b) + .60), (1.32, 1.90), (1.20, 1.90)], (.45, .9, .3))
                rows.append([(s*p, q, Z(u)) for p, q in h + h[:1]])
            out.append(self.loft(rows, "paint"))
            for u in (578 + 72, 823, 908, 1300, 1366, 1547, 1622):
                h = self.half([(1.38, Y(850)), (1.886, Y(850)), (1.886, Y(850) + .60), (1.32, 1.905)], (.45, .9)) if u > 750 else None
                if h:
                    out.append(self.tube([(s*p, q, Z(u)) for p, q in h], .006, "seam", 4))
        return out

    def engines(self):
        out = []
        for s in (1, -1):
            c = np.array([s*1.22, Y(466), 0.])
            z = lambda u: Z(u)
            out += [self.lathe([(.30, z(1690)), (.40, z(1678)), (.42, z(1690)), (.415, z(1760)), (.36, z(1830)), (.285, z(1886)), (.27, z(1886)), (0, z(1880))][::-1], "paint", c, "z", 26), self.lathe([(0, z(1688)), (.395, z(1688)), (.395, z(1684)), (0, z(1684))][::-1], "soot", c, "z", 24)]
            out += [self.lathe([(.26, z(1888)), (.262, z(1946)), (.235, z(1946)), (.235, z(1900)), (0, z(1900))][::-1], "steel", c, "z", 22), self.lathe([(0, z(1898)), (.236, z(1898)), (.236, z(1896)), (0, z(1896))][::-1], "soot", c, "z", 18), self.lathe([(0, z(1690)), (.24, z(1690)), (.25, z(1665)), (.22, z(1630)), (.13, z(1606)), (0, z(1598))][::-1], "paint", c, "z", 20)]
            out += [self.wing([((s*.30, Y(478), z(1628)), .42, .16), ((s*1.10, Y(466), z(1628)), .42, .16)], axis="y")]
            # wspornik na kadłubie z wlotem chłodnicy
            out += [self.box((s*1.18, Y(530), z(1775)), (.34, .46, 1.55), "paint", bevel=.12), self.box((s*1.30, Y(532), z(1712)), (.12, .16, .24), "soot", bevel=.03), self.box((s*1.30, Y(532), z(1780)), (.12, .16, .24), "soot", bevel=.03)]
        return out

    def outside(self):
        out = [self.box((0, Y(491), Z(1050)), (.86, .22, (1562 - 535)*K), "paint", bevel=.05)]
        out += [self.box((0, Y(480) + .004, Z(u)), (.90, .02, .03), "seam", bevel=.004) for u in np.linspace(640, 1500, 7)]
        for (x, y, z), u, v in ((FRONT, 285, 380), (REAR, 1957, 181)):                # talerze pod głowicami
            out += [self.lathe([(0, -.05), (.52, -.05), (.56, 0), (.52, .05), (.10, .13), (0, .13)], "paint", (0, Y(v), Z(u)), "y", 26), self.lathe([(0, 0), (.09, 0), (.09, .4), (0, .4)], "steel", (0, Y(v), z), "y", 14)]
        for s in (1, -1):
            out += [self.tube([(s*.63, Y(712), Z(52)), (s*.63, Y(714), Z(-28))], .022, "paint", 8), self.lathe([(0, 0), (.05, 0), (.04, s*.03), (0, s*.045)][::s], "rear" if s > 0 else "lamp", (s*1.87, 1.20, Z(700)), "x", 10)]
            out += [self.tube([(s*.10, Y(645), Z(136)), (s*.16, Y(575), Z(172))], .009, "black", 5)]
        out += [self.lathe([(0, 0), (.06, 0), (.05, .07), (0, .09)], "rear", (0, Y(171), Z(2090)), "y", 12), self.lathe([(0, 0), (.06, 0), (.05, .07), (0, .09)][::1], "rear", (0, .60, Z(1100)), "y", 12), self.lathe([(0, 0), (.11, 0), (.10, .06), (0, .07)][::-1], "lamp", (.35, .66, Z(330)), "y", 14)]
        out += [self.tube([(0, .70, Z(1155)), (0, .52, Z(1155)), (0, .48, Z(1165)), (0, .54, Z(1172))], .03, "steel", 8)]
        return out

    def gear(self):
        out = []
        for s in (1, -1):
            zf, za = Z(842), Z(1810)
            for x in (1.42, 1.78):
                out += self.slick((s*x, .32, zf), .32, .22, .14, s)
            out += [self.tube([(s*1.42, .32, zf), (s*1.78, .32, zf)], .05, "steel", 9), self.tube([(s*1.60, .32, zf), (s*1.60, .95, zf)], .06, "paint", 11), self.tube([(s*1.60, .40, zf - .05), (s*1.60, .80, zf - .45)], .035, "paint", 8)]
            out += self.slick((s*1.60, .32, za), .32, .24, .14, s)
            out += [self.tube([(s*1.40, .32, za), (s*1.60, .32, za)], .05, "steel", 9), self.tube([(s*1.41, .32, za), (s*1.41, .72, za + .30), (s*1.45, 1.10, za + .34)], .06, "paint", 10), self.tube([(s*1.42, .36, za), (s*1.42, .95, za - .25)], .035, "steel", 8)]
        return out

    # ---------------------------------------------------------------- wnętrze i rampa
    def ramp(self, shell):
        """Rampa z rysunku: zawias na STA rampy, krawędź przy (2062, 725). Górna klapa wsunięta w rampę, jak w locie z otwartym tyłem."""
        low = [C(1700, 900), C(1700, 806), C(1842, 774), C(2042, 688), C(2064, 727), C(2064, 900)]
        taken = [shell.take(way, low) for way in "lr"]
        flat = lambda a, b: [(-.98, Z(a)), (.98, Z(a)), (.98, Z(b)), (-.98, Z(b))]        # płaskie dno nie jest skierowane na żadną burtę
        taken.append(shell.take("b", flat(1700, 2064)))
        for way in "lr":                                                               # górna klapa schowana: otwarty tył
            shell.take(way, [C(2042, 688), C(2120, 640), C(2240, 566), C(2240, 900), C(2064, 900), C(2064, 727)])
        shell.take("b", flat(2064, 2215))
        out = [m.mesh() for m in taken] + [self.inside(m) for m in taken]
        a, b = (RAMP[1] + .015, RAMP[2] - .02), (Y(727) + .14, Z(2050))
        out.append(self.loft([[(x, y - q, z) for x, q in ((k, 0), (-k, 0), (-k, .05), (k, .05), (k, 0))] for (y, z), k in ((a, 1.14), (b, 1.10))], "deck"))
        slope = -np.degrees(np.arctan2(b[0] - a[0], a[1] - b[1]))
        for t in np.linspace(.08, .94, 9):
            out.append(self.box((0, a[0] + (b[0] - a[0])*t + .012, a[1] + (b[1] - a[1])*t), (2.0, .02, .04), "steel", (-slope, 0, 0), .004))
        for x in (-.75, 0, .75):                                                       # trapy pomocnicze złożone na rampie
            t = .80
            out.append(self.box((x, a[0] + (b[0] - a[0])*t + .05, a[1] + (b[1] - a[1])*t), (.52, .06, .55), "liner", (-slope, 0, 0), .012))
        return out

    def interior(self):
        out = [self.box((0, .95, (Z(400) + RAMP[2])/2), (2.36, .04, Z(400) - RAMP[2]), "deck", bevel=.004)]
        out += [self.box((s*.85, 1.95, Z(392)), (.86, 1.95, .04), "liner", bevel=.02) for s in (1, -1)]
        out += [self.box((x, .975, (Z(420) + RAMP[2])/2), (.05, .012, Z(420) - RAMP[2]), "steel", bevel=.002) for x in (-.6, .6)]
        for s in (1, -1):
            out += self.bench((s*1.05, .97, (Z(560) + Z(1680))/2), 7.6, -90*s)
        out += [self.box((0, 1.05, Z(215)), (1.7, .03, 1.2), "liner", bevel=.004), self.box((0, 1.55, Z(118)), (1.5, .34, .20), "black", (14, 0, 0), .04), self.box((0, 1.30, Z(165)), (.42, .5, .6), "black", bevel=.04)]
        for s in (1, -1):
            out += self.seat((s*.54, 1.42, Z(222)), .50, .66) + self.crew((s*.54, 1.47, Z(220))) + [self.box((s*.54, 1.58, Z(118) - .11), (.34, .16, .01), "screen", (14, 0, 0), .003)]
        return out

    def rotor(self, hub, phase, turn):
        """Trójłopatowa głowica; `turn` = -1 odwraca profil łopat (wirniki kręcą się przeciwnie)."""
        h = np.array(hub, float)
        out = [self.lathe([(0, -.14), (.16, -.14), (.24, -.08), (.24, .08), (.16, .14), (.13, .20), (0, .21)], "steel", h, "y", 20)]
        for k in range(3):
            arm = [self.box((.40, 0, 0), (.42, .15, .18), "steel", bevel=.03), self.lathe([(0, -.17), (.08, -.17), (.10, -.10), (.10, .10), (.08, .17), (0, .17)], "steel", (.75, 0, 0), "y", 14), self.lathe([(0, .55), (.075, .55), (.085, .98), (.065, 1.35), (0, 1.35)], "steel", (0, 0, 0), "x", 12), self.tube([(.42, .02, .16), (1.05, .02, .17)], .035, "black", 8), self.tube([(.62, -.05, -.18), (.28, -.42, -.16)], .018, "steel", 6)]
            arm += self.blade(1.30, 9.14, .64, .075, droop=.22, twist=9, collar=False)
            if turn < 0:
                for m in arm:
                    m.vertices = m.vertices*[1, 1, -1]
                    m.triangles = m.triangles[:, ::-1]
            out += [self.turned(self.placed(m, h), 2*np.pi/3*k + phase, h) for m in arm]
        return out

    def markings(self, e, b):
        out = []
        for way in "lr":
            out += e.text(way, "UNITED STATES ARMY", C(1180, 592), .24, "ink", stroke=.16) + b.text(way, "22280", C(1960, 395), .24, "ink", stroke=.16)
        return out

    def parts(self):
        shell, a, b = self.fuselage(), self.pylon_front(), self.pylon_rear()
        edge = copy.deepcopy(shell)
        hull = self.glaze(shell, edge)
        ramp = self.ramp(shell)
        hull += [m.mesh() for m in (shell, a, b)] + [self.inside(shell)] + self.seams(edge, a, b) + self.pods() + self.engines() + self.outside() + self.gear() + self.interior() + self.markings(edge, b)
        return dict(hull=hull, cargo_ramp=ramp, rotor_front=self.rotor(FRONT, 0., 1), rotor_rear=self.rotor(REAR, np.pi/3, -1))
