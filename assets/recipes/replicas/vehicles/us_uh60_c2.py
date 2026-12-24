"""UH-60A dowódcy: stanowiska operatorów w kabinie i dodatkowe anteny."""
import numpy as np
from uh60 import Uh60


class Replica(Uh60):
    SERIAL, NUMBER = "23501", "501"

    def cabin(self):
        return self.bench((0, .72, 2.35), 1.62, 180) + self.bench((0, .72, .62), 1.62)

    def kit(self):
        # stół z radiostacjami i mapą pośrodku kabiny
        out = [self.box((0, 1.02, 1.55), (1.30, .60, .52), "liner", bevel=.015), self.box((0, 1.33, 1.55), (1.40, .03, .62), "black", bevel=.008), self.box((-.36, 1.36, 1.55), (.50, .008, .42), "white", (0, 4, 0), .002)]
        for k, x in enumerate((.12, .42)):
            out += [self.box((x, 1.46, 1.62), (.27, .22, .30), "under", bevel=.012), self.box((x, 1.47, 1.465), (.20, .12, .012), "screen", bevel=.003)] + [self.lathe([(0, 0), (.018, 0), (.016, -.02), (0, -.022)][::-1], "black", (x - .08 + .08*i, 1.38, 1.468), "z", 8) for i in range(3)]
            out += [self.tube([(x, 1.57, 1.70), (x + .02, 1.90, 1.75), (x, 2.17, 1.75)], .010, "black", 5)]
        # anteny: płetwy na grzbiecie i pod kadłubem, pręt HF wzdłuż belki, dwa bicze
        fin = lambda at, h, c, up=1: self.wing([(at, c, .022), (np.add(at, (0, up*h*.9, -c*.35)), c*.62, .016), (np.add(at, (0, up*h, -c*.45)), c*.40, .006)], "paint")
        out += [fin((0, 2.72, 2.95), .30, .26), fin((0, 2.10, -3.35), .32, .28), fin((0, 1.92, -4.70), .28, .24), fin((.45, .55, 1.6), .26, .24, -1), fin((-.45, .55, .5), .26, .24, -1)]
        rail = [(-1.10, 1.62, -2.05), (-.96, 1.56, -3.0), (-.80, 1.50, -4.2), (-.66, 1.46, -5.3)]
        out.append(self.tube(rail, .016, "black", 7))
        for (x, y, z), w in zip(rail, (.90, .74, .55, .40)):
            out.append(self.tube([(x, y, z), (-w + .02, y, z)], .012, "black", 6))
        for x in (.42, -.42):
            out += [self.lathe([(0, 0), (.04, 0), (.03, .05), (.012, .10), (0, .10)], "black", (x, 2.60, -1.45), "y", 10), self.tube([(x, 2.68, -1.45), (x, 3.0, -1.52), (x*1.1, 3.22, -1.66)], .005, "black", 5)]
        return out
