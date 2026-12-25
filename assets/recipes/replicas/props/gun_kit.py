"""Amunicja i sprzęt obsługi dział: naboje, łuski, skrzynki. Oś naboju +z, środek w zerze; skrzynie stoją na ziemi."""
import numpy as np
from car import Car

ROUNDS = {"us": .0525, "su": .061}                                                    # promień pocisku 105 i 122 mm


class Kit(Car):
    MATERIALS = {**Car.MATERIALS, "olive": dict(color=(66, 74, 46), rough=.6, dust=.15), "brass": dict(color=(172, 134, 62), rough=.32, metal=.75, dust=.05), "fuze": dict(color=(150, 148, 140), rough=.35, metal=.6, dust=.05), "mark": dict(color=(196, 168, 60), rough=.7, dust=.1),
                 "copper": dict(color=(150, 84, 50), rough=.4, metal=.6, dust=.05), "hole": dict(color=(12, 11, 9), rough=.95, dust=0.), "wood": dict(color=(104, 96, 62), rough=.9, dust=.3), "wood2": dict(color=(88, 84, 56), rough=.9, dust=.3), "iron": dict(color=(48, 50, 46), rough=.6, dust=.2), "paint": dict(color=(86, 92, 58), rough=.62, dust=.3), "dark": dict(color=(52, 56, 38), rough=.7, dust=.3)}
    CREASE = 34

    def __init__(self, what, side="us"):
        super().__init__(False)
        self.what, self.side = what, side

    def shell(self, z, at=(0, 0, 0)):
        """Pocisk, dno w z; długość ok. 5,4 kalibru z zapalnikiem."""
        r = ROUNDS[self.side]
        ogive = [(r*np.sqrt(max(0, 1 - (.86*t)**2.2)), z + r*(4.2 + 4.0*t)) for t in np.linspace(0, 1, 9)]
        body = [(0, z), (r*.84, z), (r*.98, z + r*1.1), (r*.98, z + r*4.2)] + ogive[1:]
        tip = ogive[-1]
        return [self.lathe(body + [(0, tip[1])], "olive", at, "z", 22), self.lathe([(0, tip[1] - .002), (tip[0]*1.02, tip[1] - .002), (tip[0]*.9, tip[1] + r*.45), (tip[0]*.35, tip[1] + r*.75), (0, tip[1] + r*.8)], "fuze", at, "z", 16),
                self.lathe([(r*.97, z + r*1.2), (r*1.035, z + r*1.24), (r*1.035, z + r*1.5), (r*.97, z + r*1.54)], "copper", at, "z", 22), self.lathe([(r*.985, z + r*3.6), (r*.995, z + r*3.62), (r*.995, z + r*3.8), (r*.985, z + r*3.82)], "mark" if self.side == "us" else "dark", at, "z", 22)]

    def case(self, z, length, open_=False, at=(0, 0, 0)):
        r = ROUNDS[self.side]*1.08
        out = [self.lathe([(0, z), (r*1.09, z), (r*1.09, z + .008), (r*1.0, z + .012), (r*.985, z + length)] + ([(r*.95, z + length), (r*.95, z + .02), (0, z + .02)] if open_ else [(0, z + length)]), "brass", at, "z", 24)]
        return out + ([self.lathe([(0, z + length*.35), (r*.94, z + length*.35)], "hole", at, "z", 20)] if open_ else []) + [self.lathe([(0, z - .001), (.014, z - .001), (.014, z + .003), (0, z + .003)], "fuze", at, "z", 10)]

    def round_(self, at=(0, 0, 0)):
        return self.case(-.40, .372, at=at) + self.shell(-.075, at)

    def crate(self, w, h, l, lid=True, n=3):
        """Skrzynia z desek, otwarta, z odchylonym wiekiem."""
        t, out = .018, []
        m = lambda i: "wood" if i % 2 else "wood2"
        out += [self.box((0, .05, 0), (w, t, l), "wood2")] + [self.box((0, .02, z), (w, .04, .07), "wood") for z in (-l*.36, l*.36)]
        for k in range(2):
            y = .05 + (h - .05)*(k + .5)/2
            out += [self.box((s*(w/2 - t/2), y, 0), (t, (h - .05)/2 - .004, l), m(k), bevel=.003) for s in (1, -1)] + [self.box((0, y, s*(l/2 - t/2)), (w - 2*t, (h - .05)/2 - .004, t), m(k + 1), bevel=.003) for s in (1, -1)]
        out += [self.box((s*(w/2 + .004), h*.55, z), (.006, h*.9, .035), "iron") for s in (1, -1) for z in (-l*.33, l*.33)]
        if lid:
            out += [self.box((-w/2 - .10, h*.62, 0), (.018, w*.98, l), "wood", (0, 0, 24), .003)] + [self.box((-w/2 - .115, h*.62, z), (.02, w*.95, .06), "wood2", (0, 0, 24), .003) for z in (-l*.33, l*.33)]
        return out

    def magazine(self):
        return [self.box((0, 0, 0), (.27, .30, .46), "paint", bevel=.014), self.box((0, .16, 0), (.285, .022, .475), "dark", bevel=.005), self.box((.143, .045, 0), (.012, .05, .16), "dark"), self.box((-.143, .045, 0), (.012, .05, .16), "dark")]

    def parts(self):
        w, r = self.what, ROUNDS[self.side]
        if w == "round":
            return self.round_()
        if w == "shell":
            return self.shell(-.28)
        if w == "charge":
            return self.case(-.20, .40)
        if w == "empty":
            return self.case(-.19, .372 if self.side == "us" else .40, True)
        if w == "magazine":
            return self.magazine()
        if w == "crate_us":                                                            # dwie skrzynie, w górnej naboje w przegrodach
            low = [self.placed(m, (.03, 0, .05)) for m in self.crate(.40, .30, .98, False)] + [self.box((.03, .305, .05), (.40, .018, .98), "wood")]
            return low + [self.placed(m, (0, .315, 0)) for m in self.crate(.40, .30, .98)] + [m for x in (-.09, .09) for m in self.round_((x, .50, 0))]
        if w == "crate_su":                                                            # pociski i ładunki osobno
            a = [self.placed(m, (.36, 0, 0)) for m in self.crate(.60, .32, .74, False)] + [m for x in (.17, .36, .55) for m in self.shell(-.28, (x, .22, 0))]
            return a + [self.placed(m, (-.36, 0, 0)) for m in self.crate(.60, .32, .62)] + [m for x in (-.55, -.36, -.17) for m in self.case(-.22, .40, at=(x, .22, 0))]
        if w == "crate_zu":
            return [self.placed(m, (x, y + .15, z)) for x, y, z in ((0, 0, 0), (.31, 0, .03), (.16, .325, .01)) for m in self.magazine()]
        if w == "binocular":                                                           # lornetka 7x50, okulary przy z = 0
            return [m for s in (1, -1) for m in [self.lathe([(0, 0), (.017, 0), (.017, .022), (.012, .03), (.021, .045), (.025, .085), (.031, .11), (.033, .165), (0, .165)], "black", (s*.034 , 0, 0), "z", 16), self.lathe([(0, .166), (.029, .166)], "glass", (s*.034, 0, 0), "z", 16)]] + [self.box((0, .004, .07), (.03, .012, .05), "black", bevel=.003)]
        raise KeyError(w)


def make(what, side="us"):
    return lambda far: None if far else Kit(what, side)


PROPS = {"binocular": make("binocular"), "gun_round_105": make("round"), "gun_empty_105": make("empty"), "gun_crate_us": make("crate_us"), "gun_shell_122": make("shell", "su"), "gun_charge_122": make("charge", "su"),
         "gun_empty_122": make("empty", "su"), "gun_crate_su": make("crate_su", "su"), "gun_magazine_23": make("magazine", "su"), "gun_crate_zu": make("crate_zu", "su")}
