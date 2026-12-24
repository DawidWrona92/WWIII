"""Rura startowa TOW niesiona na plecach celowniczego, skosem. Początek układu: punkt na plecach, przód ciała to +Z."""
import numpy as np
import bgm71_tow


def slanted(meshes, middle, angle, back):
    """Z osi broni na plecy: środek `middle` do zera, oś w płaszczyźnie pleców pod kątem `angle`, `back` mm za nimi."""
    a = np.radians(angle)
    for m in meshes:
        x, y, z = m.vertices[:, 0].copy(), m.vertices[:, 1].copy(), m.vertices[:, 2] - middle
        m.vertices[:] = np.column_stack([z*np.cos(a) - x*np.sin(a), z*np.sin(a) + x*np.cos(a), y - back])
    return meshes


class Gun(bgm71_tow.Gun):
    ID = "bgm71_carried"
    PIVOTS, SOCKETS = {}, {}

    def parts(self):
        tube = self.turn([(0, 0), (107, 0), (107, 96), (81, 142), (79, 1180), (90, 1186), (90, 1220), (76, 1220), (76, 1150), (0, 1150)], "od", 0, 26)
        bands = [self.turn([(80, z), (84, z), (84, z + 30), (80, z + 30)], "polymer", 0, 26) for z in (330, 860)]
        return dict(tube=slanted([tube, *bands], 620, 48, 105))
