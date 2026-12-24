"""UH-60A ewakuacji medycznej: karuzela na cztery nosze, wyciągarka w drzwiach, czerwone krzyże."""
import numpy as np
from uh60 import Uh60


class Replica(Uh60):
    SERIAL, NUMBER, MEDICAL = "23512", "512", True

    def cabin(self):
        return self.bench((0, .72, .62), 1.62)

    def litter(self, at, blanket=False):
        x, y, z = at
        q = [self.tube([(x + s*.27, y, z - 1.0), (x + s*.27, y, z + 1.0)], .018, "steel", 6) for s in (1, -1)] + [self.box((x, y + .005, z), (.52, .02, 1.75), "seat", bevel=.006)]
        if blanket:
            q += [self.box((x, y + .07, z - .10), (.46, .11, 1.35), "blanket", bevel=.045), self.box((x, y + .07, z + .76), (.36, .10, .24), "white", bevel=.04)]
        return q

    def kit(self):
        out = [self.lathe([(0, .74), (.10, .75), (.045, .80), (.045, 2.14), (.10, 2.17), (0, 2.18)], "steel", (0, 0, 1.75), "y", 14)]
        for s in (1, -1):
            for y, b in ((1.12, True), (1.70, s > 0)):
                out += self.litter((s*.40, y, 1.75), b) + [self.box((s*.28, y - .035, z), (.56, .035, .05), "steel", bevel=.006) for z in (1.25, 2.25)]
        out += [self.box((.62, 1.05, .98), (.40, .34, .26), "white", bevel=.02), self.box((.62, 1.06, 1.112), (.16, .045, .006), "red", bevel=.001), self.box((.62, 1.06, 1.113), (.045, .16, .006), "red", bevel=.001)]
        for x in (-.30, .30):                                                            # kroplówki
            out += [self.lathe([(0, 0), (.035, .01), (.04, .14), (.015, .17), (0, .17)], "white", (x, 1.94, 2.35), "y", 8), self.tube([(x, 1.95, 2.35), (x*1.2, 1.75, 2.30), (x*1.3, 1.62, 2.20)], .004, "white", 4)]
        # wyciągarka nad prawymi drzwiami
        out += [self.tube([(-1.02, 2.10, 2.05), (-1.30, 2.36, 2.05), (-1.48, 2.36, 2.05)], .035, "paint", 9), self.lathe([(0, -.16), (.085, -.15), (.095, 0), (.085, .15), (0, .16)], "paint", (-1.46, 2.28, 2.05), "z", 16), self.tube([(-1.46, 2.20, 2.05), (-1.46, 2.02, 2.05)], .008, "steel", 5), self.tube([(-1.46, 2.02, 2.05), (-1.46, 1.94, 2.05), (-1.43, 1.92, 2.05), (-1.42, 1.95, 2.05)], .012, "yellow", 6)]
        return out


Replica.MATERIALS = {**Uh60.MATERIALS, "blanket": dict(color=(84, 82, 62), rough=1., dust=.1)}
