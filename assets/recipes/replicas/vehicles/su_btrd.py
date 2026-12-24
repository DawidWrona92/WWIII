"""BTR-D: kadłub BMD wydłużony o sześć kół, bez wieży, z niską nadbudówką (układ ze zdjęć, źródła w su_btrd.json)."""
import numpy as np
from bmd import FLOOR, Bmd, G, L, P, T


class Replica(Bmd):
    AXLES, SPROCKET, IDLER, ROLLERS = (-1.60, -.96, -.32, .32, .96, 1.60), (-2.215, .629, .185), (2.235, .681, .205), (-1.28, -.45, .45, 1.28)
    FRONT, REAR, LINKS = .22, .22, 84
    NODES = {"whip_antenna": (1.21, 1.50, -1.62), "exhaust_puff": (1.0, 1.52, -1.96), "muzzle_flash": (1.09, 1.435, 2.74)}

    def nest(self):
        """Nadbudówka przedziału załogi z włazem dowódcy i obrotowym peryskopem."""
        y, top, out = 1.49, 1.655, []
        ring = lambda h, w, a, b, c: [(x, h, z) for x, z in ((-w, a), (w, a), (w, b), (w*.55, c), (-w*.55, c), (-w, b), (-w, a))]
        out.append(self.loft([ring(y, .84, -.30, 1.10, 1.72), ring(top - .02, .72, -.17, 1.03, 1.52), ring(top, .69, -.14, 1.01, 1.48)], P))
        a = 2*np.pi*np.arange(26)/26
        out += self.lid(np.column_stack([.34 + .245*np.cos(a), .72 + .245*np.sin(a)]), top, thick=.045) + self.scope(.34, top, 1.05, 0, .16) + self.scope(.02, top, .86, -55, .14) + self.scope(.62, top, .92, 60, .14)
        out += self.lid(np.column_stack([-.34 + .23*np.cos(a), .60 + .23*np.sin(a)]), top, thick=.04) + self.scope(-.34, top, .92, 0, .16) + self.scope(-.62, top, .72, -70, .14)
        s = (.34, top + .17, .40)
        out += [self.tube([(.34, top, .38), (.34, top + .12, .39)], .016, T, 7), self.lathe([(0, -.09), (.05, -.08), (.075, -.03), (.080, .02), (0, .024)], T, s, "z", 18), self.lathe([(0, .02), (.070, .026), (.04, .036), (0, .038)], L, s, "z", 16)]
        return out

    def load(self):
        """Pakunek desantu: zwinięty brezent i skrzynki za nadbudówką."""
        return self.net_roll(self.f(-.93), FLOOR + .10, .50) + [self.box((.93, 1.575, -1.02), (.50, .16, .34), "canvas", (0, 6, 0), .05), self.box((.98, 1.57, -.55), (.42, .15, .30), T, bevel=.012)]

    def aerial(self):
        x, y, z = self.NODES["whip_antenna"]
        return [self.lathe([(0, 0), (.075, 0), (.06, .02), (.03, .045), (.042, .05), (.022, .09), (.018, .20), (.010, .24), (.008, .38), (0, .385)], G, (x, y, z), "y", 12), self.tube([(x, y + .37, z), (x, y + 1.4, z - .03), (x, y + 2.5, z - .14)], .0045, G, 5)]

    def parts(self):
        caps = [self.plate(self.round_corners([(z - .11, 1.16), (z + .11, 1.16), (z + .11, 1.38), (z - .11, 1.38)], (.03, .03, .10, .10)).tolist(), .02, T, x=1.318, bevel=.005) for z in (-.55, .62)]
        return dict(hull=self.hull() + self.both(*caps) + self.bow_crew() + self.driver() + self.nest() + self.load(), whip_antenna=self.aerial(), **self.running())
