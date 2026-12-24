"""UAZ-469B oddziału: drzwi przednie w osobnych węzłach."""
from uaz469 import Uaz


class Replica(Uaz):
    NODES = {**Uaz.NODES, "door_front_l": (.80, 0, .52), "door_front_r": (-.80, 0, .52)}
