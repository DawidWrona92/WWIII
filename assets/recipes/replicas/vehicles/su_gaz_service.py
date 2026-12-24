"""GAZ-66 z budą KUNG: ruchomy warsztat."""
from gaz66 import Gaz


class Replica(Gaz):
    def floor(self):
        return [self.box((0, 1.0, -1.22), (1.6, .10, 3.5), "under")] + [self.box((0, .93, z), (2.3, .08, .10), "under") for z in (.3, -.7, -1.9, -2.8)]

    def load(self):
        out = self.furgon(.565, -3.0, 1.245, 1.04, 3.02, (-.62, -1.75))
        out += self.both(self.lathe([(0, 0), (.10, 0), (.10, .02), (.03, .10), (0, .10)], "paint", (1.22, 2.52, .20), "x", 12), self.lathe([(0, 0), (.10, 0), (.10, .02), (.03, .10), (0, .10)], "paint", (1.22, 2.52, -2.62), "x", 12))
        return out + [self.box((-.60, 3.04, -.40), (.42, .14, .42), "paint", bevel=.02), self.lathe([(0, 0), (.07, 0), (.07, .22), (.11, .23), (.11, .28), (0, .31)], "paint", (.55, 2.98, -2.2), "y", 14)]
