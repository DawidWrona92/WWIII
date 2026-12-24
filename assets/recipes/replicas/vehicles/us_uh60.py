"""UH-60A oddziału: M60D w oknie strzelca pokładowego po lewej."""
from uh60 import Uh60


class Replica(Uh60):
    NODES = {**Uh60.NODES, "chin_turret": Uh60.GUN, "chin_gun": (0, 0, 0), "gun_barrels": (0, 0, 0), "muzzle_flash": (0, .055, .97)}
