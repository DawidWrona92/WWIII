"""9K34 Strieła-3: rura startowa, mechanizm spustowy 9P59 i kulisty zasilacz 9P51 z azotem.

Odczyty z rysunku z instrukcji (źródło w strela3.json), 2,32 mm na piksel, długość rury 1500 mm. Szerokości niezweryfikowane."""
import numpy as np
import m16a1
from su_common import MATERIALS
from surface import edge_loft


class Gun(m16a1.Gun):
    ID, REAR = "strela3", 960.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -100, 1062))
    SOCKETS = dict(muzzle=(0, 0, 1498), ejection_port=(0, 0, 0), grip_socket=(0, -160, 1054), handguard_socket=(0, -56, 1300), magazine_well=(0, -100, 1330), sight_rear=(30, 66, 1096), sight_front=(30, 74, 1310), stock_butt=(0, -40, 700))
    MATERIALS = MATERIALS

    def parts(self):
        return dict(barrel=self.tube(), receiver=self.body(), grip=self.grip(), stock=self.sights(), handguards=self.battery())

    def tube(self):
        prof = [(0, 0), (40, -8), (46, -8), (46, 18), (40, 20), (40, 60), (42, 62), (42, 82), (39, 84), (38, 565), (43, 567), (43, 597), (38, 599), (38, 778), (41, 780), (41, 802), (38, 804), (38, 1072), (42, 1074), (42, 1108), (38, 1110), (38, 1212), (43, 1214), (43, 1238), (38, 1240), (38, 1286), (45, 1290), (47, 1362), (50, 1384), (54, 1394), (54, 1454), (58, 1456), (58, 1476), (54, 1478), (54, 1498), (46, 1498), (46, 1480), (0, 1480)]
        return [self.turn(prof, "od", 0, 30), self.turn([(0, 1481), (46, 1481), (46, 1483), (0, 1483)], "inside", 0, 24), self.plate([(50, -40), (104, -40), (98, -56), (58, -56)], 34, "steel", bevel=5)]

    def body(self):
        zs = self.grid((752, 806, 5), (806, 960, 4), (960, 1080, 6))
        out = [self.loft([(752, -46), (780, -92), (806, -156), (936, -158), (968, -126), (990, -114), (1080, -108)], [(752, -34), (1080, -34)], zs, [(752, 15), (780, 24), (960, 25), (1080, 21)], 9, 8, "od", (.4, .6), 5)]
        out += [self.plate([(806, -48), (856, -48), (856, -96), (806, -96)], 58, "steel", bevel=5), self.pin(831, -72, 17, "steel", 29, 4), self.plate([(1064, -36), (1110, -36), (1110, -96), (1064, -100)], 40, "steel", bevel=4), self.rod([0, -90, 1100], [0, -88, 1200], 9, "steel", 10)]
        return out

    def grip(self):
        rear, front = [(1030, -110), (1026, -140), (1012, -176), (1010, -206)], [(1082, -110), (1078, -140), (1064, -180), (1056, -210)]
        return [edge_loft(rear, front, 15, 9, 9, steps=self.n(6, 3), material="grip"), self.strip([(1082, -104), (1086, -128), (1096, -138), (1106, -128), (1106, -98)], 2.6, 6, "steel", 16)]

    def sights(self):
        out = []
        for z, high, w in ((1090, 82, 15), (1310, 90, 13)):
            out += [self.plate([(z - 7, 34), (z + 7, 34), (z + 5, high - 24), (z - 5, high - 24)], 10, "steel", x=26, bevel=1.4), self.plate([(z - w/2 - 3, high - 26), (z + w/2 + 3, high - 26), (z + w/2 + 3, high), (z - w/2 - 3, high)], 22, "steel", x=26, bevel=2)]
        return out

    def battery(self):
        y = -104.
        return [self.turn([(0, 1196), (24, 1196), (26, 1200), (26, 1270), (20, 1276), (30, 1286), (42, 1302), (48, 1330), (42, 1358), (32, 1372), (32, 1448), (27, 1460), (0, 1462)], "od_dark", y, 28), self.plate([(1200, -44), (1272, -44), (1272, -92), (1200, -92)], 40, "steel", bevel=4),
                self.plate([(1200, -128), (1270, -128), (1268, -146), (1204, -146)], 26, "steel", bevel=3)]
