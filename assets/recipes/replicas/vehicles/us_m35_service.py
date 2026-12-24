"""M109A2: podwozie M35 z budą warsztatową."""
from m35 import M35


class Replica(M35):
    def floor(self):
        return [self.box((0, 1.05, -1.60), (1.5, .16, 3.8), "under")] + [self.box((0, 1.13, z), (2.3, .08, .10), "under") for z in (.1, -.9, -2.4, -3.4)]

    def load(self):
        out = self.furgon(.32, -3.60, 1.21, 1.20, 3.12, (-.45, -1.65, -2.85))
        return out + [self.box((0, 3.10, z), (.44, .14, .44), "paint", bevel=.02) for z in (-.8, -2.5)] + self.both(self.box((1.0, 2.98, -3.63), (.08, .07, .04), "rear"), self.box((1.0, 2.98, .34), (.08, .07, .04), "amber"))
