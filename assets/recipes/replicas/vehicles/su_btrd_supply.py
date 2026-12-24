"""BTR-D zaopatrzenia: skrzynie z amunicją pod siatką i kanistry na tylnym pancerzu."""
import numpy as np
from bmd import FLOOR, G, T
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
        y, kit = FLOOR + .035, []                                                        # skrzynie stoją we wnęce za włazem
        for x, z, n, t in ((-.29, -1.27, 3, 2), (.28, -1.27, 3, -3), (-.29, -1.71, 2, -2), (.28, -1.72, 1, 4)):
            for k in range(n):
                kit += self.crate((x + .02*k, y + .115 + .205*k, z - .015*k), (.50, .19, .40), t - 4*k)
        for k, x in enumerate((.18, .38)):
            kit += [self.placed(m, (x, y + .42, -1.72), (0, 90, 0)) for m in self.jerrycan((0, 0, 0))]
        for z in (-1.17, -1.37):                                                       # pasy mocujące
            kit.append(self.tube([(-.66, 1.50, z), (-.55, y + .635, z), (.55, y + .635, z), (.66, 1.50, z)], .008, "canvas", 5))
        out["variant_kit"] = kit
        return out
