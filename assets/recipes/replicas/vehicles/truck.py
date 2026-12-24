"""Wspólne dla ciężarówek: skrzynia z plandeką, buda furgonu, rama i podwozie."""
import numpy as np
from uaz469 import Uaz


class Truck(Uaz):
    NODES, FLOOR, RAIL = {}, 1.12, 1.62
    MATERIALS = {**Uaz.MATERIALS, "wood": dict(color=(84, 80, 54), rough=.92, dust=.45), "white": dict(color=(196, 194, 182), rough=.7, dust=.4)}

    def window(self, outer, inner, place, t=.03, r=.04, frame="paint", rubber=.009):
        """Ściana z oknem: rama, uszczelka, szyba."""
        a, b = self.round_corners(outer, .006), self.round_corners(inner, r)
        return [self.frame(a, b, place, t, frame), self.pane(b, lambda u, v, w: place(u, v, w + .4*t), .004, "glass"), self.tube([place(u, v, -.002) for u, v in np.vstack([b, b[:1]])], rubber, "black", 5)]

    def tent(self, z0, z1, w, low, top, bows, sag=.03, r=.16):
        """Plandeka na pałąkach: materiał opada między nimi, burty wiszą do `low`, tył otwarty z podwiniętą połą."""
        z = np.unique(np.concatenate([np.linspace(z0, z1, self.n(27, 9)), bows]))[::-1 if z0 > z1 else 1]
        gap = np.min(np.abs(z[:, None] - np.asarray(bows)[None]), axis=1)
        half = np.max(np.abs(np.diff(sorted(bows))))/2
        drop = sag*np.sin(np.clip(gap/half, 0, 1)*np.pi/2)
        rows = [self.across(q, w - .4*d, low + .015*np.sin(q*9), top - d, r, .06) for q, d in zip(z, drop)]
        inner = [self.across(q, w - .4*d - .02, low + .02, top - d - .02, r, .06) for q, d in zip(z, drop)]
        a, b = np.array(rows), np.array(inner)
        # łupina: przekrój = zewnętrzny łuk i wewnętrzny z powrotem
        shell = [np.vstack([p, q[::-1]]) for p, q in zip(a, b)]
        out = [self.loft(shell, "canvas")]
        front = [(x, y) for x, y, _ in rows[0]]
        out.append(self.wall([(x*.99, y) for x, y in front], z0 - .012*np.sign(z0 - z1), .016, "canvas", .002))
        out.append(self.lathe([(0, -w + .10), (.05, -w + .08), (.055, 0), (.05, w - .08), (0, w - .10)], "canvas", (0, top - .16, z1), "x", 10))
        for q in bows:
            out.append(self.tube([(w - .035, low, q), (w - .035, top - r - .08, q), (w - .12, top - .13, q), (0, top - .085, q), (-w + .12, top - .13, q), (-w + .035, top - r - .08, q), (-w + .035, low, q)], .016, "under", 6))
        for q in np.linspace(z0 - .2*np.sign(z0 - z1), z1 + .2*np.sign(z0 - z1), 9):
            out += self.both(self.tube([(w + .004, low + .05, q), (w + .012, low - .13, q)], .005, "cloth", 4))
        return out

    def furgon(self, z0, z1, w, y0, y1, windows, door=True):
        """Buda furgonu z drewna i blachy: listwy, okna z daszkiem, drzwi z tyłu, dach z rantem."""
        rows = [self.across(z, w - .012, y1 - .20, t, .13, .07) for z, t in ((z0, y1 - .05), (z0 - .05, y1 - .015), (z0 - .14, y1), (z1 + .14, y1), (z1 + .05, y1 - .015), (z1, y1 - .05))]
        out = [self.loft(rows, "paint"), self.box((0, (y0 + y1 - .19)/2, (z0 + z1)/2), (2*w - .03, y1 - y0 - .19, z0 - z1 - .02), "paint", bevel=.03)]
        for y in (y0 + .04, y0 + (y1 - y0)*.25, y0 + (y1 - y0)*.57, y1 - .23):
            out += self.both(self.box((w - .008, y, (z0 + z1)/2), (.028, .055, z0 - z1 + .02), "paint", bevel=.008))
            out += [self.box((0, y, z0), (2*w, .055, .028), "paint", bevel=.008)] + self.both(self.box((w - .30, y, z1), (.60, .055, .028), "paint", bevel=.008))
        out += self.both(self.box((w - .010, (y0 + y1 - .2)/2, z0 - .06), (.026, y1 - y0 - .3, .05), "paint", bevel=.008), self.box((w - .010, (y0 + y1 - .2)/2, z1 + .06), (.026, y1 - y0 - .3, .05), "paint", bevel=.008), self.box((w - .012, (y0 + y1 - .2)/2, (z0 + z1)/2), (.022, y1 - y0 - .3, .035), "paint", bevel=.006))
        for z in windows:
            y = y0 + (y1 - y0)*.745
            e = self.round_corners([(z - .30, y - .13), (z + .30, y - .13), (z + .30, y + .13), (z - .30, y + .13)], .05)
            out += self.both(self.plate(e.tolist(), .008, "glass", x=w - .013, bevel=.001), self.tube([(w - .008, v, u) for u, v in np.vstack([e, e[:1]])], .013, "black", 5), self.box((w + .02, y + .165, z), (.07, .012, .66), "paint", (0, 0, -14), .003))
        if door:
            h = (y0 + .10, y1 - .42)
            out += self.both(self.box((.275, (h[0] + h[1])/2, z1 - .008), (.535, h[1] - h[0], .022), "paint", bevel=.006), self.box((.09, y0 + .60, z1 - .03), (.06, .16, .03), "black", bevel=.006), *[self.box((.55, y, z1 - .022), (.10, .04, .02), "paint") for y in (h[0] + .15, h[1] - .15)])
            out += [self.box((0, h[1] + .07, z1 - .03), (1.05, .03, .07), "paint")] + self.both(self.tube([(.62, h[0] + .10, z1 - .02), (.62, h[0] + .10, z1 - .06), (.62, h[0] + .55, z1 - .06), (.62, h[0] + .55, z1 - .02)], .011, "paint", 6))
            for y in (y0 - .22, y0 - .46):
                out.append(self.box((0, y, z1 - .10), (.70, .025, .20), "under"))
            out += self.both(self.box((.36, y0 - .24, z1 - .10), (.02, .50, .16), "under"))
        return out

    def bed(self, z0, z1, w, ribs, slats=4, slat_top=2.05, wood="wood", steel=True):
        """Skrzynia: podłoga, burty z żebrami, ażurowe nadstawki, klapa tylna."""
        y, top = self.FLOOR, self.RAIL
        m = "paint" if steel else "wood"
        out = [self.box((0, y - .03, (z0 + z1)/2), (2*w, .06, z0 - z1), "wood", bevel=.008), self.box((0, (y + top)/2, z0 - .018), (2*w, top - y, .036), m), self.box((0, (y + top)/2, z1 + .018), (2*w - .02, top - y, .036), m)]
        out += self.both(self.box((w - .018, (y + top)/2, (z0 + z1)/2), (.036, top - y, z0 - z1), m, bevel=.006), self.box((w - .004, top, (z0 + z1)/2), (.055, .05, z0 - z1 + .02), m), self.box((w - .004, y + .02, (z0 + z1)/2), (.055, .06, z0 - z1 + .02), m))
        out += [self.box((0, top, z1 + .012), (2*w, .05, .05), m)]
        for z in ribs:
            out += self.both(self.box((w + .008, (y + top)/2, z), (.04, top - y - .02, .07), m, bevel=.01), self.box((w - .012, (top + slat_top)/2, z), (.035, slat_top - top + .04, .065), "wood"))
        for k in range(slats):
            h = top + .05 + (slat_top - top - .05)*(k + .5)/slats
            out += self.both(self.box((w - .036, h, (z0 + z1)/2), (.022, (slat_top - top)/slats*.62, z0 - z1 - .06), "wood", bevel=.004))
            out.append(self.box((0, h, z0 - .03), (2*w - .08, (slat_top - top)/slats*.62, .022), "wood", bevel=.004))
        for x in np.linspace(-w + .22, w - .22, 4):
            out.append(self.box((x, (y + top)/2, z1 - .006), (.07, top - y - .02, .03), m, bevel=.01))
        out += self.both(self.box((w - .30, top - .12, (z0 + z1)/2), (.40, .035, z0 - z1 - .12), "wood"))                                    # ławki
        for z in np.linspace(z0 - .3, z1 + .3, 5):
            out.append(self.box((0, y - .10, z), (2*w - .1, .09, .07), "under"))
        return out

    def axle(self, z, r, half, spring=.42, long=.62, off=0.):
        out = [self.lathe([(0, -half), (.075, -half), (.075, -half + .10), (.055, -half + .14), (.06, off - .30), (.15, off - .20), (.19, off - .08), (.19, off + .08), (.15, off + .20), (.06, off + .30), (.055, half - .14), (.075, half - .10), (.075, half), (0, half)], "under", (0, r, z), segments=14)]
        for s in (1, -1):
            q = np.linspace(-long, long, 9)
            for k in range(3):
                out.append(self.sweep(np.column_stack([np.full(9, s*spring), r + .08 + .014*k + .10*(q/long)**2*(1 - .06*k), z + q*(1 - .22*k)])[::s], [(-.04, -.006), (.04, -.006), (.04, .006), (-.04, .006)], "under"))
        return out

    def rolling(self, rim, steel="paint", dual=(), spread=.155, lugs=30, nuts=8):
        out = {}
        for k, at in self.NODES.items():
            if not k.startswith("hub"):
                continue
            s = 1 if k.endswith("_l") else -1
            if k[4] in dual:
                m = [self.placed(q, (s*spread, 0, 0)) for q in self.wheel(self.RADIUS, self.WIDTH, rim, steel=steel, out=s, lugs=lugs, nuts=nuts, dish=-.55)] + [self.placed(q, (-s*spread, 0, 0)) for q in self.wheel(self.RADIUS, self.WIDTH, rim, steel=steel, out=s, lugs=lugs, nuts=0, dish=.5)]
                m += [self.lathe([(0, s*.02), (.13, s*.02), (.13, s*.17), (.10, s*.20), (0, s*.205)], steel, (s*.02, 0, 0), "x", 18)]
            else:
                m = self.wheel(self.RADIUS, self.WIDTH, rim, steel=steel, out=s, lugs=lugs, nuts=nuts, dish=.55) + [self.lathe([(0, 0), (.10, 0), (.10, s*(self.WIDTH/2 + .015)), (.07, s*(self.WIDTH/2 + .035)), (0, s*(self.WIDTH/2 + .038))], steel, (0, 0, 0), "x", 18)]
            out["wheel" + k[3:]] = [self.placed(q, at) for q in m]
        return out
