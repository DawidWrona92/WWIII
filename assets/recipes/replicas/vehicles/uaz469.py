"""UAZ-469B z plandeką. Bryła z rysunku wymiarowego, przód, zderzaki i plandeka ze zdjęć (źródła i luki w su_uaz.json)."""
import numpy as np
from replica_vehicle import Vehicle
from surface import smooth

R, HUB = .374, .7225
AF = [(1.55, .66), (1.545, .72), (1.43, .885), (.975, .895), (.88, .835), (.663, .487), (.577, .412)]
AR = [(-.63, .412), (-.75, .52), (-.955, .785), (-1.08, .825), (-1.40, .825), (-1.52, .755), (-1.70, .525), (-1.75, .42)]
SCREEN = lambda u, v, w: np.array([u*(.80 - .055*v), 1.262 + .50*v - .0*w, .535 - .262*v - w])
SIDE = lambda y: .768 - .062*max(0., y - 1.22)
OUT = lambda s: (lambda z, y, w: np.array([s*(SIDE(y) - w), y, z]))


class Uaz(Vehicle):
    RADIUS, WIDTH = R, .215
    NODES = {"hub_f_l": (HUB, R, 1.19), "hub_f_r": (-HUB, R, 1.19), "hub_r_l": (HUB, R, -1.19), "hub_r_r": (-HUB, R, -1.19)}
    KEEP = ("exhaust_puff", "smoke_can_l", "smoke_can_r")
    TWO_SIDED = ("glass",)
    DUST_TO = 1.15
    KIT = None
    MATERIALS = dict(paint=dict(color=(82, 90, 58), rough=.6, dust=.6), under=dict(color=(34, 35, 32), rough=.9, dust=.9), black=dict(color=(25, 26, 25), rough=.65, dust=.45), tyre=dict(color=(30, 30, 29), rough=.92, dust=.5),
                     glass=dict(color=(26, 34, 34), rough=.08, alpha=.42, dust=.12), seam=dict(color=(28, 31, 22), rough=.9, dust=.3), lamp=dict(color=(168, 174, 170), rough=.1, metal=.35, dust=.1), amber=dict(color=(204, 92, 22), rough=.25, dust=.1),
                     rear=dict(color=(142, 26, 20), rough=.25, dust=.1), cloth=dict(color=(40, 38, 33), rough=.95, dust=.15), canvas=dict(color=(96, 88, 64), rough=.97, dust=.35), chrome=dict(color=(150, 152, 148), rough=.3, metal=.8, dust=.2), lattice=dict(color=(58, 64, 44), rough=.7, dust=.4),
                     net=dict(color=(70, 76, 48), rough=1., dust=.25))

    # ---------------------------------------------------------------- blachy
    def section(self, w, low, top, r, crown, n=5):
        """Przekrój w poprzek: boki pionowe, zaokrąglone krawędzie, lekko wypukły dach."""
        a = np.linspace(0, np.pi/2, n)
        right = [(w, low)] + [(w - r + r*np.cos(t), top - crown - r + r*np.sin(t)) for t in a] + [((w - r)*k, top - crown*k*k) for k in (.6, .25)]
        return right + [(-x, y) for x, y in right[::-1]]

    def across(self, z, *a, **k):
        return [(x, y, z) for x, y in self.section(*a, **k)]

    def tub(self):
        lower = [(1.725, .67), (1.735, .80), (1.715, .985), (-1.90, .985), (-1.935, .90), (-1.935, .47), (-1.90, .42)] + AR[::-1] + [(-.60, .408), (.55, .408)] + AF[::-1]
        wing = self.plate(lower, .17, "paint", x=.772, bevel=.058, segments=4)
        v = wing.vertices.copy()                                                      # błotnik z przodu zawija się ku chłodnicy
        v[:, 0] -= .075*np.clip((v[:, 2] - 1.40)/.335, 0, 1)**2
        wing.vertices = v
        waist = self.plate([(.545, .95), (.545, 1.215), (.50, 1.232), (-1.945, 1.222), (-1.935, .95)], .05, "paint", x=.743, bevel=.012)
        out, self.skins = [], []
        for m, a, b in ((wing, (-.14, .928), (.15, .425)), (waist, (-.255, 1.205), (-.15, .985))):       # otwór drzwi wycięty z nadwozia, wycinek należy do drzwi
            d = np.array([0, a[0] - b[0], b[1] - a[1]])*-1.
            rear = self.cut(m, (0, .5, .505), (0, 0, -1))
            out += self.both(self.cut(m, (0, .5, .505), (0, 0, 1)), self.cut(rear, (0, a[1], a[0]), -d))
            self.skins.append(self.cut(rear, (0, a[1], a[0]), d))
        out += self.both(self.box((.75, .80, .515), (.10, .76, .02), "under", bevel=.004), self.box((.725, 1.10, -.215), (.07, .24, .02), "under", (-25.5, 0, 0), .004), self.box((.765, .68, -.002), (.13, .56, .02), "under", (-30, 0, 0), .004))
        for arch in (AF, AR):
            out += self.both(self.tube([(.857, y, z) for z, y in smooth(arch, 16)], .012, "paint", 6))
        hood = []
        for z, w, top, r in ((1.795, .60, 1.075, .05), (1.775, .655, 1.14, .075), (1.72, .675, 1.182, .09), (1.55, .69, 1.208, .09), (1.20, .722, 1.232, .085), (.80, .755, 1.252, .08), (.56, .768, 1.262, .07), (.515, .768, 1.258, .06)):
            hood.append(self.across(z, w, .93, top, r, .022))
        out.append(self.loft(hood, "paint"))
        # twarz: tłoczona płyta zachodząca na błotniki
        face = self.round_corners([(-.72, .70), (.72, .70), (.72, 1.07), (.60, 1.115), (-.60, 1.115), (-.72, 1.07)], (.04, .04, .09, .12, .12, .09))
        out.append(self.wall(face, 1.765, .05, "paint", .015))
        out.append(self.wall([(-.70, .60), (.70, .60), (.70, .72), (-.70, .72)], 1.72, .03, "paint"))
        # tył: klapa i ściana
        out += [self.wall([(-.76, .42), (.76, .42), (.76, 1.21), (-.76, 1.21)], -1.93, .03, "paint", .006), self.wall([(-.56, .50), (.56, .50), (.56, 1.18), (-.56, 1.18)], -1.952, .014, "paint", .005)]
        out += [self.box((0, .60, -.70), (1.50, .03, 2.45), "under", bevel=.004), self.box((0, .85, .52), (1.50, .75, .02), "under", bevel=.004)]
        out += self.both(self.box((.62, .76, -1.35), (.24, .32, 1.08), "under", bevel=.02))
        return out

    def door(self, s, front):
        """Poszycie, górna rama z szybą, zawiasy i klamka."""
        lo, hi = ([(.505, .425), (.505, .928), (-.14, .928), (.15, .425)], [(.505, .992), (.505, 1.205), (-.255, 1.205), (-.15, .992)]) if front else ([(-.278, .425), (-.278, .928), (-.925, .928), (-.64, .425)], [(-.278, .992), (-.278, 1.205), (-1.05, 1.205), (-.94, .992)])
        out = [self.plate(lo, .008, "paint", x=.859, bevel=.003), self.plate(hi, .008, "paint", x=.771, bevel=.003)]
        if front:
            from forge.mesh import Mesh
            out += [Mesh(m.vertices.copy(), m.triangles.copy(), m.tri_material, m.tri_part, m.materials, m.parts) for m in self.skins]
        ring = lambda p, x: np.array([(x, y, z) for z, y in p + p[:1]])
        out += [self.tube(ring(lo, .858), .004, "seam", 4), self.tube(ring(hi, .769), .004, "seam", 4)]
        for z0, z1 in ((lo[0][0], hi[0][0]), (lo[2][0], hi[3][0])):                                # szczelina przez zaokrąglony próg
            out.append(self.tube([(.856, .926, z0), (.848, .950, .6*z0 + .4*z1), (.826, .976, .3*z0 + .7*z1), (.770, .988, z1)], .004, "seam", 4))
        if front:
            outer, inner = [(.500, 1.225), (-.262, 1.225), (-.262, 1.765), (.262, 1.765)], [(.375, 1.30), (-.205, 1.30), (-.205, 1.715), (.245, 1.715)]
        else:
            outer, inner = [(-.272, 1.225), (-1.045, 1.225), (-.80, 1.765), (-.272, 1.765)], [(-.325, 1.30), (-.945, 1.30), (-.77, 1.715), (-.325, 1.715)]
        a, b = self.round_corners(outer, .015), self.round_corners(inner, .045)
        z = -.04 if front else -.60
        out += [self.frame(a, b, OUT(1), .026, "black"), self.pane(b, lambda u, v, w: OUT(1)(u, v, w + .012), .004, "glass"), self.tube([OUT(1)(z, 1.30, .005), OUT(1)(z, 1.715, .005)], .010, "black", 6)]
        h, k = ((.525, .02) if front else (-.268, -.26))
        for y in (.62, .925):
            out.append(self.box((.868, y, h), (.022, .07, .05), "paint", bevel=.005))
        g = -.13 if front else -.90
        out += [self.box((.775, 1.145, g), (.014, .035, .13), "black", bevel=.005), self.tube([(.79, 1.145, g + .05), (.80, 1.145, g - .07)], .010, "black", 6)]
        return out if s > 0 else [self.mirrored(m) for m in out]

    def windscreen(self):
        a, b = self.round_corners([(-1, 0), (1, 0), (1, 1), (-1, 1)], .06), self.round_corners([(-.925, .13), (.925, .13), (.925, .915), (-.925, .915)], .09)
        out = [self.frame(a, b, SCREEN, .035, "black"), self.pane(b, lambda u, v, w: SCREEN(u, v, w + .015), .004, "glass")]
        for x in (-.10, .42):
            out += [self.tube([SCREEN(x, .06, -.02), SCREEN(x - .20, .20, -.028), SCREEN(x - .46, .30, -.022)], .007, "black", 5), self.box(SCREEN(x, .05, -.012), (.05, .05, .035), "black")]
        out += self.both(self.box(SCREEN(.72, 1.02, -.01), (.06, .04, .05), "black"), self.lathe([(0, -.05), (.05, -.045), (.085, .01), (.088, .03), (.078, .034), (0, .034)], "black", (.90, 1.30, .60), "z", 16))
        out += self.both(self.lathe([(0, .03), (.076, .034), (.05, .046), (0, .05)], "lamp", (.90, 1.30, .60), "z", 16), self.tube([(.77, 1.16, .52), (.84, 1.22, .56), (.90, 1.29, .58)], .012, "black", 6),
                         self.tube([(.77, 1.20, .47), (.90, 1.32, .47), (.945, 1.38, .47)], .010, "black", 6), self.box((.965, 1.42, .46), (.12, .22, .05), "black", (0, -8, 0), .02), self.box((.965, 1.42, .433), (.10, .19, .004), "chrome", (0, -8, 0), .001),
                         self.lathe([(0, 0), (.026, 0), (.024, .025), (0, .03)], "amber", (.775, 1.10, .68), "x", 12))
        return out

    def canvas(self):
        out, y0 = [], 1.755
        rows = []
        for z, top in ((.30, 1.79), (.27, 1.815), (.10, 1.852), (-.15, 1.882), (-.30, 1.898), (-.60, 1.888), (-.90, 1.893), (-1.10, 1.905), (-1.40, 1.888), (-1.70, 1.892), (-1.84, 1.898), (-1.90, 1.872), (-1.925, 1.80)):
            rows.append(self.across(z, .752, y0, top, .055 if top > 1.83 else .02, .035))
        out.append(self.loft(rows, "canvas"))
        side = [(-.785, 1.80), (-1.045, 1.222), (-1.10, 1.185), (-1.985, 1.185), (-1.93, 1.80)]
        out += self.both(self.loft([[(SIDE(y) + .008 - w, y, z) for z, y in side] for w in (0, .012)], "canvas"))
        back, hole = self.round_corners([(-.765, 1.185), (.765, 1.185), (.735, 1.80), (-.735, 1.80)], .02), self.round_corners([(-.34, 1.40), (.34, 1.40), (.34, 1.66), (-.34, 1.66)], .06)
        at = lambda u, v, w: np.array([u, v, -1.985 + .055*(v - 1.185)/.615 + w])
        out += [self.frame(back, hole, at, .012, "canvas"), self.pane(hole, lambda u, v, w: at(u, v, w + .004), .004, "glass"), self.tube([at(u, v, -.003) for u, v in np.vstack([hole, hole[:1]])], .006, "canvas", 5)]
        for z in np.arange(-1.15, -1.95, -.155):                                       # paski mocujące
            out += self.both(self.box((.782, 1.17, z), (.010, .075, .022), "cloth", bevel=.002))
        out += [self.box((x, 1.165, -1.995), (.022, .075, .010), "cloth", bevel=.002) for x in np.linspace(-.66, .66, 7)]
        for z in (-.30, -1.10, -1.82):                                                  # pałąki
            out.append(self.tube([(.715, 1.22, z), (.70, 1.74, z), (.60, 1.84, z), (-.60, 1.84, z), (-.70, 1.74, z), (-.715, 1.22, z)], .012, "under", 6))
        return out

    # ---------------------------------------------------------------- przód i osprzęt
    def front(self):
        out, z = [], 1.792
        for y, w, h in ((1.012, .305, .048), (.865, .345, .044)):
            edge = self.round_corners([(-w, y - h), (w, y - h), (w, y + h), (-w, y + h)], .03)
            out += [self.wall(edge, z, .006, "black", .001), self.tube(np.array([(u, v, z + .004) for u, v in np.vstack([edge, edge[:1]])]), .008, "paint", 5)]
            for s in (1, -1):
                for c in np.arange(-w + .02, w, .036):
                    p = np.array([(np.clip(c + s*t, -w + .01, w - .01), y + t, z + .007) for t in (-h + .006, h - .006)])
                    out.append(self.ribbon(p, np.tile([0, 0, 1.], (2, 1)), .006, .001, "lattice"))
        out += [self.box((x, .782, z), (.10, .022, .006), "black", bevel=.002) for x in (-.24, -.12, 0, .12, .24)]
        for s in (1, -1):
            out += [self.lathe([(0, 1.77), (.122, 1.77), (.122, 1.80), (.108, 1.815), (.094, 1.81), (0, 1.808)], "black", (s*.53, .95, 0), "z", 26), self.lathe([(0, 1.80), (.092, 1.80), (.088, 1.818), (.055, 1.834), (0, 1.84)], "lamp", (s*.53, .95, 0), "z", 24),
                    self.lathe([(0, 1.77), (.052, 1.77), (.052, 1.80), (0, 1.80)], "black", (s*.60, .775, 0), "z", 16), self.lathe([(0, 1.79), (.044, 1.79), (.040, 1.815), (0, 1.825)], "amber", (s*.60, .775, 0), "z", 16)]
        path = np.array([(.89, 1.70), (.87, 1.775), (.80, 1.83), (.62, 1.868), (.30, 1.88), (0, 1.882)])
        path = smooth(np.vstack([path, path[-2::-1]*[-1, 1]]), 19)
        c = .032
        out.append(self.sweep(np.column_stack([path[:, 0], np.full(19, .645), path[:, 1]]), [(-c, -.062), (0, -.062), (.012, -.045), (.012, .045), (0, .062), (-c, .062)], "black"))
        out += self.both(self.box((.38, .62, 1.80), (.06, .09, .16), "under"), self.tube([(.30, .705, 1.86), (.30, .75, 1.865), (.33, .77, 1.865), (.36, .75, 1.865), (.36, .705, 1.86)], .012, "black", 6))
        # przetłoczenia i zatrzaski maski, wlot powietrza, skrzela
        top = lambda x, q: np.interp(q, [.56, .80, 1.20, 1.55, 1.72], [1.262, 1.252, 1.232, 1.208, 1.182]) - .022*(x/.68)**2
        for x in (0, .155, -.155, .31, -.31):
            q = np.linspace(.84, 1.64, 9)
            out.append(self.tube(np.column_stack([0*q + x, top(x, q) - .004, q]), .010, "paint", 6))
        out += self.both(self.tube([(.45, 1.21, 1.42), (.45, 1.24, 1.41), (.45, 1.24, 1.35), (.45, 1.215, 1.34)], .006, "black", 5), self.tube([(.768, 1.0, .80), (.763, 1.17, .80), (.70, 1.245, .80), (0, 1.254, .80)], .003, "seam", 4))
        for k in range(6):
            out += self.both(self.box((.705, 1.225 - .000*k, .60 + .028*k), (.10, .010, .012), "black", (0, 0, -34), .002))
        out += [self.box((0, 1.262, .63), (.46, .012, .09), "black", bevel=.004)]
        # tył: koło zapasowe, światła, hak, zderzaki
        spare = [self.placed(m, (0, 1.0, -2.085), (7, 90, 0)) for m in self.wheel(R, .20, .19, steel="black", out=1, nuts=5)]
        out += spare + [self.box((0, 1.0, -1.98), (.34, .34, .06), "black", (7, 0, 0))]
        for s in (1, -1):
            out += [self.box((s*.70, .86, -1.955), (.09, .20, .04), "black"), self.box((s*.70, .905, -1.978), (.07, .07, .02), "rear"), self.box((s*.70, .825, -1.978), (.07, .07, .02), "amber"), self.box((s*.60, .52, -1.99), (.36, .10, .035), "black", bevel=.012), self.box((s*.55, .52, -1.95), (.06, .07, .08), "under"),
                    self.box((s*.735, .47, 1.19 - .80), (.20, .26, .008), "black", (-6, 0, 0)), self.box((s*.735, .44, -1.80), (.20, .30, .008), "black", (4, 0, 0))]
        out += [self.box((0, .52, -1.98), (.12, .12, .08), "under"), self.tube([(0, .52, -2.0), (0, .50, -2.08), (0, .54, -2.11), (0, .58, -2.08)], .018, "black", 8, 10)]
        out += [self.plate(self.round_corners([(-.23, .50), (-.07, .50), (-.07, .66), (-.11, .70), (-.23, .70)], .03).tolist(), .006, "paint", x=.861, bevel=.002)]
        return out

    def below(self):
        out = self.both(self.box((.40, .50, -.04), (.06, .11, 3.70), "under"))
        for z, y in ((1.19, .87), (-1.19, .80)):
            out += self.both(self.box((.60, y - .02, z), (.40, .02, .92), "under", bevel=.003))
        out += self.both(self.box((.42, .72, 1.19), (.02, .42, .98), "under", bevel=.003))
        for z in (1.19, -1.19):
            out.append(self.lathe([(0, -.62), (.055, -.62), (.055, -.56), (.036, -.52), (.036, -.36), (.075, -.32), (.135, -.25), (.145, -.23), (.135, -.20), (.07, -.10), (.036, -.06), (.036, .52), (.055, .56), (.055, .62), (0, .62)], "under", (0, R, z), segments=14))
            for s in (1, -1):
                q = np.linspace(-.52, .52, 9)
                for k in range(3):
                    out.append(self.sweep(np.column_stack([np.full(9, s*.41), .425 + .008*k + .08*(q/.52)**2*(1 - .06*k), z + q*(1 - .22*k)])[::s], [(-.028, -.0035), (.028, -.0035), (.028, .0035), (-.028, .0035)], "under"))
        out += [self.lathe([(0, -.60), (.03, -.60), (.03, .60), (0, .60)], "under", (.10, .40, -.55), "z", 8), self.box((.05, .43, .25), (.36, .20, .42), "under", bevel=.03), self.box((0, .55, 1.15), (.44, .30, .80), "under", bevel=.04),
                self.lathe([(0, -.28), (.075, -.28), (.085, -.25), (.085, .25), (.075, .28), (0, .28)], "under", (-.55, .42, -.25), "z", 14), self.tube([(-.55, .42, -.52), (-.53, .47, -.80), (-.52, .68, -1.15), (-.52, .48, -1.55), (-.54, .42, -1.96)], .022, "under", 8, 12)]
        return out

    def cabin(self):
        out = []
        for s in (1, -1):
            out += [self.box((s*.42, .93, -.02), (.46, .12, .46), "cloth", bevel=.04), self.box((s*.42, 1.23, -.27), (.46, .52, .10), "cloth", (-9, 0, 0), .04), self.box((s*.42, .76, -.02), (.40, .26, .38), "under", bevel=.01)]
        out += [self.box((0, .92, -.86), (1.10, .13, .46), "cloth", bevel=.04), self.box((0, 1.20, -1.12), (1.10, .48, .10), "cloth", (-9, 0, 0), .04), self.box((0, .74, -.88), (1.0, .26, .38), "under", bevel=.01)]
        out += [self.box((0, 1.17, .42), (1.48, .15, .10), "paint", bevel=.03), self.box((.40, 1.19, .365), (.34, .09, .012), "black", bevel=.003), self.box((0, .70, .10), (.24, .20, .70), "under", bevel=.03), self.tube([(.05, .80, .16), (.08, 1.02, .08)], .010, "black", 6), self.lathe([(0, 0), (.022, .01), (.018, .04), (0, .046)], "black", (.08, 1.01, .08), "y", 10)]
        a = 2*np.pi*np.arange(19)/18
        ring = np.column_stack([.42 + .20*np.cos(a), 1.245 + .20*np.sin(a)*.86, .19 + .20*np.sin(a)*.5])
        return out + [self.tube(ring, .011, "black", 6), self.tube([(.42, 1.245, .19), (.42, 1.05, .52)], .018, "black", 8), self.tube([(.23, 1.245, .19), (.61, 1.245, .19)], .009, "black", 5)]

    # ---------------------------------------------------------------- odmiany
    def whip(self, at, tall=2.2):
        x, y, z = at
        return [self.lathe([(0, 0), (.035, 0), (.035, .05), (.02, .09), (.014, .20), (0, .20)], "black", at, "y", 12), self.tube([(x, y + .18, z), (x, y + .18 + tall*.5, z - .02), (x, y + .18 + tall, z - .14)], .006, "black", 6, 9)]

    def jerrycan(self, at, turn=(0, 0, 0)):
        c = [self.box((0, 0, 0), (.165, .44, .34), "paint", bevel=.03), self.box((0, .235, .10), (.05, .04, .07), "black", bevel=.008), self.tube([(0, .21, -.12), (0, .255, -.10), (0, .255, .02), (0, .21, .04)], .012, "paint", 6)]
        return [self.placed(m, at, turn) for m in c]

    def shovel(self, a, b):
        a, b = np.array(a), np.array(b)
        w = (b - a)/np.linalg.norm(b - a)
        return [self.tube([a, b], .017, "canvas", 7), self.box(b + w*.12, (.012, .17, .27), "black", bevel=.004), self.box(a, (.03, .11, .03), "canvas")]

    def net_roll(self, z, y=1.885, w=.62):
        """Zwinięta siatka maskująca na dachu, związana paskami."""
        q = np.linspace(-w, w, 13)
        r = .085 + .012*np.sin(q*17) + .008*np.sin(q*31 + 1)
        return [self.lathe([(0, -w)] + list(zip(r, q)) + [(0, w)], "net", (0, y + .05, z), "x", 12)] + [self.lathe([(.098, s - .012), (.104, s - .012), (.104, s + .012), (.098, s + .012), (.098, s - .012)], "cloth", (0, y + .05, z), "x", 12) for s in (-.36, .36)]

    def parts(self):
        body = self.tub() + self.windscreen() + self.canvas() + self.front() + self.below() + self.cabin()
        doors = {(s, f): self.door(s, f) for s in (1, -1) for f in (True, False)}
        out = {}
        for (s, f), m in doors.items():
            node = f"door_front_{'l' if s > 0 else 'r'}"
            if f and node in self.NODES:
                out[node] = m
            else:
                body += m
        out["body"] = body
        for k, at in self.NODES.items():
            if k.startswith("hub"):
                out["wheel" + k[3:]] = [self.placed(m, at) for m in self.wheel(self.RADIUS, self.WIDTH, .19, steel="black", out=1 if k.endswith("_l") else -1)]
        return out
