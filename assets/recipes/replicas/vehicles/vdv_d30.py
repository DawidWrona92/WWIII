"""D-30 na stanowisku: trzy ogony co 120 stopni, koła uniesione. Odczyty z rysunku bocznego (źródła i luki w vdv_d30.json)."""
import numpy as np
from gun_common import Towed

Y = 1.02                                                                              # oś lufy nad ziemią przy czopach


class Replica(Towed):
    RADIUS, WIDTH = .465, .23
    NODES = {"gun_cradle": (0, Y, 0), "barrel": (0, 0, 0), "breech_block": (0, 0, 0), "muzzle_flash": (0, 0, 3.62), "hub_main_l": (.83, .625, .08), "hub_main_r": (-.83, .625, .08), "tow_bar": (0, -.17, 3.36), "trail_c": (0, 0, 0), "trail_l": (0, 0, 0), "trail_r": (0, 0, 0)}
    PITCH = {"gun_cradle": 14.}
    MORE = {"breech_block": "barrel", "tow_bar": "barrel", "trail_c": "hull", "trail_l": "hull", "trail_r": "hull"}   # ogony osobno: w marszu gra składa je pod lufę

    def parts(self):
        return dict(hull=self.carriage(), trail_c=self.trail(180), trail_l=self.trail(62), trail_r=self.trail(-62), gun_cradle=self.cradle(), barrel=self.tube_(), breech_block=self.block(), tow_bar=self.tow_bar(), **self.wheels())

    def tube_(self):
        brake = [(.062, 3.58), (.112, 3.58), (.118, 3.55), (.118, 3.50)]
        for z in np.arange(3.49, 3.12, -.075):                                        # żebra hamulca wylotowego
            brake += [(.082, z), (.082, z - .034), (.117, z - .036), (.117, z - .073)]
        body = brake + [(.112, 3.06), (.112, 2.98), (.096, 2.95), (.084, 2.93), (.102, .92), (.118, .90), (.118, .70), (.108, .68), (.108, -.80), (0, -.80)]
        at = (0, Y, 0)
        out = [self.lathe([(0, 3.2), (.061, 3.2), (.061, 3.58)] + body[1:], "paint", at, "z", 30), self.lathe([(0, 3.205), (.0605, 3.205), (.0605, 3.578)][::-1], "hole", at, "z", 24)]
        # blok zamkowy z klinem i dźwignią
        out += [self.box((0, Y, -1.06), (.36, .40, .52), "paint", bevel=.03), self.lathe([(0, -1.335), (.075, -1.335), (.085, -1.32), (.085, -1.31)], "hole", at, "z", 22),
                self.tube([(-.19, Y + .08, -1.0), (-.26, Y + .08, -1.0), (-.27, Y - .16, -1.12)], .014, "bare"), self.box((-.195, Y - .02, -1.0), (.04, .14, .16), "dark")]
        return out + self.both(self.plate([(3.30, Y - .10), (3.42, Y - .10), (3.40, Y - .20), (3.32, Y - .20)], .022, "dark", x=.045))

    def tow_bar(self):
        """Ucho holownicze pod hamulcem, na stanowisku opuszczone do tyłu; w holu gra wychyla je w przód."""
        a = np.linspace(0, 2*np.pi, 15)
        return [self.tube([(0, Y - .17, 3.36), (0, Y - .34, 3.10), (0, Y - .47, 2.89)], .024, "dark", 10), self.tube(np.column_stack([.055*np.cos(a), Y - .50 + .04*np.sin(a), 2.84 + .045*np.sin(a)]), .016, "dark", 8)]

    def block(self):
        """Klin zamka: przy otwieraniu zjeżdża w dół i odsłania komorę."""
        return [self.box((0, Y, -1.255), (.20, .425, .15), "bare", bevel=.012)]

    def cradle(self):
        out = [self.plate([(.80, Y + .085), (.80, Y + .285), (.76, Y + .30), (-.30, Y + .30), (-.34, Y + .275), (-.86, Y + .265), (-.88, Y + .10)], .30, "paint", bevel=.035),
               self.plate([(.58, Y - .165), (.72, Y - .02), (.72, Y + .11), (-.92, Y + .11), (-.92, Y - .20), (-.50, Y - .20)], .285, "paint", bevel=.02),
               self.box((0, Y + .19, .815), (.21, .15, .04), "dark"), self.box((0, Y + .185, -.895), (.24, .13, .05), "dark")]
        out += [self.box((0, Y + .15, z), (.33, .27, .028), "paint", (12, 0, 0)) for z in (.52, .20, -.10)]
        out += self.both(self.lathe([(0, .13), (.085, .13), (.085, .235), (.05, .25), (0, .25)], "dark", (0, Y, 0), "x", 18),                          # czopy
                         self.box((.165, Y - .02, -.60), (.05, .12, .62), "paint"), self.tube([(.13, Y + .17, -.88), (.13, Y + .17, -1.42)], .016, "dark"), self.tube([(.15, Y - .16, -.9), (.15, Y - .20, -1.34)], .016, "dark"))
        out += [self.tube([(-.13, Y + .17, -1.42), (.13, Y + .17, -1.42)], .016, "dark"), self.tube([(-.15, Y - .20, -1.34), (.15, Y - .20, -1.34)], .016, "dark")]
        # celownik po lewej: wspornik, kolimator, luneta panoramiczna
        out += [self.box((.25, Y + .06, -.36), (.12, .09, .12), "dark"), self.box((.32, Y + .10, -.36), (.09, .16, .10), "steel", bevel=.015), self.tube([(.33, Y + .16, -.36), (.33, Y + .34, -.36)], .026, "steel", 12),
                self.lathe([(0, -.45), (.028, -.45), (.028, -.36), (.036, -.35), (.036, -.27), (0, -.27)], "steel", (.33, Y + .35, 0), "z", 14), self.lathe([(0, -.265), (.029, -.265), (.029, -.262)][::-1], "glass", (.33, Y + .35, 0), "z", 14)]
        return out + self.hoop((.40, Y - .14, -.30), .085, .010, "steel")

    def carriage(self):
        cheek = [(.20, Y + .10), (.10, Y + .16), (-.12, Y + .15), (-.20, Y + .06), (-.30, .74), (-.46, .56), (-.40, .30), (.36, .30), (.34, .56), (.24, .78)]
        out = self.both(self.plate(cheek, .055, "paint", x=.215, bevel=.012), self.plate([(.10, Y + .02), (-.10, Y + .02), (-.16, .70), (-.10, .40), (.14, .40), (.14, .70)], .03, "dark", x=.255, bevel=.006),
                        self.tube([(.22, .56, .0), (.50, .60, .06), (.70, .625, .08)], .062, "paint", 14, 6), self.lathe([(0, .62), (.10, .62), (.10, .70), (.07, .73), (0, .73)], "dark", (0, .625, .08), "x", 18),
                        self.tube([(.11, .52, .34), (.11, Y - .17, .56)], .046, "paint", 14), self.tube([(.11, .70, .43), (.11, Y - .13, .60)], .030, "bare", 12),
                        self.tube([(.30, .45, .26), (.52, .56, .22), (.64, .50, .1)], .022, "dark"))
        # osłona dzielona, z odgiętym dołem i klapą
        out += self.both(self.wall([(.20, .60), (.60, .60), (.66, .74), (.66, 1.16), (.60, 1.32), (.36, 1.36), (.20, 1.30)], .30, .008, "paint", .002), self.wall([(.22, .36), (.58, .36), (.60, .59), (.20, .59)], .285, .008, "paint", .002),
                         self.box((.42, .98, .285), (.40, .03, .02), "dark"), self.box((.42, .72, .285), (.40, .03, .02), "dark"), self.tube([(.60, 1.20, .28), (.30, 1.02, .04)], .014, "dark"), self.tube([(.56, .66, .28), (.28, .60, .02)], .014, "dark"))
        out += [self.wall([(.44, 1.08), (.56, 1.08), (.56, 1.22), (.44, 1.22)], .308, .010, "dark", .002)]
        up = lambda rows, m, seg=36: self.lathe(rows, m, (0, 0, 0), "y", seg)
        out += [up([(0, .20), (.40, .20), (.44, .22), (.44, .27), (.38, .30), (.34, .32), (0, .32)], "paint"), up([(0, .06), (.33, .06), (.36, .09), (.36, .20), (0, .20)], "dark"), up([(0, 0), (.45, 0), (.47, .015), (.44, .045), (.30, .065), (0, .065)], "steel")]
        # pokrętła podniesienia i obrotu, skrzynka przekładni, dźwignik
        out += [self.box((.33, .78, -.26), (.13, .20, .18), "dark", bevel=.02), self.box((.33, .56, -.36), (.12, .16, .16), "dark", bevel=.02), self.tube([(-.30, .34, -.30), (-.30, .74, -.42)], .034, "dark", 10), self.lathe([(0, -.10), (.05, -.10), (.05, .10), (0, .10)], "paint", (-.33, .60, -.30), "z", 14)]
        return out + self.hoop((.45, .84, -.34), .15, .012, "steel") + self.hoop((.44, .58, -.47), .13, .012, "steel") + [self.tube([(.33, .84, -.34), (.46, .84, -.34)], .016, "steel"), self.tube([(.33, .58, -.47), (.45, .58, -.47)], .016, "steel")]

    def trail(self, angle):
        one = [self.plate([(.30, .05), (.30, .23), (.60, .245), (2.55, .215), (2.80, .17), (2.80, .045)], .19, "paint", bevel=.014), self.plate([(.28, .30), (.52, .27), (.52, .06), (.28, .06)], .27, "dark", bevel=.016),
               self.box((0, .035, 2.78), (.34, .03, .36), "steel", bevel=.008), self.plate([(2.60, .20), (2.86, .16), (2.93, .05), (2.60, .05)], .26, "paint", bevel=.012)]
        one += self.both(self.tube([(.115, .15, .70), (.115, .135, 2.40)], .017, "steel", 8), self.box((.11, .16, .78), (.05, .09, .03), "dark"), self.box((.11, .15, 1.55), (.05, .09, .03), "dark"), self.box((.11, .145, 2.30), (.05, .09, .03), "dark"),
                         self.tube([(.085, .05, 2.84), (.085, .43, 2.80)], .021, "steel", 8), self.box((.085, .23, 2.82), (.06, .07, .07), "dark"))
        one += [self.box((0, .255, z), (.10, .025, .14), "dark") for z in (1.15, 2.05)] + [self.tube([(-.05, .235, 1.5), (-.05, .275, 1.52), (-.05, .275, 1.72), (-.05, .235, 1.74)], .009, "steel", 6), self.box((0, .24, 2.42), (.13, .05, .26), "paint", bevel=.01)]
        return [self.placed(m, turn=(0, angle, 0)) for m in one]
