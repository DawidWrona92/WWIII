"""PKM: karabin maszynowy z dwójnogiem złożonym wzdłuż komory gazowej, chwytem na lufie i skrzynką na 100 nabojów pod korpusem.

Odczyty z lewego boku PKMS (źródło w pkm.json), 1,92 mm na piksel, długość 1160 mm. Szerokości i skrzynka z proporcji zdjęcia PKM, niezweryfikowane."""
import numpy as np
import m16a1
from su_common import MATERIALS
from surface import edge_loft, smooth


class Gun(m16a1.Gun):
    ID, REAR = "pkm", 252.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -46, 348), belt=(0, 0, 520))
    SOCKETS = dict(muzzle=(0, 0, 1163), ejection_port=(28, 0, 470), grip_socket=(0, -86, 306), handguard_socket=(0, -60, 560), magazine_well=(0, -60, 530), sight_rear=(0, 68, 396), sight_front=(0, 64, 1090), stock_butt=(0, -40, 8))
    MATERIALS = MATERIALS

    def parts(self):
        return dict(stock=self.stock(), receiver=self.receiver(), grip=self.grip(), trigger=self.trigger(), barrel=self.barrel(), handle=self.handle(), bipod=self.bipod(), belt=self.belt(), magazine=self.box())

    def frame(self, outline, hole, half, material, bevel=5):
        """Kolba szkieletowa: obrys z otworem, zszyta z czterech kawałków wzdłuż pierścienia."""
        a, b = smooth(outline + outline[:1], self.n(64, 28)), smooth(hole + hole[:1], self.n(64, 28))
        return [edge_loft(b, a, half, bevel, bevel, steps=self.n(5, 2), material=material)]

    def stock(self):
        out = self.frame([(6, 14), (24, 20), (100, 20), (184, 20), (204, 10), (206, -18), (198, -40), (188, -68), (180, -86), (166, -88), (150, -76), (128, -70), (90, -70), (66, -84), (46, -92), (34, -88), (26, -50)],
                         [(67, -8), (80, -4), (110, -4), (150, -4), (162, -8), (165, -18), (160, -28), (152, -36), (130, -38), (110, -38), (90, -38), (76, -38), (67, -32), (65, -26), (64, -20), (64, -16), (65, -12)], 15, "wood")
        zs = self.grid((196, 256, 4))
        return out + [self.loft([(196, -40), (256, -40)], [(196, 9), (256, 6)], zs, [(196, 15), (256, 14)], 6, 6, "wood", (), 4), self.plate([(0, 18), (12, 26), (22, 34), (30, 24), (28, 10), (10, 8)], 26, "steel", bevel=2),
                      self.plate([(-1, 16), (5, 16), (34, -86), (30, -90)], 28, "steel", bevel=1.2)]

    def receiver(self):
        m = "steel"
        out = [self.plate([(252, 26), (252, -36), (262, -42), (560, -42), (640, -30), (640, 14), (560, 16), (440, 22), (300, 22)], 46, m, bevel=3)]
        zs = self.grid((254, 272, 4), (272, 430, 5), (430, 556, 5))
        out += [self.loft([(254, 10), (556, 10)], [(254, 28), (264, 38), (276, 42), (430, 42), (440, 50), (548, 48), (556, 40)], zs, [(254, 18), (270, 22), (430, 23), (445, 29), (556, 29)], 2, 9, m, (), 5)]
        out += [self.plate([(300 + k*0, y), (540, y), (540, y - 3), (300, y - 3)], 47.4, "worn" if k == 0 else m, bevel=.8) for k, y in enumerate((-8, -26))]
        # podajnik taśmy z okienkami i pokrywą
        out += [self.plate([(452, -2), (548, -2), (548, 34), (452, 34)], 78, m, bevel=3), self.plate([(460, 34), (544, 34), (540, 62), (468, 62)], 50, m, bevel=5)]
        # celownik ramkowy
        out += [self.plate([(316, 42), (330, 52), (386, 54), (386, 42)], 20, m, bevel=2), self.plate([(330, 54), (392, 58), (400, 72), (394, 72), (386, 63), (330, 60)], 13, m, bevel=1), self.rod([-13, 60, 378], [13, 60, 378], 4, m, 10)]
        out += [self.strip([(338, -44), (342, -62), (354, -75), (372, -77), (390, -66), (396, -44)], 3, 7, m, 26), self.plate([(390, -40), (440, -40), (430, -56), (396, -56)], 22, m, bevel=2)]
        out += [self.rod([-24, -2, 420], [-46, -2, 418], 6, m, 12)] + [self.pin(z, y, r, m, 23.4, 1) for z, y, r in ((270, -18, 4), (330, -32, 3), (420, -32, 3.4), (600, -10, 5), (620, 0, 4))]
        # komora gazowa pod lufą
        return out + [self.plate([(636, 8), (706, -6), (706, -42), (650, -44), (630, -36)], 30, m, bevel=5), self.turn([(0, 700), (9, 700), (9, 822), (0, 822)], m, -23, 16),
                      self.turn([(0, 816), (13, 816), (13, 834), (11, 836), (11, 876), (13, 878), (13, 908), (8, 914), (0, 914)], m, -24, 18)]

    def grip(self):
        k = self.n(16, 6)
        rear, front = smooth([(287, -44), (289, -66), (288, -96), (285, -118), (290, -126)], k), smooth([(334, -44), (329, -58), (326, -84), (325, -110), (326, -128)], k)
        return [edge_loft(rear, front, 15, 9, 9, self.sides((.35, .65)), self.n(6, 3), material="wood_light")]

    def trigger(self):
        k = self.n(12, 6)
        return [edge_loft(smooth([(344, -42), (344, -54), (348, -64), (356, -70)], k), smooth([(354, -42), (351, -54), (354, -62), (359, -67)], k), 4, 1.5, 1.5, steps=1, material="steel")]

    def barrel(self):
        m = "steel"
        out = [self.turn([(0, 560), (17, 560), (17, 640), (13.5, 644), (12.5, 884), (10.6, 926), (9.2, 1104), (0, 1104)], m, 2, 24), self.turn([(9, 890), (17, 890), (17, 918), (9, 918)], m, 2, 22), self.plate([(892, -6), (916, -6), (912, -34), (896, -34)], 15, m, bevel=2.5)]
        if self.lod < 2:                                                              # podłużne żłobki lufy
            for a in np.linspace(0, 2*np.pi, 9)[:-1]:
                out.append(self.rod([13.2*np.cos(a), 2 + 13.2*np.sin(a), 654], [12.2*np.cos(a), 2 + 12.2*np.sin(a), 874], 1.5, m, 5))
        out += [self.turn([(8, 1066), (12.5, 1066), (12.5, 1100), (8, 1100)], m, 1, 20), self.plate([(1068, 10), (1078, 34), (1084, 62), (1092, 70), (1099, 66), (1100, 12), (1094, 12), (1094, 26), (1088, 32), (1082, 28), (1076, 12)], 9, m, bevel=1.4)]
        out += [self.turn([(5, 1098), (9.4, 1098), (9.6, 1140), (11, 1146), (13, 1160), (13, 1163), (8, 1163), (7, 1120), (0, 1120)], m, 1, 20)]
        return out + [self.plate([(1112, 3), (1136, 3), (1136, -1), (1112, -1)], 19.4, "hole", bevel=.2)]

    def handle(self):
        zs = self.grid((480, 490, 3), (490, 566, 4), (566, 576, 3))
        wood = self.loft([(480, 78), (490, 74), (570, 58), (576, 62)], [(480, 98), (490, 102), (566, 88), (576, 82)], zs, [(480, 9), (490, 13), (566, 13), (576, 9)], 9, 9, "wood_light", (), 6)
        return [wood, self.rod([0, 72, 572], [0, 20, 612], 6, "steel", 10), self.plate([(596, 12), (626, 12), (622, 34), (600, 34)], 22, "steel", bevel=3)]

    def bipod(self):
        out = []
        for x in (-15, 15):
            out += [self.plate([(820, -48), (840, -46), (1136, -56), (1136, -76), (840, -72), (820, -70)], 13, "steel", x=x, bevel=3), self.plate([(1134, -40), (1142, -34), (1146, -64), (1142, -100), (1136, -96)], 24, "steel", x=x, bevel=1.5)]
        return out + [self.plate([(826, -34), (850, -34), (850, -52), (826, -52)], 38, "steel", bevel=3), self.plate([(884, -34), (900, -34), (900, -50), (884, -50)], 12, "steel", bevel=1.5)]

    def belt(self):
        """Naboje 7,62x54R z prawej strony ku skrzynce."""
        out, count = [], 7 if self.lod < 2 else 5
        for k in range(count):
            t = k/(count - 1)
            x, y = -(30 + 24*np.sin(t*np.pi*.6)), 8 - 56*t**1.3
            for prof, mat in (([(0, 466), (7, 466), (7, 468), (6, 469), (5.8, 508), (4.3, 516), (4.3, 520), (0, 520)], "case"), ([(0, 520), (3.9, 520), (3.3, 532), (1, 542), (0, 542)], "bullet")):
                mesh = self.turn(prof, mat, y, 10 if self.lod < 2 else 12)
                mesh.vertices[:, 0] += x
                out.append(mesh)
        return out

    def box(self):
        zs = self.grid((444, 454, 2), (454, 606, 2), (606, 616, 2))
        body = self.loft([(444, -156), (454, -162), (606, -162), (616, -156)], [(444, -50), (616, -50)], zs, [(444, 34), (454, 40), (606, 40), (616, 34)], 12, 6, "od", (), 4)
        lid = self.plate([(440, -48), (620, -48), (620, -66), (440, -66)], 88, "od", bevel=4)
        ribs = [self.plate([(z, -72), (z + 6, -72), (z + 6, -152), (z, -152)], 82.4, "od", bevel=1) for z in ((480, 530, 580) if self.lod < 2 else ())]
        return [body, lid, *ribs, self.plate([(520, -42), (548, -42), (548, -50), (520, -50)], 30, "steel", bevel=1.5)]
