"""UAZ-469 dowódcy: dwie anteny prętowe, radiostacja za siedzeniami, siatka maskująca na dachu."""
from uaz469 import Uaz


class Replica(Uaz):
    NODES = {**Uaz.NODES, "variant_kit": (0, 0, 0), "whip_antenna": (.80, 1.0, -1.74)}

    def parts(self):
        out = super().parts()
        out["whip_antenna"] = self.whip((.80, 1.0, -1.74))
        out["variant_kit"] = self.whip((-.80, 1.0, -1.74), 1.5) + self.net_roll(-1.35) + [self.box((0, 1.20, -1.48), (.80, .34, .30), "under", bevel=.02), self.box((-.18, 1.22, -1.325), (.30, .22, .012), "lattice"), self.box((.20, 1.22, -1.325), (.28, .22, .012), "black")]
        return out
