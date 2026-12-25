"""RPG-16: rura z komorą i dyszą, drewniana osłona, zespół spustowy z drewnianym chwytem, celownik PGO-16, dwójnóg złożony pod lufą.

Odczyty z lewego boku (źródła w rpg16.json), skala z długości 1104 mm, kaliber 58,3 mm. Szerokości i grubości ścianek niezweryfikowane."""
import m16a1
from su_common import MATERIALS
from surface import edge_loft


class Gun(m16a1.Gun):
    ID, REAR = "rpg16", 560.
    PARENTS = {}
    PIVOTS = dict(trigger=(0, -76, 690))
    SOCKETS = dict(muzzle=(0, 0, 1104), ejection_port=(0, 0, 0), grip_socket=(0, -134, 652), handguard_socket=(0, -76, 830), magazine_well=(0, -70, 760),
                   sight_rear=(34, 118, 470), sight_front=(34, 118, 620), stock_butt=(0, -40, 300))
    MATERIALS = {**MATERIALS, "wood_light": ((.215, .058, .014), 0., .45)}

    def parts(self):
        return dict(barrel=self.tube(), receiver=self.body(), grip=self.grip(), stock=self.wood(), handguards=self.bipod(), sights=self.sights())

    def tube(self):
        prof = [(0, 60), (30, 60), (52, 4), (56, 0), (62, 2), (63, 12), (59, 22), (54, 30), (30, 150), (30, 158), (35, 160), (35, 172), (31, 176), (31, 200), (38, 200), (38, 480), (44, 484), (44, 500), (40, 504), (40, 592), (33.5, 604),
                (33.5, 1040), (37, 1042), (37, 1062), (34.5, 1064), (34.5, 1098), (32.5, 1104), (29.2, 1104), (29.2, 1040), (0, 1040)]
        return [self.turn(prof, "steel", 0, 60), self.turn([(0, 1041), (29, 1041), (29, 1042), (0, 1042)], "inside", 0, 24), self.turn([(0, 58), (30, 58), (30, 59), (0, 59)], "inside", 0, 24),
                self.plate([(170, 24), (222, 24), (222, 46), (170, 46)], 26, "steel", bevel=3), self.plate([(152, -28), (170, -28), (166, -46), (156, -46)], 12, "steel", bevel=2)]

    def wood(self):
        out = [self.turn([(38, 192), (42, 194), (44, 206), (44, 292), (43, 294), (43, 304), (44, 306), (45, 452), (48, 458), (48, 478), (44, 482), (38, 482)], "wood_light", 0, 60),
               self.turn([(43, 293), (46, 293), (46, 305), (43, 305)], "steel", 0, 60)]
        return out + [self.plate([(756, -42), (842, -42), (842, -76), (836, -82), (762, -82), (756, -76)], 42, "wood_light", bevel=7)]

    def body(self):
        out = [self.plate([(606, -20), (864, -20), (864, -74), (850, -82), (846, -46), (752, -46), (752, -80), (690, -76), (676, -88), (614, -88), (606, -78)], 34, "steel", bevel=4)]
        out += [self.plate([(520, -34), (608, -34), (608, -62), (560, -66), (524, -58)], 26, "steel", bevel=4), self.pin(632, -72, 5, "steel", 37, 1), self.pin(716, -62, 4, "steel", 37, 1), self.rod([0, -62, 864], [0, -62, 874], 5, "bakelite", 10)]
        return out + [self.strip([(676, -86), (680, -110), (694, -117), (718, -116), (732, -102), (734, -78)], 2.4, 9, "steel", 18), self.strip([(690, -78), (692, -92), (700, -104)], 3, 6, "steel", 8)]

    def grip(self):
        return [edge_loft([(630, -84), (628, -110), (620, -150), (613, -182)], [(672, -84), (670, -110), (661, -150), (654, -186)], 15, 9, 9, steps=self.n(6, 3), material="wood_light")]

    def sights(self):
        # mechaniczne: przeziernik złożony na podstawie, muszka z podstawą przy wylocie
        out = [self.plate([(604, 28), (680, 28), (676, 46), (612, 46)], 24, "steel", bevel=3), self.plate([(998, 28), (1052, 28), (1052, 46), (998, 46)], 18, "steel", bevel=3), self.plate([(1036, 44), (1050, 44), (1050, 78), (1040, 92), (1034, 88), (1040, 70)], 8, "steel", bevel=1.5)]
        # PGO-16 na szynie z lewej: wspornik, korpus, okular z muszlą oczną, obiektyw w górnej głowicy
        out += [self.plate([(505, 8), (612, 8), (612, -22), (505, -22)], 12, "steel", x=40, bevel=2), self.plate([(520, 0), (575, 0), (570, 96), (528, 96)], 24, "steel", x=48, bevel=4)]

        def ring(profile, material="polymer", x=42., y=118., n=22):
            m = self.turn(profile, material, y, n)
            m.vertices[:, 0] += x
            return m
        out += [ring([(0, 452), (20, 450), (25, 456), (25, 478), (19, 486), (17, 520), (19, 524), (0, 524)]), ring([(0, 449), (15, 449), (15, 450), (0, 450)], "glass"),
                self.plate([(514, 92), (590, 92), (600, 120), (604, 176), (590, 186), (552, 182), (526, 150), (514, 140)], 40, "steel", x=44, bevel=8),
                ring([(0, 560), (21, 560), (24, 566), (24, 610), (20, 612), (20, 604), (0, 604)], "polymer", 44, 158), ring([(0, 604.5), (19, 604.5), (19, 605.5), (0, 605.5)], "glass", 44, 158)]
        return out

    def bipod(self):
        out = [self.turn([(34, 1066), (40, 1066), (40, 1082), (34, 1082)], "steel", 0, 30), self.plate([(1056, -34), (1092, -34), (1088, -58), (1060, -58)], 30, "steel", bevel=3)]
        for x in (-13, 13):
            out += [self.rod([x, -48, 1072], [x, -44, 900], 6.5, "steel", 8), self.rod([x, -44, 950], [x, -43, 880], 8, "steel", 8), self.plate([(880, -34), (886, -34), (886, -60), (880, -60)], 20, "steel", x=x*1.2, bevel=1)]
        return out
