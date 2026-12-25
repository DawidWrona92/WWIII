"""ZU-23-2 na podporach, koła na ziemi, dyszel z tyłu. Odczyty z rysunku bocznego (źródła i luki w vdv_zu.json)."""
import numpy as np
from gun_common import Towed

Y, Z = 1.20, .09                                                                      # oś armat przy czopach


class Replica(Towed):
    RADIUS, WIDTH, RIM = .378, .17, .23
    NODES = {"turret": (0, .46, 0), "gun_cradle": (0, Y - .46, Z), "ammo_box_l": (0, 0, 0), "ammo_box_r": (0, 0, 0), "muzzle_flash": (0, 0, 2.52), "hub_main_l": (.83, .378, 0), "hub_main_r": (-.83, .378, 0)}
    PITCH = {"gun_cradle": 24.}
    MORE = {"ammo_box_l": "gun_cradle", "ammo_box_r": "gun_cradle"}

    def parts(self):
        return dict(hull=self.base(), turret=self.mount(), gun_cradle=self.guns(), ammo_box_l=self.magazine(1), ammo_box_r=self.magazine(-1), **self.wheels(nuts=5, lugs=24))

    def guns(self):
        out = []
        for s in (-1, 1):
            at, z = (s*.135, Y, Z), lambda *p: [(r, q) for r, q in p]
            out += [self.lathe(z((0, 2.42), (.017, 2.42), (.034, 2.52), (.041, 2.52), (.046, 2.50), (.044, 2.14), (.030, 2.10), (.021, 2.08), (.025, 1.30), (.034, 1.28), (.034, 1.12), (0, 1.12)), "steel", at, "z", 16),
                    self.box((s*.135, Y, Z + .72), (.105, .125, .80), "paint", bevel=.018), self.box((s*.135, Y + .01, Z + .05), (.125, .165, .62), "steel", bevel=.016), self.box((s*.135, Y + .10, Z + .04), (.085, .05, .30), "dark", bevel=.01),
                    self.lathe(z((0, -.40), (.030, -.40), (.036, -.36), (.040, -.24), (0, -.24)), "steel", at, "z", 14), self.tube([(s*.215, Y + .02, Z + .20), (s*.26, Y + .06, Z + .18), (s*.26, Y + .06, Z + .02)], .009, "bare", 6)]
            # chwyt do wymiany lufy, taśma z naczelnika do komory, skrzynka
            out += [self.tube([(s*.17, Y + .02, Z + 1.62), (s*.245, Y - .01, Z + 1.58), (s*.265, Y - .02, Z + 1.20), (s*.18, Y, Z + 1.14)], .010, "dark", 8, 14),
                    self.box((s*.29, Y + .085, Z + .02), (.34, .03, .13), "dark", (0, 0, s*4))]
            out += [self.lathe([(0, 0), (.0125, 0), (.0125, .11), (.007, .125), (.007, .15), (0, .15)], "brass", (s*(.33 + .035*k), Y + .115, Z - .06), "z", 8) for k in range(3)]
        out += [self.box((0, Y, Z + 1.60), (.36, .035, .05), "dark"), self.box((0, Y - .03, Z + .62), (.20, .10, .10), "dark"), self.box((0, Y - .02, Z + .16), (.17, .12, .42), "dark"), self.box((0, Y - .02, Z - .22), (.36, .06, .06), "dark")]
        out += self.both(self.lathe([(0, .19), (.075, .19), (.075, .31), (0, .31)], "dark", (0, Y, Z), "x", 16))
        return out + [self.tube([(.05, Y + .08, Z - .12), (.02, Y + .52, Z - .56)], .011, "dark", 8)]

    def magazine(self, s):
        """Skrzynka z taśmą na 50 naboi, zdejmowana przy ładowaniu."""
        return [self.box((s*.57, Y + .015, Z - .02), (.27, .30, .46), "paint", bevel=.014), self.box((s*.57, Y + .175, Z - .02), (.285, .022, .475), "dark", bevel=.005), self.box((s*.713, Y + .06, Z - .02), (.012, .05, .16), "dark")]

    def mount(self):
        cheek = [(Z + .13, Y + .05), (Z - .13, Y + .05), (Z - .34, .66), (Z - .36, .52), (Z + .34, .52), (Z + .30, .66)]
        disc = [(.0, .315), (.33, .315), (.345, .322), (.345, .348), (.33, .355), (.30, .345), (.0, .345)]
        out = self.both(self.plate(cheek, .035, "paint", x=.29, bevel=.008), self.lathe(disc, "paint", (0, Y, Z), "x", 34), self.lathe([(0, .345), (.10, .345), (.10, .365), (0, .37)], "dark", (0, Y, Z), "x", 18),
                        self.plate([(Z + .30, .56), (Z + .52, .60), (Z + .50, .88), (Z + .24, .94)], .010, "paint", x=.27, bevel=.002),
                        self.slab([(.20, -.92), (.56, -.92), (.58, -.62), (.20, -.62)], .53, .02, "dark"),
                        self.lathe([(0, .60), (.16, .60), (.185, .625), (.17, .645), (.05, .632), (0, .632)], "seat", (.38, 0, -.80), "y", 16), self.tube([(.38, .52, -.80), (.38, .61, -.80)], .022, "dark"),
                        self.tube([(.38, .56, -.90), (.38, .62, -1.02), (.38, .80, -1.06)], .014, "dark", 8, 10), self.box((.38, .84, -1.06), (.28, .16, .03), "seat", (12, 0, 0), .012),
                        self.tube([(.30, .52, -.40), (.32, .50, -.56), (.44, .56, -.60)], .013, "steel"), self.box((.42, .57, -.55), (.11, .015, .14), "steel", (-20, 0, 0)))
        out += [self.lathe([(0, .465), (.53, .465), (.56, .48), (.56, .515), (.52, .53), (0, .53)], "paint", (0, 0, 0), "y", 36), self.box((.0, .66, -.30), (.30, .26, .22), "dark", bevel=.02),
                self.tube([(.04, .60, -.44), (.02, 1.30, -.56), (.02, 1.52, -.50)], .032, "dark", 12, 10)]
        # celownik na wysięgniku
        out += [self.box((.02, 1.60, -.50), (.13, .17, .15), "dark", bevel=.02), self.box((.02, 1.735, -.46), (.09, .10, .12), "steel", bevel=.015), self.tube([(-.14, 1.63, -.50), (.18, 1.63, -.50)], .028, "steel", 12),
                self.tube([(.15, 1.66, -.62), (.15, 1.70, -.34)], .032, "steel", 12), self.tube([(.02, 1.78, -.46), (.02, 1.83, -.46)], .012, "steel"), self.lathe([(0, -.338), (.028, -.338), (.028, -.335)][::-1], "glass", (.15, 1.70, 0), "z", 12),
                self.box((.02, 1.70, -.36), (.16, .12, .008), "dark")]
        out += self.hoop((.40, 1.02, -.42), .12, .010, "steel") + self.hoop((-.40, 1.02, -.42), .12, .010, "steel")
        return out + self.both(self.tube([(.10, .74, -.36), (.18, 1.02, -.42), (.41, 1.02, -.42)], .018, "dark"))

    def base(self):
        out = self.both(self.box((.36, .40, -.02), (.12, .10, 1.56), "paint", (0, 21, 0), .015), self.tube([(.30, .38, 0), (.60, .36, 0), (.74, .378, 0)], .035, "dark", 10), self.lathe([(0, .70), (.06, .70), (.06, .76), (0, .77)], "dark", (0, .378, 0), "x", 14))
        out += [self.box((0, .40, .74), (1.16, .10, .12), "paint", bevel=.015), self.box((0, .40, -.80), (.30, .11, .22), "paint", bevel=.015), self.lathe([(0, .35), (.44, .35), (.46, .37), (.46, .465), (0, .465)], "dark", (0, 0, 0), "y", 32)]
        for x, z in ((.52, .80), (-.52, .80), (0, -.94)):                              # podpory z zębatymi talerzami
            out += [self.lathe([(0, .06), (.035, .06), (.035, .47), (.045, .48), (.045, .52), (0, .52)], "steel", (x, 0, z), "y", 14), self.lathe([(0, .015), (.15, .02), (.17, .035), (.15, .06), (.06, .10), (0, .10)], "paint", (x, 0, z), "y", 22)]
            out += [self.box((x + .155*np.sin(a), .012, z + .155*np.cos(a)), (.035, .035, .03), "dark", (0, np.degrees(a), 0), .003) for a in np.linspace(0, 2*np.pi, 13)[:-1]]
        for s in (-1, 1):                                                              # błotniki nad kołami
            a = np.linspace(.42, 2.35, self.n(12, 6))
            out.append(self.slat(s*.83, a))
            out += [self.tube([(s*.60, .37, .10), (s*.74, .60, .22), (s*.80, .75, .22)], .010, "dark", 6), self.tube([(s*.60, .37, -.10), (s*.74, .60, -.26), (s*.80, .74, -.24)], .010, "dark", 6)]
        # dyszel z zaczepem
        out += [self.tube([(0, .41, -.88), (0, .46, -1.6), (0, .53, -2.75)], .036, "paint", 12)] + self.both(self.tube([(.13, .40, -.88), (.02, .47, -1.72)], .020, "dark", 8))
        out += [self.tube([(0, .40, -1.35), (0, .23, -1.62), (0, .30, -1.80), (0, .47, -1.72)], .016, "dark", 8, 14), self.box((0, .57, -2.25), (.05, .04, .34), "dark")]
        a = np.linspace(0, 2*np.pi, 17)
        return out + [self.tube(np.column_stack([.055*np.cos(a), np.full(17, .535), -2.82 + .055*np.sin(a)]), .017, "steel", 8)]

    def slat(self, x, a):
        """Blaszany łuk nad kołem: grubość 6 mm, szerokość 19 cm."""
        from surface import solid
        rows = [np.array([[x + u, .378 + r*np.sin(t), r*np.cos(t)] for u, r in ((-.095, .452), (.095, .452), (.095, .458), (-.095, .458))]) for t in a]
        return solid(rows, "paint")
