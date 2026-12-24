"""Podnos złożony do marszu: lufa skosem na plecach, płyta przy plecach."""
import numpy as np
import podnos_mortar
from bgm71_carried import slanted


class Gun(podnos_mortar.Gun):
    ID = "podnos_carried"
    SOCKETS = {}

    def lean(self, meshes):
        return meshes

    def parts(self):
        flat = self.plate_()
        for m in flat:
            m.vertices[:] = np.column_stack([m.vertices[:, 0]*.82, m.vertices[:, 2]*.82 - 40, -m.vertices[:, 1]*.8 - 10])
        return dict(barrel=slanted(self.barrel(), 600, 56, 160), baseplate=flat)
