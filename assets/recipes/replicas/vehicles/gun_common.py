"""Wspólne dla dział holowanych: materiały i koła."""
from replica_vehicle import Vehicle

OLIVE = dict(paint=dict(color=(86, 92, 58), rough=.62, dust=.55), dark=dict(color=(52, 56, 38), rough=.7, dust=.6), steel=dict(color=(46, 47, 45), rough=.42, metal=.5, dust=.4), bare=dict(color=(120, 121, 116), rough=.35, metal=.7, dust=.25),
             tyre=dict(color=(30, 30, 29), rough=.92, dust=.55), hole=dict(color=(9, 9, 9), rough=.95, dust=.1), rubber=dict(color=(22, 22, 21), rough=.9, dust=.4), glass=dict(color=(20, 30, 36), rough=.08, metal=.2, dust=.05),
             seat=dict(color=(70, 60, 42), rough=.9, dust=.3), brass=dict(color=(168, 128, 60), rough=.35, metal=.7, dust=.2))


class Towed(Vehicle):
    KEEP = ("muzzle_flash",)
    MATERIALS = OLIVE
    DUST_TO = .6
    RIM = .27

    def wheels(self, nuts=6, lugs=30, **k):
        out = {}
        for side, s in (("l", 1), ("r", -1)):
            at = self.NODES[f"hub_main_{side}"]
            out[f"wheel_main_{side}"] = [self.placed(m, at) for m in self.wheel(self.RADIUS, self.WIDTH, self.RIM, steel="paint", out=s, nuts=nuts, lugs=lugs, **k)]
        return out
