"""BTR-D zaopatrzenia: skrzynie z amunicją pod siatką i kanistry na tylnym pancerzu."""
import numpy as np
from bmd import G, T
from su_btrd import Replica as Btrd


class Replica(Btrd):
    def load(self):
        return []

    def crate(self, at, size, turn=0.):
        w, h, d = size
        q = [self.box((0, 0, 0), size, "wood", bevel=.006)] + [self.box((0, 0, s*d*.36), (w + .016, h + .016, .035), "wood", bevel=.004) for s in (1, -1)] + [self.box((s*(w/2 + .008), 0, 0), (.014, .03, .10), G, bevel=.003) for s in (1, -1)]
        return [self.placed(m, at, (0, turn, 0)) for m in q]

    def parts(self):
        out = super().parts()
        y, kit = 1.50, []
        for x, z, n, t in ((-.62, -.72, 2, 2), (-.05, -.70, 2, -3), (.52, -.74, 1, 4), (-.60, -1.20, 1, -2), (.0, -1.22, 2, 3), (.60, -1.24, 1, -5)):
            for k in range(n):
                kit += self.crate((x + .02*k, y + .115 + .205*k, z - .015*k), (.50, .19, .40), t - 4*k)
        for k, x in enumerate((.42, .62)):
            kit += [self.placed(m, (x, y + .43, -.74), (0, 90, 0)) for m in self.jerrycan((0, 0, 0))]
        t = np.linspace(-1, 1, 13)
        for z in (-.72, -1.22):                                                       # pasy mocujące
            kit.append(self.tube(np.column_stack([1.10*t, y + .02 + .44*np.clip(1.25 - 1.25*np.abs(t)**4, 0, 1), np.full(13, z)]), .008, "canvas", 5))
        out["variant_kit"] = kit + self.net_roll(-1.78, 1.555, .60)
        return out
