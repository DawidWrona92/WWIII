"""Mi-24D: UB-32 na belkach, 9M17P na końcach skrzydeł."""
from mi24 import Mi24


class Replica(Mi24):
    KEEP = Mi24.KEEP + ("rocket_flame_l", "rocket_flame_r", "atgm_flame_l", "atgm_flame_r")
