"""AH-1S (późny, płaskie szyby) z rysunku AH-1F: bok z obu stron, rzut z góry, przód i spód (luki w us_ah1s.json)."""
import copy

import numpy as np
from helicopter import Helicopter

K = .008833
A = lambda u, v: (1.2 + (634 - u)*K, (548 - v)*K)                                      # piksele boku -> (z, y)
Z = lambda u: A(u, 0)[0]
Y = lambda v: A(0, v)[1]
X = lambda v: (993 - v)*K                                                              # rzut z góry -> x
HUB, TAIL = (0, 3.60, 1.2), (-.40, Y(227), Z(1587))


class Cobra(Helicopter):
    NODES = {"rotor_main": HUB, "rotor_tail": TAIL, "chin_turret": (0, .68, Z(278)), "chin_gun": (0, -.17, .04), "gun_barrels": (0, 0, 0), "muzzle_flash": (0, 0, 1.58), "damage_smoke_puff": (0, 2.2, -1.9),
             "rocket_l": (X(877), .92, 1.55), "rocket_r": (-X(877), .92, 1.55), "atgm_l": (1.58, .89, 1.75), "atgm_r": (-1.58, .89, 1.75)}
    KEEP = Helicopter.KEEP + ("rocket_flame_l", "rocket_flame_r", "atgm_flame_l", "atgm_flame_r")
    MATERIALS = {**Helicopter.MATERIALS, "paint": dict(color=(66, 70, 50), rough=.8, dust=.2), "missile": dict(color=(116, 118, 104), rough=.6, dust=.1)}

    def fuselage(self):
        def S(u, bot, sill, top, w, wt, flat=.80):                                     # nos ma przekrój U, dalej płaskie dno
            z, b = A(u, bot)
            return (z, (0, b), (w*flat, b), (w, b + .22*(Y(sill) - b)), (w, Y(sill)), (wt, Y(top)), (0, Y(top)))
        rows = [S(187, 446, 403, 372, .345, .20, .42), S(215, 455, 396, 359, .40, .26, .46), S(228, 460, 390, 353, .425, .29, .50), S(268, 474, 378, 324, .46, .30, .62), S(300, 482, 369, 306, .47, .30), S(380, 506, 353, 265, .485, .31), S(500, 499, 327, 265, .485, .32), S(552, 497, 325, 268, .485, .33), S(600, 497, 352, 320, .49, .40), S(660, 497, 380, 372, .495, .44),
                S(770, 497, 388, 376, .495, .44), S(825, 494, 390, 374, .47, .38), S(915, 476, 392, 361, .385, .25), S(1155, 447, 385, 361, .265, .15), S(1375, 419, 378, 361, .165, .09), S(1470, 408, 378, 364, .10, .05), S(1520, 397, 382, 373, .04, .02)]
        u = [187, 200, 215, 228, 247, 268, 284, 300, 326, 353, 380, 420, 460, 500, 526, 552, 576, 600, 660, 715, 770, 825, 870, 915, 995, 1075, 1155, 1230, 1300, 1375, 1425, 1470, 1520]
        return self.body(rows, [Z(q) for q in u], (.75, .7, .16, .22), tip=(0, Y(410), Z(186.5)), tail=(0, Y(388), Z(1530)))

    def cowl(self):
        """Osłona silnika od wlotów do dyszy."""
        def S(u, top, w, wt):
            return (Z(u), (0, Y(400)), (w*.98, Y(400)), (w, Y(352)), (w*.94, Y(top) - .22), (wt, Y(top)), (0, Y(top)))
        rows = [S(560, 300, .40, .20), S(585, 292, .46, .26), S(640, 280, .50, .30), S(715, 268, .505, .32), S(827, 268, .42, .28), S(870, 276, .39, .26), S(905, 284, .35, .24)]
        return self.body(rows, [Z(q) for q in (560, 572, 585, 612, 640, 677, 715, 755, 790, 827, 850, 870, 888, 905)], (.3, .8, .8, .8), tip=(0, Y(345), Z(548)), tail=(0, Y(330), Z(907)))

    def pylon(self):
        """Osłona przekładni i masztu."""
        def S(u, top, w):
            return (Z(u), (0, Y(330)), (w, Y(330)), (w, Y(290)), (w*.86, Y(top) - .10), (w*.60, Y(top)), (0, Y(top)))
        rows = [S(560, 222, .16), S(575, 210, .27), S(600, 207, .345), S(640, 208, .365), S(700, 211, .32), S(745, 214, .22), S(786, 219, .07)]
        return self.body(rows, [Z(q) for q in (560, 567, 575, 587, 600, 620, 640, 670, 700, 722, 745, 766, 786)], (.2, .5, .8, .9), tip=(0, Y(238), Z(552)), tail=(0, Y(275), Z(826)))

    def canopy(self, shell, edge):
        out = []
        r = lambda *p: self.round_corners(p, .035, 3)
        def cut(way, poly, w=.026):
            out.append(shell.take(way, poly).mesh("glass", -.004))
            out.append(edge.line(way, poly, w, "paint", .006, .1, True))
        cut("t", r((-.24, Z(230)), (.24, Z(230)), (.255, Z(262)), (-.255, Z(262))))
        cut("t", r((-.26, Z(272)), (.26, Z(272)), (.27, Z(371)), (-.27, Z(371))))
        cut("t", r((-.27, Z(384)), (.27, Z(384)), (.28, Z(492)), (-.28, Z(492))))
        for way in "lr":
            cut(way, r(A(240, 373), A(238, 362), A(276, 315), A(350, 289), A(355, 303), A(340, 350)))
            cut(way, r(A(367, 343), A(384, 276), A(494, 274), A(505, 297), A(498, 322)))
        for u, seat in ((318, 1.06), (446, 1.36)):
            out += self.seat((0, seat, Z(u + 12)), .44, .60) + self.crew((0, seat + .04, Z(u + 10)))
        out += [self.box((0, Y(352), Z(262)), (.52, .22, .14), "black", (18, 0, 0), .03), self.box((0, Y(318), Z(372)), (.50, .30, .10), "black", (12, 0, 0), .03), self.box((0, Y(300), Z(376) - .04), (.26, .14, .02), "screen", (12, 0, 0), .004)]
        out += [self.box((0, Y(300), Z(520)), (.60, .62, .03), "liner", bevel=.01)]
        return out

    def seams(self, e, cowl, pylon):
        out = []
        side = [[(187, 403), (245, 385), (340, 366), (505, 340)], [(332, 502), (332, 437), (463, 437), (463, 497)], [(245, 445), (245, 402)], [(249, 440), (332, 438)], [(465, 472), (595, 472)], [(498, 325), (490, 490)], [(595, 385), (595, 495)], [(680, 385), (680, 495)], [(770, 390), (770, 495)], [(920, 378), (920, 474)], [(685, 475), (920, 473)], [(977, 375), (977, 468)], [(1156, 377), (1156, 446)], [(1348, 377), (1348, 420)], [(912, 377), (1500, 375)]]
        for way in "lr":
            out += [e.line(way, [A(*p) for p in q], .009) for q in side]
            for u0, u1, v0, v1 in ((501, 556, 401, 454), (978, 1026, 397, 431), (1035, 1084, 395, 428), (1091, 1145, 394, 426)):
                out.append(e.line(way, self.round_corners([A(u0, v1), A(u1, v1), A(u1, v0), A(u0, v0)], .08, 4), .009, closed=True))
            out.append(e.patch(way, [A(788, 455), A(810, 455), A(810, 402), A(788, 402)], "black"))
            out += [cowl.line(way, [A(*p) for p in q], .009) for q in ([(640, 380), (640, 290)], [(714, 380), (714, 272)], [(831, 385), (831, 274)], [(831, 325), (902, 328)], [(605, 368), (830, 372)])]
            for u in (842, 862, 881):
                q = self.round_corners([A(u - 7, 320), A(u + 7, 320), A(u + 7, 286), A(u - 7, 286)], .05, 3)
                out.append(cowl.patch(way, q, "soot"))
            for u, v in ((708, 278), (722, 278), (820, 293), (610, 372), (700, 372)):
                out.append(cowl.patch(way, [A(u - 5, v + 3), A(u + 5, v + 3), A(u + 5, v - 3), A(u - 5, v - 3)], "black"))
            out += [pylon.line(way, [A(*p) for p in q], .008) for q in ([(617, 266), (680, 266), (680, 220), (617, 220), (617, 266)], [(714, 214), (714, 285)])]
        return out

    def side_parts(self):
        out = []
        for s in (1, -1):
            # wlot powietrza: spłaszczony lejek z ciemnym gardłem
            y, z = Y(320), Z(655)
            ring = lambda x, a, b, d=0.: [(s*x, y + b*np.sin(t), z + d + a*np.cos(t)) for t in np.linspace(0, 2*np.pi, 21)][::s]
            out += [self.loft([ring(.42, .34, .24), ring(.56, .30, .19), ring(.575, .27, .165), ring(.55, .25, .15)], "paint"), self.loft([ring(.556, .262, .157)[::-1], ring(.557, .001, .001)[::-1]], "soot")]
            lamp = (s*.385, Y(426), Z(222))                                            # reflektor w kroplowej osłonie
            out += [self.lathe([(0, -.17), (.05, -.12), (.085, -.02), (.09, .05), (.08, .09), (.062, .10), (0, .10)][::1], "paint", lamp, "z", 16), self.lathe([(0, .095), (.062, .095), (.05, .112), (0, .118)], "black", lamp, "z", 14)]
            out += [self.tube([(s*.47, Y(446), Z(312)), (s*.58, Y(448), Z(312)), (s*.58, Y(448), Z(328))], .012, "black", 5)]
            out += [self.lathe([(0, 0), (.05, 0), (.04, s*.035), (0, s*.045)][::s], "rear" if s > 0 else "lamp", (s*.10, Y(408), Z(1420)), "x", 10)]
        # dysza z tłumikiem podczerwieni
        a, b = np.array([0, Y(314), Z(893)]), np.array([0, Y(301), Z(1000)])
        d = b - a
        tilt = -np.degrees(np.arctan2(d[1], -d[2]))
        L = np.linalg.norm(d)
        pipe = [self.lathe([(0, 0), (.27, 0), (.285, .06), (.27, .10), (.295, .16), (.28, .20), (.305, .26), (.315, .30)][::1], "steel", segments=26, axis="z"), self.lathe([(.29, .28), (.35, .30), (.375, L), (.34, L), (.31, .34), (.29, .28)], "exhaust", segments=26, axis="z"), self.lathe([(0, .55), (.33, .55), (.33, .58), (0, .58)], "soot", segments=22, axis="z")]
        out += [self.placed(m, a, (tilt, 180, 0)) for m in pipe]
        # zakłócacz AN/ALQ-144 i jego cokół
        out += [self.lathe([(.0, Y(280)), (.20, Y(278)), (.17, Y(262)), (.13, Y(255)), (0, Y(255))], "paint", (0, 0, Z(858)), "y", 18), self.lathe([(0, Y(256)), (.115, Y(256)), (.12, Y(253)), (.12, Y(231)), (.10, Y(228)), (0, Y(228))], "black", (0, 0, Z(858)), "y", 16)]
        out += [self.lathe([(.121, Y(v)), (.124, Y(v) + .006), (.121, Y(v) + .012)], "steel", (0, 0, Z(858)), "y", 16) for v in (247, 240, 234)]
        # przecinaki linek, światło, antena
        out += [self.tube([(0, Y(262), Z(500)), (0, Y(229), Z(456))], .014, "black", 6), self.plate([(Z(478), Y(262)), (Z(500), Y(264)), (Z(470), Y(240))], .012, "black", bevel=.002), self.tube([(0, Y(264), Z(516)), (0, Y(248), Z(516))], .015, "black", 6)]
        out += [self.lathe([(0, 0), (.05, 0), (.045, .06), (0, .08)], "rear", (0, Y(212) + .12, Z(692)), "y", 10), self.box((0, Y(207), Z(692)), (.12, .20, .22), "paint", bevel=.03), self.tube([(0, Y(495), Z(985)), (0, Y(480) - .02, Z(1000))], .012, "black", 5)]
        # czujnik prędkości powietrza na prawej burcie
        out += [self.tube([(-.40, Y(330), Z(362)), (-.78, Y(320), Z(318)), (-.98, Y(318), Z(312))], .02, "paint", 7), self.tube([(-.98, Y(318), Z(312)), (-1.12, Y(318), Z(312))], .012, "steel", 6), self.lathe([(0, -.05), (.045, -.02), (.05, .02), (0, .05)], "black", (-1.16, Y(318), Z(312)), "x", 10)]
        return out

    def nose(self):
        """Głowica celownicza M65 TSU i kosz działka."""
        def H(u, top, w):                                                             # daszek: zaokrąglony z góry i w planie
            return (Z(u), (0, Y(403)), (w, Y(403)), (w, Y(397)), (w*.62, Y(top)), (0, Y(top)))
        rows = [H(194, 367.4, .362), H(187, 371.4, .349), H(172, 379, .335), H(160, 384.5, .31), H(150, 389, .27), H(144, 392, .225), H(139, 395, .165), H(135.5, 397.5, .11)]
        out = [self.body(rows, [Z(u) for u in (194, 190, 187, 180, 172, 166, 160, 155, 150, 147, 144, 141.5, 139, 137, 135.5)], (.1, .8, .9), tail=(0, Y(400.5), Z(134))).mesh()]
        out += [self.lathe([(0, Y(440)), (.285, Y(440)), (.285, Y(402)), (0, Y(402))], "black", (0, 0, Z(184)), "y", 24)]
        # obrotowa głowica: ścięte naroża, przednia ściana pochylona, dwa okna w ramach
        low, high = (Y(437.5), Z(157)), (Y(405.5), Z(142.5))
        ring = lambda y, z: [(x, y, q) for x, q in ((-.235, Z(182)), (.235, Z(182)), (.235, z - .12), (.185, z), (-.185, z), (-.235, z - .12), (-.235, Z(182)))]
        out.append(self.loft([ring(*low), ring(*high)], "under"))
        f = np.array([0, high[0] - low[0], high[1] - low[1]])
        up = f/np.linalg.norm(f)
        face = lambda u, v, w: np.array([0, low[0], low[1]]) + [u, 0, 0] + up*v + np.cross([1, 0, 0], up)*(.014 - w)
        L = np.linalg.norm(f)
        for s in (1, -1):
            o = self.round_corners([(s*.092 + a, L*.5 + b) for a, b in ((-.086, -.145), (.086, -.145), (.086, .145), (-.086, .145))], .045, 4)
            i = self.round_corners([(s*.092 + a, L*.5 + b) for a, b in ((-.068, -.125), (.068, -.125), (.068, .125), (-.068, .125))], .038, 4)
            out += [self.frame(o, i, face, .016, "black"), self.pane(i, lambda u, v, w: face(u, v, w + .006), .005, "glass"), self.pane(i, lambda u, v, w: face(u, v, w + .0125), .001, "soot")]
        # broda pod głowicą i pręt nad nią
        out.append(self.loft([[(x, y, Z(u)) for x, y in ((-w, Y(b)), (w, Y(b)), (w*1.1, Y(439)), (-w*1.1, Y(439)), (-w, Y(b)))] for u, w, b in ((192, .20, 449), (172, .17, 446), (157, .13, 441))], "paint"))
        out += [self.tube([(-.10, Y(400), Z(141)), (-.10, Y(379), Z(140))], .008, "black", 5)]
        out += [self.lathe([(0, 0), (.27, 0), (.28, -.05), (.25, -.09), (0, -.10)], "paint", (0, Y(474), Z(278)), "y", 22)]
        return out

    def turret(self):
        t, g = np.array(self.NODES["chin_turret"]), np.array(self.NODES["chin_turret"]) + self.NODES["chin_gun"]
        head = [self.lathe([(0, -.05), (.24, -.05), (.25, .02), (.22, .06), (0, .06)], "black", t, "y", 20)] + [self.box(t + [s*.15, -.15, .0], (.06, .24, .26), "black", bevel=.02) for s in (1, -1)]
        gun = [self.box(g + [0, 0, -.06], (.18, .20, .38), "black", bevel=.03), self.box(g + [-.17, -.05, .02], (.14, .30, .16), "steel", bevel=.03), self.lathe([(0, .10), (.075, .10), (.075, .26), (.055, .28), (0, .28)], "black", g, "z", 14)]
        a = 2*np.pi/3*np.arange(3) + .5
        barrels = [self.tube([g + [.042*np.cos(q), .042*np.sin(q), .26], g + [.042*np.cos(q), .042*np.sin(q), 1.54]], .017, "black", 8) for q in a]
        return head, gun, barrels + [self.lathe([(0, q), (.066, q), (.066, q + .025), (0, q + .025)], "steel", g, "z", 14) for q in (.30, .88, 1.34, 1.50)]

    def wings(self):
        out = []
        for s in (1, -1):
            y = Y(392)
            out.append(self.wing([((s*.44, y, Z(577)), .84, .20), ((s*.56, y, Z(582)), .80, .13), ((s*1.46, y - .01, Z(616)), .50, .10)], axis="y"))
            # końcówka z wyrzutnią TOW
            out += [self.lathe([(0, Z(594)), (.05, Z(596)), (.09, Z(608)), (.09, Z(668)), (.04, Z(694)), (0, Z(697))][::-1], "paint", (s*1.58, y, 0), "z", 14), self.box((s*1.58, y - .13, Z(636)), (.07, .16, .56), "paint", bevel=.02)]
            for x in (1.44, 1.72):
                for yy in (1.13, .87):
                    out.append(self.lathe([(0, Z(745)), (.075, Z(745)), (.078, Z(704)), (.092, Z(700)), (.092, Z(535)), (.080, Z(531)), (.078, Z(545)), (0, Z(545))], "paint", (s*x, yy, 0), "z", 16))
                    out += [self.lathe([(.0925, Z(u)), (.099, Z(u) + .005), (.099, Z(u) + .035), (.0925, Z(u) + .04), (.0925, Z(u))], "seam", (s*x, yy, 0), "z", 16) for u in (574, 690)]
            out += [self.box((s*1.58, 1.0, Z(u)), (.44, .42, .05), "paint", bevel=.012) for u in (585, 676)]
            # belka i zasobnik M200
            x = X(877)
            out += [self.box((s*x, y - .17, Z(640)), (.07, .24, .62), "paint", (-3, 0, 0), .02), self.box((s*x, y - .28, Z(640)), (.10, .05, .70), "steel", bevel=.012)]
            out += self.rocket_pod((s*x, .90, Z(640)), .20, 1.58, ((12, .150), (6, .080), (1, 0.)))
        return out

    def missile(self, at):
        """BGM-71 z rozłożonymi skrzydłami."""
        x, y, z = at
        out = [self.lathe([(0, 0), (.05, -.03), (.074, -.14), (.074, -1.10), (.06, -1.14), (0, -1.14)][::-1], "missile", at, "z", 14), self.lathe([(0, -1.15), (.05, -1.15), (.05, -1.13), (0, -1.13)], "soot", at, "z", 10)]
        for k in range(4):
            a = np.pi/4 + np.pi/2*k
            for p in ([(-.62, .07), (-.80, .07), (-.80, .22), (-.74, .22)], [(-.98, .07), (-1.12, .07), (-1.12, .17), (-1.07, .17)]):
                m = self.plate(p, .006, "steel", bevel=.001)
                m.vertices = m.vertices @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]).T + np.array(at, float)
                out.append(m)
        return out

    def rocket(self, at):
        out = [self.lathe([(0, 0), (.012, -.02), (.035, -.18), (.035, -1.20), (0, -1.21)][::-1], "missile", at, "z", 10)]
        for k in range(4):
            m = self.plate([(-1.12, .03), (-1.22, .03), (-1.27, .10), (-1.22, .10)], .004, "steel", bevel=.001)
            a = np.pi/2*k
            m.vertices = m.vertices @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]).T + np.array(at, float)
            out.append(m)
        return out

    def skids(self):
        out, w = [], 1.06
        for s in (1, -1):
            out.append(self.tube([(s*w, .17, Z(363)), (s*w, .075, Z(385)), (s*w, .04, Z(410)), (s*w, .04, Z(735))], .042, "paint", 10))
            for u in (500, 694):
                out += [self.tube([(s*.10, Y(487), Z(u)), (s*.46, Y(486), Z(u)), (s*.80, Y(500), Z(u)), (s*.99, Y(520), Z(u)), (s*w, .06, Z(u))], .034, "paint", 9), self.tube([(s*w, .045, Z(u) - .12), (s*w, .045, Z(u) + .12)], .055, "paint", 10)]
            out.append(self.box((s*.72, .60, Z(484)), (.18, .02, .10), "black", bevel=.004))
        return out

    def tail(self):
        at = lambda u, v: (0, Y(v), Z(u))
        out = [self.wing([(at(1350, 384), 1.45, .10), (at(1385, 360), (1532 - 1385)*K, .13), (at(1490, 270), (1604 - 1490)*K, .11), (at(1585, 190), (1666 - 1585)*K, .09), (at(1592, 180), (1662 - 1592)*K, .03)])]
        y = Y(408)
        out += self.both(self.wing([((.20, y, Z(1172)), .72, .08), ((1.03, y, Z(1196)), .52, .06), ((1.06, y, Z(1204)), .40, .02)], axis="y"))
        x0 = np.array([0, TAIL[1], TAIL[2]])
        out += [self.flip(m) for m in (self.lathe([(0, -.13), (.10, -.12), (.18, -.05), (.18, .06), (.10, .13), (.06, .16), (.06, .32), (0, .32)], "paint", x0, "x", 18),)]
        out += [self.tube([(0, Y(410), Z(1475)), (0, Y(421), Z(1535)), (0, Y(424), Z(1562))], .018, "paint", 7), self.lathe([(0, 0), (.03, 0), (.025, .04), (0, .05)], "rear", (0, Y(180), Z(1633)), "y", 8)]
        return out

    def rotor(self):
        h = np.array(HUB, float)
        out = [self.lathe([(0, -.16), (.075, -.16), (.075, .10), (.11, .12), (.11, .17), (.05, .20), (0, .21)], "steel", h, "y", 18), self.box(h, (.36, .16, .40), "steel", bevel=.04)]
        for k in range(2):
            arm = [self.box((.52, 0, 0), (.80, .10, .26), "steel", bevel=.03), self.box((1.00, 0, 0), (.36, .07, .42), "steel", bevel=.02), self.tube([(.62, -.02, .24), (.16, -.42, .20)], .018, "steel", 7), self.tube([(.35, .02, -.28), (.95, .02, -.26)], .03, "steel", 8)]
            arm += self.blade(1.10, 6.70, .72, .080, droop=.10, twist=8, collar=False) + [self.box((6.45, -.092, 0), (.44, .03, .60), "blade", bevel=.004)]
            out += [self.turned(self.placed(m, h), np.pi*k, h) for m in arm]
        return out

    def small_rotor(self):
        t = np.array(TAIL)*[-1, 1, 1]
        out = [self.lathe([(0, -.08), (.06, -.08), (.075, 0), (.05, .08), (0, .10)], "steel", t, "x", 12), self.box(t, (.10, .30, .12), "steel", bevel=.02)]
        for k in range(2):
            for q in self.blade(.22, 1.295, .29, .035, twist=0, collar=False) + [self.box((.30, 0, 0), (.36, .055, .14), "steel", bevel=.01)]:
                v = q.vertices
                q.vertices = np.column_stack([v[:, 1], v[:, 0], -v[:, 2]]) + t
                out.append(self.turned(q, np.pi*k + 1.35, t, "x"))
        return [self.flip(m) for m in out]

    def mast(self):
        z = HUB[2]
        return [self.lathe([(0, Y(210)), (.16, Y(210)), (.13, Y(200)), (.065, Y(192)), (.065, 3.46), (0, 3.46)], "steel", (0, 0, z), "y", 16), self.lathe([(0, 3.18), (.17, 3.18), (.19, 3.21), (.17, 3.25), (0, 3.26)], "black", (0, 0, z), "y", 18)] + [self.tube([(.15, 3.21, z + s*.05), (.16, 3.0, z + s*.08)], .014, "steel", 6) for s in (1, -1)]

    def markings(self, e):
        out = []
        for way in "lr":
            out += e.text(way, "UNITED STATES", A(1035, 384), .10, "ink", stroke=.17) + e.text(way, "ARMY", A(1210, 386), .16, "ink", stroke=.17)
        return out

    def parts(self):
        shell, cowl, pylon = self.fuselage(), self.cowl(), self.pylon()
        edge = copy.deepcopy(shell)
        hull = self.canopy(shell, edge)
        hull += [m.mesh() for m in (shell, cowl, pylon)] + self.seams(edge, cowl, pylon) + self.side_parts() + self.nose() + self.wings() + self.skids() + self.tail() + self.mast() + self.markings(edge)
        head, gun, barrels = self.turret()
        out = dict(hull=hull, rotor_main=self.rotor(), rotor_tail=self.small_rotor(), chin_turret=head, chin_gun=gun, gun_barrels=barrels)
        for k in "lr":
            out["rocket_" + k] = self.rocket(self.NODES["rocket_" + k])
            out["atgm_" + k] = self.missile(self.NODES["atgm_" + k])
        return out


Cobra.MATERIALS["exhaust"] = dict(color=(52, 50, 44), rough=.9, dust=.1)
