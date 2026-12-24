"""M16A1 z granatnikiem M203: karabin z m16a1.py, inne łoże, granatnik i ramka celownika.

Odczyty z tego samego zdjęcia co magazynek (źródło 3 w m16a1.json, 1,68 mm na piksel, więc dokładność ok. 2 mm). Kaliber 40 mm."""
import numpy as np
import m16a1
from replica_weapon import rings_mesh


class Gun(m16a1.Gun):
    ID = "m16a1_m203"
    SOCKETS = {**m16a1.Gun.SOCKETS, "handguard_socket": (0, -85, 600)}

    def parts(self):
        return {**super().parts(), "launcher": self.launcher(), "leaf_sight": self.leaf()}

    def handguards(self):
        zs = self.grid((479, 483, 1), (483, 700, 4), (700, 748, 2))
        high = [(479, 25), (483, 26.5), (748, 23.5)]
        body = self.loft([(479, -32), (748, -32)], high, zs, [(479, 25), (748, 22.5)], 5, 15, "steel", (), 7)
        nose = self.loft([(740, -15), (776, -15)], [(740, 23), (776, 20)], self.grid((740, 776, 2)), [(740, 21), (776, 19)], 9, 12, "steel", (), 6)
        out = [body, nose, self.turn([(0, 455), (21, 456), (21.4, 481), (0, 481)], "steel", 0, 30), self.turn([(0, 774), (20, 774), (20, 778.5), (0, 778.5)], "steel", 0, 26)]
        for row, y, start in ((0, 8, 540), (1, -6, 520)):                         # otwory chłodzące w dwóch rzędach
            for k in range(6):
                z = start + 41.4*k
                w = np.interp(z, [479, 748], [25, 22.5])
                out += [self.pin(z, y, 5.6, "hole", .25, .1, x=s*w) for s in (-1, 1)]
        return out

    def launcher(self):
        axis, m = -60., "steel"
        out = [self.turn([(20, 512), (21.6, 514), (21.6, 829), (20.6, 831), (19.4, 831), (19.2, 700), (0, 700)], m, axis, 30)]
        ribs = [(0, 527), (22, 527), (22.4, 530)]
        for z in np.arange(531, 690, 15.3):
            ribs += [(22.6, z), (26, z + 1.6), (26.6, z + 4), (26, z + 7), (22.6, z + 8.6)]
        ribs += [(22.4, 696), (0, 697)]
        out.append(self.turn(ribs if self.lod < 2 else [r for k, r in enumerate(ribs) if k < 3 or k > len(ribs) - 3 or (k - 3) % 5 in (0, 2, 4)], "polymer", axis, 26))
        out.append(self.plate([(486, -31.5), (694, -31.5), (694, -44), (486, -44)], 16, m, bevel=1.5))
        body = [(456, -31.5), (484, -31.5), (500, -42), (514, -49), (520, -59), (520, -83), (504, -85), (494, -79), (488, -76), (464, -74), (456, -66), (453, -56), (453, -46)]
        out.append(self.plate(body, 38, m, bevel=4))
        out.append(self.strip([(462, -72), (464, -84), (468, -90), (473, -94)], 4, 3.4, m, 14))
        out.append(self.strip([(440, -80), (447, -92), (452, -101), (462, -105.5), (482, -105.5), (492, -102), (497, -94), (498, -84)], 2.2, 6, m, 26))
        out.append(self.pin(503, -87, 4, m, 6, 1))
        return out

    def leaf(self):
        out = [self.plate([(672, 24), (766, 24), (768, 29), (764, 36), (758, 38.5), (700, 38.5), (692, 43), (674, 43), (671, 34)], 21, "steel", bevel=1.6)]
        return out + ([self.plate([(696, 38), (760, 38), (760, 41), (696, 41)], 15, "steel", bevel=.8), self.pin(681, 34, 4.5, "worn", 10.6, .7)] if self.lod < 2 else [])
