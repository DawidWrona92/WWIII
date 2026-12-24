"""M47 Dragon: wyrzutnia rurowa z tylnym amortyzatorem z pianki i celownikiem dziennym w piankowych osłonach. Dwójnóg złożony pod rurą.

Długość wyrzutni 1154 mm; proporcje ze zdjęć wojskowych (źródła w m47_dragon.json). Szerokości i położenie uchwytu niezweryfikowane:
prawdziwy spust jest na celowniku, tutaj uchwyt schodzi pod rurę, żeby pasował do wspólnych klipów piechoty."""
import numpy as np
import m16a1
from surface import edge_loft


class Gun(m16a1.Gun):
    ID, REAR = "m47_dragon", 700.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -84, 770))
    SOCKETS = dict(muzzle=(0, 0, 1154), ejection_port=(0, 0, 0), grip_socket=(0, -118, 718), handguard_socket=(0, -67, 990), magazine_well=(0, -64, 850),
                   sight_rear=(62, 96, 660), sight_front=(62, 96, 930), stock_butt=(0, -66, 400))
    MATERIALS = {**m16a1.Gun.MATERIALS, "tube": ((.043, .047, .03), .1, .7), "foam": ((.028, .029, .03), 0., .97), "yellow": ((.5, .34, .03), 0., .6), "glass": ((.02, .03, .05), .9, .08)}

    def parts(self):
        return dict(barrel=self.tube(), stock=self.cap(), receiver=self.tracker(), grip=self.grip(), handguards=self.bipod())

    def tube(self):
        out = [self.turn([(0, 130), (64, 130), (64, 1078)], "tube", 0, 32), self.turn([(64, 1078), (64.6, 1079), (64.6, 1101), (64, 1102)], "yellow", 0, 32),
               self.turn([(64, 1102), (64, 1150), (62, 1154), (58, 1154), (58, 1000), (0, 1000)], "tube", 0, 32)]
        for z in (260, 585):
            out.append(self.turn([(64, z), (67, z), (67, z + 14), (64, z + 14)], "steel", 0, 32))
        out.append(self.plate([(262, 62), (600, 62), (600, 70), (262, 70)], 22, "steel", bevel=1.5))
        return out

    def cap(self):
        return [self.turn([(0, 0), (92, 0), (106, 8), (144, 92), (146, 118), (142, 142), (100, 196), (76, 214), (64, 214)], "foam", 0, 36)]

    def tracker(self):
        out = [self.plate([(640, 60), (900, 60), (900, 84), (640, 84)], 46, "steel", x=30, bevel=2)]
        def ring(profile, material="foam", x=62., y=96., n=26):
            m = self.turn(profile, material, y, n)
            m.vertices[:, 0] += x
            return m
        out += [ring([(0, 632), (22, 632), (25, 640), (25, 668), (40, 676), (40, 930), (0, 930)], "tube"),
                ring([(38, 684), (58, 684), (66, 696), (66, 716), (58, 728), (38, 728)]), ring([(38, 846), (60, 846), (67, 858), (67, 888), (60, 900), (38, 900)]),
                ring([(38, 900), (54, 902), (56, 962), (50, 972), (0, 972)]), ring([(0, 972.4), (22, 972.4), (22, 973.5), (0, 973.5)], "glass", 78, 104, 18), ring([(0, 972.4), (15, 972.4), (15, 973.5), (0, 973.5)], "glass", 34, 86, 16),
                ring([(0, 626), (19, 626), (22, 632), (0, 632)], "foam"), self.plate([(740, 74), (830, 74), (830, 126), (740, 126)], 58, "steel", x=2, bevel=6)]
        return out

    def grip(self):
        rear, front = [(700, -60), (700, -74), (688, -110), (682, -150)], [(742, -60), (738, -74), (728, -110), (724, -146)]
        out = [edge_loft(rear, front, [15, 15, 15, 16], 9, 8, steps=self.n(6, 3), material="grip"), self.plate([(660, -62), (800, -62), (800, -76), (660, -76)], 34, "steel", bevel=2)]
        return out + [self.strip([(748, -76), (752, -98), (766, -106), (786, -100), (792, -76)], 2.4, 7, "steel", 18), self.strip([(758, -76), (762, -88), (770, -95)], 3, 5, "steel", 8)]

    def bipod(self):
        out = [self.turn([(64, 1112), (69, 1112), (69, 1130), (64, 1130)], "steel", 0, 32), self.plate([(1090, -64), (1134, -64), (1134, -90), (1090, -90)], 50, "steel", bevel=3)]
        for x in (-20, 20):
            out += [self.rod([x, -80, 1100], [x*1.2, -86, 830], 8, "steel", 10), self.rod([x*1.2, -86, 830], [x*1.2, -86, 800], 11, "steel", 10)]
        return out
