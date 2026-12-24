"""M151A2 z rozłożoną budą, bez drzwi. Odczyty ze zdjęcia z boku i z przodu (źródła i luki w us_m151.json)."""
import numpy as np
from uaz469 import Uaz

R, HUB = .368, .69
SCREEN = lambda u, v, w: np.array([u*(.655 - .03*v), 1.085 + .50*v, .435 - .145*v - w])


class Replica(Uaz):
    RADIUS, WIDTH = R, .185
    NODES = {"hub_f_l": (HUB, R, 1.08), "hub_f_r": (-HUB, R, 1.08), "hub_r_l": (HUB, R, -1.08), "hub_r_r": (-HUB, R, -1.08), "whip_antenna": (-.70, .94, -1.50)}
    MATERIALS = {**Uaz.MATERIALS, "paint": dict(color=(70, 77, 50), rough=.68, dust=.6), "canvas": dict(color=(88, 86, 58), rough=.97, dust=.3), "cloth": dict(color=(72, 72, 48), rough=.95, dust=.2), "black": dict(color=(28, 29, 27), rough=.65, dust=.45)}

    def tub(self):
        side = [(-1.612, .50), (-1.612, .94), (-.63, .94), (-.605, .80), (-.56, .64), (-.50, .575), (.36, .575), (.415, .62), (.45, .80), (.47, 1.0), (.546, 1.0), (.70, .855), (.905, .855), (.555, .36), (.53, .345), (-.57, .345), (-.60, .36), (-.90, .865), (-1.303, .865), (-1.465, .59), (-1.465, .50)]
        out = self.both(self.plate(side, .028, "paint", x=.782, bevel=.006))
        line = [(.90, .84), (.565, .365), (.53, .35), (-.57, .35), (-.60, .365), (-.90, .857), (-1.303, .857), (-1.47, .585)]
        out += self.both(self.tube([(.797, y, z) for z, y in line], .016, "paint", 6))
        # błotnik przedni ze ściętym, zawiniętym nosem
        rows = []
        for z, t in ((.68, .857), (.90, .857), (1.25, .852), (1.36, .842), (1.43, .812), (1.475, .762), (1.485, .715)):
            rows.append([(x, t + d, z) for x, d in ((.52, 0), (.75, 0), (.79, -.014), (.808, -.045), (.808, -.085), (.79, -.085), (.785, -.045), (.75, -.028), (.52, -.028))])
        out += self.both(self.loft(rows, "paint"))
        hood = [self.across(z, w, .78, t, r, .016) for z, w, t, r in ((1.425, .505, .985, .05), (1.40, .53, 1.022, .07), (1.32, .54, 1.042, .075), (1.0, .555, 1.058, .075), (.60, .575, 1.078, .07), (.43, .585, 1.088, .06))]
        out += [self.loft(hood, "paint"), self.wall([(-.785, .50), (.785, .50), (.785, .995), (.66, 1.06), (-.66, 1.06), (-.785, .995)], .43, .05, "paint", .01), self.wall([(-.785, .46), (.785, .46), (.785, .94), (-.785, .94)], -1.60, .028, "paint")]
        face = [(-.40, .50), (.40, .50), (.545, .74), (.545, .925), (.50, .985), (-.50, .985), (-.545, .925), (-.545, .74)]
        out += [self.wall(face, 1.415, .04, "paint", .01), self.wall([(-.545, .97), (-.50, 1.015), (.50, 1.015), (.545, .97), (.545, .94), (-.545, .94)], 1.43, .03, "paint", .01)] + self.both(self.wall([(.39, .50), (.78, .72), (.78, .80), (.53, .82), (.53, .74)], 1.40, .02, "paint", .004))
        out += [self.box((0, .40, -.55), (1.50, .025, 2.05), "under", bevel=.004), self.box((0, .66, -1.56), (1.45, .5, .02), "under")] + self.both(self.box((.655, .895, -1.10), (.25, .04, .95), "paint", bevel=.01), self.box((.535, .66, -1.10), (.02, .50, .95), "paint"), self.box((.56, .60, 1.05), (.03, .50, .75), "under"))
        return out

    def windscreen(self):
        a, b = self.round_corners([(-1, 0), (1, 0), (1, 1), (-1, 1)], .08), self.round_corners([(-.93, .27), (.93, .27), (.93, .93), (-.93, .93)], .10)
        out = [self.frame(a, b, SCREEN, .04, "paint"), self.pane(b, lambda u, v, w: SCREEN(u, v, w + .018), .004, "glass"), self.tube([SCREEN(u, v, -.002) for u, v in np.vstack([b, b[:1]])], .009, "black", 5)]
        for x in (-.10, .55):
            out += [self.box(SCREEN(x, .17, -.012), (.06, .05, .03), "black"), self.tube([SCREEN(x, .17, -.02), SCREEN(x - .20, .42, -.024), SCREEN(x - .42, .70, -.018)], .006, "black", 5)]
        out += self.both(self.box(SCREEN(.90, .06, -.015), (.07, .10, .035), "paint"), self.tube([SCREEN(.92, .12, 0), (.70, 1.16, .52), (.78, 1.28, .56)], .010, "black", 6))
        out += self.both(self.lathe([(0, 0), (.075, .0), (.085, .012), (.08, .02), (0, .022)], "black", (.80, 1.32, .56), "z", 18))
        return out + [self.box((x, 1.075, .50), (.10, .012, .035), "paint") for x in (-.4, 0, .4)]

    def canvas(self):
        rows = []
        for z, t in ((.325, 1.585), (.30, 1.635), (.10, 1.672), (-.20, 1.722), (-.45, 1.752), (-.63, 1.782), (-.85, 1.778), (-1.10, 1.788), (-1.35, 1.808), (-1.52, 1.835), (-1.575, 1.825), (-1.60, 1.77)):
            rows.append(self.across(z, .69, t - .085 if t > 1.6 else t - .03, t, .045 if t > 1.6 else .015, .03))
        out = [self.loft(rows, "canvas")]
        at = lambda z, y, w: np.array([.765 - .075*(y - .9)/.85 - w, y, z])
        side, hole = self.round_corners([(-1.595, .90), (-.60, .90), (-.585, 1.745), (-1.575, 1.79)], .012), self.round_corners([(-1.41, 1.33), (-.71, 1.33), (-.71, 1.585), (-1.41, 1.60)], .02)
        out += self.both(self.frame(side, hole, at, .012, "canvas"), self.pane(hole, lambda z, y, w: at(z, y, w + .004), .004, "glass"), self.tube([at(z, y, -.002) for z, y in np.vstack([hole, hole[:1]])], .006, "canvas", 5), self.tube([at(-.60, y, .004) for y in (.90, 1.3, 1.74)], .012, "canvas", 6))
        back, bh = self.round_corners([(-.755, .90), (.755, .90), (.69, 1.80), (-.69, 1.80)], .012), self.round_corners([(-.36, 1.30), (.36, 1.30), (.36, 1.62), (-.36, 1.62)], .03)
        bt = lambda u, v, w: np.array([u, v, -1.612 + .012*(v - .9) + w])
        out += [self.frame(back, bh, bt, .012, "canvas"), self.pane(bh, lambda u, v, w: bt(u, v, w + .004), .004, "glass"), self.tube([bt(u, v, -.002) for u, v in np.vstack([bh, bh[:1]])], .006, "canvas", 5)]
        for z in (-1.47, -1.23, -1.02, -.76):
            out += self.both(self.box((.79, .90, z), (.012, .13, .028), "cloth", bevel=.003))
        out += [self.box((x, .90, -1.622), (.028, .13, .012), "cloth", bevel=.003) for x in np.linspace(-.6, .6, 5)]
        for foot, top in ((-1.0, -.62), (-1.05, -1.55)):
            out.append(self.tube([(.70, .94, foot), (.66, 1.68 if top > -1 else 1.72, top), (.55, 1.735 if top > -1 else 1.78, top), (-.55, 1.735 if top > -1 else 1.78, top), (-.66, 1.68 if top > -1 else 1.72, top), (-.70, .94, foot)], .013, "under", 6))
        return out

    def front(self):
        out = []
        for k in range(7):
            y = .865 - .052*k
            w = .27 if k < 6 else .24
            e = self.round_corners([(-w, y - .016), (w, y - .016), (w, y + .016), (-w, y + .016)], .015)
            out += [self.wall(e, 1.4365, .004, "black", .001), self.tube(np.array([(u, v, 1.438) for u, v in np.vstack([e, e[:1]])]), .005, "paint", 4)]
        for s in (1, -1):
            out += [self.lathe([(0, 1.41), (.105, 1.41), (.108, 1.448), (.098, 1.458), (.088, 1.452), (0, 1.45)], "black", (s*.405, .80, 0), "z", 26), self.lathe([(0, 1.44), (.088, 1.442), (.084, 1.458), (.05, 1.474), (0, 1.48)], "lamp", (s*.405, .80, 0), "z", 24),
                    self.lathe([(0, 1.24), (.045, 1.25), (.062, 1.30), (.062, 1.37), (0, 1.372)], "paint", (s*.70, .93, 0), "z", 18), self.lathe([(0, 1.365), (.052, 1.368), (.046, 1.392), (0, 1.40)], "amber", (s*.70, .93, 0), "z", 18), self.box((s*.70, .87, 1.30), (.035, .05, .07), "paint"),
                    self.box((s*.40, .44, 1.40), (.07, .08, .34), "paint", bevel=.01), self.tube([(s*.29, .52, 1.515), (s*.29, .47, 1.56), (s*.29, .42, 1.55), (s*.29, .40, 1.515)], .014, "black", 7, 8)]
        out += [self.box((0, .475, 1.51), (1.28, .10, .045), "paint", bevel=.012), self.box((0, 1.055, 1.05), (.02, .02, .10), "paint")]
        for x in (0, .24, -.24):
            q = np.linspace(.55, 1.32, 7)
            out.append(self.tube(np.column_stack([0*q + x, np.interp(q, [.43, .60, 1.0, 1.32], [1.086, 1.076, 1.056, 1.040]) - .016*(x/.5)**2 - .005, q]), .010, "paint", 6))
        out += self.both(self.box((.555, .95, 1.33), (.03, .07, .05), "black"), self.box((.572, .955, .66), (.03, .07, .05), "black"), self.box((.735, .50, -1.625), (.17, .11, .07), "paint", bevel=.015), self.box((.70, .73, -1.625), (.10, .14, .04), "black"), self.box((.70, .75, -1.648), (.075, .05, .012), "rear"))
        # tył: koło zapasowe po prawej, kanister po lewej, zaczep
        out += [self.placed(m, (-.36, .93, -1.725), (0, 90, 0)) for m in self.wheel(R, .18, .205, steel="paint", out=1, nuts=5)] + [self.box((-.36, .93, -1.64), (.26, .26, .08), "paint")]
        out += self.jerrycan((.36, .76, -1.72), (0, 90, 0)) + [self.box((.36, .53, -1.72), (.40, .025, .20), "paint"), self.box((.36, .78, -1.815), (.40, .03, .012), "cloth")]
        out += [self.box((0, .44, -1.63), (.14, .12, .08), "under"), self.tube([(0, .44, -1.66), (0, .42, -1.73), (0, .46, -1.76), (0, .50, -1.73)], .018, "black", 8, 10)]
        out += self.shovel((.812, .47, -.34), (.812, .47, .16)) + [self.box((.812, .47, z), (.02, .07, .03), "cloth") for z in (-.18, .10)]
        # maskownica świateł marszowych i kolumna tłumika
        return out + [self.tube([(-.42, .36, .60), (-.44, .30, 0), (-.44, .30, -.80), (-.42, .34, -1.55)], .024, "under", 8, 12), self.lathe([(0, -.24), (.07, -.24), (.075, -.2), (.075, .2), (.07, .24), (0, .24)], "under", (-.44, .30, -.35), "z", 14)]

    def below(self):
        out = self.both(self.box((.36, .38, -.05), (.06, .09, 2.9), "under"))
        for z in (1.08, -1.08):
            out += [self.box((0, R, z), (.26, .20, .30), "under", bevel=.05)]
            for s in (1, -1):
                out += [self.tube([(s*.10, R, z), (s*.60, R, z)], .026, "under", 8), self.tube([(s*.25, .30, z + .16), (s*.58, .29, z)], .024, "under", 7), self.tube([(s*.25, .30, z - .16), (s*.58, .29, z)], .024, "under", 7),
                        self.lathe([(.0, .30), (.055, .30), (.06, .33), (.045, .36), (.06, .39), (.045, .42), (.06, .45), (.045, .48), (.06, .51), (0, .53)], "under", (s*.45, 0, z), "y", 12)]
        return out + [self.box((0, .45, .85), (.42, .34, .80), "under", bevel=.04), self.box((.05, .36, .15), (.30, .18, .50), "under", bevel=.04), self.lathe([(0, -.65), (.028, -.65), (.028, .45), (0, .45)], "under", (.05, .36, -.40), "z", 8)]

    def cabin(self):
        out = []
        for s in (1, -1):
            out += [self.box((s*.36, .66, -.20), (.48, .10, .46), "cloth", (4, 0, 0), .035), self.box((s*.36, .93, -.46), (.46, .50, .08), "cloth", (-12, 0, 0), .035), self.tube([(s*.36 + .2, .42, 0), (s*.36 + .2, .62, .0), (s*.36 - .2, .62, .0), (s*.36 - .2, .42, 0)], .014, "paint", 6)]
        out += [self.box((0, .78, -1.10), (.94, .09, .40), "cloth", bevel=.035), self.box((0, 1.02, -1.35), (.94, .42, .07), "cloth", (-8, 0, 0), .03), self.box((0, .96, .385), (1.45, .15, .05), "paint", bevel=.01), self.box((0, .97, .352), (.42, .11, .012), "black", bevel=.003), self.box((0, .50, .10), (.26, .18, .62), "paint", bevel=.03),
                self.tube([(.05, .58, .10), (.06, .82, .02)], .009, "black", 6), self.lathe([(0, 0), (.02, .01), (.016, .035), (0, .04)], "black", (.06, .81, .02), "y", 10)]
        a = 2*np.pi*np.arange(19)/18
        ring = np.column_stack([.36 + .20*np.cos(a), 1.02 + .20*np.sin(a)*.80, .16 + .20*np.sin(a)*.6])
        return out + [self.tube(ring, .010, "black", 6), self.tube([(.36, 1.02, .16), (.36, .74, .50)], .018, "black", 8), self.tube([(.17, 1.02, .16), (.55, 1.02, .16)], .009, "black", 5)]

    def parts(self):
        out = {"hull": self.tub() + self.windscreen() + self.canvas() + self.front() + self.below() + self.cabin(), "whip_antenna": self.whip((-.70, .94, -1.50))}
        for k, at in self.NODES.items():
            if k.startswith("hub"):
                out["wheel" + k[3:]] = [self.placed(m, at) for m in self.wheel(R, self.WIDTH, .205, steel="paint", out=1 if k.endswith("_l") else -1, lugs=22)]
        return out
