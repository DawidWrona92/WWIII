"""SWD: karabin wyborowy Dragunowa z kolbą szkieletową, drewnianym łożem i lunetą PSO-1 po lewej stronie korpusu.

Odczyty z lewego boku (źródło w svd.json), 1,442 mm na piksel, długość 1225 mm. Szerokości niezweryfikowane."""
import numpy as np
import pkm
from su_common import MATERIALS
from surface import edge_loft, smooth


class Gun(pkm.Gun):
    ID, REAR = "svd", 262.
    PARENTS = {}
    PIVOTS = dict(magazine=(0, -30, 470), trigger=(0, -44, 340), bolt_carrier=(0, 6, 460))
    SOCKETS = dict(muzzle=(0, -4, 1218), ejection_port=(-16, 6, 470), grip_socket=(0, -76, 292), handguard_socket=(0, -30, 640), magazine_well=(0, -46, 470), sight_rear=(24, 58, 222), sight_front=(0, 32, 1122), stock_butt=(0, -62, 24))
    MATERIALS = {**MATERIALS, "scope": ((.02, .021, .022), .3, .4)}

    def parts(self):
        return dict(stock=self.stock(), receiver=self.receiver(), trigger=self.trigger(), barrel=self.barrel(), handguards=self.handguards(), magazine=self.magazine(), bolt_carrier=self.bolt(), scope=self.scope(), grip=self.grip())

    def stock(self):
        big = self.frame([(20, -14), (60, -12), (160, -10), (256, -6), (266, -20), (270, -40), (262, -66), (256, -84), (240, -98), (222, -94), (180, -97), (120, -108), (70, -117), (40, -120), (33, -116), (26, -64)],
                         [(141, -40), (150, -30), (172, -30), (210, -29), (240, -28), (252, -32), (254, -44), (250, -60), (244, -74), (232, -80), (210, -84), (180, -87), (160, -89), (148, -88), (143, -76), (140, -58)], 15.5, "wood", 6)
        return big + [self.plate([(46, -36), (56, -32), (84, -34), (88, -44), (88, -66), (80, -76), (58, -76), (48, -56)], 31.8, "inside", bevel=1), self.plate([(18, -14), (23, -14), (38, -119), (33, -120)], 32, "steel", bevel=1.2)]

    def grip(self):
        """Tylna część kolby pod chwyt dłoni."""
        rear, front = smooth([(256, -26), (250, -58), (244, -84), (236, -100), (240, -110)], self.n(14, 6)), smooth([(320, -34), (314, -52), (304, -66), (296, -92), (290, -118)], self.n(14, 6))
        return [edge_loft(rear, front, 15.5, 9, 10, self.sides((.35, .65)), self.n(6, 3), material="wood")]

    def receiver(self):
        m = "steel"
        zs = self.grid((262, 284, 4), (284, 548, 6))
        out = [self.plate([(262, 2), (262, -20), (320, -36), (330, -44), (424, -44), (430, -38), (550, -34), (572, -32), (572, 18), (262, 10)], 32, m, bevel=2),
               self.loft([(262, 0), (548, 0)], [(262, 4), (274, 16), (288, 20), (548, 20)], zs, [(262, 13), (284, 16), (548, 16)], 2, 12, m, (), 6), self.plate([(552, 14), (552, 36), (558, 36), (562, 30), (618, 32), (618, 26), (572, 20)], 14, m, bevel=1.2)]
        out += [self.strip([(322, -42), (323, -62), (330, -76), (344, -80), (366, -79), (375, -70), (376, -44)], 2.6, 6, m, 28), self.plate([(414, -42), (426, -42), (424, -66), (418, -66)], 11, m, bevel=1), self.pin(280, -8, 4, m, 16, 1)]
        return out + [self.plate([(300, -24), (410, -4), (410, -8), (302, -30)], 35, m, bevel=.8)]

    def trigger(self):
        k = self.n(12, 6)
        return [edge_loft(smooth([(337, -42), (336, -54), (339, -64), (346, -72)], k), smooth([(346, -42), (343, -54), (345, -62), (349, -69)], k), 3.6, 1.3, 1.3, steps=1, material="steel")]

    def handguards(self):
        zs = self.grid((572, 584, 3), (584, 700, 5), (700, 830, 5), (830, 842, 2))
        out = [self.loft([(572, -34), (600, -32), (660, -23), (740, -20), (842, -20)], [(572, 24), (600, 26), (842, 27)], zs, [(572, 19), (620, 22), (720, 20), (842, 18)], 11, 13, "wood", (.4, .6), 6)]
        if self.lod < 2:
            out += [self.plate([(z, 7), (z + 26, 7), (z + 28, 4), (z + 26, 1), (z, 1), (z - 2, 4)], 41.4, "inside", bevel=.6) for z in (691, 746, 800)]
        return out + [self.loft([(838, -21), (852, -20)], [(838, 27), (852, 24)], np.array([838., 852.]), [(838, 19), (852, 17)], 10, 11, "steel", (), 5), self.loft([(560, -32), (576, -34)], [(560, 20), (576, 25)], np.array([560., 576.]), [(560, 18), (576, 19)], 10, 11, "steel", (), 5)]

    def barrel(self):
        m, y = "steel", -4.
        out = [self.turn([(0, 560), (11, 560), (10.5, 850), (8.6, 940), (7.8, 1150), (0, 1150)], m, y, 22), self.turn([(0, 846), (7.4, 846), (7.4, 912), (0, 914)], m, 16, 16), self.plate([(858, 24), (912, 25), (924, 8), (934, 2), (934, -14), (906, -14), (902, 8), (858, 8)], 14, m, bevel=2.5)]
        out += [self.turn([(7, 1104), (11, 1104), (11, 1134), (7, 1134)], m, y, 20), self.plate([(1106, 4), (1112, 18), (1114, 40), (1122, 43), (1132, 40), (1133, 22), (1130, 4)], 9, m, bevel=1.6)] + [self.plate([(1113, 22), (1132, 22), (1133, 40), (1114, 40)], 2.6, m, x=x, bevel=.6) for x in (-7, 7)]
        out += [self.turn([(4, 1134), (8, 1136), (10.5, 1148), (10.5, 1206), (8.5, 1218), (4.5, 1218), (4.5, 1170), (0, 1170)], m, y, 20)]
        return out + [self.plate([(1156, -2), (1200, -2), (1200, -6), (1156, -6)], 21.6, "hole", bevel=.2)]

    def bolt(self):
        return [self.plate([(470, 4), (548, 4), (548, 18), (470, 18)], 33, "worn", bevel=4), self.rod([-14, 10, 536], [-40, 12, 534], 5, "steel", 12)]

    def magazine(self):
        k = self.n(10, 3)
        rear, front = smooth([(432, -36), (434, -70), (438, -106), (441, -128)], k), smooth([(518, -34), (518, -62), (517, -90), (519, -112)], k)
        out = [edge_loft(rear, front, 13, 3.5, 3.5, steps=self.n(3, 1), material="steel"), self.plate([(439, -124), (518, -108), (520, -113), (442, -129)], 28, "steel", bevel=1)]
        for z in (448, 474, 500):                                                     # tłoczone żebra
            out.append(self.plate([(z, -52), (z + 5, -52), (z + 7, -104), (z + 2, -104)], 28.2, "steel", bevel=.9))
        return out + [self.plate([(440, -78), (516, -72), (516, -77), (440, -83)], 28, "steel", bevel=.9)]

    def scope(self):
        """PSO-1 na szynie z lewej strony; oś lunety 6 mm w lewo od osi lufy."""
        s, y = "scope", 61.
        out = [self.turn([(0, 214), (17, 211), (21, 216), (23, 224), (20, 232), (18, 234), (18.5, 298), (14, 304), (10.5, 330), (10.5, 372), (19, 374), (19, 462), (17, 464), (17, 541), (15, 541), (15, 530), (0, 530)], s, y, 26),
               self.turn([(0, 531), (15, 531), (15, 532), (0, 532)], "glass", y, 18), self.turn([(0, 212.6), (14, 212.6), (14, 213.4), (0, 213.4)], "glass", y, 18)]
        column = self.turn([(0, 0), (13, 0), (13, 14), (10, 18), (0, 18)], "steel", 0, 20)
        v = column.vertices.copy()
        column.vertices[:] = np.column_stack([v[:, 0], v[:, 2] + 79, v[:, 1] + 418])
        out += [column, self.pin(418, y, 11, s, 22, 2), self.plate([(376, 44), (470, 44), (474, 20), (468, -30), (452, -36), (400, -34), (384, -10), (374, 26)], 9, s, x=17, bevel=2.5), self.plate([(384, 40), (466, 40), (466, 48), (384, 48)], 26, s, x=8, bevel=2)]
        out += [self.plate([(352, 12), (376, 12), (376, 38), (352, 38)], 14, s, x=16, bevel=3), self.pin(440, -18, 9, "steel", 4, 1.5, x=22)]
        for mesh in out:
            if mesh is not None:
                mesh.vertices[:, 0] += 6
        return out
