"""BMD-1K: wóz dowodzenia, druga antena, maszt na burcie i agregat na tylnym pancerzu."""
import numpy as np
from bmd import FLOOR, G, T
from su_bmd1 import Replica as Bmd1


class Replica(Bmd1):
    def load(self):
        return []

    def parts(self):
        out = super().parts()
        x, y, z = -1.21, 1.50, -1.39
        kit = [self.lathe([(0, 0), (.075, 0), (.06, .02), (.03, .045), (.042, .05), (.022, .09), (.018, .20), (.010, .24), (.008, .38), (0, .385)], G, (x, y, z), "y", 12), self.tube([(x, y + .37, z), (x, y + 1.3, z - .03), (x, y + 2.1, z - .11)], .0045, G, 5)]
        kit += [self.box((1.02, 1.60, -.62), (.40, .21, .46), T, bevel=.02), self.box((1.02, 1.712, -.62), (.34, .02, .40), T, bevel=.006), self.box((1.225, 1.60, -.62), (.012, .13, .30), G, bevel=.003)]
        kit += [self.tube([(-1.355, 1.20 + .055*k, -1.75), (-1.355, 1.20 + .055*k, .35)], .024, T, 8) for k in range(2)]             # składany maszt
        kit += [self.box((-1.335, 1.23, q), (.06, .16, .03), G, bevel=.004) for q in (-1.55, -.70, .15)]
        out["variant_kit"] = kit + self.net_roll(-.93, FLOOR + .10, .50)
        return out
