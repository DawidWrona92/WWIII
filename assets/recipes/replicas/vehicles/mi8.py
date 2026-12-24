"""Mi-8T: kadłub z rysunku Mi-8MT (bok, góra, przód, przekroje 1-13), napęd i śmigło ogonowe po prawej jak w Mi-8T (luki w su_mi8.json)."""
import copy

import numpy as np
from mi24 import Mi24

K = .005113
P = lambda u, v: (2.2 + (1175 - u)*K, (1030 - v)*K)                                    # kadłub: piksele boku -> (z, y)
T = lambda u, v: P(1760 + 1.2*u, 1.2*v)                                                # belka ogonowa
F = lambda u, v: ((745 - u)/287.6, .72 + (1290 - v)/287.6)                             # przód -> (x, y)
HUB, TAIL = (0, 4.55, 2.2), (-.73, 4.65, -10.58)
RAMP = (0, .95, .05)


class Mi8(Mi24):
    RADIUS, WIDTH = .43, .28
    ROTOR, SMALL, SIDE, NUMBER = (10.645, .52, .24), (1.955, .27), -1, "52"
    NODES = {"rotor_main": HUB, "rotor_tail": TAIL, "damage_smoke_puff": (.85, 3.3, 2.2), "hub_main_l": (2.22, .43, .92), "hub_main_r": (-2.22, .43, .92), "hub_tail_l": (.16, .295, 5.18), "hub_tail_r": (-.16, .295, 5.18)}
    RADII = {"hub_tail_l": .295, "hub_tail_r": .295}
    KEEP = ("damage_smoke_puff",)
    MEDICAL = False

    # ---------------------------------------------------------------- poszycie
    def fuselage(self):
        def S(u, bottom, top, w):
            z, b = P(u, bottom)
            h = (bottom - top)*K
            return (z, (0, b), (w*.74, b + .02*h), (w*1.01, b + .20*h), (w*.98, b + .62*h), (w*.62, b + .985*h), (0, b + h))
        rows = [S(124, 768, 700, .20), S(135, 782, 678, .36), S(150, 800, 655, .52), S(180, 830, 612, .72), S(225, 852, 560, .93), S(262, 866, 530, 1.05), S(345, 879, 500, 1.20), S(470, 887, 482, 1.26), S(560, 890, 477, 1.27),
                S(1500, 890, 478, 1.27), S(1600, 888, 480, 1.26), S(1700, 881, 484, 1.23), S(1800, 866, 486, 1.17), S(1900, 826, 492, 1.05), S(2000, 758, 503, .84), S(2060, 682, 520, .66), S(2100, 590, 545, .48)]
        u = np.r_[124, 129, 135, 142, 150, 163, 180, 200, 225, 242, 262, 285, 310, 345, 390, 430, 470, 515, np.arange(560, 1560, 72), np.arange(1560, 2000, 36), 2000, 2030, 2060, 2082, 2100]
        return self.body(rows, [P(q, 0)[0] for q in u], (.85, .9, .95, .95), tip=(0, P(0, 735)[1], P(118, 0)[0]), tail=(0, P(0, 565)[1], P(2110, 0)[0]))

    def boom(self):
        def S(z, bottom, top, w):
            h = top - bottom
            return (z, (0, bottom), (w*.86, bottom), (w, bottom + h*.45), (w*.86, top), (0, top))
        a, b = (lambda u, lo, hi: (P(u, 0)[0], P(0, lo)[1], P(0, hi)[1])), (lambda u, lo, hi: (T(u, 0)[0], T(0, lo)[1], T(0, hi)[1]))
        rows = [S(*a(1500, 520, 360), .60), S(*a(1640, 520, 347), .70), S(*a(1900, 530, 343), .64), S(*a(2108, 552, 344), .54), S(*b(420, 448, 292), .47), S(*b(900, 422, 302), .36), S(*b(1300, 399, 312), .27), S(*b(1440, 388, 320), .16), S(*b(1480, 372, 335), .06)]
        zs = [P(q, 0)[0] for q in (1500, 1570, 1640, 1720, 1800, 1900, 2000, 2108)] + [T(q, 0)[0] for q in (420, 540, 660, 780, 900, 1000, 1100, 1200, 1300, 1370, 1440, 1480)]
        return self.body(rows, zs, (.98, .98, .98), tail=(0, T(0, 355)[1], T(1500, 0)[0]))

    def engines(self):
        def S(u, v, w, h):
            z, y = P(u, v)
            return (z, (0, 2.45), (w*1.06, 2.45), (w, 3.02), (w*.95, y - .16), (h, y + .01), (0, y - .05))
        rows = [S(640, 352, .60, .32), S(690, 330, .72, .34), S(760, 321, .76, .35), S(900, 319, .80, .35), S(1180, 319, .80, .34), S(1330, 345, .70, .3)]
        return self.body(rows, [P(q, 0)[0] for q in (640, 662, 690, 725, 760, 830, 900, 1000, 1100, 1180, 1260, 1330)], (.4, .5, .85, .9), tip=(0, 3.05, P(634, 0)[0]))

    def gearbox(self):
        def S(u, v, a=1.):
            z, y = P(u, v)
            h = y - 2.7
            return (z, (0, 2.45), (1.0*a, 2.45), (.88*a, 2.98), (.70*a, 2.7 + h*.56), (.34*a, 2.7 + h*.94), (0, y))
        rows = [S(892, 246, .94), S(910, 240, .97), S(960, 237, 1.0), S(1370, 237, 1.0), S(1450, 252, .97), S(1530, 288, .90), S(1610, 325, .80), S(1700, 352, .66)]
        return self.body(rows, [P(q, 0)[0] for q in (892, 900, 910, 935, 960, 1060, 1170, 1270, 1370, 1410, 1450, 1490, 1530, 1570, 1610, 1655, 1700)], (.3, .6, .9, .9), tip=(0, 3.3, P(889, 0)[0]), tail=(0, 3.2, P(1740, 0)[0]))

    def glaze(self, shell, edge):
        out = []
        r = lambda *p: self.round_corners(p, .05, 4)
        def cut(way, poly, w=.03, m="paint"):
            out.append(shell.take(way, poly).mesh("glass", -.004))
            out.append(edge.line(way, poly, w, m, .007, .08, True))
        f = lambda *p: r(*(F(*q) for q in p))
        m = lambda *p: tuple((1490 - u, v) for u, v in p)
        cut("f", f((690, 824), (800, 824), (816, 988), (674, 988)))
        cut("f", f((674, 1024), (816, 1024), (816, 1124), (674, 1124)))
        cut("f", f((674, 1150), (816, 1150), (816, 1240), (674, 1240)))
        for g in (lambda *p: p, m):
            cut("f", f(*g((826, 828), (912, 848), (940, 1008), (840, 990))))
            cut("f", f(*g((840, 1032), (940, 1052), (944, 1120), (915, 1195), (840, 1225))))
        for way in "lr":
            cut(way, r(P(272, 588), P(334, 606), P(292, 724), P(212, 698)))
            cut(way, r(P(362, 598), P(438, 598), P(440, 732), P(318, 736)), .035, "black")
            for u in (647, 787, 962, 1145, 1283, 1475):
                c = np.array(P(u, 667))
                q = [tuple(c + .185*np.array([np.cos(a), np.sin(a)])) for a in 2*np.pi*np.arange(16)/16]
                cut(way, q, .032, "black")
        return out

    def seams(self, e, cowl, boom):
        out = []
        side = [[(546, 478), (546, 888)], [(556, 580), (1590, 582)], [(748, 480), (748, 575)], [(1588, 480), (1588, 888)], [(1715, 578), (1590, 872)], [(1590, 582), (1718, 578), (1930, 567)], [(1735, 630), (1790, 765), (1790, 868)], [(1790, 765), (1975, 698)], [(348, 505), (348, 590)], [(300, 748), (300, 835)], [(172, 748), (460, 746)], [(205, 835), (400, 833), (432, 765)], [(546, 860), (1590, 860)], [(1095, 582), (1095, 860)]]
        for way in "lr":
            out += [e.line(way, [P(*p) for p in q], .011) for q in side]
            for box in ([(482, 708), (540, 708), (540, 762), (482, 762)], [(482, 772), (540, 772), (540, 828), (482, 828)], [(1532, 670), (1574, 670), (1574, 692), (1532, 692)], [(850, 730), (880, 730), (880, 752), (850, 752)]):
                out.append(e.line(way, self.round_corners([P(*p) for p in box], .04, 3), .010, closed=True))
            out += [e.patch(way, [P(1870 + 14*k, 700), P(1879 + 14*k, 700), P(1879 + 14*k, 672), P(1870 + 14*k, 672)], "black") for k in range(5)]
            out += [cowl.line(way, [P(*p) for p in q], .010) for q in ([(908, 298), (1370, 298)], [(1366, 240), (1366, 455)], [(908, 250), (908, 455)], [(1100, 300), (1100, 455)])]
            out += [boom.line(way, [T(*p) for p in q], .010) for q in ([(197, 290), (197, 440)], [(414, 290), (414, 448)], [(805, 300), (805, 428)], [(1298, 312), (1298, 398)], [(414, 392), (1298, 367)], [(640, 296), (640, 440)], [(1050, 305), (1050, 412)])]
        # drzwi przesuwne po lewej i ich szyna
        out += [e.line("l", [P(*p) for p in ((570, 587), (724, 587), (724, 870), (570, 870))], .016, closed=True), e.line("l", [P(552, 580), P(892, 580)], .045, "paint", .02), e.line("l", [P(585, 730), P(585, 768)], .03, "black", .015)]
        return out

    # ---------------------------------------------------------------- wyposażenie zewnętrzne
    def outside(self, e, boom):
        out = []
        for s in (1, -1):
            c = np.array([s*.315, 3.10, P(640, 0)[0]])                                 # okrągłe wloty silników TW2-117
            out += [self.lathe([(.285, -.12), (.325, -.10), (.335, .04), (.31, .115), (.275, .125), (.25, .09), (.235, -.06), (.285, -.12)], "paint", c, "z", 26), self.lathe([(0, .03), (.25, .03), (.25, .05), (0, .05)], "soot", c, "z", 22), self.lathe([(0, .05), (.10, .05), (.085, .10), (.04, .15), (0, .16)], "steel", c, "z", 14)]
            z, y = P(1050, 400)
            out += self.exhaust((s*.86, y + .06, z), s)
            out += [self.lathe([(0, 0), (.055, 0), (.045, s*.04), (0, s*.05)][::s], "lamp" if s > 0 else "rear", (s*.93, P(0, 768)[1], P(218, 0)[0]), "x", 12)]
            out += [self.tube([(s*.72, P(0, 838)[1], P(238, 0)[0]), (s*.86, P(0, 890)[1], P(226, 0)[0]), (s*.88, P(0, 893)[1], P(196, 0)[0])], .014, "black", 6)]
        out += self.fan((0, P(0, 288)[1], P(886, 0)[0]))
        # zbiorniki zewnętrzne; prawy dłuższy, z nagrzewnicą KO-50 z przodu
        def tank(s, z0, z1, r, x, y):
            n = 5
            nose = [(r*np.sin(a), z1 - r*1.35*(1 - np.cos(a))) for a in np.linspace(0, np.pi/2, n)]
            back = [(r*np.sin(a), z0 + r*1.1*(1 - np.cos(a))) for a in np.linspace(np.pi/2, 0, n)]
            q = [self.lathe((nose + back)[::-1], "paint", (s*x, y, 0), "z", 24)] + [self.lathe([(r, z - .03), (r + .012, z - .025), (r + .012, z + .025), (r, z + .03), (r, z - .03)], "seam", (s*x, y, 0), "z", 24) for z in np.linspace(z0 + .55, z1 - .95, 4)]
            for m in q:                                                                # od środka płasko przy burcie
                m.vertices[:, 0] = s*np.maximum(s*m.vertices[:, 0], 1.215)
            return q
        out += tank(1, .44, 3.73, .365, 1.34, 1.10) + tank(-1, .60, 4.10, .365, 1.34, 1.10) + tank(-1, 3.3, 5.45, .26, 1.30, 1.12)
        out += [self.lathe([(.14, 0), (.16, .0), (.16, .05), (.13, .06), (.12, .01), (0, .01), (0, .0)], "black", (-1.30, 1.12, 5.41), "z", 16)]
        # lusterka i reflektor, stopień, szyna zewnętrzna
        out += [self.box((0, .69, 3.4), (.9, .06, 1.2), "paint", bevel=.02), self.lathe([(0, 0), (.10, 0), (.10, .05), (0, .06)][::-1], "lamp", (.35, .70, 5.9), "y", 14), self.lathe([(0, 0), (.10, 0), (.10, .05), (0, .06)][::-1], "lamp", (-.35, .70, 5.9), "y", 14)]
        # anteny na belce, osłona radaru dopplerowskiego, światło ostrzegawcze
        for u, v in ((160, 240), (495, 232)):
            z, y = T(u, 292)
            out.append(self.wing([((0, y - .02, z + .10), .22, .035), ((0, T(0, v)[1], z - .08), .17, .02)]))
        z, y = T(570, 440)
        out += [self.box((0, y - .15, z), (.50, .46, 1.0), "paint", bevel=.10), self.lathe([(0, 0), (.06, 0), (.055, .09), (0, .11)], "rear", (0, T(0, 296)[1], T(550, 0)[0]), "y", 12), self.lathe([(0, 0), (.06, 0), (.055, .08), (0, .10)], "rear", (0, .66, 2.9), "y", 12)]
        out += [self.lathe([(0, 0), (.035, 0), (.035, .02), (0, .025)], "lamp", (0, T(0, 303)[1], T(q, 0)[0]), "y", 8) for q in (320, 770, 1000)]
        return out

    def gear(self):
        out = []
        top, low = P(1340, 580), P(1590, 0)[0]
        for s in (1, -1):
            hub = np.array([s*2.22, .43, .92])
            out += self.slick(hub, .43, .28, .20, s)
            out += [self.tube([(s*1.24, top[1], top[0]), (s*1.72, 1.32, 1.14)], .052, "paint", 11), self.tube([(s*1.70, 1.35, 1.14), (s*2.0, .55, .96)], .036, "steel", 10), self.tube([(s*.80, .78, 1.02), (s*2.06, .44, .92)], .055, "paint", 11), self.tube([(s*.80, .80, low), (s*2.02, .44, .90)], .042, "paint", 10), self.tube([(s*1.98, .43, .92), (s*2.2, .43, .92)], .05, "steel", 10)]
            out += self.slick((s*.16, .295, 5.18), .295, .17, .13, s)
        return out + [self.tube([(-.10, .295, 5.18), (.10, .295, 5.18)], .04, "paint", 9), self.tube([(0, .30, 5.20), (0, .50, 5.42), (0, .80, 5.46)], .055, "paint", 11), self.tube([(0, .52, 5.42), (0, .78, 4.85)], .03, "paint", 8)]

    def tail(self):
        at = lambda u, v: (0, T(u, v)[1], T(u, v)[0])
        c = lambda a, b: (b - a)*K*1.2
        out = [self.wing([(at(1318, 392), c(1318, 1448), .22), (at(1335, 308), c(1335, 1512), .23), (at(1415, 237), c(1415, 1556), .20), (at(1510, 150), c(1510, 1588), .18), (at(1570, 85), c(1570, 1628), .18), (at(1590, 70), c(1590, 1618), .04)])]
        z, y = T(1088, 345)
        out += self.both(self.wing([((.25, y, z), .80, .10), ((1.80, y, z - .03), .70, .08), ((1.88, y, z - .10), .55, .03)], axis="y"))
        x0 = np.array([0, TAIL[1], TAIL[2]])
        gear = [self.lathe([(0, -.13), (.13, -.11), (.21, .03), (.21, .20), (.16, .40), (.12, .58), (0, .58)], "paint", x0, "x", 18), self.lathe([(0, .58), (.075, .58), (.075, .64), (0, .64)], "steel", x0, "x", 14)]
        out += [self.flip(m) for m in gear]
        a, b, d = T(1190, 405), T(1292, 400), T(1288, 545)
        out += [self.tube([(s*.10, a[1], a[0]), (0, d[1], d[0])], .022, "paint", 7) for s in (1, -1)] + [self.tube([(0, b[1], b[0]), (0, d[1], d[0])], .03, "paint", 8), self.box((0, d[1] - .02, d[0]), (.12, .03, .20), "steel", bevel=.01)]
        out += self.both(self.tube([(.45, P(0, 350)[1] - .10, P(1720, 0)[0]), (1.80, y + .03, z - .05)], .004, "black", 4))
        return out

    def mast(self):
        z = HUB[2]
        return [self.lathe([(0, 3.88), (.36, 3.90), (.33, 3.98), (.15, 4.05), (.12, 4.38), (0, 4.38)], "steel", (0, 0, z), "y", 20), self.lathe([(0, 4.02), (.36, 4.02), (.38, 4.05), (.36, 4.09), (0, 4.10)], "black", (0, 0, z), "y", 22), self.wing([((0, 3.95, z + .60), 1.2, .60), ((0, 4.10, z - .25), .6, .5)])]

    # ---------------------------------------------------------------- wnętrze
    def cockpit(self):
        out = [self.box((0, 1.0, 6.1), (1.4, .03, 1.5), "liner", bevel=.004), self.box((0, 1.62, 5.36), (2.0, 1.3, .03), "liner", bevel=.01), self.box((0, 1.25, 6.75), (.40, .50, .35), "black", bevel=.03)]
        for s in (1, -1):
            out += self.seat((s*.52, 1.32, 6.02), .48, .62) + self.crew((s*.52, 1.37, 6.05)) + [self.box((s*.50, 1.72, 6.78), (.52, .34, .08), "black", (12, 0, 0), .03), self.box((s*.50, 1.74, 6.735), (.30, .14, .01), "screen", (12, 0, 0), .004)]
        return out

    def cabin(self):
        return self.bench((.92, .97, 2.7), 4.2, -90) + self.bench((-.92, .97, 2.7), 4.2, 90)

    def kit(self):
        return []

    def markings(self, e, boom):
        out = []
        for way in "lr":
            z, y = T(500, 365)
            out += self.star(boom, way, (z, y), .34)
            out += self.cross(e, way, P(1850, 668), .66) if self.MEDICAL else e.text(way, self.NUMBER, P(1690, 640), .42, "yellow", stroke=.15)
        if self.MEDICAL:
            out += self.cross(e, "l", P(648, 800), .56)
        return out

    def parts(self):
        shell, boom, deck, box = self.fuselage(), self.boom(), self.engines(), self.gearbox()
        edge = copy.deepcopy(shell)
        hull = self.glaze(shell, edge)
        out = self.doors(shell) if self.MEDICAL else {}
        skin = self.seams(edge, box, boom) + self.markings(edge, boom)
        if self.MEDICAL:                                                               # linie i znaki leżące na rampie jadą razem z nią
            moving = [m for m in skin if (lambda c: c[1] < 2.33 and c[2] < RAMP[2] - (c[1] - .8)*.43)(m.vertices.mean(axis=0))]
            out["medical_ramp"] += moving
            skin = [m for m in skin if not any(m is q for q in moving)] + [self.inside(shell)]
        hull += [m.mesh() for m in (shell, boom, deck, box)] + skin + self.outside(edge, boom) + self.gear() + self.tail() + self.mast() + self.cockpit() + self.cabin() + self.kit()
        hull += [self.box((0, .95, 2.55), (2.0, .03, 5.0), "liner", bevel=.004)]
        return dict(out, hull=hull, rotor_main=self.rotor(), rotor_tail=self.small_rotor())
