"""Mi-24D z rysunków "AiV" 3/96: bok, rzut z góry, przód i przekroje (źródła i luki w su_mi24.json)."""
import copy

import numpy as np
from helicopter import Helicopter

K = .004934
M = lambda u, v: (1.55 + (1335 - u)*K, (946 - v)*K)                                    # przednia część boku: piksele -> (z, y)
N = lambda u, v: (-.646 - u*K, 5.754 - v*K)                                            # belka i statecznik
HUB, TAIL = (0, 4.03, 1.55), (.66, 4.18, -8.98)


class Mi24(Helicopter):
    RADIUS, WIDTH = .36, .30
    RADII = {"hub_tail_l": .25, "hub_tail_r": .25}
    NODES = {"rotor_main": HUB, "rotor_tail": TAIL, "chin_turret": (0, .66, 6.86), "chin_gun": (0, -.06, .10), "gun_barrels": (0, 0, 0), "muzzle_flash": (0, 0, .98), "damage_smoke_puff": (.85, 2.9, 1.7),
             "rocket_l": (1.75, 1.22, 1.30), "rocket_r": (-1.75, 1.22, 1.30), "atgm_l": (3.33, .92, .80), "atgm_r": (-3.33, .92, .80),
             "hub_main_l": (1.47, .36, -.07), "hub_main_r": (-1.47, .36, -.07), "hub_tail_l": (.16, .25, 4.21), "hub_tail_r": (-.16, .25, 4.21)}
    MATERIALS = {**Helicopter.MATERIALS, "paint": dict(color=(84, 88, 58), rough=.72, dust=.2), "missile": dict(color=(112, 114, 98), rough=.6, dust=.15), "yellow": dict(color=(204, 168, 40), rough=.7, dust=.1)}
    NUMBER = "34"
    ROTOR, SMALL, SIDE = (8.65, .58, .16), (1.955, .27), 1                              # promień, cięciwa, zwis; śmigło ogonowe i jego burta (1 = lewa)

    def fuselage(self):
        def S(u, v0, v1, wb, w1, y1, w2, y2, wt, f=M):
            z, yb = f(u, v0)
            return (z, (0, yb), (wb, yb + .012), (w1, y1), (w2, y2), (wt, f(u, v1)[1] - .025), (0, f(u, v1)[1]))
        rows = [S(212, 772, 740, .08, .12, .93, .11, .98, .07), S(225, 786, 728, .16, .25, .93, .24, 1.02, .16), S(260, 798, 716, .28, .38, .94, .36, 1.07, .28), S(340, 818, 688, .36, .55, .96, .52, 1.15, .42), S(470, 824, 632, .42, .69, 1.0, .60, 1.36, .46), S(560, 825, 592, .45, .74, 1.02, .63, 1.50, .47), S(645, 825, 568, .46, .77, 1.05, .67, 1.60, .47),
                S(775, 825, 500, .47, .80, 1.10, .77, 1.80, .56), S(815, 825, 470, .47, .81, 1.12, .795, 1.95, .66), S(950, 825, 468, .48, .825, 1.15, .82, 1.95, .72), S(1500, 825, 462, .48, .81, 1.15, .82, 1.95, .70), S(1640, 820, 440, .48, .80, 1.18, .81, 2.0, .64), S(1745, 800, 405, .46, .765, 1.25, .80, 2.05, .56), S(1820, 780, 370, .43, .72, 1.32, .76, 2.10, .50), S(1940, 742, 352, .38, .62, 1.45, .70, 2.20, .42),
                S(200, 945, 572, .30, .50, 1.55, .58, 2.30, .34, N), S(355, 893, 572, .22, .36, 1.72, .43, 2.36, .27, N), S(800, 812, 572, .17, .28, 2.0, .35, 2.45, .22, N), S(1240, 735, 572, .13, .21, 2.32, .27, 2.60, .17, N), S(1420, 700, 572, .07, .12, 2.46, .15, 2.62, .10, N), S(1600, 668, 575, .02, .04, 2.5, .05, 2.65, .03, N)]
        u = np.r_[212, 218, 225, 240, 260, 285, 310, 340, 380, 425, 470, 515, 560, 600, 645, 690, 735, 775, 795, 815, 860, 950, np.arange(1040, 1745, 70), 1745, 1820, 1880, 1940]
        zs = np.r_[[M(q, 0)[0] for q in u], [N(q, 0)[0] for q in (200, 280, 355, 450, 560, 680, 800, 920, 1040, 1140, 1240, 1330, 1420, 1510, 1600)]]
        return self.body(rows, zs, (.85, .95, .9, .85), tip=(0, .945, 7.11), tail=(0, 2.52, -8.58))

    def engines(self):
        """Dwie gondole pod wspólnym grzbietem: przekrój z wgłębieniem pośrodku."""
        def S(u, v, w, h):
            z, y = M(u, v)
            return (z, (0, 2.10), (w*.97, 2.12), (w, 2.40), (w*.97, y - .16), (h, y), (0, y - .035))
        rows = [S(792, 345, .56, .30), S(815, 335, .66, .32), S(870, 324, .76, .33), S(950, 318, .80, .34), S(1045, 313, .81, .35), S(1180, 316, .79, .35), S(1290, 345, .66, .30)]
        return self.body(rows, [M(q, 0)[0] for q in (792, 803, 815, 840, 870, 910, 950, 1000, 1045, 1110, 1180, 1220, 1255, 1290)], (.4, .5, .8, .9), tip=(0, 2.45, 4.235))

    def gearbox(self):
        """Osłona przekładni: przekrój G/D, z tyłu schodzi w belkę."""
        def S(u, v, a=1.):
            z, y = M(u, v)
            h = y - 2.2
            return (z, (0, 2.1), (.80*a, 2.12), (.80*a, 2.42), (.66*a, 2.2 + h*.58), (.34*a, 2.2 + h*.93), (0, y))
        rows = [S(1046, 242, .93), S(1062, 237, .97), S(1120, 235, 1.0), S(1500, 237, 1.0), S(1650, 239, .97), S(1750, 252, .90), S(1820, 272, .80), S(1900, 305, .66), S(1965, 345, .50)]
        return self.body(rows, [M(q, 0)[0] for q in (1046, 1053, 1062, 1090, 1120, 1210, 1300, 1400, 1500, 1580, 1650, 1700, 1750, 1785, 1820, 1860, 1900, 1965)], (.3, .6, .9, .9), tip=(0, 2.9, 2.985), tail=(0, 2.6, -1.62))

    # ---------------------------------------------------------------- kabiny
    def bubble(self, stations, base, dense):
        """Kopuła kabiny: (u, v góry, połowa szerokości przy ramie, y ramy)."""
        rows = []
        for u, v, w, y in stations:
            z, top = M(u, v)
            h = top - y
            rows.append((z, (0, y - .12), (w*.96, y - .10), (w, y + h*.30), (w*.80, y + h*.80), (w*.34, top - h*.02), (0, top)))
        return self.body(rows, [M(q, 0)[0] for q in dense], (.2, .9, .9, .9))

    def canopies(self):
        front = self.bubble([(243, 708, .30, 1.09), (262, 655, .36, 1.10), (285, 606, .42, 1.13), (340, 580, .50, 1.24), (400, 564, .53, 1.36), (470, 556, .52, 1.50), (520, 552, .46, 1.62)], 0, (243, 252, 262, 273, 285, 300, 320, 340, 370, 400, 435, 470, 520))
        back = self.bubble([(494, 570, .33, 1.66), (520, 532, .40, 1.68), (550, 492, .44, 1.72), (585, 458, .47, 1.77), (640, 443, .49, 1.86), (700, 445, .50, 1.95), (780, 462, .50, 2.03), (840, 474, .48, 2.05)], 0, (494, 507, 520, 535, 550, 567, 585, 610, 640, 670, 700, 740, 780, 840))
        out = []
        e1, e2 = copy.deepcopy(front), copy.deepcopy(back)
        def cut(shell, edge, way, poly, w=.022):
            out.append(shell.take(way, poly).mesh("glass", -.003))
            out.append(edge.line(way, poly, w, "black", .003, .08, True))
        r = lambda *p: self.round_corners(p, .03, 3)
        cut(front, e1, "f", r((-.23, 1.21), (.23, 1.21), (.26, 1.56), (.19, 1.64), (-.19, 1.64), (-.26, 1.56)))
        cut(back, e2, "f", r((-.24, 1.90), (.24, 1.90), (.27, 2.16), (.19, 2.30), (-.19, 2.30), (-.27, 2.16)))
        cut(front, e1, "t", r((-.26, M(310, 0)[0]), (.26, M(310, 0)[0]), (.27, M(452, 0)[0]), (-.27, M(452, 0)[0])))
        cut(back, e2, "t", r((-.24, M(600, 0)[0]), (.24, M(600, 0)[0]), (.25, M(690, 0)[0]), (-.25, M(690, 0)[0])))
        for way in "lr":
            cut(front, e1, way, r(M(262, 708), M(318, 688), M(290, 628), M(276, 632)))
            cut(front, e1, way, r(M(305, 606), M(362, 676), M(452, 624), M(456, 588), M(420, 584), M(340, 594)))
            cut(back, e2, way, r(M(512, 562), M(545, 594), M(700, 556), M(694, 470), M(600, 470), M(560, 498)))
            cut(back, e2, way, r(M(716, 550), M(764, 528), M(752, 490), M(712, 470)))
        out += [front.mesh(), back.mesh()]
        for z, x, y, t in ((M(425, 0)[0], 0, .80, 0), (M(665, 0)[0], 0, 1.36, 0)):
            out += self.seat((x, y, z), .46, .55) + self.crew((x, y + .03, z + .04))
        out += [self.box((0, 1.30, M(315, 0)[0]), (.50, .20, .10), "black", (20, 0, 0), .03), self.box((0, 1.88, M(560, 0)[0]), (.56, .18, .12), "black", (20, 0, 0), .03), self.box((.10, 1.46, M(318, 0)[0]), (.14, .12, .22), "black", bevel=.02)]
        out += [self.tube([(-.10, 1.93, 6.26 - .62), (.10, 2.10, 6.26 - .72)], .008, "black", 5), self.tube([(-.14, 1.26, 6.96), (.02, 1.45, 6.88)], .008, "black", 5)]
        return out

    # ---------------------------------------------------------------- poszycie
    def openings(self, shell):
        self._edge = copy.deepcopy(shell)
        out = []
        for way in "lr":
            for u in (1055, 1170, 1308, 1420):
                q = self.round_corners([M(u - 27, 625), M(u + 27, 625), M(u + 27, 571), M(u - 27, 571)], .04, 4)
                out += [shell.take(way, q).mesh("glass", -.004), self._edge.line(way, q, .03, "black", .004, .1, True)]
        out += [self.box((0, 1.0, 2.0), (1.40, .03, 3.2), "liner", bevel=.004), self.box((0, 2.25, 2.0), (1.30, .03, 3.2), "liner", bevel=.004), self.box((0, 1.62, 3.62), (1.38, 1.22, .03), "liner", bevel=.004), self.box((0, 1.62, .35), (1.38, 1.22, .03), "liner", bevel=.004)]
        out += self.bench((.12, 1.02, 2.0), 2.4, 90)[:4] + self.bench((-.12, 1.02, 2.0), 2.4, -90)[:4]
        return out

    def seams(self, e, cowl):
        out = []
        side = [[(987, 517), (1238, 517), (1238, 743), (987, 743), (987, 517)], [(987, 636), (1238, 636)], [(778, 470), (778, 740), (310, 740)], [(310, 740), (920, 740), (920, 822)], [(920, 478), (920, 740)], [(940, 478), (940, 748)], [(940, 748), (1498, 748), (1498, 480)], [(650, 745), (650, 822)], [(540, 748), (540, 822)], [(1615, 490), (1615, 690)], [(1848, 490), (1848, 650)], [(1740, 650), (1990, 650)], [(778, 535), (650, 570)]]
        aft = [[(355, 575), (355, 890)], [(160, 575), (160, 705)], [(0, 706), (350, 706)], [(355, 622), (1240, 602)], [(355, 815), (1240, 706)], [(810, 610), (810, 760)], [(1240, 575), (1240, 732)], [(68, 710), (68, 865)], [(545, 575), (545, 850)], [(985, 575), (985, 780)], [(0, 866), (350, 866)]]
        for way in "lr":
            out += [e.line(way, [M(*p) for p in q], .010) for q in side] + [e.line(way, [N(*p) for p in q], .008) for q in aft]
            for u in (1033, 1212, 1290, 1358):                                         # wloty pod podłogą
                q = self.round_corners([M(u - 24, 803), M(u + 24, 803), M(u + 24, 772), M(u - 24, 772)], .07, 4)
                out.append(e.line(way, q, .010, closed=True))
            for u in (335, 430, 682, 896):
                out.append(e.patch(way, [M(u - 16, 782), M(u + 16, 782), M(u + 16, 762), M(u - 16, 762)], "black"))
            out += [e.line(way, [M(970, 505), M(1185, 503)], .035, "black", .012)]
            out += [cowl.line(way, [M(*p) for p in q], .009) for q in ([(1060, 290), (1500, 290)], [(1500, 240), (1500, 470)], [(1650, 245), (1670, 350)], [(1500, 285), (1650, 285)], [(1055, 315), (1150, 470)], [(1510, 362), (1700, 358), (1510, 470)])]
            out += [cowl.patch(way, [M(u, 272), M(u + 9, 272), M(u + 9, 245), M(u, 245)], "black") for u in (1620, 1634)]
        return out

    def sides(self, e):
        """Filtry PZU, wyloty silników, klamki, stopnie, reflektory i osłony golenia."""
        out = []
        for s in (1, -1):
            c = np.array([s*.33, 2.70, 4.30])
            out += [self.lathe([(0, -.10), (.20, -.09), (.255, 0), (.262, .09), (.235, .20), (.17, .28), (.08, .33), (0, .34)], "paint", c, "z", 24), self.lathe([(.262, .06), (.272, .07), (.272, .10), (.262, .11), (.262, .06)], "seam", c, "z", 24)]
            out += [self.lathe([(0, -.30), (.27, -.28), (.27, -.05), (.20, -.02), (0, -.02)], "soot", c + [0, 0, -.02], "z", 22), self.tube([c + [s*.05, -.22, .0], c + [s*.22, -.30, -.28]], .022, "paint", 7)]
            z, y = M(1235, 392)
            out += self.exhaust((s*.80, y, z), s)
            # kuliste osłony kół głównych
            z, y = M(1750, 762)
            out.append(self.lathe([(0, -.05), (.24, -.04), (.27, .0), (.20, .07), (0, .09)][::1] if s > 0 else [(0, .05), (.24, .04), (.27, 0), (.20, -.07), (0, -.09)][::-1], "paint", (s*.72, y, z), "x", 22))
            z, y = M(1112, 675)
            out += [self.lathe([(0, 0), (.035, 0), (.035, s*.02), (0, s*.022)][::s], "black", (s*.822, y, z), "x", 12)]
            out += [self.lathe([(0, 0), (.06, 0), (.045, s*.035), (0, s*.045)][::s], "lamp" if s > 0 else "rear", (s*3.235, 1.56, .30), "x", 12)]
        # listwa stopni drzwi
        out += [self.tube([(.60, .70, M(998, 0)[0]), (.74, .52, M(998, 0)[0]), (.76, .48, M(1560, 0)[0]), (.60, .68, M(1560, 0)[0])], .022, "paint", 7), self.tube([(-.60, .70, M(998, 0)[0]), (-.74, .52, M(998, 0)[0]), (-.76, .48, M(1560, 0)[0]), (-.60, .68, M(1560, 0)[0])], .022, "paint", 7)]
        # wentylator chłodnicy nad silnikami
        out += self.fan((0, 3.29, 2.985))
        # osłona wału i zakłócacz L-166W
        out += [self.lathe([(0, 0), (.20, 0), (.18, .10), (.145, .13), (.15, .36), (.14, .42), (.08, .47), (0, .485)], "black", (0, 2.93, N(163, 0)[0]), "y", 18)] + [self.lathe([(.152, h), (.166, h + .005), (.166, h + .02), (.152, h + .025), (.152, h)], "steel", (0, 2.93, N(163, 0)[0]), "y", 18) for h in (.16, .24, .32)]
        out += [self.wing([((0, 2.88, N(163, 0)[0] + .42), .75, .30), ((0, 3.05, N(163, 0)[0] + .30), .55, .24)])]
        return out

    def exhaust(self, at, s):
        """Wylot silnika na burcie `s`."""
        tube = [(.30, -.34), (.325, .02), (.335, .12), (.315, .135), (.295, .11), (.27, -.12), (0, -.14)]
        return [self.lathe([(r, s*q) for r, q in tube][::s], "steel", at, "x", 26), self.lathe([(0, s*-.02), (.29, s*-.02), (.29, s*-.04), (0, s*-.04)][::-s], "soot", at, "x", 20), self.lathe([(0, s*-.03), (.12, s*-.02), (0, s*.10)][::s], "soot", at, "x", 14)]

    def fan(self, at):
        """Wlot wentylatora chłodnic nad silnikami."""
        c = np.array(at, float)
        out = [self.lathe([(.16, -.10), (.215, -.10), (.23, .05), (.20, .075), (.175, .05), (.16, -.10)], "paint", c, "z", 22), self.lathe([(0, -.08), (.19, -.08), (.19, -.06), (0, -.06)], "soot", c, "z", 18), self.lathe([(0, -.02), (.07, -.02), (.05, .06), (0, .08)], "steel", c, "z", 14)]
        out += [self.tube([c + [.06*np.cos(a), .06*np.sin(a), .03], c + [.18*np.cos(a), .18*np.sin(a), .03]], .012, "steel", 5) for a in np.pi/3*np.arange(6)]
        return out

    def flip(self, mesh):
        """Odbicie na drugą burtę."""
        mesh.vertices = mesh.vertices*[-1, 1, 1]
        mesh.triangles = mesh.triangles[:, ::-1]
        return mesh

    def nose(self):
        """Ciśnieniomierz na wysięgniku, antena swój-obcy, głowica Raduga-F i antena naprowadzania."""
        x, y = -.26, 1.64
        out = [self.tube([(x, y, 6.75), (x, y, 7.75), (x, y, 8.05)], .026, "paint", 9), self.lathe([(0, 8.04), (.018, 8.05), (.018, 8.14), (0, 8.15)], "steel", (x, y, 0), "z", 8), self.box((x, y, 7.92), (.16, .012, .05), "steel", bevel=.002), self.box((x, y, 7.92), (.012, .16, .05), "steel", bevel=.002), self.box((x + .02, y - .02, 6.74), (.05, .09, .20), "paint", bevel=.02)]
        out += [self.lathe([(0, 0), (.012, 0), (.008, .16), (0, .16)], "black", (.09*k, 1.70, 6.70 - .02*abs(k)), "y", 6) for k in (-1, 0, 1)] + [self.box((0, 1.69, 6.70), (.26, .03, .10), "paint", bevel=.01)]
        z = M(372, 0)[0]
        out += [self.lathe([(0, -.32), (.10, -.29), (.145, -.12), (.15, .10), (.12, .24), (.06, .31), (0, .32)], "paint", (.42, .31, z), "z", 18), self.box((.40, .47, z - .05), (.12, .20, .34), "paint", bevel=.02)]
        z = M(480, 0)[0]
        out += [self.box((-.38, .38, z), (.34, .34, .62), "paint", bevel=.06), self.box((-.38, .36, z + .315), (.24, .22, .02), "black", bevel=.006), self.box((-.38, .58, z), (.30, .14, .80), "paint", bevel=.05)]
        out += [self.lathe([(0, 0), (.09, 0), (.085, .025), (0, .03)][::-1], "lamp", (.0, .595, 5.35), "y", 14)]
        for s in (1, -1):
            out += [self.tube([(s*.42, 1.18, 6.72), (s*.62, 1.10, 6.78), (s*.66, 1.0, 6.80)], .014, "black", 6)]
        return out

    # ---------------------------------------------------------------- skrzydła i uzbrojenie
    def wings(self):
        out = []
        root, tip = (.72, 2.30, M(1488, 0)[0]), (3.20, 1.70, M(1553, 0)[0])
        for s in (1, -1):
            q = lambda t: np.add(root, np.subtract(tip, root)*t)*[s, 1, 1]
            out += [self.wing([(q(0), 1.22, .15, 19), (q(.5), .97, .125, 19), (q(1.), .73, .10, 19), (q(1.02) + [0, -.02, -.05], .60, .03, 19)], axis="y")]
            out += [self.wing([(q(-.03) + [0, .03, .06], 1.34, .22, 19), (q(.07), 1.20, .155, 19)], axis="y")]
            # płyta końcowa z prowadnicami 9M17P
            out += [self.box((s*3.20, 1.24, .30), (.07, .92, .42), "paint", (0, 0, 0), .025), self.box((s*3.20, .78, .42), (.44, .035, .10), "steel", bevel=.01), self.box((s*3.20, .78, .08), (.44, .035, .10), "steel", bevel=.01)]
            for k in (1, -1):
                out.append(self.box((s*(3.20 + .13*s*k*s), .805, .30), (.05, .04, 1.10), "black", bevel=.01))
            out += self.missile((s*3.07, .92, .80))
            for x, t in ((1.75, .42), (2.33, .65)):                                    # belki i zasobniki UB-32
                a = q(t)
                out += [self.box((s*x, a[1] - .22, .38), (.07, .30, .62), "paint", (-6, 0, 0), .025), self.box((s*x, a[1] - .36, .38), (.10, .06, .74), "steel", bevel=.012), self.lathe([(0, .55), (.04, .50), (.065, .30), (.065, .0), (0, -.02)][::-1], "paint", (s*x, a[1] - .06, .40), "z", 10)]
                out += self.rocket_pod((s*x, a[1] - .635, .38), .24, 1.75, ((16, .185), (11, .125), (5, .06)))
        return out

    def missile(self, at, flame=False):
        """9M17P: korpus, krzyż skrzydeł z tyłu i małe stateczniki z przodu; `at` = dziób."""
        x, y, z = at
        out = [self.lathe([(0, 0), (.022, -.02), (.055, -.16), (.070, -.34), (.070, -1.32), (.055, -1.42), (0, -1.42)][::-1], "missile", at, "z", 14), self.lathe([(0, -1.43), (.045, -1.43), (.045, -1.41), (0, -1.41)], "soot", at, "z", 10)]
        for a in np.pi/4 + np.pi/2*np.arange(4):
            for p, t in (([(-.80, .06), (-1.30, .06), (-1.38, .30), (-1.22, .31)], .010), ([(-.20, .05), (-.32, .06), (-.32, .14), (-.27, .14)], .007)):
                m = self.plate(p, t, "missile", bevel=.002)
                c, s = np.cos(a), np.sin(a)
                m.vertices = m.vertices @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T + np.array(at, float)
                out.append(m)
        return out

    def rocket(self, at):
        """S-5 w locie."""
        out = [self.lathe([(0, 0), (.012, -.02), (.0285, -.16), (.0285, -.86), (0, -.87)][::-1], "missile", at, "z", 10)]
        for k in range(4):
            m = self.plate([(-.80, .025), (-.90, .025), (-.96, .11), (-.90, .11)], .004, "steel", bevel=.001)
            a = np.pi/2*k
            m.vertices = m.vertices @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]).T + np.array(at, float)
            out.append(m)
        return out

    def turret(self):
        """USPU-24 z karabinem JakB-12,7."""
        t = np.array([0, .66, 6.86])
        head = [self.lathe([(0, -.20), (.12, -.17), (.20, -.08), (.225, .04), (.225, .14), (0, .14)], "paint", t, "y", 22), self.box(t + [0, -.02, .10], (.14, .22, .22), "black", bevel=.05)]
        g = t + [0, -.06, .10]
        gun = [self.box(g + [0, 0, -.02], (.13, .13, .28), "black", bevel=.03), self.lathe([(0, .10), (.055, .10), (.055, .30), (.04, .32), (0, .32)], "black", g, "z", 14)]
        barrels = [self.tube([g + [.022*np.cos(a), .022*np.sin(a), .28], g + [.022*np.cos(a), .022*np.sin(a), .95]], .0105, "black", 7) for a in np.pi/2*np.arange(4) + .4]
        barrels += [self.lathe([(0, q), (.042, q), (.042, q + .025), (0, q + .025)], "steel", g, "z", 12) for q in (.42, .62, .84)]
        return head, gun, barrels

    # ---------------------------------------------------------------- podwozie, ogon, wirniki
    def gear(self):
        out = []
        for s in (1, -1):
            out += self.slick((s*1.47, .36, -.07), .36, .28, .17, s)
            out += [self.tube([(s*.66, 1.15, -.30), (s*1.02, .82, -.18)], .062, "paint", 12), self.tube([(s*1.0, .84, -.19), (s*1.28, .52, -.08)], .042, "steel", 10), self.tube([(s*.55, .66, .10), (s*1.30, .42, -.06)], .045, "paint", 10), self.tube([(s*.55, .68, -.40), (s*1.28, .42, -.09)], .036, "paint", 9), self.tube([(s*1.26, .36, -.07), (s*1.45, .36, -.07)], .045, "paint", 10)]
            door = [(.62, .74), (.80, .90), (1.04, .95), (1.16, .82), (1.18, .60), (1.14, .60), (1.10, .80), (1.02, .90), (.82, .85), (.65, .70)]
            out.append(self.loft([[(s*x, y, z) for x, y in door + door[:1]] for z in (-.55, .22)], "paint"))
            out += self.slick((s*.16, .25, 4.21), .25, .15, .11, s)
        out += [self.tube([(-.10, .25, 4.21), (.10, .25, 4.21)], .035, "paint", 9), self.tube([(0, .27, 4.21), (0, .74, 4.28)], .05, "paint", 11), self.tube([(0, .42, 4.23), (0, .70, 4.66)], .026, "paint", 8), self.tube([(0, .36, 4.30), (.0, .45, 4.33)], .03, "steel", 8)]
        out += self.both(self.box((.24, .55, 4.30), (.02, .26, .86), "paint", (0, 0, 14), .006))
        return out

    def tail(self):
        at = lambda u, v: (0, N(u, v)[1], N(u, v)[0])
        c = lambda a, b: (b - a)*K
        fin = [(at(1350, 706), c(1350, 1572), .16), (at(1322, 572), c(1322, 1671), .17), (at(1435, 470), c(1435, 1742), .15), (at(1650, 285), c(1650, 1876), .13), (at(1690, 252), c(1690, 1893), .12), (at(1735, 236), c(1735, 1860), .03)]
        out = [self.wing(fin)]
        z, y = N(1240, 640)
        out += self.both(self.wing([((.15, y, -7.10), .78, .09), ((1.45, y, -7.22), .60, .07), ((1.56, y, -7.30), .45, .03)], axis="y"))
        # gondola przekładni ogonowej
        x0 = np.array([0, TAIL[1], TAIL[2]])
        out += [self.lathe([(0, -.10), (.12, -.08), (.20, .04), (.21, .20), (.17, .40), (.13, .50), (0, .50)], "paint", x0, "x", 18), self.lathe([(.0, .50), (.075, .50), (.075, .56), (0, .56)], "steel", x0, "x", 14)]
        # płoza ogonowa, światło, anteny i ich linki
        a, b, d = N(1375, 700), N(1475, 685), N(1515, 845)
        out += [self.tube([(0, a[1], a[0]), (0, d[1] + .05, d[0] + .03)], .022, "paint", 8), self.tube([(0, b[1], b[0]), (0, d[1], d[0])], .032, "paint", 9), self.box((0, d[1] - .02, d[0]), (.10, .03, .22), "steel", (8, 0, 0), .01)]
        out += [self.wing([((0, 2.90, N(760, 0)[0]), .13, .04), ((0, 3.40, N(805, 0)[0]), .06, .02)]), self.wing([((0, 2.90, N(500, 0)[0]), .15, .03), ((0, 3.18, N(520, 0)[0]), .13, .03)]), self.box((0, 3.185, N(540, 0)[0]), (.03, .015, .34), "black", bevel=.004), self.lathe([(0, 0), (.055, 0), (.05, .08), (0, .10)], "rear", (0, 2.92, N(817, 0)[0]), "y", 12)]
        out += self.both(self.tube([(.18, 3.02, N(248, 0)[0]), (1.52, y + .02, -7.35)], .004, "black", 4), self.tube([(.15, 2.90, N(248, 0)[0]), (.18, 3.03, N(248, 0)[0])], .008, "black", 5))
        z, y = N(750, 838)
        out += [self.tube([(0, y + .10, z + .22), (0, y - .02, z + .20), (0, y - .02, z - .20), (0, y + .12, z - .24)], .014, "black", 6)]
        return out

    def rotor(self):
        h = np.array(self.NODES["rotor_main"], float)
        reach, chord, droop = self.ROTOR
        out = [self.lathe([(0, -.20), (.15, -.20), (.22, -.10), (.22, .06), (.13, .10), (.11, .14), (.135, .15), (.135, .20), (.12, .21), (.12, .31), (.09, .34), (0, .35)], "steel", h, "y", 22)]
        for k in range(5):
            a = 2*np.pi*k/5
            arm = [self.box((.33, 0, 0), (.30, .13, .15), "steel", bevel=.03), self.lathe([(0, .46), (.065, .47), (.075, .60), (.095, .62), (.095, .72), (.07, .74), (.07, .92), (0, .93)], "steel", (0, 0, 0), "x", 14), self.box((.38, .02, .17), (.26, .10, .09), "black", bevel=.03), self.tube([(.34, -.02, -.16), (.36, -.55, -.20)], .016, "steel", 7), self.box((.52, 0, -.10), (.10, .05, .20), "steel", bevel=.01)]
            arm += [self.box((1.02, 0, 0), (.26, .055, .15), "steel", bevel=.012)] + self.blade(1.12, reach, chord, .064, droop=droop, twist=8, collar=False)
            out += [self.turned(self.placed(m, h), a, h) for m in arm]
        return out

    def mast(self):
        z = HUB[2]
        out = [self.lathe([(0, 3.40), (.36, 3.42), (.34, 3.50), (.14, 3.56), (.12, 3.86), (0, 3.86)], "steel", (0, 0, z), "y", 20), self.lathe([(0, 3.50), (.36, 3.50), (.38, 3.53), (.36, 3.57), (0, 3.58)], "black", (0, 0, z), "y", 22)]
        return out + [self.wing([((0, 3.44, z + .60), 1.25, .62), ((0, 3.56, z + .40), .85, .44)])]

    def small_rotor(self):
        tail = np.array(self.NODES["rotor_tail"], float)*[self.SIDE, 1, 1]
        out = [self.lathe([(0, -.10), (.09, -.09), (.12, 0), (.12, .10), (.06, .14), (.06, .20), (0, .21)], "steel", tail, "x", 16)]
        for k in range(3):
            tip = self.box((self.SMALL[0] - .06, 0, 0), (.13, .032, self.SMALL[1]*.94), "red", bevel=.004)
            for q in self.blade(.42, *self.SMALL, .034, twist=5) + [tip, self.lathe([(0, .10), (.04, .10), (.055, .22), (.04, .30), (.04, .44), (0, .44)], "steel", (0, 0, 0), "x", 10)]:
                v = q.vertices
                q.vertices = np.column_stack([v[:, 1], v[:, 0], -v[:, 2]]) + tail
                out.append(self.turned(q, 2*np.pi/3*k + .5, tail, "x"))
        return out if self.SIDE > 0 else [self.flip(m) for m in out]

    def markings(self, e):
        out = []
        for way in "lr":
            out += self.star(e, way, N(620, 0)[:1] + (2.42,), .30)
            z, y = M(860, 610)
            out += e.text(way, self.NUMBER, (z, y), .40, "yellow", stroke=.15)
        return out

    def parts(self):
        shell, deck, box = self.fuselage(), self.engines(), self.gearbox()
        hull = self.openings(shell)
        hull += [shell.mesh(), deck.mesh(), box.mesh()] + self.canopies() + self.seams(self._edge, box) + self.sides(self._edge) + self.nose() + self.wings() + self.gear() + self.tail() + self.mast() + self.markings(self._edge)
        head, gun, barrels = self.turret()
        out = dict(hull=hull, rotor_main=self.rotor(), rotor_tail=self.small_rotor(), chin_turret=head, chin_gun=gun, gun_barrels=barrels)
        for s, k in ((1, "l"), (-1, "r")):
            out["rocket_" + k] = self.rocket(self.NODES["rocket_" + k])
            out["atgm_" + k] = self.missile(self.NODES["atgm_" + k])
        return out
