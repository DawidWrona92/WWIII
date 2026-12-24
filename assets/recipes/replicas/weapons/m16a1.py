"""M16A1 (Colt 603) z magazynkiem 30-nabojowym: bezpiecznik włączony, osłona okna zamknięta.

Odczyty z trzech zdjęć (źródła i skala w m16a1.json): z od stopki, y od osi lufy. Długość 986 mm. Szerokości bez zdjęcia z góry
są założone z opisów; w karcie mają status „niezweryfikowany”.
"""
import numpy as np
from build import Builder
from replica_weapon import rings_mesh
from surface import edge_loft, shell, smooth


class Gun(Builder):
    ID, REAR = "m16a1", 256.
    PARENTS = {"rounds": "magazine"}
    PIVOTS = dict(magazine=(0, -14, 408), rounds=(0, -14, 408), trigger=(0, -38, 333), charging_handle=(0, 20, 272), selector=(0, -31, 304))
    SOCKETS = dict(muzzle=(0, 0, 986), ejection_port=(-16, 8, 400), grip_socket=(0, -82, 284), handguard_socket=(0, -30, 600),
                   magazine_well=(0, -40, 408), sight_rear=(0, 66, 312), sight_front=(0, 64, 809), stock_butt=(0, -45, 0))
    MATERIALS = dict(steel=((.026, .027, .029), .55, .46), alloy=((.043, .045, .048), .35, .5), polymer=((.014, .014, .015), 0., .4),
                     grip=((.012, .012, .013), 0., .62), hole=((.003, .003, .003), 0., .95), magazine=((.085, .087, .088), .55, .42),
                     worn=((.16, .16, .16), .8, .35), case=((.36, .2, .06), .85, .3), bullet=((.42, .17, .075), .9, .35))

    def parts(self):
        return dict(stock=self.stock(), receiver=self.lower() + self.upper(), barrel=self.barrel(), handguards=self.handguards(), grip=self.grip(),
                    magazine=self.magazine(), rounds=self.rounds(), trigger=self.trigger(), selector=self.selector(), charging_handle=self.charging())

    def stock(self):
        zs = self.grid((3, 14, 4), (14, 40, 3), (40, 200, 8), (200, 256, 4))
        low = smooth([(3, -103), (7, -107.5), (13, -109), (30, -104), (100, -80), (150, -61), (200, -45), (236, -37), (256, -33)], 70)
        high = [(3, 7), (6, 12), (11, 14.8), (30, 15.6), (254, 16.6)]
        body = self.loft(low, high, zs, [(3, 16), (12, 18.5), (60, 19), (180, 18), (254, 17.5)], 13, 13, "polymer", (.3, .7), 7)
        plate = edge_loft([(0, -98), (3.2, -103)], [(0, 3), (3.2, 8)], [13.5, 15.5], 11, 11, steps=self.n(6, 2), material="steel")
        out = [body, plate]
        if self.lod < 2:
            out += [self.rod([0, -96, 46], [0, -106, 54], 5, "steel"), self.strip([(52, -104), (40, -106), (28, -116), (40, -122), (53, -112), (52, -104)], 3, 3, "steel", 26)]
            out += [self.plate([(-.6, y), (0.6, y), (.6, y + 3), (-.6, y + 3)], 23, "steel", bevel=.3) for y in np.arange(-90, 0, 7.)]
        return out

    def lower(self):
        m = "alloy"
        body = [(256, -8), (443, -11), (443, -46), (372, -46.5), (327, -46.5), (311, -47.5), (279, -46), (275, -39), (267, -34), (256, -33)]
        out = [self.plate(body, 22, m, bevel=1.6)]
        # gniazdo magazynka z kołnierzem, wzmocnieniem i pochyłym dołem
        out.append(self.plate([(384, -21), (443, -21), (443.5, -62), (371, -76), (374, -52), (384, -49)], 27.5, m, bevel=2))
        out.append(self.plate([(369, -73.5), (443, -59.5), (444.5, -64), (371, -78)], 30.5, m, bevel=1.4))
        # wieża tuby bufora i tylny kabłąk przy chwycie
        out.append(self.turn([(0, 255), (17, 255), (17.4, 257), (17.4, 268), (16, 272), (0, 272)], m, 0, 30))
        out.append(self.plate([(256, -33), (256, 0), (275, -6), (292, -11), (292, -30)], 25, m, bevel=2.5))
        out.append(self.plate([(311, -45), (326, -45), (320.5, -52), (318.5, -60), (320, -69), (327, -77), (327, -81), (313, -80), (311, -76)], 15, m, bevel=1.5))
        out.append(self.plate([(366, -45), (384, -45), (376, -76), (369, -78), (366.5, -74), (371, -64), (371, -55)], 15, m, bevel=1.2))
        out.append(self.plate([(320, -78), (372, -76.5), (372, -79.6), (320, -81)], 11, m, bevel=.8))
        # obramowanie i przycisk zatrzasku magazynka po prawej, zwalniacz zamka i dźwignia po lewej
        out.append(self.plate([(360, -17), (383, -17), (387, -22), (387, -50), (381, -52), (377, -45), (360, -45), (360, -41), (377, -40), (379, -38),
                               (379, -23), (360, -22)], 3, m, x=-12.6, bevel=.8))
        out.append(self.pin(368.5, -31.5, 5, "steel", 1.6, .8, x=-12.4))
        out.append(self.plate([(352, -27), (358, -23), (371, -25), (376, -29), (373, -34), (358, -33)], 2.4, "steel", x=13, bevel=.7))
        out.append(self.plate([(354, 2), (356, 5.5), (360, 5.5), (362, 2), (361.5, -8), (360, -19), (356, -19), (354.5, -8)], 3.4, "steel", x=14.2, bevel=.9))
        for z, y, r in ((284, -20, 5), (448, -20, 5.4), (304, -31, 4.6), (333, -37, 2.2), (355.5, -28.5, 2.2)):
            out.append(self.pin(z, y, r, "steel", 11.4 if z != 448 else 12.6, .9))
        out.append(self.plate([(440, -12), (450, -12), (454.5, -17), (454.5, -23), (450, -27.5), (443, -27)], 21, m, bevel=1.4))
        return out

    def upper(self):
        m, out = "alloy", []
        # tuleja komory: przekrój okrągły na dole ścięty do płaszczyzny podziału
        zs = self.grid((257, 262, 1), (262, 456, 4))
        half = [(257, 14.6), (456, 15.4)]
        out.append(self.loft([(257, -7.5), (292, -11.6), (456, -11.6)], [(257, 17), (456, 17)], zs, half, 2.5, 13.8, m, (), 10))
        out.append(self.plate([(268, 12), (456, 12), (456, 24), (448, 27.5), (300, 27.5), (283, 27), (272, 20)], 15, m, bevel=2))
        # uchwyt transportowy: środek niżej niż boki, więc z góry widać rowek celowniczy
        back = [(281, 25), (289, 38), (300, 59), (305, 65), (311, 68.4), (319, 68.6), (350, 66.5), (400, 62.6), (438, 58.8), (445, 57), (450, 52.5), (453, 47),
                (454.6, 39), (454.6, 24), (448, 24), (450.4, 34), (450.4, 41), (447.6, 47), (441, 51), (336, 51.4), (329, 49.6)]
        middle = [(281, 25), (289, 38), (300, 56), (306, 60.5), (318, 61.4), (350, 60.4), (400, 57.6), (441, 54.4), (447.6, 50.4), (451, 45), (453, 39), (453, 24), (448, 24),
                  (450.4, 34), (450.4, 41), (447.6, 47), (441, 51), (336, 51.4), (329, 49.6), (323, 44), (318, 35), (317, 25)]
        out.append(self.plate(middle, 12.5, m, bevel=1.2))
        side = back + [(323, 47), (296, 46.5), (291, 42), (291, 36), (296, 31), (318, 31), (317, 25)]
        for x in (-7, 7):
            out.append(self.plate(side, 3.6, m, x=x, bevel=1.2))
        # celownik: tarcza poprawki z prawej, przeziernik
        out.append(self.pin(312, 58.5, 8.4, "steel", 1.4, .8, x=-8.6))
        out.append(self.pin(312, 58.5, 2.6, "steel", 2.6, .6, x=-8.6))
        out.append(self.plate([(309, 58), (315, 58), (314.4, 67.4), (312, 69.6), (309.6, 67.4)], 9, "steel", bevel=1))
        # dosyłacz zamka po prawej, z przyciskiem
        a, b = np.array([-13.5, 5, 340.]), np.array([-20, 6.5, 268.])
        out.append(self.rod(a, b, 8.6, m, 18))
        out.append(self.rod(b, b + (b - a)*.09, 6.6, "steel", 16))
        out.append(self.rod(b + (b - a)*.09, b + (b - a)*.15, 8, "steel", 16))
        # okno wyrzutowe z zamkniętą osłoną
        out.append(self.plate([(357, -8), (445, -8), (445, 18.5), (357, 18.5)], 3, m, x=-14.4, bevel=1.2))
        out.append(self.plate([(361, -5), (441, -5), (441, 13.5), (361, 13.5)], 2.6, "steel", x=-15.8, bevel=.9))
        if self.lod < 2:
            out += [self.plate([(364, 1), (394, 1), (394, 10.5), (364, 10.5)], 1.4, "steel", x=-17, bevel=.5), self.plate([(408, 1), (438, 1), (438, 10.5), (408, 10.5)], 1.4, "steel", x=-17, bevel=.5)]
        out.append(self.rod([-16.4, -7, 358], [-16.4, -7, 444], 1.9, "steel", 8))
        out.append(self.plate([(376, 14), (380, 21), (396, 21), (400, 14)], 3, m, x=13, bevel=1))
        return out

    def charging(self):
        return [self.plate([(262, 18.5), (264, 29), (268, 33), (274, 33), (279, 28), (284, 26), (286, 18.5)], 40, "steel", bevel=2.2), self.plate([(270, 17), (330, 17), (330, 22), (270, 22)], 9, "steel", bevel=.6),
                self.plate([(259, 20), (264, 28), (276, 28), (282, 21)], 7, "steel", x=17, bevel=1.6)]

    def grip(self):
        rear = smooth([(279, -46), (277.6, -54), (276.6, -62), (269.5, -72), (256, -91.5), (241.5, -111), (228, -127), (222.8, -134.5), (224, -139.5)], self.n(26, 8))
        front = smooth([(311, -46), (311.8, -60), (311, -74), (304, -87), (296, -103), (287, -121), (279.5, -135), (278, -144), (273, -149)], self.n(26, 8))
        half = np.interp(np.linspace(0, 1, len(rear)), [0, .2, .45, 1], [11, 11.5, 14, 14.5])
        out = [edge_loft(rear, front, half, 9, 8, self.sides((.3, .7)), self.n(7, 3), material="grip")]
        out.append(self.pin(269, -142, 6.4, "grip", 12.5, 1))
        return out

    def trigger(self):
        outside = [(343, -44), (337.5, -52), (335, -60), (335.6, -68), (338.4, -75.5)]
        inside = [(332, -44), (330.4, -52), (330.4, -60), (332.4, -69), (337, -76.4)]
        k = self.n(16, 6)
        return [edge_loft(smooth(inside, k), smooth(outside, k), 3.6, 1.4, 1.4, steps=self.n(3, 1), material="steel")]

    def selector(self):
        return [self.pin(304, -31, 6, "steel", 1.2, .8, x=12), self.plate([(299, -28.5), (321, -29), (324, -31), (321, -33), (299, -33.5)], 3, "steel", x=14, bevel=1)]

    def handguards(self):
        """Dwie połówki o zaokrąglonym trójkątnym przekroju, zwężane do przodu, z żebrami u góry i otworami u dołu."""
        zs = self.grid((479, 484, 3), (484, 500, 2), (500, 740, 46), (740, 770, 4), (770, 776, 2))
        high = np.interp(zs, [479, 482, 486, 500, 700, 770, 776], [25, 29, 30.4, 30, 25, 22.4, 20.5])
        low = np.interp(zs, [479, 482, 488, 500, 700, 770, 776], [-26, -31, -34.8, -34.6, -23.6, -18.6, -16.5])
        wide = np.interp(zs, [479, 482, 488, 500, 700, 770, 776], [25, 30, 32.5, 32.5, 26, 23.4, 21])
        n = self.n(44, 14)
        a = 2*np.pi*np.arange(n)/n
        rings = []
        for z, t, b, w in zip(zs, high, low, wide):
            y = np.sin(a)
            shape = np.sign(np.cos(a))*abs(np.cos(a))**.82                         # trójkąt zaokrąglony: szeroki nisko, wąski u góry
            x = w*shape*np.interp(y, [-1, -.55, 0, .6, 1], [.9, 1.04, .98, .84, .8])
            v = np.where(y > 0, t*abs(y)**.9, b*abs(y)**.72)
            rib = 1.5*(.5 - .5*np.cos((z - 508)/21*2*np.pi)) if 508 < z < 760 and self.lod < 2 else 0
            v = v - rib*np.clip(y - .55, 0, 1)/.45
            rings.append(np.column_stack([x, v, np.full(n, z)]))
        out = [rings_mesh(rings, "polymer")]
        for z in np.arange(624, 766, 25.):                                         # otwory wentylacyjne przy dolnych krawędziach
            y, w = np.interp(z, zs, low)*.8, np.interp(z, zs, wide)*.80
            for s in (-1, 1):
                out.append(self.rod([s*w, y, z - 7], [s*w, y + 1, z + 7], 2.6, "hole", 8))
        ring = [(0, 455), (20, 455), (21, 458)] + [(r, z) for k in np.arange(460, 476, 4.) for r, z in ((21.2, k), (20.2, k + 1), (20.2, k + 2.4), (21.2, k + 3.4))] + [(22, 477), (22, 481), (0, 481)]
        return out + [self.turn(ring if self.lod < 2 else [(0, 455), (21, 456), (21.4, 481), (0, 481)], "steel", 0, 30),
                      self.turn([(0, 774), (20, 774), (20, 778.5), (0, 778.5)], "steel", 0, 26)]

    def barrel(self):
        m, out = "steel", []
        out.append(self.turn([(0, 470), (8.6, 470), (8.6, 780), (7.5, 781), (7.5, 936), (8.8, 937), (8.8, 940), (0, 940)], m, 0, 24))
        out.append(self.turn([(7, 782), (10.2, 782), (10.2, 796), (7, 796)], m, 0, 22))
        out.append(self.turn([(7, 812), (10.2, 812), (10.2, 824), (7, 824)], m, 0, 22))
        # podstawa muszki: trójkąt z oknem, uchwyt bagnetu, przelotka paska
        frame = [(777, 21), (780, 29), (790, 45), (801, 60.5), (805, 64), (810, 65), (814, 62.5), (816.5, 52), (819, 35), (822.5, 12), (823, 5), (782, 5), (780, 18),
                 (812.6, 20), (812.6, 34), (808, 37), (806, 43), (803, 47.5), (800, 46), (797, 42), (786.5, 25.5), (786, 21)]
        out.append(self.plate(frame, 9.5, m, bevel=1.2))
        for x in (-6, 6):
            out.append(self.plate([(800, 50), (802.4, 58.4), (806, 63.6), (810.4, 65), (814, 62), (816.6, 50)], 3.2, m, x=x, bevel=1))
        out.append(self.rod([0, 48, 808.5], [0, 62, 808.5], 1.2, m, 8))
        out.append(self.plate([(812, -6), (822, -6), (823, -11), (830.5, -12), (830.5, -19.5), (820, -20), (818, -23), (812.5, -23)], 10, m, bevel=1.2))
        out.append(self.plate([(780, -7), (790, -7), (787, -14), (783, -20.5), (779, -20.5), (778, -15)], 7, m, bevel=1.2))
        out += [self.turn([(0, 740), (2.6, 740), (2.6, 800), (0, 800)], m, 14.5, 10), self.flash_hider()]
        return out

    def flash_hider(self):
        """Klatkowy tłumik płomienia: tuleja z sześcioma podłużnymi szczelinami."""
        n = 24 if self.lod < 2 else 12
        step = n//6
        a = 2*np.pi*(np.arange(n) + .5)/n
        ring = np.column_stack([np.cos(a), np.sin(a)])
        outside = [(938, 10.2), (940, 11), (959, 11), (961, 10.8), (980, 10.8), (984.5, 10.6), (986, 9.4)]
        inside = [(938, 6), (940, 6), (959, 6), (961, 7.6), (980, 7.6), (984.5, 7.6), (986, 7.8)]
        grid = lambda rows: np.array([np.column_stack([ring*r, np.full(n, z)]) for z, r in rows])
        keep = np.ones((len(outside) - 1, n), bool)
        for k in range(6):
            keep[3, [(k*step + i) % n for i in range(max(1, step//2))]] = False
        return shell(grid(outside), grid(inside), keep, wrap=True, material="steel")

    def magazine(self):
        rear = [(376, -13), (376, -40), (376.4, -78), (378, -92), (381, -110), (386, -130), (391.4, -150), (397, -169), (402, -184)]
        front = [(441, -13), (441, -40), (440.6, -72), (440.8, -88), (442, -102), (445.4, -122), (450, -142), (455, -159), (459, -171)]
        k = self.n(26, 7)
        a, b = smooth(rear, k), smooth(front, k)
        centres, wide = np.array([.2, .47, .74]), .035

        def press(z, y):
            """Trzy podłużne przetłoczenia na boku."""
            p = np.column_stack([np.atleast_1d(z), np.atleast_1d(y)])
            line = b - a
            size = np.linalg.norm(line, axis=1)
            i = (abs((p[:, None, 0] - a[:, 0])*line[:, 1] - (p[:, None, 1] - a[:, 1])*line[:, 0])/size).argmin(1)
            share = ((p - a[i])*line[i]).sum(1)/size[i]**2
            return 1.5*np.clip(1.8*(1 - abs(share[:, None] - centres)/wide), 0, 1).max(1)
        rows = np.sort(np.concatenate([centres + d for d in (-.036, -.018, 0, .018, .036)])) if self.lod == 0 else np.sort(np.concatenate([centres - .036, centres, centres + .036]))
        body = edge_loft(a, b, 11.2, 3.2, 3.2, rows if self.lod < 2 else (), self.n(4, 1), press if self.lod < 2 else None, "magazine")
        d = np.array([.34, -.94])*4
        base = edge_loft([a[-1] - d*.2 - [1, 0], a[-1] + d - [1, 0]], [b[-1] - d*.2 + [1.4, 0], b[-1] + d + [1.4, 0]], 12.2, 3, 3, steps=self.n(3, 1), material="magazine")
        return [body, base]

    def rounds(self):
        out = []
        for x, y in ((3.4, -10.5), (-3.4, -15))[:1 if self.lod == 2 else 2]:
            out.append(self.shifted([(0, 379), (4.7, 379), (4.7, 380.2), (4.2, 380.8), (4.8, 382), (4.5, 415), (3.2, 418), (3.2, 423.5), (0, 423.5)], x, y, "case"))
            out.append(self.shifted([(0, 423), (2.8, 423), (2.7, 428), (1.8, 433), (.5, 436), (0, 436.2)], x, y, "bullet"))
        return out

    def shifted(self, profile, x, y, material):
        mesh = self.turn(profile, material, y, 14)
        mesh.vertices[:, 0] += x
        return mesh
