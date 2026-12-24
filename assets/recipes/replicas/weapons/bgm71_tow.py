"""BGM-71 TOW na trójnogu M151: rura startowa, zespół obrotowy, celownik dzienny i nocny AN/TAS-4, blok naprowadzania na ziemi.

Odczyty z rysunku bocznego (źródło w bgm71_tow.json), 4,65 mm na piksel, skala z rury z pociskiem 2210 mm. Początek układu: ziemia pod osią obrotu.
Szerokości, celownik nocny i blok naprowadzania z proporcji zdjęć, niezweryfikowane."""
import numpy as np
import m16a1

K, H = 4.65, 1079.                                                                    # mm na piksel, wysokość osi rury
Z = lambda px: (388 - px)*K
Y = lambda py: (287 - py)*K


class Gun(m16a1.Gun):
    ID, REAR = "bgm71_tow", 0.
    PARENTS = {}
    PIVOTS = dict(launcher=(0, 850, 0))
    SOCKETS = dict(muzzle=(-70, H, Z(5)), sight_rear=(95, H, Z(480)))
    MATERIALS = {**m16a1.Gun.MATERIALS, "od": ((.046, .052, .03), .1, .68), "glass": ((.02, .03, .05), .9, .08), "inside": ((.012, .012, .012), 0., .95)}

    def parts(self):
        return dict(launcher=self.launcher(), tripod=self.tripod(), guidance=self.guidance())

    def at(self, x, meshes):
        for m in meshes:
            m.vertices[:, 0] += x
        return meshes

    def launcher(self):
        out = self.at(-70, [self.turn([(0, Z(382)), (84, Z(382)), (88, Z(378)), (88, Z(300)), (107, Z(283)), (107, Z(262)), (81, Z(252)), (79, Z(14)), (90, Z(13)), (90, Z(5)), (76, Z(5)), (76, Z(200))], "od", H, 36),
                            self.turn([(76, Z(200)), (0, Z(200))], "inside", H, 36), self.plate([(Z(376), 1165), (Z(300), 1165), (Z(290), 1185), (Z(376), 1185)], 60, "od", bevel=3)])
        for z in (Z(345), Z(310)):
            out += self.at(-70, [self.turn([(88, z), (93, z), (93, z + 26), (88, z + 26)], "steel", H, 32)])
        out += self.at(95, [self.plate([(Z(462), Y(76)), (Z(376), Y(76)), (Z(376), Y(14)), (Z(462), Y(14))], 170, "od", bevel=8),
                            self.turn([(0, Z(486)), (24, Z(486)), (30, Z(482)), (30, Z(472)), (20, Z(470)), (20, Z(460))], "polymer", H + 40, 20),
                            self.plate([(Z(376), Y(70)), (Z(362), Y(70)), (Z(362), Y(20)), (Z(376), Y(20))], 150, "od", bevel=6)])
        for x, y, r in ((55, H + 50, 38), (135, H + 50, 38), (95, H - 45, 26)):
            out += self.at(x, [self.turn([(r + 6, Z(364)), (r + 6, Z(352)), (r, Z(352)), (r, Z(358)), (0, Z(358))], "steel", y, 22), self.turn([(0, Z(357)), (r, Z(357)), (r, Z(357) + 1), (0, Z(357) + 1)], "glass", y, 20)])
        night = Y(14) + 62                                                              # celownik nocny na dziennym
        out += self.at(95, [self.turn([(0, Z(470)), (28, Z(470)), (32, Z(464)), (32, Z(455)), (54, Z(448)), (54, Z(385)), (62, Z(380)), (62, Z(352)), (54, Z(352)), (54, Z(360)), (0, Z(360))], "od", night, 26),
                            self.turn([(0, Z(359)), (54, Z(359)), (54, Z(359) + 1), (0, Z(359) + 1)], "glass", night, 24), self.plate([(Z(440), Y(14)), (Z(392), Y(14)), (Z(392), night - 40), (Z(440), night - 40)], 46, "steel", bevel=3)])
        # zespół obrotowy z pokrętłami
        out += [self.plate([(Z(416), Y(107)), (Z(362), Y(107)), (Z(362), Y(74)), (Z(372), Y(60)), (Z(412), Y(60)), (Z(416), Y(74))], 210, "od", bevel=10)]
        for z in (Z(374), Z(402)):
            out += self.at(118, [self.turn([(0, -30), (34, -30), (36, -26), (36, -6), (30, 0), (0, 0)], "steel", 0, 20)])
            m = out[-1]
            m.vertices[:] = np.column_stack([118 + m.vertices[:, 2] - 118*0, m.vertices[:, 1] + Y(94), m.vertices[:, 0] - 118 + z])
        for s in (-1, 1):                                                               # uchwyty prowadzenia
            out += [self.rod([s*90 + 20, Y(92), Z(414)], [s*110 + 20, Y(92), Z(440)], 11, "steel", 10), self.rod([s*110 + 20, Y(100), Z(440)], [s*110 + 20, Y(76), Z(440)], 15, "grip", 12)]
        return out

    def column(self, rows, material, sides=30):
        """Bryła obrotowa wokół osi pionowej: [(promień, wysokość)]."""
        m = self.turn([(r, h) for r, h in rows], material, 0, sides)
        v = m.vertices.copy()
        m.vertices[:] = np.column_stack([v[:, 1], v[:, 2], v[:, 0]])
        return m

    def tripod(self):
        out = [self.column([(0, Y(190)), (118, Y(190)), (124, Y(186)), (124, Y(180)), (92, Y(176)), (92, Y(150)), (122, Y(146)), (122, Y(137)), (104, Y(133)), (104, Y(118)), (120, Y(114)), (120, Y(107)), (0, Y(107))], "od")]
        for a in (0., 120., 240.):
            s, c = np.sin(np.radians(a)), np.cos(np.radians(a))
            p = lambda r, y: [s*r, y, c*r]
            out += [self.rod(p(70, Y(142)), p(640, 215), 40, "od", 16), self.rod(p(640, 215), p(800, 40), 24, "steel", 12), self.rod(p(90, Y(184)), p(390, Y(206)), 11, "steel", 8)]
            foot = self.column([(0, 0), (84, 0), (88, 8), (60, 18), (26, 46), (0, 46)], "steel", 18)
            foot.vertices[:, 0] += s*812
            foot.vertices[:, 2] += c*812
            out.append(foot)
        return out

    def guidance(self):
        x, z = 430, -420
        out = [self.plate([(z - 190, 0), (z + 190, 0), (z + 190, 230), (z - 190, 230)], 330, "od", x=x, bevel=8), self.plate([(z - 196, 150), (z + 196, 150), (z + 196, 166), (z - 196, 166)], 338, "steel", x=x, bevel=2)]
        out += [self.rod([x + s*120, 246, z - 80], [x + s*120, 246, z + 80], 8, "steel", 8) for s in (-1, 1)]
        path = np.array([[x, 232, z], [x - 60, 330, z + 40], [x - 180, 420, z + 170], [150, 640, -140], [90, 860, -60]], float)
        return out + [self.rod(a, b, 13, "polymer", 8) for a, b in zip(path[:-1], path[1:])]
