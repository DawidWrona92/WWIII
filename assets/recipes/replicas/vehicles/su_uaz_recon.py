"""UAZ-469 zwiadu: antena, kanistry na tylnym narożniku, łopata na burcie, siatka maskująca."""
from uaz469 import Uaz


class Replica(Uaz):
    NODES = {**Uaz.NODES, "variant_kit": (0, 0, 0), "whip_antenna": (-.80, 1.0, -1.74)}

    def parts(self):
        out = super().parts()
        out["whip_antenna"] = self.whip((-.80, 1.0, -1.74))
        out["variant_kit"] = self.net_roll(-.75, w=.55) + self.jerrycan((.60, .84, -2.07), (0, 90, 0)) + self.shovel((.795, 1.09, .62), (.795, 1.09, 1.20)) + [self.box((.60, .60, -2.06), (.40, .03, .20), "black"), self.box((.60, .86, -2.165), (.40, .03, .01), "black")]
        return out
