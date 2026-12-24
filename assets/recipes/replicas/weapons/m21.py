"""M21: karabin wyborowy M14 z orzechową osadą, lunetą ART II i magazynkiem na 20 nabojów.

Odczyty z prawego boku egzemplarza wojskowego (źródło w m21.json), skala z długości 1118 mm. Szerokości są założone i niezweryfikowane."""
import numpy as np
import m16a1
from surface import edge_loft, smooth

K = 1118/1097.                                                                        # odczyty zdjęcia -> długość z dokumentacji


class Gun(m16a1.Gun):
    ID, REAR = "m21", 330.
    PARENTS = {}
    PIVOTS = dict(magazine=(0, -30, 472), trigger=(0, -58, 352), op_rod=(-20, 4, 480))
    SOCKETS = dict(muzzle=(0, -2, 1117), ejection_port=(-20, 6, 450), grip_socket=(0, -76, 296), handguard_socket=(0, -47, 640), magazine_well=(0, -60, 472),
                   sight_rear=(0, 50, 330), sight_front=(0, 27, 1040), stock_butt=(0, -90, 6))
    MATERIALS = {**m16a1.Gun.MATERIALS, "wood": ((.062, .025, .013), 0., .55), "wood_dark": ((.03, .016, .012), 0., .55), "scope": ((.02, .021, .023), .3, .38), "glass": ((.02, .03, .05), .9, .08)}

    def parts(self):
        made = dict(stock=self.stock(), receiver=self.receiver(), barrel=self.barrel(), handguards=self.handguards(), magazine=self.magazine(), trigger=self.trigger(), op_rod=self.op_rod(), scope=self.scope(), grip=self.grip())
        for items in made.values():
            for mesh in items:
                if mesh is not None:
                    mesh.vertices[:, 2] *= K
        return made

    def stock(self):
        zs = self.grid((4, 20, 3), (20, 200, 7), (200, 262, 5), (262, 330, 6), (330, 660, 5), (660, 838, 3))
        low = smooth([(4, -118), (12, -148), (19, -158), (40, -157), (100, -138), (160, -119), (208, -104), (235, -108), (256, -110), (264, -100), (274, -86), (288, -73), (302, -67), (330, -64), (430, -66), (500, -58), (560, -47),
                      (620, -42.5), (700, -39), (838, -38)], 160)
        high = [(4, -44), (12, -40), (36, -37), (236, -31), (248, -36), (262, -38), (280, -31), (306, -19), (326, -17), (470, -20), (660, -13), (838, -11)]
        half = [(4, 17), (20, 21), (150, 21), (230, 17), (256, 15.5), (290, 17), (330, 22), (440, 26), (520, 25), (660, 22), (838, 19)]
        body = self.loft(low, high, zs, half, 13, 9, "wood", (.35, .65), 6)
        plate = edge_loft([(-1, -112), (4, -118), (12, -150), (19, -160)][:1] + [(6, -124)], [(-1, -46), (6, -42)], [17, 20], 9, 9, steps=2, material="steel")
        return [body, plate, self.plate([(-1, -46), (5, -40), (36, -36.5), (36, -40), (6, -48), (2, -100), (14, -150), (20, -160), (14, -156), (3, -118), (-2, -90)], 38, "steel", bevel=1.5)]

    def grip(self):
        """Szyjka kolby: osobny węzeł, bo dłoń trzyma tu, a nie na chwycie pistoletowym."""
        rear = [(268, -40), (262, -70), (258, -100)]
        front = [(296, -34), (292, -64), (268, -100)]
        return [edge_loft(rear, front, [16.6, 16.4, 14], 6, 6, steps=self.n(4, 2), material="wood")]

    def receiver(self):
        m = "steel"
        out = [self.plate([(320, -16), (322, 1), (356, 5), (376, 7), (384, -2), (470, -4), (478, 8), (530, 12), (534, -20), (322, -20)], 36, m, bevel=2.5),
               self.plate([(384, -4), (470, -4), (470, 6), (384, 6)], 19, "worn", bevel=4), self.pin(354, -26, 8, m, 24, 1.5, x=0),
               self.plate([(350, 5), (372, 5), (370, 14), (354, 14)], 30, m, bevel=2)]
        out += [self.strip([(330, -65), (333, -82), (342, -92), (356, -94.5), (368, -91), (374, -82), (377, -74)], 2.6, 6.5, m, 26), self.plate([(322, -63), (430, -64), (430, -68), (322, -67)], 20, m, bevel=1),
                self.strip([(424, -66), (423, -74), (420, -81)], 3, 6, m, 8)]
        # podstawa i pierścienie lunety
        out += [self.plate([(362, 8), (400, 6), (452, 8), (452, 20), (528, 22), (528, 31), (362, 31)], 17, m, bevel=1.5), self.plate([(452, -2), (506, -2), (506, 14), (452, 14)], 8, m, x=20, bevel=1.5),
                self.pin(479, 6, 9, m, 3, 1.5, x=26)]
        return out

    def scope(self):
        s, y = "scope", 49.
        out = [self.turn([(0, 311), (15, 311), (19, 314), (20.4, 318), (20.4, 350), (15, 360), (13.2, 362), (13.2, 545), (15, 560), (20.4, 600), (22, 612), (22, 642), (21, 647), (17, 647), (16, 636), (0, 636)], s, y, 28),
               self.turn([(0, 312), (13, 312), (13, 312.8), (0, 312.8)], "glass", y, 20), self.turn([(0, 637), (17, 637), (17, 638), (0, 638)], "glass", y, 20)]
        for z, r, w in ((394, 19, 12), (489, 20, 12)):
            out.append(self.turn([(11, z - w), (r - 1, z - w), (r, z - w + 1.5), (r, z + w - 1.5), (r - 1, z + w), (11, z + w)], s, y, 24))
            out.append(self.plate([(z - 9, 26), (z + 9, 26), (z + 9, 36), (z - 9, 36)], 20, "steel", bevel=1.5))
        out += [self.turn([(12, 414), (18, 414), (18, 432), (12, 432)], s, y, 24), self.plate([(478, 62), (500, 62), (498, 71), (480, 71)], 18, s, bevel=3), self.pin(489, y, 9, s, 21, 2)]
        return out

    def op_rod(self):
        """Suwadło z rączką po prawej, biegnące obok łoża."""
        return [self.plate([(450, -13), (652, -13), (660, -8), (652, -4), (520, -3), (516, 6), (482, 6), (478, -3), (450, -3)], 6, "steel", x=-22, bevel=1.2), self.rod([-22, 1, 486], [-42, 5, 482], 5.4, "steel", 12)]

    def barrel(self):
        m, y = "steel", -2.5
        out = [self.turn([(0, 530), (12, 530), (11, 700), (9.2, 838), (9.2, 868), (8.6, 880), (7.8, 1000), (7.8, 1010), (0, 1010)], m, y, 22),
               self.turn([(0, 838), (11.6, 838), (13, 842), (13, 850), (0, 850)], m, y, 22), self.turn([(0, 838), (8.6, 838), (8.6, 893), (6.4, 896), (6.4, 912), (4, 916), (0, 916)], m, -23, 18),
               self.plate([(874, 6), (894, 6), (894, -30), (874, -30)], 17, m, bevel=3), self.turn([(0, 1000), (9, 1002), (9, 1012), (10, 1014), (10, 1030), (8.6, 1032), (8.6, 1094), (7.4, 1097), (5, 1097), (5, 1080), (0, 1080)], m, y, 20)]
        out += [self.plate([(1013, 6), (1016, 25), (1022, 27), (1028, 24), (1029, 6)], 4.5, m, bevel=1)] + [self.plate([(1013, 6), (1015, 21), (1019, 26), (1027, 25), (1029, 6)], 2.6, m, x=x, bevel=.7) for x in (-8, 8)]
        out += [self.plate([(1012, -8), (1024, -8), (1021, -22), (1008, -22), (1009, -19), (1014, -17)], 9, m, bevel=1.2)]
        out += [self.plate([(1044, 0), (1086, 0), (1088, -2.5), (1086, -5), (1044, -5), (1042, -2.5)], 1.2, "hole", x=x, bevel=.2) for x in (-8.4, 8.4)]
        return out

    def handguards(self):
        zs = self.grid((530, 838, 5), (838, 842, 1))
        out = [self.loft([(530, -12), (842, -10)], [(530, 15.5), (770, 14.5), (838, 11), (842, 10)], zs, [(530, 19), (770, 18), (842, 17)], 2, 14, "wood_dark", (), 8)]
        out += [self.loft([(832, -37), (846, -37)], [(832, 11), (846, 11)], np.array([832, 846.]), [(832, 19.6), (846, 19)], 9, 12, "steel", (), 5)]
        if self.lod < 2:
            out += [self.loft([(z, 0), (z + 2, 0)], [(z, 15.4), (z + 2, 15.4)], np.array([z, z + 2.]), [(z, 18.7), (z + 2, 18.7)], 1, 13.8, "hole", (), 6) for z in (600, 690, 732, 780)]
        return out

    def magazine(self):
        a, b = np.array([(434, -30), (434, -64), (443, -157)], float), np.array([(505, -30), (504, -58), (511, -143)], float)
        k = self.n(12, 3)
        t = np.linspace(0, 1, k)
        line = lambda p: np.column_stack([np.interp(t, [0, .3, 1], p[:, j]) for j in range(2)])
        out = [edge_loft(line(a), line(b), 13, 3, 3, steps=self.n(3, 1), material="steel"), self.plate([(441, -155), (512, -140), (513, -145), (442, -160)], 28, "steel", bevel=1)]
        for u, v in (((440, -64), (448, -152)), ((486, -60), (492, -145))):
            out.append(self.plate([u, (u[0] + 7, u[1] + 1), (v[0] + 7, v[1] + 1), v], 27.6, "steel", bevel=.8))
        return out

    def trigger(self):
        k = self.n(12, 6)
        return [edge_loft(smooth([(348, -62), (346, -72), (347, -80), (351, -87)], k), smooth([(358, -62), (351, -70), (350.4, -79), (353, -85.4)], k), 3.6, 1.2, 1.2, steps=1, material="steel")]
