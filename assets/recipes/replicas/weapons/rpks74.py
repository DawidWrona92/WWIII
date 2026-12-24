"""RPKS-74: korpus AK-74, długa lufa z dwójnogiem, kolba klinowa składana na bok, magazynek 45 nabojów.

Odczyty z boku RPK-74 (źródło w rpks74.json), 1,65 mm na piksel, długość 1060 mm. Szerokości niezweryfikowane."""
import numpy as np
import m16a1
from su_common import MATERIALS, ak_parts
from surface import edge_loft, smooth

SHIFT = 213. - 240.                                                                   # tył korpusu na zdjęciu RPK minus tył AK-74


class Gun(m16a1.Gun):
    ID, REAR = "rpks74", 213.
    PARENTS = {}
    PIVOTS = dict(magazine=(0, -14, 392), bolt_carrier=(0, 14, 330), trigger=(0, -34, 306))
    SOCKETS = dict(muzzle=(0, 0, 1052), ejection_port=(-16, 14, 400), grip_socket=(0, -78, 246), handguard_socket=(0, -28, 540), magazine_well=(0, -34, 392), sight_rear=(0, 44, 440), sight_front=(0, 46, 994), stock_butt=(0, -72, 4))
    MATERIALS = MATERIALS

    def parts(self):
        return dict(stock=self.stock(), receiver=ak_parts(self.lod, ["receiver"], SHIFT), grip=ak_parts(self.lod, ["grip"], SHIFT, {"grip": "bakelite"}), handguards=self.handguards(), barrel=self.barrel(), bipod=self.bipod(),
                    magazine=self.magazine(), bolt_carrier=self.bolt(), trigger=self.trigger())

    def stock(self):
        zs = self.grid((4, 12, 3), (12, 112, 7), (112, 140, 5), (140, 196, 5))
        low = smooth([(4, -110), (9, -128), (18, -134), (60, -129), (104, -120), (116, -108), (122, -88), (132, -70), (148, -60), (172, -52), (196, -45)], 90)
        body = self.loft(low, [(4, -34), (12, -30), (150, -7), (176, -3), (196, -2)], zs, [(4, 15), (14, 18.5), (100, 19), (150, 16), (196, 14)], 12, 11, "wood", (.35, .65), 6)
        return [body, self.plate([(0, -36), (5, -32), (10, -128), (16, -134), (9, -133), (4, -122)], 34, "steel", bevel=1.4),
                self.plate([(186, -4), (214, 1), (214, -36), (186, -44)], 25, "steel", bevel=2), self.rod([15, -38, 200], [15, 0, 200], 5, "steel", 12), self.plate([(184, -14), (196, -14), (196, -30), (184, -30)], 32, "steel", bevel=1.5)]

    def handguards(self):
        zs = self.grid((468, 480, 3), (480, 596, 7), (596, 612, 3))
        low = self.loft([(468, -30), (478, -33), (520, -34), (560, -29), (600, -33), (612, -29)], [(468, 14), (612, 14)], zs, [(468, 17), (484, 21), (596, 21.5), (612, 18)], 9, 6, "wood", (.35, .65), 6)
        up = self.loft([(498, 14), (612, 14)], [(498, 35), (612, 34)], self.grid((498, 612, 6)), [(498, 18), (612, 18)], 2.5, 18, "wood", (), 8)
        return [low, up, self.loft([(608, -31), (620, -30)], [(608, 32), (620, 31)], np.array([608., 620.]), [(608, 20), (620, 19)], 8, 12, "steel", (), 5)]

    def barrel(self):
        m = "steel"
        out = [self.turn([(0, 460), (11, 460), (11, 620), (9.4, 622), (9.4, 1000), (0, 1000)], m, 0, 22), self.turn([(0, 610), (9.6, 610), (9.6, 690), (0, 692)], m, 21, 18),
               self.plate([(684, -8), (700, 32), (704, 32), (724, 8), (722, -9)], 16, m, bevel=2.5), self.plate([(620, 8), (690, 8), (690, 12), (620, 12)], 4, m, bevel=1)]
        out += [self.turn([(9, z), (12.6, z), (12.6, z + 14), (9, z + 14)], m, 0, 20) for z in (704, 812)] + [self.plate([(708, -8), (718, -8), (718, -24), (708, -24)], 6, m), self.rod([0, -21, 614], [0, -13, 948], 2.4, m, 8)]
        # szczerbinka, podstawa muszki, tłumik szczelinowy
        out += [self.plate([(432, 16), (432, 32), (452, 40), (488, 38), (506, 34), (506, 12)], 24, m, bevel=2), self.plate([(434, 42), (440, 44), (482, 40), (482, 36), (440, 38)], 12, m, bevel=1), self.rod([-12, 40, 466], [12, 40, 466], 3.4, m, 10)]
        out += [self.turn([(8, 942), (13, 942), (13, 976), (8, 976)], m, 0, 20), self.turn([(8, 984), (12, 984), (12, 1002), (8, 1002)], m, 0, 20), self.plate([(984, 8), (990, 26), (993, 48), (1000, 52), (1004, 48), (1004, 24), (1000, 8)], 10, m, bevel=2)]
        out += [self.plate([(988, 30), (1003, 30), (1003, 52), (990, 50)], 3, m, x=x) for x in (-8, 8)]
        out += [self.turn([(4, 1002), (8, 1002), (8, 1014), (9.4, 1016), (9.4, 1046), (8, 1050), (4, 1050), (4, 1030), (0, 1030)], m, 0, 18)]
        return out + [self.plate([(1018, 1.6), (1042, 1.6), (1042, -1.6), (1018, -1.6)], 19.2, "hole", bevel=.2)]

    def bipod(self):
        """Dwójnóg złożony pod lufą, stopy ku korpusowi."""
        m, out = "steel", [self.plate([(946, -8), (974, -8), (972, -28), (948, -28)], 26, "steel", bevel=3)]
        for x in (-9, 9):
            out += [self.rod([x, -24, 958], [x*1.2, -31, 660], 5.2, m, 10), self.plate([(640, -25), (664, -25), (664, -37), (640, -37)], 11, m, x=x*1.2, bevel=2)]
        return out

    def magazine(self):
        rear = smooth([(354, -36), (357, -60), (366, -95), (383, -135), (408, -180), (438, -222), (462, -256)], self.n(30, 9))
        front = smooth([(419, -34), (424, -60), (433, -95), (447, -128), (466, -160), (488, -190), (504, -212)], self.n(30, 9))
        out = [edge_loft(rear, front, 13, 4, 4, steps=self.n(5, 2), material="bakelite"), self.plate([(459, -251), (500, -209), (506, -214), (466, -259)], 28, "bakelite", bevel=2), self.plate([(350, -32), (420, -30), (419, -40), (354, -42)], 24, "steel", bevel=1)]
        if self.lod < 2:
            for t in (.26, .74):
                a, b = rear[3:-2]*(1 - t) + front[3:-2]*t, rear[3:-2]*(1 - t - .06) + front[3:-2]*(t + .06)
                out.append(edge_loft(a, b, 13.8, .6, .6, steps=1, material="bakelite"))
        return out

    def bolt(self):
        return [self.plate([(384, 12), (462, 12), (462, 26), (384, 26)], 25, "worn", bevel=3), self.rod([-12, 18, 398], [-38, 24, 396], 4.6, "worn", 12)]

    def trigger(self):
        k = self.n(14, 6)
        return [edge_loft(smooth([(299, -32), (297, -44), (301, -56), (309, -63)], k), smooth([(308, -32), (304, -44), (307, -54), (312, -60)], k), 3.6, 1.4, 1.4, steps=1, material="steel")]
