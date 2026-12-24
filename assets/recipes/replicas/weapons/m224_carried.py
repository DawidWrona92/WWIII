"""Moździerz M224 złożony do marszu: lufa skosem na płycie, na plecach celowniczego."""
import numpy as np
import m224_mortar
from bgm71_carried import slanted


class Gun(m224_mortar.Gun):
    ID = "m224_carried"
    SOCKETS = {}

    def lean(self, meshes):
        return meshes

    def parts(self):
        flat = self.plate_()                                                            # płyta z ziemi na plecy: góra do pleców
        for m in flat:
            m.vertices[:] = np.column_stack([m.vertices[:, 0]*.95, m.vertices[:, 2]*.95 - 40, -m.vertices[:, 1] - 10])
        return dict(barrel=slanted(self.barrel(), 480, 52, 140), baseplate=flat)
