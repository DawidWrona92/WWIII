"""BMD-1: wieża z działem 73 mm Grom i pociskiem Malutka na szynie."""
import numpy as np
from bmd import Bmd, G, L, P, T

Y, Z = 1.69, 1.37                                                                     # oś lufy, czopy


class Replica(Bmd):
    NODES = {"turret": (0, 1.50, .75), "gun_cradle": (0, Y - 1.50, Z - .75), "barrel": (0, 0, .14), "atgm_rail": (0, .21, .38), "atgm_missile": (0, .075, .12), "muzzle_flash": (0, 0, 1.58),
             "whip_antenna": (1.21, 1.50, -1.39), "exhaust_puff": (1.0, 1.52, -1.74)}

    def turret(self):
        a = 2*np.pi*np.arange(45)/44
        ring = lambda y, r, z: np.column_stack([r*np.cos(a), np.full(45, y), z + r*np.sin(a)])
        out = [self.loft([ring(1.485, .86, .75), ring(1.512, .86, .75), ring(1.515, .825, .75)], T), self.loft([ring(1.505, .815, .75), ring(1.535, .815, .75), ring(1.800, .612, .645), ring(1.812, .595, .645)], P)]
        slope = lambda t, u: np.array([(.817 + (.614 - .817)*u)*np.sin(t), 1.535 + .265*u, .75 - .105*u + (.817 + (.614 - .817)*u)*np.cos(t)])
        for t in (90, -90, 145, -145):                                                # spoiny płyt wieży
            out.append(self.tube([slope(np.radians(t), u) for u in (0, 1)], .011, T, 5))
        for t in (62, -62, 118, -118, 180):
            m = slope(np.radians(t), .55)
            out.append(self.tube([m, m + [.02*np.sin(np.radians(t)), .03, .02*np.cos(np.radians(t))], m + [0, .05, 0]], .007, T, 5))
        out += [self.plate([(.95, 1.56), (1.38, 1.555), (1.50, 1.59), (1.535, 1.66), (1.52, 1.775), (1.46, 1.812), (.95, 1.818)], .43, P, x=-.012, bevel=.018), self.slab(self.round_corners([(-.17, .93), (.17, .93), (.17, 1.36), (-.17, 1.36)], .04).tolist(), 1.826, .026, P, .010)] + self.both(self.box((.10, 1.835, .955), (.05, .03, .06), T))
        # właz dowódcy-strzelca z peryskopami, celownik, reflektor
        b = np.radians(np.linspace(0, 360, 25)[:-1])
        lid = np.column_stack([.12 + .235*np.cos(b), np.minimum(.43 + .235*np.sin(b), .61)])
        out += self.lid(lid, 1.812, thick=.035) + self.scope(.36, 1.805, .46, 80, .14) + self.scope(.30, 1.805, .74, 38, .15) + self.scope(.13, 1.805, .72, 0, .14) + self.scope(-.21, 1.805, .42, -80, .14)
        out += [self.box((.335, 1.86, .93), (.24, .10, .30), P, bevel=.03), self.box((.335, 1.94, .98), (.19, .13, .17), P, bevel=.02), self.box((.335, 1.945, 1.068), (.13, .085, .008), L, bevel=.002), self.box((.335, 2.015, 1.06), (.20, .010, .16), T, (-8, 0, 0), .003)]
        s = (-.40, 2.02, .965)
        out += [self.box((-.40, 1.83, .93), (.14, .05, .14), T, bevel=.02), self.tube([(-.40, 1.84, .94), (-.40, 1.94, .95)], .016, T, 7), self.lathe([(0, -.11), (.05, -.10), (.082, -.04), (.088, .02), (.080, .03), (0, .028)], T, s, "z", 20), self.lathe([(0, .024), (.076, .030), (.04, .042), (0, .044)], G, s, "z", 18)]
        return out + [self.box((0, 1.822, .14), (.27, .022, .12), T, bevel=.008), self.tube([(0, 1.66, -.045), (0, 1.70, -.075), (0, 1.74, -.045), (0, 1.73, -.01)], .010, T, 6)]

    def gun(self):
        out = [self.lathe([(0, 1.36), (.115, 1.37), (.125, 1.50), (.112, 1.60), (.085, 1.655), (0, 1.655)], P, (0, Y, 0), "z", 24), self.box((0, Y + .09, 1.60), (.12, .05, .16), T, bevel=.012), self.lathe([(0, 1.45), (.030, 1.46), (.030, 1.60), (.016, 1.61), (.016, 1.78), (0, 1.78)], G, (-.164, Y - .005, 0), "z", 12)]
        barrel = [self.lathe([(0, 1.52), (.062, 1.53), (.062, 1.965), (.068, 1.97), (.068, 2.02), (.054, 2.025), (.054, 2.165), (.060, 2.17), (.060, 2.215), (.044, 2.225), (.042, 3.01), (.047, 3.015), (.047, 3.04), (.037, 3.04), (.0365, 2.85), (0, 2.85)], T, (0, Y, 0), "z", 22)]
        rail = [self.box((0, Y + .13, 1.80), (.06, .12, .10), T, bevel=.012), self.box((0, Y + .185, 2.03), (.045, .035, .95), T, (-1.2, 0, 0), .006), self.box((0, Y + .225, 1.63), (.10, .07, .12), T, bevel=.012)]
        q = (0, Y + .285, 0)
        missile = [self.lathe([(0, 1.66), (.040, 1.665), (.0625, 1.74), (.0625, 2.20), (.066, 2.21), (.066, 2.25), (.056, 2.33), (.018, 2.46), (0, 2.465)], P, q, "z", 18), self.lathe([(0, 1.62), (.030, 1.62), (.030, 1.67), (0, 1.67)], G, q, "z", 10)]
        for k in range(4):
            t = np.pi/4 + k*np.pi/2
            m = self.placed(self.plate([(1.72, .055), (1.90, .055), (1.86, .175), (1.77, .185)], .006, T, bevel=.001), (0, 0, 0), (0, 0, 0))
            c, d = np.cos(t), np.sin(t)
            m.vertices = m.vertices @ np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]]).T + np.array(q)
            missile.append(m)
        return dict(gun_cradle=out, barrel=barrel, atgm_rail=rail, atgm_missile=missile)

    def aerial(self):
        x, y, z = self.NODES["whip_antenna"]
        return [self.lathe([(0, 0), (.075, 0), (.06, .02), (.03, .045), (.042, .05), (.022, .09), (.018, .20), (.010, .24), (.008, .38), (0, .385)], G, (x, y, z), "y", 12), self.tube([(x, y + .37, z), (x, y + 1.4, z - .03), (x, y + 2.5, z - .14)], .0045, G, 5)]

    def parts(self):
        out = dict(hull=self.hull() + self.bow_crew() + self.driver() + self.load(), turret=self.turret(), whip_antenna=self.aerial(), **self.gun(), **self.running())
        return out

    def load(self):
        """Pakunek załogi na tylnym pancerzu: zwinięty brezent i skrzynka."""
        return [self.box((1.05, 1.56, -.52), (.36, .12, .26), T, bevel=.012)] + self.net_roll(-1.80, 1.555, .50)
