"""Moździerz M224 kal. 60 mm na okrągłej płycie M7 i dwójnogu M170, lufa podniesiona pod kątem 62 stopni.

Lufa 1016 mm; reszta z proporcji zdjęcia instrukcyjnego (źródło w m224_mortar.json), niezweryfikowana. Początek układu: ziemia pod gniazdem płyty."""
import numpy as np
import m16a1

UP = np.radians(62.)


class Gun(m16a1.Gun):
    ID, REAR = "m224_mortar", 0.
    PARENTS = {}
    PIVOTS = {}
    SOCKETS = dict(muzzle=(0, 75 + 1016*np.sin(UP), 1016*np.cos(UP)))
    MATERIALS = {**m16a1.Gun.MATERIALS, "od": ((.043, .047, .032), .3, .55), "inside": ((.01, .01, .01), 0., .95)}

    def parts(self):
        return dict(barrel=self.barrel(), baseplate=self.plate_(), bipod=self.bipod())

    def lean(self, meshes):
        """Układ lufy (z wzdłuż osi od gniazda, y ku górze) na ukos."""
        for m in meshes:
            z, y = m.vertices[:, 2].copy(), m.vertices[:, 1].copy()
            m.vertices[:, 2], m.vertices[:, 1] = z*np.cos(UP) - y*np.sin(UP), 75 + z*np.sin(UP) + y*np.cos(UP)
        return meshes

    def barrel(self):
        ribs = [(37, 150)]
        for z in np.arange(170, 430, 26.):
            ribs += [(37, z), (41, z + 3), (41, z + 14), (37, z + 17)]
        body = [(0, -30), (20, -26), (24, -8), (24, 10), (40, 16), (44, 24), (44, 96), (40, 104)] + (ribs if self.lod < 2 else [(39, 160), (39, 440)]) + [(37, 450), (36, 560), (43, 562), (43, 590), (36, 592), (36, 700), (43, 702), (43, 742), (36, 744), (36, 990), (39, 994), (39, 1016), (30, 1016), (30, 780)]
        out = [self.turn(body, "od", 0, 28), self.turn([(30, 780), (0, 780)], "inside", 0, 24)]
        out += [self.strip([(60, 40), (70, 92), (120, 108), (300, 100), (330, 84), (336, 44)], 8, 16, "steel", 26), self.plate([(80, 40), (150, 40), (140, 62), (90, 62)], 34, "steel", bevel=3), self.strip([(150, 96), (132, 74), (126, 56)], 5, 8, "steel", 8)]
        return self.lean(out)

    def column(self, rows, material, sides=36):
        m = self.turn(rows, material, 0, sides)
        v = m.vertices.copy()
        m.vertices[:] = np.column_stack([v[:, 1], v[:, 2], v[:, 0]])
        return m

    def plate_(self):
        out = [self.column([(168, 38), (170, 34), (206, 34), (212, 42), (212, 62), (206, 66), (192, 58), (168, 46), (168, 38)], "od"), self.column([(0, 30), (62, 30), (66, 36), (66, 64), (48, 78), (0, 78)], "od", 24)]
        for a in range(0, 360, 60):
            s, c = np.sin(np.radians(a)), np.cos(np.radians(a))
            out.append(self.rod([s*50, 46, c*50], [s*185, 46, c*185], 15, "od", 8))
            out.append(self.rod([s*150, 36, c*150], [s*150, -10, c*150], 22, "od", 8))
        return out

    def bipod(self):
        m, top = "steel", 722.
        a = np.array([0, 75 + top*np.sin(UP) - 40*np.cos(UP), top*np.cos(UP) + 40*np.sin(UP)])
        head = a + [0, -36, 50]
        out = [self.rod(a + [-85, -10, 28], a + [85, -10, 28], 15, "od", 14), self.rod(a + [85, -10, 28], a + [112, -10, 28], 30, m, 14), self.rod(a, head, 20, "od", 12), self.rod(head, head + [0, -230, 34], 17, "od", 12)]
        knee = head + [0, -170, 25]
        for s in (-1, 1):
            foot = np.array([s*230, 22, head[2] + 150])
            mid = knee + (foot - knee)*.45
            out += [self.rod(knee, mid, 17, "od", 12), self.rod(mid, foot, 11, m, 10), self.rod(foot + [0, 22, 0], foot + [0, -4, 0], 26, m, 10)]
        # celownik M64 po lewej
        eye = a + [70, 62, -10]
        return out + [self.rod(eye - [0, 60, 0], eye, 13, m, 10), self.rod(eye + [0, 14, -46], eye + [0, 14, 46], 17, "polymer", 14), self.rod(eye - [34, 26, 0], eye + [36, -26, 0], 15, m, 12)]
