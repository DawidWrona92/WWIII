"""M35 z budą dowodzenia: dwie anteny, siatka maskująca i agregat na dachu."""
from us_m35_service import Replica as Service


class Replica(Service):
    NODES = {**Service.NODES, "whip_antenna": (1.16, 2.62, -3.40)}

    def parts(self):
        out = super().parts()
        out["whip_antenna"] = self.whip((1.23, 2.62, -3.40), 2.6) + [self.box((1.23, 2.60, -3.40), (.12, .05, .12), "paint")]
        out["cargo_top"] += self.whip((-1.23, 2.62, .16), 1.8) + [self.box((-1.23, 2.60, .16), (.12, .05, .12), "paint")] + self.net_roll(-3.15, 3.07, .85) + [self.box((.55, 3.12, -1.65), (.60, .18, .70), "paint", bevel=.02)]
        return out
