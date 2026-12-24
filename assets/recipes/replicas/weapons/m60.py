"""Karabin maszynowy M60: dwójnóg złożony wzdłuż lufy, uchwyt lufy podniesiony na bok, w podajniku krótka taśma z torby na 100 nabojów.

Odczyty z prawego boku (źródło w m60.json), długość 1105 mm. Szerokości są założone i niezweryfikowane."""
import numpy as np
import m16a1
from surface import edge_loft, smooth


class Gun(m16a1.Gun):
    ID, REAR = "m60", 300.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -62, 352), belt=(0, 10, 400))
    SOCKETS = dict(muzzle=(0, 2, 1102), ejection_port=(-28, 5, 360), grip_socket=(0, -108, 300), handguard_socket=(0, -64, 560), magazine_well=(30, -30, 400),
                   sight_rear=(0, 80, 432), sight_front=(0, 80, 985), stock_butt=(0, -45, 2))
    MATERIALS = {**m16a1.Gun.MATERIALS, "belt_link": ((.05, .05, .05), .7, .4), "bag": ((.075, .085, .045), 0., .9)}

    def parts(self):
        return dict(stock=self.stock(), receiver=self.receiver(), barrel=self.barrel(), handguards=self.handguards(), grip=self.grip(), trigger=self.trigger(),
                    bipod=self.bipod(), handle=self.handle(), belt=self.belt(), magazine=self.bag())

    def stock(self):
        zs = self.grid((3, 16, 3), (16, 60, 4), (60, 140, 6))
        low = smooth([(3, 20), (9, -30), (13, -80), (16, -98), (24, -107), (42, -110), (60, -104), (84, -86), (108, -68), (122, -58), (140, -57)], 80)
        low = low[np.argsort(low[:, 0])]
        high = [(3, 40), (10, 43), (20, 42), (60, 34), (90, 27), (140, 30)]
        body = self.loft(low, high, zs, [(3, 14), (20, 19), (60, 21), (110, 26), (140, 27)], 9, 9, "polymer", (.35, .65), 5)
        out = [body, self.plate([(-1, 42), (3, 43), (15, -80), (18, -100), (22, -107), (14, -100), (9, -80)], 33, "steel", bevel=1.5),
               self.plate([(16, 43), (20, 51), (44, 51), (60, 42), (88, 31), (88, 27)], 30, "steel", bevel=1.5)]
        return out

    def receiver(self):
        m = "steel"
        out = [self.plate([(110, 5), (110, -42), (400, -43), (412, -38), (424, -38), (424, 8), (400, 12)], 52, m, bevel=2),
               self.plate([(136, -11), (400, -12), (400, -16), (136, -15)], 56, "worn", bevel=.6), self.plate([(136, -23), (400, -21), (400, -25), (136, -27)], 56, m, bevel=.6)]
        # pokrywa zamka i podajnika
        zs = self.grid((96, 212, 2), (212, 280, 4), (280, 424, 4))
        out.append(self.loft([(96, 0), (424, 0)], [(96, 30), (212, 32), (280, 41), (370, 42), (424, 38)], zs, [(96, 24), (212, 25), (290, 35), (424, 36)], 2, 9, m, (), 5))
        out.append(self.plate([(212, 33), (212, 27), (222, 27), (222, 35), (216, 36)], 54, m, bevel=1))
        out.append(self.plate([(316, 42), (322, 46.5), (360, 47.5), (366, 42)], 30, m, bevel=1.5))
        out.append(self.plate([(318, -2), (420, -2), (420, 14), (318, 14)], 92, m, bevel=2))                     # koryto taśmy
        out.append(self.plate([(326, 14), (410, 14), (404, 32), (330, 32)], 84, m, bevel=3))
        out.append(self.rod([-30, -6, 380], [-46, -6, 384], 5.5, m, 12))
        # celownik ramkowy podniesiony
        out.append(self.plate([(424, 20), (445, 20), (447, 44), (424, 44)], 34, m, bevel=1.5))
        for x in (-8, 8):
            out.append(self.plate([(430, 40), (440, 40), (435, 100), (429, 100)], 3.4, m, x=x, bevel=.7))
        out += [self.plate([(429, 97), (435, 97), (435, 102), (429, 102)], 19, m, bevel=.7), self.plate([(427, 64), (440, 64), (438, 80), (429, 80)], 22, m, bevel=1)]
        # gniazdo spustu i czop trójnogu
        out.append(self.plate([(263, -43), (396, -43), (396, -66), (330, -68), (322, -82), (290, -76), (283, -68), (263, -64)], 30, m, bevel=2))
        out.append(self.strip([(332, -72), (333, -86), (342, -95), (360, -97.5), (380, -96), (389, -88), (391, -66)], 3, 7, m, 28))
        out.append(self.plate([(396, -40), (424, -40), (424, -86), (400, -86), (396, -70)], 24, m, bevel=2))
        out += [self.pin(z, y, r, m, 26, 1.2) for z, y, r in ((407, -34, 5.5), (416, -27, 5), (150, -30, 4), (290, -30, 3))]
        out.append(self.plate([(420, -48), (440, -48), (440, 6), (420, 6)], 46, m, bevel=2))
        return out

    def grip(self):
        rear = smooth([(277, -66), (286, -73), (289, -84), (286, -98), (277, -114), (270, -126), (268, -134), (272, -141)], self.n(24, 8))
        front = smooth([(332, -66), (331, -82), (328, -94), (321, -106), (315, -120), (313, -132), (315, -142), (309, -148)], self.n(24, 8))
        return [edge_loft(rear, front, np.interp(np.linspace(0, 1, len(rear)), [0, .3, 1], [14, 14.5, 17]), 9, 8, self.sides((.3, .7)), self.n(6, 3), material="grip")]

    def trigger(self):
        k = self.n(14, 6)
        return [edge_loft(smooth([(348, -66), (347, -76), (350, -84), (357, -90)], k), smooth([(358, -66), (354, -76), (356, -83), (360, -88)], k), 4, 1.5, 1.5, steps=1, material="steel")]

    def handguards(self):
        """Dolne łoże z żebrami, górna osłona lufy z oknami."""
        zs = self.grid((440, 446, 1), (446, 700, 2), (700, 714, 1))
        out = [self.loft([(440, -58), (446, -64), (706, -64), (714, -62)], [(440, -4), (714, -4)], zs, [(440, 27), (446, 31), (706, 31), (714, 29)], 14, 4, "polymer", (), 6)]
        if self.lod < 2:
            for z in np.arange(480, 690, 12.):
                out.append(self.plate([(z, -20), (z + 5, -20), (z + 5, -56), (z, -56)], 64.5, "polymer", bevel=1))
        out.append(self.plate([(500, -3), (714, -3), (714, 10), (500, 10)], 46, "steel", bevel=3))
        for z in np.arange(500, 710, 19.2 if self.lod < 2 else 38.4):
            out.append(self.loft([(z, 8), (z + 8, 8)], [(z, 26), (z + 8, 26)], np.array([z, z + 8]), [(z, 22), (z + 8, 22)], 2, 14, "steel", (), 6))
        out += [self.plate([(500, 22), (706, 22), (706, 27), (500, 27)], 13, "steel", bevel=1), self.plate([(700, -62), (714, -62), (714, 26), (700, 26)], 44, "steel", bevel=5)]
        return out

    def barrel(self):
        m, y = "steel", 1.5
        out = [self.turn([(0, 430), (13, 430), (13, 500), (12, 502), (11.6, 950), (10.6, 952), (10.6, 1000), (12.6, 1001), (12.6, 1022), (11.4, 1023), (11.6, 1080), (10.8, 1100), (9, 1102), (6, 1102), (6, 1060), (0, 1060)], m, y, 26),
               self.turn([(0, 712), (8, 712), (8, 732), (14.4, 734), (14.4, 884), (10.6, 898), (9.4, 900), (9.4, 952), (7, 955), (0, 955)], m, -31, 24)]
        for z in (822, 873):
            out += [self.turn([(8, z - 8), (14, z - 8), (14, z + 8), (8, z + 8)], m, y, 24), self.plate([(z - 7, -8), (z + 7, -8), (z + 7, -22), (z - 7, -22)], 13, m, bevel=1.2)]
        out.append(self.plate([(815, -44), (831, -44), (831, -58), (815, -58)], 14, m, bevel=1.5))
        for x in (-10.8, 10.8):                                                     # szczeliny tłumika płomienia
            out.append(self.plate([(1034, 2), (1042, 4.5), (1084, 4.5), (1092, 2), (1084, -1.5), (1042, -1.5)], 1.6, "hole", x=x, bevel=.2))
        out.append(self.plate([(957, 11), (978, 79), (986, 83), (995, 78), (996, 11), (989, 11), (989, 57), (985, 61), (980, 57), (966, 16), (966, 11)], 9, m, bevel=1.2))
        out.append(self.plate([(955, 8), (998, 8), (998, 14), (955, 14)], 15, m, bevel=1.5))
        return out

    def bipod(self):
        out = [self.turn([(11, 1000), (16, 1002), (16, 1016), (11, 1018)], "steel", 1.5, 22), self.plate([(996, -8), (1018, -8), (1016, -30), (998, -30)], 40, "steel", bevel=3)]
        for x in (-22, 22):
            out.append(self.plate([(1012, -14), (1012, -36), (850, -42), (846, -36), (846, -18), (850, -14)], 11, "steel", x=x, bevel=2))
            out.append(self.rod([x, -28, 850], [x, -28, 792], 6, "steel", 10))
            out.append(self.plate([(780, -44), (786, -44), (794, -28), (786, -12), (780, -12)], 26, "steel", x=x, bevel=1.5))
            if self.lod < 2:
                out += [self.pin(z, -28, 5.2, "hole", 6, .2, x=x) for z in np.arange(866, 1004, 17.)]
        return out

    def handle(self):
        """Uchwyt do przenoszenia lufy, odchylony na lewo."""
        out = [self.rod([6, 34, 486], [30, 34, 560], 4.2, "steel", 10), self.rod([30, 34, 560], [58, 62, 566], 4.2, "steel", 10), self.rod([58, 62, 566], [60, 64, 556], 4.2, "steel", 10),
               self.rod([60, 64, 558], [60, 64, 462], 8, "polymer", 12), self.plate([(482, 22), (502, 22), (502, 38), (482, 38)], 20, "steel", bevel=2)]
        return out

    def belt(self):
        """Naboje 7,62 od podajnika łukiem do torby po lewej stronie."""
        out, count = [], 14 if self.lod < 2 else 11
        for k in range(count):
            t = k/(count - 1)
            x, y = 26 + 52*np.sin(t*np.pi*.62), 17 - 74*t**1.7
            for profile, material in (([(0, 352), (5.9, 352), (5.7, 393), (4.2, 398), (4.2, 403), (0, 403)], "case"), ([(0, 402), (3.8, 402), (3, 414), (1, 422), (0, 422)], "bullet")):
                mesh = self.turn(profile if self.lod < 2 else profile[1:-1:2] + [profile[-1]] if False else profile, material, y, 10 if self.lod < 2 else 12)
                mesh.vertices[:, 0] += x
                out.append(mesh)
            if self.lod < 2:
                link = self.turn([(5.4, 366), (6.9, 366), (6.9, 384), (5.4, 384)], "belt_link", y, 10)
                link.vertices[:, 0] += x
                out.append(link)
        return out

    def bag(self):
        """Bawełniana torba na taśmę 100 nabojów."""
        zs = self.grid((338, 346, 1), (346, 432, 2), (432, 440, 1))
        body = self.loft([(338, -142), (440, -142)], [(338, -48), (440, -48)], zs, [(338, 24), (346, 27), (432, 27), (440, 24)], 12, 8, "bag", (), 4)
        body.vertices[:, 0] += 64
        flap = self.plate([(336, -46), (442, -46), (442, -76), (336, -76)], 58, "bag", x=64, bevel=3)
        return [body, flap]
