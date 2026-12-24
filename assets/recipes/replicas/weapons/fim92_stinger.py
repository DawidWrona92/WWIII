"""FIM-92A Stinger: rura startowa z włókna, zespół chwytu, celownik i rozłożona antena IFF.

Długość 1524 mm; proporcje ze zdjęcia egzemplarza w gablocie i zdjęć wojskowych (źródła w fim92_stinger.json). Szerokości niezweryfikowane."""
import numpy as np
import m16a1
from surface import edge_loft


class Gun(m16a1.Gun):
    ID, REAR = "fim92_stinger", 1040.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -70, 1105))
    SOCKETS = dict(muzzle=(0, 0, 1524), ejection_port=(0, 0, 0), grip_socket=(0, -112, 1062), handguard_socket=(0, -84, 1300), magazine_well=(0, -90, 1400),
                   sight_rear=(38, 96, 1075), sight_front=(38, 96, 1390), stock_butt=(0, -40, 745))
    MATERIALS = {**m16a1.Gun.MATERIALS, "tube": ((.05, .054, .034), .05, .62), "glass": ((.02, .03, .05), .9, .08)}

    def parts(self):
        return dict(barrel=self.tube(), receiver=self.body(), grip=self.grip(), stock=self.sight(), handguards=self.antenna())

    def tube(self):
        prof = [(0, 0), (62, 0), (67, 6), (67, 22), (60, 30), (44, 40), (40, 52), (38, 130), (38, 290), (41, 292), (41, 308), (38, 310), (38, 1090), (41, 1094), (41, 1430), (44, 1434), (45, 1500), (43, 1522), (39, 1524), (0, 1518)]
        return [self.turn(prof, "tube", 0, 28), self.rod([-20, -36, 110], [-20, -52, 112], 9, "steel", 10), self.plate([(112, 34), (330, 34), (330, 41), (112, 41)], 10, "steel", bevel=1.5)]

    def body(self):
        zs = self.grid((1080, 1096, 4), (1096, 1400, 18), (1400, 1416, 4))
        out = [self.loft([(1080, -62), (1100, -78), (1300, -84), (1400, -80), (1416, -66)], [(1080, 34), (1100, 42), (1400, 42), (1416, 36)], zs, [(1080, 30), (1100, 39), (1400, 41), (1416, 34)], 12, 12, "polymer", (.35, .65), 5)]
        if self.lod < 2:
            out += [self.plate([(z, 20), (z + 10, 20), (z + 10, -52), (z, -52)], 84.4, "hole", bevel=.4) for z in np.arange(1200, 1370, 22.)]
        batt = self.turn([(0, 1384), (22, 1384), (24, 1388), (24, 1452), (20, 1458), (0, 1458)], "steel", -88, 20)                 # akumulator z chłodziwem
        return out + [batt, self.plate([(1372, -70), (1400, -70), (1400, -100), (1372, -100)], 38, "polymer", bevel=3)]

    def grip(self):
        rear, front = [(1042, -56), (1044, -72), (1032, -108), (1024, -150)], [(1090, -56), (1086, -74), (1076, -108), (1070, -146)]
        return [edge_loft(rear, front, [16, 16, 16, 17], 10, 9, steps=self.n(6, 3), material="grip"), self.plate([(1030, -30), (1120, -34), (1130, -66), (1034, -62)], 40, "polymer", bevel=4),
                self.strip([(1092, -64), (1096, -90), (1112, -100), (1134, -94), (1140, -70)], 2.6, 8, "steel", 18), self.strip([(1102, -64), (1105, -78), (1112, -86)], 3, 5, "steel", 8)]

    def sight(self):
        """Celownik na zawiasie, po lewej u góry."""
        m, x = "polymer", 34
        return [self.plate([(1090, 36), (1150, 36), (1140, 84), (1100, 84)], 16, m, x=x, bevel=2), self.plate([(1084, 80), (1392, 80), (1392, 92), (1084, 92)], 20, m, x=x, bevel=2),
                self.plate([(1076, 88), (1098, 88), (1098, 132), (1076, 132)], 40, m, x=x, bevel=3), self.plate([(1382, 88), (1392, 88), (1392, 130), (1382, 130)], 42, m, x=x, bevel=2),
                self.plate([(1380.5, 97), (1393.5, 97), (1393.5, 122), (1380.5, 122)], 26, "glass", x=x, bevel=.5)]

    def antenna(self):
        """Antena IFF: dwa ażurowe skrzydła po prawej, rozłożone jak do strzału."""
        out = [self.plate([(1210, 30), (1244, 30), (1244, 56), (1210, 56)], 60, "polymer", x=-46, bevel=3)]
        def fence(x0, x1, z0, z1, y0, y1):
            rows = [self.rod([x0, y, z0], [x1, y, z1], 3.2, "steel", 6) for y in (y0, y1)] + [self.rod([x0, (y0 + y1)/2, z0], [x1, (y0 + y1)/2, z1], 2.4, "steel", 6)]
            for t in np.linspace(0, 1, 9 if self.lod < 2 else 6):
                a = [x0 + (x1 - x0)*t, y0, z0 + (z1 - z0)*t]
                rows.append(self.rod(a, [a[0], y1, a[2]], 3.2, "steel", 6))
            return rows
        return out + fence(-62, -190, 1226, 1190, 2, 158) + fence(-190, -262, 1190, 1270, 2, 158)
