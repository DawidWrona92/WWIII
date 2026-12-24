"""Fagot złożony do marszu (tornister N1): wyrzutnia ze złożonym trójnogiem i jeden pocisk w pojemniku, na plecach celowniczego."""
import fagot
from bgm71_carried import slanted


class Gun(fagot.Gun):
    ID = "fagot_carried"
    PIVOTS, SOCKETS = {}, {}

    def parts(self):
        tube = slanted(self.tube(), 560, 74, 120)
        for m in tube:
            m.vertices[:, 0] += 90
        pack = [self.plate([(-250, -190), (-60, -190), (-60, 210), (-250, 210)], 210, "od", x=-60, bevel=24), self.plate([(-262, -90), (-248, -90), (-248, 120), (-262, 120)], 130, "od_dark", x=-60, bevel=5)]
        legs = [self.rod([x, -330, -120], [x*.8, 300, -110], 15, "od", 10) for x in (-150, -20)]
        return dict(tube=tube, pack=pack, legs=legs)
