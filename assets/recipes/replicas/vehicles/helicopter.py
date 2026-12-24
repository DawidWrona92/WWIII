"""Wspólne części śmigłowców: kadłub z przekrojów, łopaty, głowice, płaty i fotele."""
import numpy as np
from replica_shell import skin
from uaz469 import Uaz


class Helicopter(Uaz):
    HOME, KEEP, TWO_SIDED, DUST_TO = "air", ("damage_smoke_puff", "muzzle_flash"), ("paint", "glass"), 1.0
    MATERIALS = {**Uaz.MATERIALS, "paint": dict(color=(64, 68, 53), rough=.74, dust=.25), "blade": dict(color=(36, 37, 34), rough=.7, dust=.1), "steel": dict(color=(78, 80, 76), rough=.48, metal=.6, dust=.15), "seam": dict(color=(30, 32, 25), rough=.85, dust=.1),
                 "glass": dict(color=(22, 30, 29), rough=.06, alpha=.50, dust=.04), "ink": dict(color=(18, 19, 18), rough=.8, dust=.1), "yellow": dict(color=(190, 146, 34), rough=.7, dust=.1), "white": dict(color=(204, 202, 190), rough=.7, dust=.15), "red": dict(color=(150, 26, 24), rough=.7, dust=.15),
                 "liner": dict(color=(74, 78, 70), rough=.92, dust=.1), "soot": dict(color=(16, 15, 14), rough=.95, dust=.05), "seat": dict(color=(92, 74, 52), rough=.95, dust=.1), "suit": dict(color=(72, 78, 54), rough=.95, dust=.1), "helmet": dict(color=(58, 62, 44), rough=.5, dust=.1), "screen": dict(color=(34, 62, 48), rough=.2, dust=.0)}

    # ---------------------------------------------------------------- kadłub
    def half(self, corners, soft, count=5):
        """Połowa przekroju: łamana z zaokrąglonymi rogami, od spodu do góry; `soft` 0..1 dla każdego rogu."""
        p, out = np.asarray(corners, float), [corners[0]]
        for i in range(1, len(p) - 1):
            u, w = p[i - 1] - p[i], p[i + 1] - p[i]
            a, b = p[i] + u*.49*soft[i - 1], p[i] + w*.49*soft[i - 1]
            out += [tuple((1 - t)**2*a + 2*t*(1 - t)*p[i] + t*t*b) for t in np.linspace(0, 1, count)]
        return out + [corners[-1]]

    def body(self, stations, zs, soft, material="paint", tip=None, tail=None):
        """`stations` = [(z, (x, y), (x, y)...)] od przodu; przekroje dogładza PCHIP. Pierwszy i ostatni punkt leżą na osi."""
        from scipy.interpolate import PchipInterpolator
        s = sorted(stations, key=lambda q: q[0])
        f = PchipInterpolator([q[0] for q in s], np.array([np.ravel(q[1:]) for q in s]))
        rows = []
        for z in zs:
            h = self.half([tuple(q) for q in f(z).reshape(-1, 2)], soft)
            rows.append([(x, y, z) for x, y in h] + [(-x, y, z) for x, y in h[-2:0:-1]])
        for at, k in ((tip, 0), (tail, len(rows))):
            if at is not None:
                rows.insert(k, [at]*len(rows[-1]))
        return skin(rows, material, close=True)

    def foil(self, chord, thick, n=9):
        """Profil symetryczny: (wzdłuż cięciwy od noska 0..chord, grubość) dookoła."""
        t = .5 - .5*np.cos(np.linspace(0, np.pi, n))
        h = 5*thick*(.2969*np.sqrt(t) - .1260*t - .3516*t*t + .2843*t**3 - .1015*t**4)*1.03
        return np.vstack([np.column_stack([t, h]), np.column_stack([t, -h])[-2:0:-1]])*[chord, 1]

    def wing(self, sections, material="paint", axis="x"):
        """Płat z przekrojów (nosek (x, y, z), cięciwa ku -z, grubość); `axis` = kierunek grubości: "y" dla płata, "x" dla statecznika."""
        rows = []
        for at, chord, thick, *pitch in sections:
            q = self.foil(chord, thick)
            if pitch:                                                                  # kąt zaklinowania w stopniach, nosek w górę
                a = np.radians(pitch[0])
                q = np.column_stack([q[:, 0]*np.cos(a) + q[:, 1]*np.sin(a), q[:, 1]*np.cos(a) - q[:, 0]*np.sin(a)])
            d = np.column_stack([0*q[:, 0], q[:, 1], -q[:, 0]]) if axis == "y" else np.column_stack([q[:, 1], 0*q[:, 0], -q[:, 0]])
            r = np.asarray(at, float) + d
            rows.append(np.vstack([r, r[:1]]))
        return self.loft(rows, material)

    def flip(self, mesh):
        """Odbicie na drugą burtę."""
        mesh.vertices = mesh.vertices*[-1, 1, 1]
        mesh.triangles = mesh.triangles[:, ::-1]
        return mesh

    def inside(self, shell):
        """Wykładzina: to samo poszycie 3 cm głębiej, odwrócone do środka."""
        m = shell.mesh("liner", -.03)
        m.triangles = m.triangles[:, ::-1]
        m.normals = -m.normals
        return m

    # ---------------------------------------------------------------- wirnik
    def turned(self, mesh, angle, at, axis="y"):
        """Obrót o kąt w radianach wokół osi przez `at`."""
        c, s = np.cos(angle), np.sin(angle)
        m = {"y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "x": [[1, 0, 0], [0, c, -s], [0, s, c]]}[axis]
        mesh.vertices = (mesh.vertices - at) @ np.array(m).T + at
        return mesh

    def blade(self, root, tip, chord, thick, sweep=0., droop=0., twist=8., material="blade", taper=1., tip_chord=None, collar=True):
        """Łopata wzdłuż +X od `root` do `tip`; nosek ku +Z, zwichrzona, ze skośną końcówką i okuciem."""
        r = np.r_[np.linspace(root, tip*.93, 7), tip*.965, tip*.992, tip]
        rows = []
        for q in r:
            u = (q - root)/(tip - root)
            c = chord*(1 + (taper - 1)*u)*(1. if q < tip - .02 else .93)
            back = sweep*max(0., (q - tip*.93)/(tip*.07))
            f = self.foil(c, thick*c/chord*(1. if q < tip*.985 else .55))
            a = np.radians(twist*(.75 - u))
            x, y = f[:, 0] - .25*c, f[:, 1]
            p = np.column_stack([np.full(len(f), q), y*np.cos(a) - x*np.sin(a) - droop*u*u, -(x*np.cos(a) + y*np.sin(a)) - back])
            rows.append(np.vstack([p, p[:1]]))
        out = [self.loft(rows, material)]
        if collar:
            out += [self.box((root + .10, 0, 0), (.34, thick*1.5, chord*.55), "steel", bevel=.012), self.box((root + .10, 0, 0), (.10, thick*1.9, chord*.40), "steel", bevel=.008)]
        return out

    # ---------------------------------------------------------------- wnętrze
    def seat(self, at, w=.50, back=.72, armored=True, turn=0.):
        """Fotel załogi: miska pancerna, poduszki, zagłówek i pasy."""
        q = [self.box((0, 0, 0), (w, .10, .46), "cloth", bevel=.03), self.box((0, .05 + back/2, -.24), (w, back, .09), "cloth", (-7, 0, 0), .03), self.box((0, .12 + back, -.285), (.26, .20, .08), "cloth", bevel=.03), self.box((0, -.22, -.04), (w*.55, .32, .30), "under", bevel=.01)]
        if armored:
            q += [self.box((s*(w/2 + .02), .10, -.05), (.025, .32, .50), "liner", bevel=.008) for s in (1, -1)] + [self.box((0, .40, -.31), (w + .06, .95, .03), "liner", (-7, 0, 0), .008)]
        q += [self.tube([(s*.10, .86, -.20), (s*.12, .45, -.165), (s*.15, .07, -.10)], .016, "seat", 5) for s in (1, -1)]
        return [self.placed(m, at, (0, turn, 0)) for m in q]

    def crew(self, at, suit="suit"):
        """Pilot w hełmie, siedzący; `at` = środek siedziska."""
        q = [self.loft([[(x*w, y, z + d*c) for x, c in ((-1, 0), (-.7, 1), (0, 1.15), (.7, 1), (1, 0), (.7, -1), (0, -1), (-.7, -1), (-1, 0))] for y, w, z, d in ((.05, .17, -.09, .11), (.22, .165, -.10, .11), (.42, .205, -.12, .12), (.52, .19, -.12, .10), (.57, .07, -.11, .06), (.63, .055, -.10, .055))], suit)]
        q += [self.box((0, .33, .01), (.30, .28, .05), "cloth", bevel=.02), self.lathe([(0, -.155), (.075, -.14), (.118, -.08), (.132, 0), (.118, .075), (.07, .125), (0, .14)], "helmet", (0, .73, -.09), "y", 14), self.box((0, .72, .03), (.17, .085, .05), "black", bevel=.02), self.tube([(.09, .66, .0), (.05, .645, .05), (0, .645, .055)], .007, "black", 5)]
        for s in (1, -1):
            q += [self.tube([(s*.10, .09, -.02), (s*.15, .15, .30), (s*.16, .13, .42)], .075, suit, 8), self.tube([(s*.16, .12, .42), (s*.15, -.16, .52), (s*.15, -.28, .56)], .055, suit, 8), self.box((s*.15, -.31, .60), (.10, .08, .24), "black", bevel=.02),
                  self.tube([(s*.20, .49, -.12), (s*.25, .27, -.02), (s*.16, .20, .24)], .046, suit, 7), self.box((s*.14, .20, .28), (.07, .06, .10), "cloth", bevel=.02)]
        return [self.placed(m, at) for m in q]

    def cross(self, shell, way, at, size, lift=.004):
        """Czerwony krzyż na białym polu, po powierzchni; `at` = środek rzutu."""
        r = lambda w, h: [(at[0] + a*w/2, at[1] + b*h/2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return [shell.patch(way, r(size, size), "white", lift), shell.patch(way, r(size*.80, size*.26), "red", lift*2), shell.patch(way, r(size*.26, size*.80), "red", lift*2.2)]

    def star(self, shell, way, at, r):
        """Gwiazda czerwona z białym i czerwonym obrzeżem."""
        out, flip = [], {"l": -1, "r": 1}.get(way, 1)
        for k, (size, m) in enumerate(((r, "red"), (r*.92, "white"), (r*.76, "red"))):
            a = np.pi/2 + np.pi/5*np.arange(10)
            q = np.column_stack([flip*np.cos(a), np.sin(a)])*np.where(np.arange(10) % 2, .382*size, size)[:, None] + at
            out += [shell.patch(way, [at, q[i - 1], q[i], q[(i + 1) % 10]], m, .004 + .003*k) for i in range(0, 10, 2)]
        return out

    def rocket_pod(self, at, r, length, tubes, m="paint"):
        """Zasobnik rakiet: stożkowy przód z otworami w kręgach, `tubes` = [(liczba, promień kręgu)]."""
        x, y, z = at
        h = length/2
        out = [self.lathe([(0, h), (r*.80, h - .005), (r*.97, h - .10), (r, h - .20), (r, -h*.45), (r*.80, -h*.80), (r*.45, -h), (0, -h)][::-1], m, at, "z", 22)]
        for n, ring in tubes:
            for a in 2*np.pi*np.arange(n)/n + .2:
                out.append(self.lathe([(0, h - .012), (.026, h - .011), (.031, h + .03), (.036, h + .028), (.036, h - .03)][::1], "steel", (x + ring*np.cos(a), y + ring*np.sin(a), z), "z", 7))
        return out

    def slick(self, at, r, w, rim, out=1):
        """Koło lotnicze: bieżnik z podłużnymi rowkami, gładka tarcza."""
        h = w/2
        side = [(rim, -h*.80), (r*.72, -h), (r*.90, -h*.93), (r*.985, -h*.62)]
        ribs = [p for k in (-.42, 0., .42) for p in ((r, h*(k - .13)), (r*.972, h*(k - .10)), (r*.972, h*(k + .10)), (r, h*(k + .13)))]
        q = [self.lathe(side + ribs + [(a, -b) for a, b in side[::-1]] + [side[0]], "tyre", segments=28), self.lathe([(0, -h*.7), (rim*1.01, -h*.7), (rim*1.01, h*.7), (0, h*.7)], "paint", segments=20)]
        q.append(self.lathe([(0, out*h*.70), (rim*.95, out*h*.71), (rim*.9, out*h*.82), (rim*.5, out*h*.74), (rim*.42, out*h*.95), (0, out*h*.98)][::out], "paint", segments=20))
        return [self.placed(m, at) for m in q]

    def bench(self, at, w, turn=0.):
        """Siedzisko desantu: rurowa rama i płótno."""
        q = [self.box((0, .40, 0), (w, .03, .38), "seat", bevel=.01), self.box((0, .80, -.20), (w, .52, .025), "seat", (-5, 0, 0), .01)]
        for x in np.linspace(-w/2 + .02, w/2 - .02, max(2, int(w/.5) + 1)):
            q += [self.tube([(x, 0, .17), (x, .39, .17), (x, .39, -.19), (x, 1.10, -.235)], .012, "steel", 5), self.tube([(x, 0, -.17), (x, .39, -.17)], .012, "steel", 5)]
        q.append(self.tube([(-w/2, 1.08, -.232), (w/2, 1.08, -.232)], .012, "steel", 5))
        return [self.placed(m, at, (0, turn, 0)) for m in q]

    def m60d(self):
        """M60D w położeniu: czop w zerze, lufa ku +Z. (korpus, lufa)."""
        body = [self.box((0, .03, -.13), (.075, .10, .46), "black", bevel=.012), self.box((0, .09, -.10), (.085, .035, .32), "black", bevel=.01), self.box((-.10, .01, -.06), (.13, .16, .18), "paint", bevel=.012), self.box((.055, .05, -.02), (.05, .05, .10), "black"),
                self.tube([(0, .03, -.36), (0, .03, -.46)], .02, "black", 8), self.tube([(-.10, -.06, -.47), (-.10, .08, -.47), (.10, .08, -.47), (.10, -.06, -.47)], .013, "black", 7), self.box((0, .06, .24), (.06, .075, .30), "black", bevel=.02),
                self.tube([(0, -.02, .02), (0, -.12, .02)], .022, "steel", 8), self.box((0, .14, -.02), (.012, .07, .012), "black"),
                self.tube([(-.10, .06, -.05), (-.15, .11, -.04), (-.19, .06, -.03), (-.19, -.10, -.03)], .022, "brass_belt", 6)]
        barrel = [self.lathe([(0, .36), (.013, .36), (.013, .84), (.021, .85), (.021, .95), (.010, .955), (0, .90)], "black", (0, .055, 0), "z", 12), self.tube([(0, .02, .38), (0, .02, .66)], .013, "black", 8), self.box((0, .085, .82), (.01, .045, .02), "black")]
        return body, barrel
