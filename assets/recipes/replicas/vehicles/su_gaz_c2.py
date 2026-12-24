"""GAZ-66 z budą KUNG: wóz łączności i dowodzenia, dwie anteny."""
from su_gaz_service import Replica as Service


class Replica(Service):
    NODES = {**Service.NODES, "whip_antenna": (1.20, 2.55, -2.88)}

    def parts(self):
        out = super().parts()
        out["whip_antenna"] = self.whip((1.20, 2.55, -2.88), 2.6) + [self.box((1.22, 2.53, -2.88), (.12, .05, .12), "paint")]
        out["cargo_top"] += self.whip((-1.20, 2.55, .42), 1.8) + [self.box((-1.22, 2.53, .42), (.12, .05, .12), "paint")] + self.net_roll(-2.3, 2.98, .8) + [self.box((.62, 3.04, -1.1), (.50, .16, .60), "paint", bevel=.02)]
        return out
