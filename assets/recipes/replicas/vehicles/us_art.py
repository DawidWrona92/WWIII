"""M102 na podstawie ogniowej: łoże w kształcie widełek, rolka z tyłu, dwa odciążniki. Odczyty ze zdjęć (źródła i luki w us_art.json)."""
import numpy as np
from gun_common import Towed, OLIVE

Y, Z, UP = .82, -.78, 20.                                                             # czopy na tylnej części łoża


class Replica(Towed):
    RADIUS, WIDTH, RIM = .38, .19, .23
    NODES = {"gun_cradle": (0, Y, Z), "barrel": (0, 0, 0), "breech_block": (0, 0, 0), "muzzle_flash": (0, .02, 3.12), "hub_main_l": (.86, .38, .10), "hub_main_r": (-.86, .38, .10)}
    PITCH = {"gun_cradle": UP}
    MORE = {"breech_block": "barrel"}
    MATERIALS = {**OLIVE, "paint": dict(color=(72, 80, 52), rough=.65, dust=.55), "dark": dict(color=(48, 52, 36), rough=.7, dust=.6)}

    def parts(self):
        return dict(hull=self.carriage(), gun_cradle=self.cradle(), barrel=self.tube_(), breech_block=self.block(), **self.wheels(nuts=5, lugs=26))

    def tube_(self):
        at = (0, Y + .02, Z)
        body = [(.0525, 2.7), (.0525, 3.10), (.068, 3.10), (.072, 3.08), (.070, 2.62), (.076, 2.60), (.076, 2.52), (.074, 2.50), (.080, 1.20), (.092, 1.18), (.092, 1.08), (.084, 1.06), (.092, -.05), (0, -.05)]
        out = [self.lathe([(0, 2.7)] + body, "paint", at, "z", 26), self.lathe([(0, 2.705), (.052, 2.705), (.052, 3.098)][::-1], "hole", at, "z", 20), self.box((0, Y + .02, Z - .16), (.27, .27, .34), "paint", bevel=.03),
               self.lathe([(0, -.345), (.058, -.345), (.066, -.335), (.066, -.32)], "hole", at, "z", 18), self.tube([(.14, Y + .08, Z - .15), (.21, Y + .10, Z - .17), (.22, Y - .06, Z - .28)], .012, "bare")]
        return out + [self.box((0, Y + .11, Z + 2.56), (.10, .04, .06), "steel")]          # uchwyt lusterka wylotowego

    def block(self):
        """Klin zamka: przy otwieraniu zjeżdża w dół i odsłania komorę."""
        return [self.box((0, Y + .02, Z - .29), (.15, .29, .13), "bare", bevel=.01)]

    def cradle(self):
        z = lambda *p: [(Z + a, Y + b) for a, b in p]
        out = self.both(self.plate(z((1.96, -.02), (1.96, -.13), (1.70, -.17), (-.10, -.17), (-.30, -.10), (-.30, -.02)), .035, "paint", x=.115, bevel=.008), self.box((.14, Y - .015, Z + .85), (.05, .035, 2.2), "dark"),
                        self.lathe([(0, .12), (.075, .12), (.075, .25), (0, .25)], "dark", (0, Y - .06, Z), "x", 16), self.box((.155, Y - .10, Z + 1.55), (.06, .13, .16), "dark", bevel=.015))
        out += [self.lathe([(0, -.35), (.055, -.35), (.062, -.33), (.062, 1.72), (.050, 1.76), (0, 1.76)], "paint", (0, Y - .115, Z), "z", 18), self.box((0, Y - .165, Z + .85), (.20, .03, 1.9), "dark"),
                self.box((0, Y - .06, Z + 1.90), (.27, .16, .10), "paint", bevel=.015)] + [self.box((0, Y - .10, Z + q), (.275, .17, .05), "dark") for q in (.25, .80, 1.32)]
        # pałąk ochronny nad zamkiem, celownik po lewej
        out += [self.tube([(.27, Y - .06, Z + .05), (.33, Y + .22, Z - .02), (.20, Y + .36, Z - .04), (-.20, Y + .36, Z - .04), (-.33, Y + .22, Z - .02), (-.27, Y - .06, Z + .05)], .022, "paint", 10)]
        out += [self.box((.25, Y + .10, Z + .34), (.10, .14, .12), "dark", bevel=.015), self.tube([(.27, Y + .14, Z + .34), (.27, Y + .32, Z + .34)], .028, "steel", 12), self.tube([(.27, Y + .33, Z + .27), (.27, Y + .33, Z + .45)], .034, "steel", 12), self.box((.35, Y + .12, Z + .34), (.10, .08, .09), "steel", bevel=.01)]
        return out

    def carriage(self):
        # widełki łoża: obrys z góry
        path = np.array([(.29, .30), (.31, -.05), (.33, -.50), (.42, -.95), (.52, -1.35), (.545, -1.75), (.49, -2.15), (.36, -2.55), (.22, -2.95), (.17, -3.25)])
        from surface import smooth, solid
        p = smooth(path, self.n(34, 14))
        way = np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        side = np.column_stack([-way[:, 1], way[:, 0]])
        rows = []
        for (x, z), (a, b) in zip(p, side):
            top, low = np.interp(z, [-3.25, -2.6, -1.4, -.8, -.3, .3], [.47, .50, .56, .74, .62, .50]), np.interp(z, [-3.25, -2.6, -1.2, .3], [.24, .20, .24, .26])
            t = .055
            rows.append(np.array([[x - a*t, low, z - b*t], [x + a*t, low, z + b*t], [x + a*t, top, z + b*t], [x - a*t, top, z - b*t]]))
        out = self.both(solid(rows, "paint"))
        out += self.both(self.box((.30, Y - .06, Z), (.13, .20, .24), "paint", bevel=.03), self.lathe([(0, .36), (.09, .36), (.09, .39), (0, .40)], "dark", (0, Y - .06, Z), "x", 16),
                         self.tube([(.30, .40, .12), (.55, .33, .14), (.76, .38, .10)], .045, "dark", 12, 8), self.box((.50, .37, .12), (.20, .10, .12), "paint", bevel=.02), self.lathe([(0, .74), (.06, .74), (.06, .80), (0, .81)], "dark", (0, .38, .10), "x", 14))
        out += [self.box((0, .40, .26), (.62, .20, .14), "paint", bevel=.02), self.box((0, .38, -.20), (.60, .12, .12), "dark", bevel=.015), self.box((0, .46, -3.06), (.44, .05, .62), "paint", bevel=.012), self.box((0, .34, -3.22), (.36, .22, .16), "paint", bevel=.02)]
        # rolka obrotu, zaczep, tyczki na łożu, lina
        out += [self.lathe([(0, -.13), (.13, -.13), (.16, -.10), (.16, .10), (.13, .13), (0, .13)], "tyre", (0, .16, -3.02), "x", 22)] + self.both(self.box((.16, .28, -3.02), (.025, .26, .09), "dark"))
        out += [self.tube([(0, .40, -3.30), (0, .46, -3.48), (0, .66, -3.52)], .030, "dark", 10, 10)]
        a = np.linspace(0, 2*np.pi, 17)
        out += [self.tube(np.column_stack([.055*np.cos(a), .69 + 0*a, -3.57 + .055*np.sin(a)]), .017, "steel", 8)]
        out += [self.tube([(.60 + .0*k, .40 + .045*k, -1.30), (.555, .38 + .045*k, -2.05)], .015, "bare", 8) for k in range(3)] + [self.box((.60, .43, z), (.06, .18, .05), "dark") for z in (-1.42, -1.98)]
        out += self.hoop((.50, .62, -.78), .15, .012, "steel") + self.hoop((-.50, .62, -.78), .13, .012, "steel") + self.both(self.tube([(.34, .62, -.78), (.51, .62, -.78)], .018, "dark"))
        # podstawa ogniowa: ośmiokątny talerz z żebrami i otworami na kołki
        ring = [(.66*np.sin(t), .42 + .56*np.cos(t)) for t in np.pi*(2*np.arange(8) + 1)/8]
        out += [self.slab(ring, .035, .04, "paint", .008), self.lathe([(.34, .05), (.40, .05), (.40, .085), (.34, .085), (.34, .05)], "dark", (0, 0, .42), "y", 30), self.lathe([(0, .05), (.10, .05), (.10, .16), (.06, .32), (0, .32)], "dark", (0, 0, .36), "y", 18)]
        out += [self.box((.21*np.sin(t), .07, .42 + .21*np.cos(t)), (.03, .04, .26), "dark", (0, np.degrees(t), 0)) for t in np.pi*np.arange(8)/4] + [self.lathe([(0, .054), (.03, .054), (.03, .058), (0, .058)], "hole", (.53*np.sin(t), 0, .42 + .46*np.cos(t)), "y", 10) for t in np.pi*(np.arange(8)/4 + .125)]
        # odciążniki w harmonijkowych osłonach, ustawione do kąta spoczynkowego
        e = np.radians(UP)
        tip = lambda s: np.array([s*.205, Y - .10*np.cos(e) + 1.55*np.sin(e), Z + 1.55*np.cos(e) + .10*np.sin(e)])
        for s in (-1, 1):
            foot, top = np.array([s*.21, .52, .22]), tip(s)
            n = self.n(17, 8)
            line, l = top - foot, np.linalg.norm(top - foot)
            rows = [(0, 0)] + [(r, l*(k + d)/n) for k in range(n) for r, d in ((.046, .0), (.066, .5))] + [(.046, l), (0, l)]
            m = self.lathe(rows, "rubber", segments=16, axis="y")
            u = line/l
            m.vertices = m.vertices @ np.array([[1, 0, 0], [0, u[1], -u[2]], [0, u[2], u[1]]]).T + foot
            out += [m, self.box(foot, (.10, .12, .12), "dark")]
        return out
