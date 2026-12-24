"""9K111 Fagot: pocisk 9M111 w pojemniku na wyrzutni 9P135 z przyrządem 9Sz119 i trójnogiem.

Odczyty z lewego boku (źródło w fagot.json), 2,19 mm na piksel, pojemnik 1098 mm. Początek układu: ziemia pod osią obrotu. Szerokości niezweryfikowane."""
import numpy as np
import bgm71_tow
from su_common import MATERIALS

Z0, H = 560., 545.                                                                    # oś obrotu na zdjęciu, wysokość osi pojemnika nad ziemią


class Gun(bgm71_tow.Gun):
    ID, REAR = "fagot", 0.
    PARENTS = {}
    PIVOTS = dict(launcher=(0, 300, 0))
    SOCKETS = dict(muzzle=(0, H, 1125 - Z0), sight_rear=(60, H - 160, 300 - Z0))
    MATERIALS = MATERIALS

    def put(self, meshes, x=0.):
        """Odczyty zdjęcia (z od tyłu pojemnika, y od jego osi) -> układ ziemi."""
        for m in meshes:
            m.vertices[:] = m.vertices + [x, H, -Z0]
        return meshes

    def parts(self):
        return dict(launcher=self.launcher(), tripod=self.tripod())

    def tube(self):
        return [self.turn([(0, 4), (66, 4), (74, 8), (74, 26), (68, 28), (68, 44), (71, 46), (71, 54), (66, 58), (66, 330), (62, 340), (62, 610), (60, 640), (58, 860), (64, 960), (66, 1040), (70, 1070), (78, 1080), (78, 1112), (72, 1124), (62, 1126), (0, 1126)], "od", 0, 34),
                self.turn([(0, 1126), (62, 1126.5), (62, 1127.5), (0, 1127.5)], "inside", 0, 30), self.turn([(0, 2), (64, 2), (64, 3.5), (0, 3.5)], "inside", 0, 30)] + [self.turn([(58, z), (68, z), (68, z + 16), (58, z + 16)], "steel", 0, 30) for z in (740, 380)] + [self.plate([(20, -60), (70, -60), (56, -78), (32, -78)], 24, "steel", bevel=4)]

    def launcher(self):
        out = self.put(self.tube())
        # przyrząd naprowadzania: skrzynia z optyką nad pojemnikiem, na wsporniku po lewej
        out += self.put([self.plate([(448, 60), (640, 58), (668, 130), (666, 176), (648, 186), (448, 178)], 150, "od", bevel=9), self.plate([(330, 66), (444, 60), (444, 262), (330, 250)], 120, "od_dark", bevel=8), self.plate([(440, 188), (560, 188), (560, 262), (440, 262)], 80, "od_dark", bevel=8),
                         self.plate([(206, 254), (330, 244), (330, 228), (290, 240), (206, 250)], 74, "polymer", bevel=2)])
        ball = self.turn([(0, -56), (24, -52), (42, -38), (54, -16), (54, 14), (44, 34), (44, 52), (36, 54), (36, 46), (0, 46)], "polymer", 0, 24)
        ball.vertices[:] = ball.vertices + [0, 244, 574]
        glass = self.turn([(0, 46.5), (36, 46.5), (36, 47.5), (0, 47.5)], "glass", 0, 20)
        glass.vertices[:] = glass.vertices + [0, 244, 574]
        out += self.put([ball, glass])
        out += self.put([self.turn([(0, 660), (24, 660), (24, 672), (0, 672)], "glass", 150, 18)], -34)
        # słup, blok elektroniki 9S451 z tyłu, mechanizmy obrotu i podniesienia
        out += self.put([self.plate([(500, 60), (628, 60), (616, -40), (520, -62), (504, -10)], 40, "od", bevel=6)], 84) + self.put([self.plate([(540, -56), (612, -44), (650, -150), (640, -250), (560, -290), (532, -260), (520, -120)], 96, "od", bevel=12)], 30)
        out += self.put([self.plate([(310, -140), (330, -124), (500, -130), (560, -180), (552, -272), (480, -286), (330, -276), (310, -262)], 190, "od", bevel=16), self.plate([(340, -80), (490, -80), (490, -40), (380, -36), (340, -60)], 140, "od_dark", bevel=8)])
        out += self.put([self.turn([(0, 540), (46, 540), (50, 548), (50, 640), (42, 660), (30, 664), (0, 664)], "steel", -198, 24)], 60) + self.put([self.rod([0, -96, 640], [0, -98, 870], 13, "steel", 12), self.rod([0, -96, 760], [0, -98, 876], 20, "polymer", 12)])
        for a, b in (((60, -30, 380), (60, -90, 350)), ((86, -70, 612), (70, -190, 670)), ((92, -110, 470), (80, -250, 560))):
            out += self.put([self.rod(a, b, 8, "polymer", 8)])
        return out + self.put([self.rod([80, -170, 660], [80, -214, 712], 6, "steel", 8), self.rod([80, -214, 700], [104, -214, 712], 13, "polymer", 12)])

    def tripod(self):
        out = [self.column([(0, 210), (78, 210), (86, 220), (86, 246), (70, 256), (70, 290), (0, 290)], "od", 28)]
        for a, reach in ((180., 520.), (38., 480.), (-38., 480.)):
            s, c = np.sin(np.radians(a)), np.cos(np.radians(a))
            p = lambda r, y, o=0.: [s*r + c*o, y, c*r - s*o]
            out += [self.rod(p(40, 230), p(300, 214), 24, "od", 12)] + [self.rod(p(290, 218, o), p(reach, 26, o*1.6), 10, "od", 10) for o in (-22, 22)]
            out += [self.rod(p(reach, 26, -36), p(reach, 26, 36), 11, "od", 10), self.rod(p(reach - 6, 30), p(reach + 24, 4), 12, "od", 8), self.rod(p(292, 216, -30), p(292, 216, 30), 20, "od", 12)]
        return out
