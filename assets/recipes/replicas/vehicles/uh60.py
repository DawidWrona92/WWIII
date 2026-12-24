"""UH-60A Black Hawk z rysunków 1:72 (bok i przód) na poszyciu z wycinanymi oknami i drzwiami (źródła i luki w us_uh60.json)."""
import numpy as np
from helicopter import Helicopter

A = lambda u, v: (6.085 - .003155*u, 3.836 - .003155*v)                               # wycinek boku, przód: piksele -> (z, y)
B = lambda u, v: (.291 - .003786*u, 3.087 - .003786*v)                                # wycinek boku, belka ogonowa
F = lambda u, v: ((u - 572)*.002706, (1565 - v)*.002706)                              # widok z przodu: piksele -> (x, y)
HUB = (0, 3.56, 1.35)
TAIL = (-.44, 3.74, -8.64)
RECT = lambda u0, u1, v0, v1, f=A: [f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)]


class Uh60(Helicopter):
    RADIUS, WIDTH = .33, .24
    RADII = {"hub_tail_l": .227, "hub_tail_r": .227}
    GUN = (1.30, 1.47, 2.98)
    NODES = {"rotor_main": HUB, "rotor_tail": TAIL, "damage_smoke_puff": (.8, 2.9, -1.3), "cabin_door_l": (1.18, 0, 1.34), "cabin_door_r": (-1.18, 0, 1.34),
             "hub_main_l": (1.37, .33, 2.50), "hub_main_r": (-1.37, .33, 2.50), "hub_tail_l": (.07, .227, -6.36), "hub_tail_r": (-.07, .227, -6.36)}
    MATERIALS = {**Helicopter.MATERIALS, "brass_belt": dict(color=(150, 112, 50), rough=.4, metal=.7, dust=.1)}
    SERIAL, NUMBER, MEDICAL = "23478", "478", False

    def fuselage(self):
        S = lambda z, yb, yt, wb, w0, y0, w1, y1, w2, y2, wt, top=None: (z, (0, yb), (wb, yb + .004), (w0, y0), (w1, y1), (w2, y2), (wt, yt - .02 if top is None else top), (0, yt))
        rows = [S(5.90, .89, 1.215, .16, .30, .95, .33, 1.05, .30, 1.15, .14), S(5.77, .79, 1.345, .30, .52, .87, .57, 1.03, .52, 1.23, .30), S(5.52, .68, 1.488, .48, .76, .80, .82, 1.02, .77, 1.34, .52), S(5.30, .625, 1.562, .60, .90, .78, .95, 1.03, .92, 1.39, .64), S(5.10, .586, 1.636, .70, .98, .77, 1.02, 1.04, 1.01, 1.45, .72),
                S(4.98, .57, 1.742, .75, 1.01, .77, 1.05, 1.05, 1.02, 1.56, .74), S(4.75, .55, 1.955, .82, 1.05, .77, 1.09, 1.10, 1.02, 1.77, .74), S(4.51, .545, 2.178, .86, 1.08, .78, 1.12, 1.15, .985, 2.00, .73), S(4.38, .543, 2.262, .87, 1.09, .79, 1.13, 1.17, .98, 2.09, .71), S(4.09, .54, 2.330, .88, 1.105, .80, 1.15, 1.2, 1.00, 2.15, .69),
                S(3.70, .54, 2.335, .89, 1.12, .82, 1.175, 1.25, 1.04, 2.14, .74), S(3.0, .54, 2.32, .90, 1.13, .82, 1.18, 1.28, 1.08, 2.11, .82), S(.4, .54, 2.30, .90, 1.13, .82, 1.18, 1.28, 1.08, 2.10, .84), S(-.6, .545, 2.30, .89, 1.12, .82, 1.175, 1.28, 1.07, 2.09, .82), S(-1.15, .55, 2.30, .84, 1.06, .82, 1.12, 1.28, 1.01, 2.08, .74),
                S(-1.81, .573, 2.40, .70, .90, .84, .98, 1.30, .84, 2.10, .52), S(-2.28, .596, 2.37, .60, .78, .86, .86, 1.32, .72, 2.06, .40), S(-3.28, .642, 2.13, .46, .60, .87, .67, 1.32, .55, 1.90, .28), S(-4.63, .694, 1.932, .32, .42, .88, .48, 1.30, .39, 1.74, .19), S(-5.40, .672, 1.812, .24, .335, .84, .385, 1.24, .31, 1.64, .15),
                S(-6.34, .868, 1.672, .16, .23, .99, .27, 1.26, .21, 1.54, .10), S(-6.90, .98, 1.60, .10, .165, 1.07, .19, 1.26, .15, 1.48, .07), S(-7.90, 1.165, 1.50, .03, .06, 1.20, .07, 1.30, .055, 1.42, .03)]
        zs = np.r_[5.90, 5.84, 5.77, 5.68, 5.60, 5.52, 5.41, 5.30, 5.20, 5.10, 5.06, 5.02, 4.98, 4.87, 4.75, 4.63, 4.51, 4.45, 4.38, 4.28, 4.18, 4.09, np.arange(3.9, .4, -.35), np.arange(.35, -7.9, -.28), -7.90]
        return self.body(rows, zs, (.9, .95, .95, .9, .95), tip=(0, 1.06, 5.955), tail=(0, 1.33, -7.95))

    def cowling(self):
        S = lambda z, y0, yt, wb, wt: (z, (0, y0 - .05), (wb*.98, y0 - .04), (wb, y0), (wb*.5 + wt*.5 + .015, (y0 + yt)/2), (wt, yt - .015), (0, yt))
        rows = [S(4.05, 2.25, 2.40, .50, .38), S(3.88, 2.22, 2.500, .64, .50), S(3.59, 2.2, 2.582, .74, .58), S(2.08, 2.2, 2.876, .83, .70), S(1.67, 2.2, 2.925, .83, .71), S(.72, 2.2, 2.943, .83, .71), S(-.16, 2.2, 2.852, .83, .71), S(-1.15, 2.2, 2.832, .80, .66), S(-1.60, 2.18, 2.640, .74, .56), S(-2.28, 2.10, 2.418, .60, .34), S(-3.0, 1.95, 2.205, .45, .24)]
        return self.body(rows, np.r_[4.05, 3.98, 3.88, 3.75, 3.59, 3.2, 2.7, 2.3, 2.08, 1.67, 1.2, .72, .3, -.16, -.6, -1.0, -1.15, -1.35, -1.60, -1.9, -2.28, -2.65, -3.0], (.3, .5, .5, .55), tip=(0, 2.31, 4.09), tail=(0, 2.1, -3.05))

    def nacelle(self):
        """Gondola silnika po lewej: wlot z przodu, owalny wylot na zewnątrz."""
        out, rows = [], []
        for z, x0, x1, y0, y1 in ((1.66, .60, 1.13, 2.36, 2.94), (1.62, .56, 1.19, 2.31, 2.985), (1.50, .55, 1.215, 2.29, 3.0), (.3, .55, 1.215, 2.28, 2.99), (-.55, .55, 1.20, 2.28, 2.92), (-1.05, .50, 1.13, 2.31, 2.86), (-1.40, .45, .93, 2.38, 2.76), (-1.66, .40, .62, 2.46, 2.64)):
            q = self.round_corners([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .24, 6)
            rows.append([(x, y, z) for x, y in q])
        from replica_shell import skin
        shell = skin(rows, "paint", close=True)
        c = np.array([.905, 2.655])
        lip = self.round_corners([(.60, 2.36), (1.13, 2.36), (1.13, 2.94), (.60, 2.94)], .24, 6)
        hole = c + (lip - c)*.80
        at = lambda u, v, w: np.array([u, v, 1.66 - w])
        out += [self.frame(lip, hole, at, .10, "paint"), self.pane(hole, lambda u, v, w: at(u, v, w + .20), .01, "soot"), self.frame(hole, c + (hole - c)*.995, at, .21, "soot")]
        out += [self.lathe([(0, 1.98), (.06, 1.97), (.10, 1.90), (.115, 1.78), (.12, 1.40), (0, 1.40)][::-1], "paint", (.80, 2.64, 0), "z", 16)]               # osłona wału przed wlotem
        # wylot: odgięta rura z czernią w środku
        z, y = -.86, 2.575
        out += [self.turned(self.lathe([(.30, -.20), (.305, .10), (.285, .115), (.27, .10), (.262, -.05), (0, -.06)], "steel", (1.16, y, z), "x", 26), np.radians(14), np.array([1.16, y, z])), self.turned(self.lathe([(0, .02), (.262, .021), (.262, .03), (0, .031)], "soot", (1.16, y, z), "x", 24), np.radians(14), np.array([1.16, y, z]))]
        out += [shell.line("l", RECT(1585, 2250, 292, 482), .008), shell.line("l", [A(1435, 300), A(1435, 490)], .008), shell.line("l", RECT(1437, 1533, 348, 402), .006), shell.line("l", RECT(1460, 1516, 366, 390), .012, "black"), shell.line("t", [(.70, 1.45), (.70, -.5)], .008), shell.line("l", [B(120, 62), B(100, 220)], .008)]
        return [shell.mesh()] + out

    # ---------------------------------------------------------------- otwory
    def glaze(self, shell, way, polygon, frame=.026):
        """Okno: otwór, szyba w miejscu blachy i uszczelka."""
        pane = shell.take(way, polygon)
        q = [pane.mesh("glass", -.004)]
        if frame:
            q.append(self._edge.line(way, polygon, frame, "black", .003, .12, True))
        return q

    def openings(self, shell):
        import copy
        self._edge = copy.deepcopy(shell)                                              # całe poszycie: po nim biegną ramy i szwy
        r = lambda f, u0, u1, v0, v1, k: self.round_corners([f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)], k, 4)
        out, doors = [], {}
        for way, s in (("l", 1), ("r", -1)):
            out += self.glaze(shell, way, [A(*p) for p in ((430, 762), (548, 556), (570, 549), (684, 549), (700, 566), (700, 766), (686, 780), (440, 780))])
            out += self.glaze(shell, way, [A(*p) for p in ((164, 860), (172, 826), (196, 792), (240, 770), (290, 763), (345, 772), (386, 795), (386, 1000), (335, 994), (262, 970), (205, 928), (174, 893))], .02)
            x = lambda u: 572 + s*(u - 572)
            out += self.glaze(shell, "f", self.round_corners([F(x(682), 754), F(x(912), 754), F(x(946), 992), F(x(682), 950)], .03, 4))
            out += self.glaze(shell, "t", self.round_corners([(s*.28, 3.97), (s*.80, 3.97), (s*.76, 4.24), (s*.28, 4.36)], .03, 4), .018)
            out += self.glaze(shell, way, r(A, 895, 976, 572, 778, .035), .016)
            gap = r(A, 1002, 1092, 570, 780, .035)
            if s > 0 and "chin_turret" in self.NODES:
                shell.take(way, gap)
                out.append(self._edge.line(way, gap, .02, "black", .003, .12, True))
            else:
                out += self.glaze(shell, way, gap, .016)
            leaf = shell.take(way, RECT(1228, 1782, 530, 995))
            keep, self._edge = self._edge, copy.deepcopy(leaf)
            door = []
            for u in ((1272, 1476), (1528, 1742)):
                door += self.glaze(leaf, way, r(A, *u, 575, 778, .05), .024)
            door += [self._edge.line(way, RECT(1231, 1779, 533, 992), .012, "seam", .002, .15, True)]
            z, y = A(1284, 806)
            door += [leaf.mesh(), self.box((s*1.20, y, z), (.03, .035, .17), "black", bevel=.008), self.tube([(s*1.205, A(0, 992)[1], A(1240, 0)[0]), (s*1.205, A(0, 992)[1], A(1770, 0)[0])], .012, "steel", 5)]
            if self.MEDICAL:
                door += self.cross(leaf, way, A(1505, 893), .44)
            for m in door:                                                             # drzwi leżą na zewnątrz burty
                m.vertices = m.vertices + [s*.014, 0, 0]
            doors["cabin_door_" + way], self._edge = door, keep
        out += self.glaze(shell, "f", self.round_corners([F(493, 754), F(661, 754), F(661, 948), F(493, 948)], .03, 4))
        return out, doors

    def seams(self, e):
        out = []
        A_ = [[(727, 480), (727, 1022)], [(742, 520), (742, 955)], [(765, 535), (1118, 535)], [(765, 795), (1118, 795)], [(865, 545), (865, 790)], [(985, 545), (985, 790)], [(1116, 540), (1116, 790)], [(920, 800), (920, 1010)], [(1122, 582), (1218, 582), (1218, 980), (1122, 980), (1122, 582)], [(405, 770), (405, 915), (716, 920), (716, 535), (550, 535), (405, 770)],
              [(50, 908), (155, 908)], [(155, 908), (146, 860), (160, 815), (218, 765), (224, 738)], [(1808, 530), (1808, 995)], [(1808, 747), (1900, 747)], [(880, 1000), (1900, 998)]]
        B_ = [[(98, 245), (98, 632)], [(0, 424), (100, 424), (250, 395), (382, 421), (678, 421)], [(380, 268), (380, 668)], [(553, 142), (553, 664)], [(680, 182), (680, 660)], [(380, 268), (555, 291), (680, 315)], [(820, 290), (820, 652)], [(682, 268), (1742, 415)], [(682, 332), (1750, 471)], [(1300, 355), (1300, 632)], [(1473, 380), (1473, 595)], [(0, 632), (380, 628), (1490, 580), (1768, 579)], [(1750, 375), (1742, 415), (1768, 579)],
              *[[(a, c), (b, c), (b, d), (a, d), (a, c)] for a, b, c, d in ((108, 204, 337, 370), (225, 274, 406, 446), (274, 373, 458, 542), (100, 151, 480, 514), (166, 216, 602, 626), (538, 589, 458, 500), (1702, 1750, 477, 530), (400, 434, 465, 520))]]
        for way in "lr":
            out += [e.line(way, [A(*p) for p in q], .008) for q in A_] + [e.line(way, [B(*p) for p in q], .008) for q in B_]
            out += [e.line(way, [A(765, 533), A(1120, 540)], .025, "paint", .010), e.line(way, [A(1225, 527), A(1900, 520), B(355, 240)], .035, "black", .012), e.line(way, [A(1228, 998), A(1900, 998), B(300, 632)], .028, "black", .010)]
            o = 2*np.pi*np.arange(16)/16
            out += [e.line(way, np.column_stack([B(650, 0)[0] + .07*np.cos(o), B(0, 271)[1] + .11*np.sin(o)]), .012, "black", .003, .1, True)]
        for v in (1010, 1205):
            out.append(e.line("f", [F(300, v), F(848, v)], .008))
        out += [e.line("f", [F(295, 1015), F(295, 1195)], .008), e.line("f", [F(850, 1015), F(850, 1195)], .008)]
        for s in (1, -1):                                                              # wycieraczki
            out.append(e.line("f", [F(572 + s*(800 - 572), 975), F(572 + s*(672 - 572), 845)], .022, "black", .02))
        return out

    def nose(self):
        out = []
        for s in (1, -1):
            out += [self.lathe([(0, 0), (.075, .0), (.07, .02), (0, .024)][::-1], "lamp", (s*.37, .60, 5.24), "y", 14), self.tube([(s*.52, 2.36, 3.80), (s*.60, 2.58, 3.72), (s*.64, 2.60, 3.62), (s*.86, 2.36, 3.43)][:3], .022, "paint", 7), self.tube([(s*.60, 2.56, 3.66), (s*.60, 2.57, 3.86)], .012, "steel", 6)]
            out += [self.box((s*1.115, y, z), (.03, .04, .10), "black", bevel=.01) for z, y in (A(415, 797), A(413, 890))] + [self.box((s*1.155, A(0, 850)[1], A(672, 0)[0]), (.03, .035, .15), "black", bevel=.01)]
            out += [self.tube([(s*1.02, .62, 4.02), (s*1.16, .48, 3.99), (s*1.16, .48, 3.80), (s*1.02, .60, 3.78)], .013, "black", 6)]
        out += [self.box((0, 1.70, 5.02), (.06, .05, .05), "black"), self.tube([(0, .58, 5.0), (0, .46, 4.98)], .02, "paint", 6)]
        out += [self.lathe([(0, 0), (.21, 0), (.21, .05), (.13, .06), (.13, .20), (.11, .22), (0, .22)], "black", (0, 2.89, -.10), "y", 18)]      # zakłócacz podczerwieni ALQ-144
        out += [self.box((.125*np.cos(a), 3.04, -.10 + .125*np.sin(a)), (.03, .13, .03), "lamp", (0, -np.degrees(a), 0), .003) for a in 2*np.pi*np.arange(10)/10]
        return out

    # ---------------------------------------------------------------- podwozie
    def gear(self):
        out = []
        for s in (1, -1):
            at = (s*1.37, .33, 2.50)
            out += self.slick(at, .33, .24, .155, s)
            rows = []
            for z, x, y, c in ((3.98, .98, .80, .20), (3.85, 1.05, .78, .26), (3.45, 1.13, .69, .25), (3.22, 1.17, .635, .17)):
                a = 2*np.pi*np.arange(15)/14
                rows.append([(s*(x + .085*np.sin(q)), y + c*.5*np.cos(q), z) for q in a])
            out += [self.loft(rows, "paint"), self.tube([(s*1.17, .64, 3.25), (s*1.21, .52, 2.92)], .058, "paint", 12), self.tube([(s*1.21, .53, 2.95), (s*1.235, .36, 2.52)], .042, "steel", 10), self.tube([(s*1.20, .33, 2.50), (s*1.38, .33, 2.50)], .045, "paint", 10),
                    self.tube([(s*1.225, .36, 2.52), (s*1.215, .60, 2.47)], .042, "steel", 10), self.tube([(s*1.215, .58, 2.47), (s*1.17, .92, 2.42)], .065, "paint", 12), self.tube([(s*1.18, .60, 3.0), (s*1.18, .72, 2.72), (s*1.20, .62, 2.50)], .010, "black", 5)]
        for s in (1, -1):
            out.append(self.placed(self.lathe([(.10, -.045), (.15, -.075), (.20, -.075), (.227, -.045), (.227, .045), (.20, .075), (.15, .075), (.10, .045), (.10, -.045)], "tyre", segments=22), (s*.0, .227, -6.36)) if s > 0 else self.lathe([(0, -.05), (.10, -.05), (.10, .05), (0, .05)], "paint", (0, .227, -6.36), segments=16))
            out += [self.tube([(s*.095, .227, -6.36), (s*.095, .34, -6.22), (s*.05, .44, -6.08)], .024, "paint", 8)]
        out += [self.tube([(0, .42, -6.12), (0, .62, -5.66)], .055, "paint", 10), self.tube([(0, .46, -6.05), (0, .62, -6.03), (0, .86, -6.0)], .038, "steel", 9), self.lathe([(0, .48), (.075, .49), (.075, .56), (0, .57)], "paint", (0, 0, -6.05), "y", 14), self.tube([(0, .70, -5.52), (0, .55, -5.80)], .07, "paint", 9)]
        return out

    # ---------------------------------------------------------------- ogon
    def tail(self):
        fin = [((0, 1.45, -6.62), 1.50, .11), ((0, 1.66, -6.86), 1.14, .105), ((0, 2.2, -7.32), .98, .095), ((0, 3.0, -7.99), .90, .088), ((0, 3.60, -8.49), .86, .08), ((0, 3.86, -8.72), .80, .075), ((0, 3.92, -8.80), .70, .02)]
        out = [self.wing(fin)]
        out += self.both(self.wing([((0, 1.70, -7.46), 1.07, .065), ((1.9, 1.70, -7.60), .90, .055), ((2.17, 1.70, -7.64), .84, .05), ((2.19, 1.70, -7.70), .70, .015)], axis="y"), self.tube([(.06, 1.72, -7.9), (.20, 1.715, -7.9)], .05, "steel", 9))
        x, y, z = 0, 3.70, -8.62
        out += [self.lathe([(0, -.24), (.17, -.235), (.22, -.10), (.30, 0), (.335, .06), (.31, .17), (.22, .27), (.10, .32), (0, .325)], "paint", (x, y, z), "x", 24), self.tube([(-.16, 3.69, -8.625), (-.27, 3.71, -8.64)], .07, "steel", 10)]
        out += [self.lathe([(0, 0), (.055, 0), (.05, .06), (.035, .07), (.035, .12), (0, .13)], "red", (0, 3.93, -9.05), "y", 12), self.box((0, 1.30, -7.98), (.05, .07, .06), "lamp", bevel=.015)]
        for q in (.08, .38, .68, .92):                                                 # zawiasy klapy wału
            a, b = np.array([.05, 1.95, -7.12]), np.array([.05, 3.45, -8.37])
            out += self.both(self.box(a + (b - a)*q + [0, 0, -.12], (.03, .05, .06), "paint", bevel=.01))
        g = [(s*.055, y_, z_) for s in (1,) for z_, y_ in (B(1848, 365), B(1848, 430), B(1890, 432))]
        out += self.both(self.box((.085, 1.56, -6.82), (.012, .20, .14), "black", (0, 0, 0), .004))
        out += [self.tube([(0, .66, -4.06), (0, .52, -4.08)], .035, "paint", 8), self.tube([(0, .52, -4.08), (0, .50, -4.08)], .045, "black", 8)]
        return out

    # ---------------------------------------------------------------- wirniki
    def rotor(self):
        h = np.array(HUB, float)
        out = [self.lathe([(0, -.12), (.17, -.12), (.24, -.06), (.24, .05), (.16, .10), (.10, .16), (0, .17)], "steel", h, "y", 24)]
        for k in range(4):
            a = np.pi/2*k + np.pi/4
            arm = [self.box((.34, -.01, 0), (.34, .14, .17), "steel", bevel=.03), self.box((.62, 0, 0), (.32, .10, .13), "steel", bevel=.025), self.tube([(.28, .02, .16), (.70, .02, .20)], .028, "black", 8), self.box((.70, .0, .13), (.10, .08, .14), "steel", bevel=.015), self.tube([(.44, -.03, -.17), (.50, -.62, -.21)], .018, "steel", 7), self.box((.46, -.02, -.12), (.12, .06, .14), "steel", bevel=.012)]
            arm += self.blade(.82, 8.18, .53, .055, sweep=.19, droop=.16, twist=9)
            arm += [self.box((.18, .20, 0), (.34, .025, .07), "steel", bevel=.006), self.lathe([(0, -.035), (.075, -.035), (.075, .035), (0, .035)], "black", (.37, .20, 0), "y", 14)]                 # tłumik drgań na szczycie
            out += [self.turned(self.placed(m, h), a, h) for m in arm]
        return out

    def mast(self):
        x, y, z = HUB
        out = [self.lathe([(0, 2.86), (.20, 2.86), (.17, 2.96), (.125, 3.0), (.125, 3.44), (0, 3.44)], "steel", (0, 0, z), "y", 20), self.lathe([(0, 2.955), (.34, 2.955), (.36, 2.975), (.36, 3.005), (.30, 3.03), (0, 3.03)], "black", (0, 0, z), "y", 24)]
        return out

    def small_rotor(self):
        """Śmigło ogonowe w płaszczyźnie własnej osi X; pochylenie daje węzeł."""
        out = [self.lathe([(0, -.09), (.10, -.085), (.12, 0), (.10, .07), (0, .08)], "steel", TAIL, "x", 18)]
        for k in range(4):
            m = self.blade(.24, 1.675, .245, .026, twist=6, material="blade")
            for q in m:
                v = q.vertices.copy()
                q.vertices = np.column_stack([v[:, 1], v[:, 0], v[:, 2]])*[1, 1, -1] + TAIL
                v = q
                out.append(self.turned(q, np.pi/2*k, np.array(TAIL, float), "x"))
        return out

    # ---------------------------------------------------------------- wnętrze
    def cockpit(self):
        out = [self.box((0, .70, 2.10), (2.0, .04, 3.5), "liner", bevel=.004), self.box((0, .70, 4.35), (1.62, .04, 1.0), "liner", bevel=.004), self.box((0, 2.20, 2.4), (1.70, .03, 3.6), "liner", bevel=.004), self.box((0, 1.45, .36), (2.08, 1.46, .03), "liner", bevel=.004), self.box((0, .95, 5.15), (1.1, .50, .03), "under", (-30, 0, 0), .004)]
        for s in (1, -1):
            out += self.seat((s*.53, 1.05, 4.12)) + self.seat((s*.72, 1.02, 3.02), .42, .55, False) + self.crew((s*.53, 1.10, 4.16))
            out += [self.tube([(s*.53, .74, 4.52), (s*.53, 1.02, 4.50), (s*.53, 1.12, 4.44)], .014, "black", 6), self.box((s*.53, 1.15, 4.43), (.04, .11, .05), "black", bevel=.012), self.box((s*.53, .80, 4.95), (.34, .10, .06), "under", (-30, 0, 0))]
        out += [self.box((0, 1.50, 4.83), (1.75, .33, .12), "black", (18, 0, 0), .03), self.box((0, 1.68, 4.88), (1.80, .03, .30), "black", (8, 0, 0), .012), self.box((0, 1.0, 4.45), (.36, .42, .95), "black", bevel=.02), self.box((0, 2.14, 4.05), (.44, .06, .60), "black", bevel=.02)]
        out += [self.lathe([(0, 0), (.055, 0), (.05, .008), (0, .010)][::-1], "screen", (x, y, 4.765 - .30*(y - 1.5)), "z", 14) for x in (-.66, -.50, -.34, .34, .50, .66) for y in (1.42, 1.56)]
        return out

    def cabin(self):
        out = []
        for z, t in ((2.35, 180), (1.55, 0), (.62, 0)):
            out += self.bench((0, .72, z), 1.62, t)
        return out

    def markings(self, e):
        out = []
        for way in "lr":
            out += e.text(way, "UNITED STATES ARMY", (-3.95, 1.52), .23, "ink", slope={"l": -.135, "r": .135}[way])
            out += e.text(way, self.SERIAL, (4.20 if way == "l" else 4.20, .985), .085, "ink")
        if self.MEDICAL:
            return out + self.cross(e, "f", (0, 1.30), .40)
        out += e.text("f", self.NUMBER, (0, 1.30), .16, "ink")
        return out

    def kit(self):
        return []

    def parts(self):
        shell, cowl = self.fuselage(), self.cowling()
        glass, doors = self.openings(shell)
        engine = self.nacelle()
        hull = [shell.mesh(), cowl.mesh()] + glass + engine + [self.mirrored(m) for m in engine] + self.seams(self._edge) + self.nose() + self.gear() + self.tail() + self.mast() + self.cockpit() + self.cabin() + self.markings(self._edge)
        for way in "lr":
            hull += [cowl.line(way, [A(*p) for p in q], .008) for q in ([(1272, 305), (1272, 495)], [(1535, 285), (1535, 510)], [(700, 425), (640, 475)])]
        hull += [cowl.line("t", [(-.6, z), (.6, z)], .008) for z in (2.08, 1.24, -.16, -1.15)]
        if self.MEDICAL:
            hull += self.cross(cowl, "t", (0, 2.62), .62)
        out = dict(hull=hull, rotor_main=self.rotor(), rotor_tail=self.small_rotor(), **doors)
        if "chin_turret" in self.NODES:
            body, barrel = self.m60d()
            at = np.array(self.GUN)
            out["chin_turret"] = [self.box(at + [-.10, -.17, 0], (.26, .04, .07), "steel", bevel=.01), self.lathe([(0, -.19), (.045, -.19), (.045, -.09), (0, -.09)], "steel", at, "y", 12)]
            out["chin_gun"], out["gun_barrels"] = [self.placed(m, at) for m in body], [self.placed(m, at) for m in barrel]
        if kit := self.kit():
            out["variant_kit"] = kit
        return out
