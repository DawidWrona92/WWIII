"""OH-58A: kadłub z boku i przekrojów A-F rysunku OH-58D, osłona napędu, wydechy, wirnik i szyba z OH-58A ze zdjęć (luki w us_oh58a.json)."""
import copy

import numpy as np
from helicopter import Helicopter

K = .00529
Z = lambda u: 1.1 + (u - 1440)*K                                                       # dziób na rysunku w prawo
Y = lambda v: (505 - v)*K
B = lambda u, v: (Z(u), Y(v))
HUB, TAIL = (0, 2.90, 1.1), (.34, Y(175), Z(275))


class Kiowa(Helicopter):
    NODES = {"rotor_main": HUB, "rotor_tail": TAIL, "damage_smoke_puff": (0, 2.25, -.1)}
    KEEP = ("damage_smoke_puff",)
    MATERIALS = {**Helicopter.MATERIALS, "paint": dict(color=(66, 70, 50), rough=.8, dust=.2)}

    def fuselage(self):
        def S(u, bot, top, w, t=.72):
            b, h = Y(bot), (bot - top)*K
            return (Z(u), (0, b), (w*.78, b + .01), (w, b + .30*h), (w*.96, b + .70*h), (w*t, b + .985*h), (0, b + h))
        rows = [S(1970, 368, 334, .14), S(1945, 383, 318, .30), S(1890, 398, 291, .52), S(1840, 406, 243, .60), S(1790, 411, 207, .63), S(1740, 416, 187, .645), S(1690, 420, 179, .65), S(1580, 428, 182, .66), S(1400, 430, 193, .68), S(1280, 421, 195, .64), S(1180, 402, 195, .55),
                S(1090, 376, 193, .40), S(1030, 320, 191, .28), S(975, 280, 190, .21), S(650, 252, 186, .155), S(320, 224, 181, .10), S(200, 215, 185, .06)]
        u = [1970, 1958, 1945, 1920, 1890, 1865, 1840, 1815, 1790, 1765, 1740, 1715, 1690, 1635, 1580, 1500, 1400, 1340, 1280, 1230, 1180, 1135, 1090, 1060, 1030, 1000, 975, 850, 650, 480, 320, 260, 200]
        return self.body(rows, [Z(q) for q in u], (.85, .9, .9, .95), tip=(0, Y(350), Z(1982)), tail=(0, Y(200), Z(180)))

    def cowl(self):
        def S(z, top, w):
            return (z, (0, 1.55), (w*1.08, 1.55), (w, 1.72), (w*.88, 1.62 + (top - 1.62)*.72), (w*.52, top), (0, top + .01))
        rows = [S(2.42, 1.70, .30), S(2.15, 1.92, .40), S(1.75, 2.13, .45), S(1.2, 2.22, .46), S(-.1, 2.22, .44), S(-.75, 2.08, .38), S(-1.25, 1.82, .27)]
        return self.body(rows, [2.42, 2.30, 2.15, 1.95, 1.75, 1.5, 1.2, .8, .35, -.1, -.4, -.75, -1.0, -1.25], (.3, .7, .9, .9), tip=(0, 1.60, 2.50), tail=(0, 1.70, -1.42))

    def glaze(self, shell, edge):
        out = []
        r = lambda *p: self.round_corners(p, .05, 4)
        def cut(way, poly, m="paint", w=.026):
            out.append(shell.take(way, poly).mesh("glass", -.003))
            out.append(edge.line(way, poly, w, m, .005, .07, True))
        for s in (1, -1):
            cut("t", r((s*.025, Z(1712)), (s*.42, Z(1716)), (s*.40, Z(1800)), (s*.33, Z(1862)), (s*.22, Z(1884)), (s*.025, Z(1892))))
            way = "l" if s > 0 else "r"
            cut(way, r(B(1712, 206), B(1752, 218), B(1822, 262), B(1868, 306), B(1835, 326), B(1762, 330)))
            cut(way, r(B(1605, 214), B(1680, 210), B(1722, 303), B(1625, 302)))
            cut(way, r(B(1425, 224), B(1562, 217), B(1588, 304), B(1545, 312), B(1432, 278)))
            cut(way, r(B(1836, 396), B(1852, 354), B(1922, 352), B(1948, 360), B(1900, 390)))
        return out

    def seams(self, e, cowl):
        out = []
        for way in "lr":
            for q in ([(1410, 215), (1420, 200), (1580, 196), (1618, 402), (1470, 396), (1435, 380), (1410, 215)], [(1584, 196), (1690, 198), (1780, 380), (1770, 398), (1620, 402)], [(1366, 200), (1376, 428)], [(1195, 200), (1195, 403)], [(1064, 200), (1064, 350)], [(980, 200), (980, 280)], [(985, 268), (1410, 298)], [(1130, 362), (1440, 392)], [(1808, 398), (1782, 356), (1975, 352)], [(672, 190), (672, 252)]):
                out.append(e.line(way, [B(*p) for p in q], .008))
            for box in ([(1198, 224), (1267, 224), (1267, 268), (1198, 268)], [(985, 208), (1056, 208), (1056, 252), (985, 252)], [(660, 200), (748, 200), (748, 225), (660, 225)]):
                out.append(e.line(way, [B(*p) for p in box], .007, closed=True))
            out += [e.patch(way, [(Z(1400) + .085*np.cos(a), Y(332) + .085*np.sin(a)) for a in 2*np.pi*np.arange(14)/14], "black"), e.line(way, [B(1432, 320), B(1456, 320)], .02, "black", .012), e.line(way, [B(1610, 315), B(1634, 315)], .02, "black", .012)]
            for k in range(4):
                q = self.round_corners([(.06 - .17*k, 1.98), (.17 - .17*k, 1.98), (.17 - .17*k, 2.10), (.06 - .17*k, 2.10)], .02, 3)
                out.append(cowl.patch(way, q, "soot"))
            out += [cowl.patch(way, [(1.92, 1.80), (2.10, 1.80), (2.08, 1.90), (1.92, 1.98)], "soot"), cowl.line(way, [(.40, 1.66), (.40, 2.18)], .008), cowl.line(way, [(-.62, 1.66), (-.62, 2.08)], .008), cowl.line(way, [(1.62, 1.66), (1.62, 2.12)], .008)]
        return out

    def outside(self):
        out = []
        for s in (1, -1):                                                              # dwa wydechy z osłonami podczerwieni
            c = np.array([s*.17, 2.12, -.02])
            pipe = [self.lathe([(0, 0), (.085, 0), (.085, .20), (0, .20)], "steel", segments=16, axis="y"), self.lathe([(.085, .14), (.125, .16), (.13, .38), (.115, .38), (.11, .20), (0, .20)], "black", segments=18, axis="y")]
            out += [self.placed(m, c, (0, 0, -16*s)) for m in pipe]
        out += [self.lathe([(0, 2.12), (.33, 2.14), (.28, 2.24), (.25, 2.33), (.27, 2.36), (0, 2.36)], "paint", (0, 0, HUB[2]), "y", 24), self.lathe([(0, 2.30), (.045, 2.30), (.045, 2.80), (0, 2.80)], "steel", (0, 0, HUB[2]), "y", 14), self.lathe([(0, 2.42), (.13, 2.42), (.15, 2.45), (.13, 2.49), (0, 2.50)], "black", (0, 0, HUB[2]), "y", 18)]
        out += [self.tube([(s*.12, 2.46, HUB[2]), (s*.10, 2.84, HUB[2] + .10*s)], .012, "steel", 6) for s in (1, -1)]
        # przecinaki linek, anteny, światła
        for a, b in ((B(1690, 175), B(1800, 100)), (B(1850, 405), B(1932, 462))):
            z0, z1 = sorted((a[0], b[0]))
            out += [self.tube([(0, a[1], a[0]), (0, b[1], b[0])], .014, "black", 6), self.plate([(a[0], a[1]), (a[0] + .16, a[1]), (b[0] - .10, a[1] + (b[1] - a[1])*.72)], .010, "black", bevel=.002)]
        out += [self.tube([(.20, Y(180), Z(1660)), (.20, Y(40), Z(1654))], .011, "black", 6), self.tube([(.20, Y(40), Z(1654)), (.20, Y(40), Z(1580))], .008, "black", 5)]
        out += [self.lathe([(0, 0), (.045, 0), (.04, .06), (0, .075)], "rear", (0, 2.22, .62), "y", 10), self.tube([(0, Y(348), Z(1975)), (0, Y(347), Z(2028))], .008, "steel", 6), self.lathe([(0, 0), (.09, 0), (.08, .05), (0, .06)][::-1], "lamp", (0, Y(405) - .06, Z(1840)), "y", 12)]
        for s in (1, -1):
            out.append(self.lathe([(0, 0), (.035, 0), (.03, s*.03), (0, s*.04)][::s], "rear" if s > 0 else "lamp", (s*.60, Y(372), Z(1810)), "x", 10))
        # osłona wału na belce
        out += [self.loft([[(x, y, Z(u)) for x, y in ((-.05, Y(b)), (.05, Y(b)), (.045, Y(t)), (-.045, Y(t)), (-.05, Y(b)))] for u, b, t in ((340, 184, 166), (985, 192, 170))], "paint")] + [self.box((0, Y(176), Z(u)), (.13, .10, .025), "steel", bevel=.004) for u in np.linspace(400, 960, 9)]
        return out

    def skids(self):
        out, w = [], .98
        for s in (1, -1):
            out.append(self.tube([(s*w, .03, Z(1300)), (s*w, .03, Z(1690)), (s*w, .05, Z(1725)), (s*w, .11, Z(1757))], .032, "paint", 9))
            for u, u1 in ((1370, 1376), (1640, 1652)):
                out += [self.tube([(s*.20, .44, Z(u)), (s*.48, .43, Z(u)), (s*.74, .36, Z(u)), (s*.91, .21, Z(u1)), (s*w, .05, Z(u1))], .028, "paint", 9)]
        return out

    def tail(self):
        at = lambda u, v: (-.09, Y(v), Z(u))
        out = [self.wing([(at(236, 348), 54*K, .03), (at(240, 340), 60*K, .06), (at(333, 186), 104*K, .09), (at(212, -40), 58*K, .06), (at(208, -46), 52*K, .02)])]
        out += self.both(self.wing([((.10, Y(202), Z(752)), .47, .055), ((1.0, Y(202), Z(752)), .47, .05), ((1.02, Y(202), Z(744)), .38, .02)], axis="y"))
        x0 = np.array([0, TAIL[1], TAIL[2]])
        out += [self.lathe([(0, -.05), (.09, -.04), (.10, .06), (.05, .12), (.04, .28), (0, .28)], "paint", x0, "x", 14), self.tube([(-.09, Y(340), Z(212)), (-.09, Y(364), Z(90)), (-.09, Y(372), Z(50)), (-.09, Y(368), Z(30))], .013, "black", 6), self.lathe([(0, 0), (.03, 0), (.025, .05), (0, .06)], "rear", (-.09, Y(-46), Z(185)), "y", 8)]
        return out

    def interior(self):
        out = [self.box((0, .56, Z(1590)), (.84, .03, 1.7), "liner", bevel=.004), self.box((0, 1.08, Z(1395)), (1.12, .95, .03), "liner", bevel=.02), self.box((0, .90, Z(1790)), (.34, .66, .26), "black", (15, 0, 0), .03), self.box((0, 1.12, Z(1800)), (.78, .16, .22), "black", (15, 0, 0), .03)]
        for s in (1, -1):
            out += [self.shrunk(m, (s*.30, .86, Z(1660))) for m in self.seat((0, -.03, 0), .44, .58, False) + self.crew((0, 0, 0))]
        return out + [self.shrunk(m, (0, .50, Z(1450)), .85) for m in self.bench((0, 0, 0), 1.10)]

    def shrunk(self, m, at, k=.92):
        """Załoga w niskiej kabinie: skala wokół siedziska, żeby stopy i hełm zostały w środku."""
        m.vertices = m.vertices*k + np.asarray(at, float)
        return m

    def rotor(self):
        h = np.array(HUB, float)
        out = [self.lathe([(0, -.12), (.06, -.12), (.06, .06), (.08, .08), (.08, .12), (0, .14)], "steel", h, "y", 14), self.box(h, (.26, .11, .28), "steel", bevel=.03)]
        for k in range(2):
            arm = [self.box((.38, 0, 0), (.60, .08, .16), "steel", bevel=.02), self.box((.72, 0, 0), (.26, .06, .28), "steel", bevel=.012), self.tube([(.45, -.01, .15), (.12, -.38, .12)], .013, "steel", 6)] + self.blade(.80, 5.385, .335, .042, droop=.09, twist=9, collar=False)
            out += [self.turned(self.placed(m, h), np.pi*k, h) for m in arm]
        return out

    def small_rotor(self):
        t = np.array(TAIL, float)
        out = [self.lathe([(0, -.07), (.045, -.07), (.055, 0), (.04, .06), (0, .07)], "steel", t, "x", 12)]
        for k in range(2):
            for q in self.blade(.14, .826, .135, .018, twist=0, collar=False) + [self.box((.17, 0, 0), (.24, .035, .08), "steel", bevel=.008)]:
                v = q.vertices
                q.vertices = np.column_stack([v[:, 1], v[:, 0], -v[:, 2]]) + t
                out.append(self.turned(q, np.pi*k + 1.1, t, "x"))
        return out

    def markings(self, e, cowl):
        out = []
        for way in "lr":
            out += e.text(way, "UNITED STATES ARMY", B(790, 228), .125, "ink", stroke=.17) + cowl.text(way, "16687", (.78, 1.90), .16, "ink", stroke=.16)
        return out

    def parts(self):
        shell, cowl = self.fuselage(), self.cowl()
        edge = copy.deepcopy(shell)
        hull = self.glaze(shell, edge)
        hull += [shell.mesh(), cowl.mesh()] + self.seams(edge, cowl) + self.outside() + self.skids() + self.tail() + self.interior() + self.markings(edge, cowl)
        return dict(hull=hull, rotor_main=self.rotor(), rotor_tail=self.small_rotor())
