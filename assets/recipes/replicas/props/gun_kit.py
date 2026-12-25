"""Amunicja i sprzęt obsługi dział: naboje, łuski, skrzynki. Oś naboju +z, środek w zerze; skrzynie stoją na ziemi."""
import numpy as np
from car import Car

ROUNDS = {"us": .0525, "su": .061}                                                    # promień pocisku 105 i 122 mm


class Kit(Car):
    MATERIALS = {**Car.MATERIALS, "olive": dict(color=(66, 74, 46), rough=.6, dust=.15), "brass": dict(color=(172, 134, 62), rough=.32, metal=.75, dust=.05), "fuze": dict(color=(150, 148, 140), rough=.35, metal=.6, dust=.05), "mark": dict(color=(196, 168, 60), rough=.7, dust=.1),
                 "copper": dict(color=(150, 84, 50), rough=.4, metal=.6, dust=.05), "hole": dict(color=(12, 11, 9), rough=.95, dust=0.), "wood": dict(color=(104, 96, 62), rough=.9, dust=.3), "wood2": dict(color=(88, 84, 56), rough=.9, dust=.3), "iron": dict(color=(48, 50, 46), rough=.6, dust=.2), "paint": dict(color=(86, 92, 58), rough=.62, dust=.3), "dark": dict(color=(52, 56, 38), rough=.7, dust=.3),
                 "paper": dict(color=(226, 222, 208), rough=.9, dust=0.), "cork": dict(color=(190, 134, 74), rough=.9, dust=0.), "ember": dict(color=(220, 74, 22), rough=.9, dust=0.), "tin": dict(color=(158, 156, 146), rough=.35, metal=.7, dust=.05), "stew": dict(color=(104, 58, 30), rough=.5, dust=0.),
                 "sheet": dict(color=(206, 202, 172), rough=.95, dust=.05), "sheet2": dict(color=(196, 194, 162), rough=.95, dust=.05), "road": dict(color=(150, 58, 44), rough=.9, dust=0.), "forest": dict(color=(126, 156, 104), rough=.95, dust=0.), "house": dict(color=(60, 56, 52), rough=.9, dust=0.)}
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
        if w == "bomb":                                                                # granat moździerzowy, nos w +z; M49A4 60 mm albo O-832 82 mm
            r, l = (.0295, .245) if self.side == "us" else (.0405, .330)
            body = [(.30, .010), (.36, .012), (.44, r*.62), (.54, r*.97), (.60, r), (.68, r), (.80, r*.86), (.90, r*.55), (.92, r*.50)]
            out = [self.lathe([(0, l*.30 - l/2)] + [(q, l*z - l/2) for z, q in body] + [(0, l*.92 - l/2)], "olive", (0, 0, 0), "z", 22), self.lathe([(0, l*.915 - l/2), (r*.5, l*.915 - l/2), (r*.42, l*.97 - l/2), (0, l*1.0 - l/2)], "fuze", (0, 0, 0), "z", 14),
                   self.lathe([(0, -l/2), (.009, -l/2), (.010, l*.31 - l/2), (0, l*.31 - l/2)], "dark", (0, 0, 0), "z", 10), self.lathe([(r*1.0, l*.605 - l/2), (r*1.015, l*.61 - l/2), (r*1.015, l*.655 - l/2), (r*1.0, l*.66 - l/2)], "mark" if self.side == "us" else "dark", (0, 0, 0), "z", 22)]
            fins = 8 if self.side == "us" else 10
            return out + [self.placed(self.box((0, r*.62, l*.09 - l/2), (.0022, r*.72, l*.17), "iron"), turn=(0, 0, 360/fins*k)) for k in range(fins)]
        if w == "bomb_box":                                                            # otwarta skrzynka z granatami na sztorc
            low = self.crate(.34, .26, .46)
            return low + [self.lathe([(0, .10), (.030, .10), (.034, .19), (.022, .27), (.010, .30), (0, .30)], "olive" if k % 2 else "paint", (x, 0, z), "y", 14) for k, (x, z) in enumerate((x, z) for x in (-.09, 0, .09) for z in (-.15, -.05, .05, .15))]
        if w == "missile_tube":                                                        # kontener pocisku, środek w zerze: TOW 1,28 m albo Fagot 1,10 m
            l, r, m = (1.28, .083, "olive") if self.side == "us" else (1.098, .066, "paint")
            out = [self.lathe([(0, -l/2), (r*.94, -l/2), (r, -l/2 + .01), (r, l/2 - .01), (r*.94, l/2), (0, l/2)], m, (0, 0, 0), "z", 26)]
            for z in (-l*.40, -l*.12, l*.18, l*.42):
                out += [self.lathe([(r, z - .018), (r*1.07, z - .015), (r*1.07, z + .015), (r, z + .018)], "dark", (0, 0, 0), "z", 26)]
            return out + [self.lathe([(r*1.0, l*.30), (r*1.012, l*.301), (r*1.012, l*.33), (r*1.0, l*.331)], "mark", (0, 0, 0), "z", 26), self.box((0, -r*1.05, -l*.05), (.03, .03, .14), "dark", bevel=.004), self.lathe([(0, -l/2 - .001), (r*.8, -l/2 - .001), (r*.8, -l/2 + .002), (0, -l/2 + .002)], "hole", (0, 0, 0), "z", 22)]
        if w == "canteen":                                                             # manierka w lewej dłoni, szyjka w +y
            m = "olive" if self.side == "us" else "iron"
            return [self.box((0, 0, 0), (.115, .15, .055), m, bevel=.022), self.lathe([(0, .07), (.016, .07), (.016, .095), (.019, .096), (.019, .118), (0, .118)], "black", (0, 0, 0), "y", 14)]
        if w == "smoke_can":                                                           # granat dymny M18 albo RDG-2, oś +y
            if self.side == "us":
                return [self.lathe([(0, -.06), (.031, -.06), (.032, -.055), (.032, .05), (.028, .058), (.012, .06), (.012, .078), (0, .078)], "olive", (0, 0, 0), "y", 18), self.box((.014, .045, 0), (.006, .10, .014), "iron"), self.lathe([(.032, .03), (.0325, .031), (.0325, .046), (.032, .047)], "mark", (0, 0, 0), "y", 18)]
            return [self.lathe([(0, -.12), (.023, -.12), (.0235, -.115), (.0235, .115), (.023, .12), (0, .12)], "wood", (0, 0, 0), "y", 16), self.lathe([(0, .119), (.025, .119), (.025, .135), (0, .135)], "iron", (0, 0, 0), "y", 16)]
        if w == "cigarette":                                                           # wzdłuż +z, filtr albo tutka w zerze; żar osobnym materiałem
            tip, l = ("cork", .084) if self.side == "us" else ("paper", .082)
            return [self.lathe([(0, 0), (.0044, 0), (.0044, .024), (0, .024)], tip, (0, 0, 0), "z", 10), self.lathe([(0, .024), (.0041, .024), (.0041, l - .007), (0, l - .007)], "paper", (0, 0, 0), "z", 10), self.lathe([(0, l - .007), (.0043, l - .007), (.0036, l), (0, l + .001)], "ember", (0, 0, 0), "z", 10)]
        if w == "can":                                                                 # otwarta konserwa, dno w -y; w dłoni
            r, h, m = (.037, .10, "olive") if self.side == "us" else (.049, .062, "tin")
            return [self.lathe([(0, -h/2), (r, -h/2), (r*1.03, -h/2 + .003), (r, -h/2 + .007), (r, h/2 - .005), (r*1.03, h/2 - .002), (r*1.02, h/2), (r*.94, h/2), (r*.94, h*.28), (0, h*.28)], m, (0, 0, 0), "y", 22), self.lathe([(0, h*.29), (r*.93, h*.29)], "stew", (0, 0, 0), "y", 18), self.placed(self.lathe([(0, 0), (r*.95, 0), (r*.95, .0015), (0, .0015)], "tin", (0, 0, 0), "y", 18), (0, h/2 + r*.8, -r*1.25), (68, 0, 0))]
        if w == "spoon":                                                               # trzonek w dłoni, czerpak w +z
            return [self.box((0, 0, .02), (.011, .003, .13), "tin", bevel=.001), self.placed(self.lathe([(0, -.004), (.012, -.002), (.017, .004), (.015, .004), (.010, 0), (0, -.001)], "tin", (0, 0, 0), "y", 14), (0, 0, .10))]
        if w == "map":                                                                 # rozłożona mapa, zgięcia co 14 cm, +y od czytającego do góry kartki
            out, n = [], 3
            for i in range(n):
                for j in range(2):
                    x, z = (i - 1)*.14, (j - .5)*.15
                    out.append(self.placed(self.box((0, 0, 0), (.139, .0012, .149), "sheet" if (i + j) % 2 else "sheet2"), (x, .004*(1 if i % 2 else -1), z), (0, 0, 5*(1 if i % 2 else -1)*(1 if i else 1))))
            lines = [((-.12, .0072, -.03), (.10, .0010, .004), "road"), ((.02, .0072, .05), (.16, .0010, .004), "road"), ((.05, .0074, -.06), (.11, .0010, .07), "forest"), ((-.13, .0074, .08), (.09, .0010, .05), "forest"), ((.13, .0074, .02), (.05, .0010, .09), "forest"), ((-.03, .0076, .015), (.03, .0010, .025), "house")]
            return out + [self.box(at, size, m, (0, turn, 0)) for (at, size, m), turn in zip(lines, (24, -12, 10, -20, 6, 0))]
        raise KeyError(w)


def make(what, side="us"):
    return lambda far: None if far else Kit(what, side)


PROPS = {"binocular": make("binocular"), "gun_round_105": make("round"), "gun_empty_105": make("empty"), "gun_crate_us": make("crate_us"), "gun_shell_122": make("shell", "su"), "gun_charge_122": make("charge", "su"),
         "gun_empty_122": make("empty", "su"), "gun_crate_su": make("crate_su", "su"), "gun_magazine_23": make("magazine", "su"), "gun_crate_zu": make("crate_zu", "su"),
         "bomb_us": make("bomb"), "bomb_su": make("bomb", "su"), "bomb_box_us": make("bomb_box"), "bomb_box_su": make("bomb_box", "su"), "missile_tube_us": make("missile_tube"), "missile_tube_su": make("missile_tube", "su"),
         "canteen_us": make("canteen"), "canteen_su": make("canteen", "su"), "cigarette_us": make("cigarette"), "cigarette_su": make("cigarette", "su"), "can_us": make("can"), "can_su": make("can", "su"), "spoon": make("spoon"), "field_map": make("map"), "smoke_can_us": make("smoke_can"), "smoke_can_su": make("smoke_can", "su")}
