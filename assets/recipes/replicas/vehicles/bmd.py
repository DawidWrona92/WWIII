"""Rodzina BMD-1 / BTR-D: kadłub i zawieszenie z rysunku czterech rzutów, tor gąsienicy liczony z kół (źródła i luki w su_bmd1.json)."""
import numpy as np
from uaz469 import Uaz

P, T, G, L, R, W, K = "alpen_bmd_4bo", "alpen_bmd_4bo_trim", "alpen_bmd_gunmetal", "alpen_bmd_glass", "alpen_bmd_rubber", "alpen_bmd_wheel_steel", "steel_dark"
TX, ROAD, THICK = 1.19, .252, .026
NOTCH, FLOOR = .617, 1.218                                                            # wnęka z tyłu: połowa szerokości i wysokość dna


class Bmd(Uaz):
    MATERIALS = {**Uaz.MATERIALS, P: dict(color=(80, 88, 58), rough=.62, metal=.12, dust=.22), T: dict(color=(66, 73, 48), rough=.64, metal=.12, dust=.22), G: dict(color=(44, 45, 44), rough=.5, metal=.5, dust=.15), L: dict(color=(150, 166, 168), rough=.12, metal=.05, dust=.05),
                 R: dict(color=(34, 34, 33), rough=.93, dust=.35), W: dict(color=(74, 80, 54), rough=.66, metal=.3, dust=.35), K: dict(color=(78, 70, 60), rough=.6, metal=.55, dust=.35), "wood": dict(color=(108, 96, 70), rough=.9, dust=.3)}
    KEEP = ("exhaust_puff", "smoke_can_l", "smoke_can_r", "muzzle_flash")
    RADIUS, WIDTH, DUST_TO, LINKS = ROAD + THICK, .247, 1.2, 77
    AXLES, SPROCKET, IDLER, ROLLERS = (-1.425, -.712, 0., .712, 1.425), (-2.018, .629, .185), (2.041, .681, .205), (-1.076, -.364, .356, 1.070)
    FRONT = REAR = 0.                                                                 # wydłużenie kadłuba (BTR-D)

    def __init__(self):
        r = self.RADIUS
        self.NODES = {"track_l": (TX, 0, 0), "track_r": (-TX, 0, 0), **self.NODES}
        self.SHARE = {}
        for s in "lr":
            for i, z in enumerate(self.AXLES):
                self.NODES[f"road_{s}{i}"] = (0, r, z)
            for i, z in enumerate(self.ROLLERS):
                self.NODES[f"roller_{s}{i}"] = (0, .767, z)
            self.NODES[f"sprocket_{s}"], self.NODES[f"idler_{s}"] = (0, self.SPROCKET[1], self.SPROCKET[0]), (0, self.IDLER[1], self.IDLER[0])
            self.SHARE |= {f"road_{s}{i}": f"road_{s}0" for i in range(1, len(self.AXLES))} | {f"roller_{s}{i}": "roller_l0" for i in range(len(self.ROLLERS)) if (s, i) != ("l", 0)}
            self.SHARE |= {f"link_{s}{i}": "link_l0" for i in range(self.LINKS) if (s, i) != ("l", 0)}
        self.path()
        for s in "lr":
            for i in range(self.LINKS):
                q, _ = self.link(i)
                self.NODES[f"link_{s}{i}"] = tuple(q)

    # --- gąsienica
    def path(self):
        """Obwód: dół i końce = otoczka kół, góra opada między rolkami. Punkty (z, y) od tyłu dołem do przodu."""
        o = THICK*.5
        a = 2*np.pi*np.arange(180)/180
        ring = lambda z, y, r: np.column_stack([z + (r + o)*np.cos(a), y + (r + o)*np.sin(a)])
        (sz, sy, sr), (iz, iy, ir) = self.SPROCKET, self.IDLER
        P2 = np.vstack([ring(sz, sy, sr), ring(iz, iy, ir)] + [ring(z, self.RADIUS, ROAD) for z in self.AXLES])
        P2 = P2[np.lexsort((P2[:, 1], P2[:, 0]))]
        low = []
        for p in P2:                                                                  # dolna otoczka od najdalszego tyłu do przodu
            while len(low) > 1 and np.cross(low[-1] - low[-2], p - low[-1]) <= 0:
                low.pop()
            low.append(p)
        arc = lambda z, y, r, u, v: [np.array([z + (r + o)*np.cos(t), y + (r + o)*np.sin(t)]) for t in np.radians(np.linspace(u, v, 14))]
        top = [(iz, iy + ir + o)]
        rolls = sorted(self.ROLLERS, reverse=True)
        y = .767 + .094 + o
        for i, z in enumerate(rolls):
            back = rolls[i - 1] if i else iz
            top += [((back + z)/2, (y if i else (y + iy + ir + o)/2) - .035), (z, y)]
        top += [((rolls[-1] + sz)/2, (y + sy + sr + o)/2 - .03), (sz, sy + sr + o)]
        from surface import smooth
        upper = smooth(np.array([(0, b, a_) for a_, b in top]), 90)[:, [2, 1]]
        ends = arc(iz, iy, ir, 0, 88)[1:], arc(sz, sy, sr, 92, 180)[1:-1]
        q = np.vstack([low, ends[0], upper, ends[1], low[:1]])
        q = q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6]]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        self.total, self.pitch = s[-1], s[-1]/self.LINKS
        self.at = lambda t: np.column_stack([np.interp(np.mod(t, self.total), s, q[:, k]) for k in (0, 1)])

    def link(self, i):
        """Ogniwo o numerze i (ułamkowy = w ruchu): położenie i obrót; oś z ogniwa wzdłuż toru."""
        i = np.atleast_1d(np.asarray(i, float))
        h = self.pitch*.5
        a, b = self.at(i*self.pitch - h), self.at(i*self.pitch + h)
        d, m = b - a, (a + b)/2
        t = np.unwrap(np.arctan2(-d[:, 1], d[:, 0]))
        pos = np.column_stack([0*t, m[:, 1], m[:, 0]])
        quat = np.column_stack([np.sin(t/2), 0*t, 0*t, np.cos(t/2)])
        return (pos[0], quat[0]) if len(i) == 1 else (pos, quat)

    def pose(self, node):
        return self.link(int(node[6:]))[1] if node.startswith("link_") else None

    def motion(self, clip, node, duration):
        steps = {"drive": 8, "turn": 6}.get(clip, 1)
        if not node.startswith("link_"):
            return None
        u = np.linspace(0, 1, 3*steps + 1)
        return (u*duration, *self.link(int(node[6:]) - u*steps))

    def shoe(self, at):
        h = self.pitch
        q = [self.cube((.100, .022, h*.98), K)]
        for z in (-h*.25, h*.25):                                                     # dwa ostrogi na ogniwo: podziałka w grze jest rzadsza niż w wozie
            q.append(self.placed(self.cube((.240, .034, h*.24), K), (0, -.003, z)))
        for s in (1, -1):
            q.append(self.placed(self.cube((.040, .024, h*.96), K), (s*.088, 0, 0)))
        horn = [[(x*w, y, z*d) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))] for y, w, d in ((.008, .014, .030), (.045, .010, .018), (.062, .011, .024), (.075, .007, .014))]
        q.append(self.loft(horn, K))
        rot = lambda m: self.spun(m, self.pose("link_l0"))
        return [self.placed(rot(m), at) for m in q]

    def spun(self, m, q):
        t = 2*np.arctan2(q[0], q[3])
        c, s = np.cos(t), np.sin(t)
        m.vertices = m.vertices @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T
        return m

    # --- koła
    def disc(self, at, s, r, width, ribs=10):
        """Podwójne koło nośne: dwa bandaże, tarcza z żebrami i piastą; s = strona zewnętrzna."""
        h, g = width/2, .026
        q = []
        for k in (1, -1):
            q.append(self.lathe([(r - .036, k*g), (r, k*(g + .004)), (r, k*(h - .010)), (r - .010, k*h), (r - .036, k*h), (r - .036, k*g)][::k], R, segments=26))
        q.append(self.lathe([(0, -s*h*.7), (r*.80, -s*h*.7), (r*.83, -s*h*.98), (r - .034, -s*h*.98), (r - .034, s*h*.98), (r*.80, s*h*.98), (r*.76, s*h*.55), (r*.40, s*h*.42), (r*.30, s*h*.72), (r*.20, s*h*.78), (r*.19, s*(h + .012)), (0, s*(h + .016))][::s], W, segments=24))
        for k in range(ribs):
            a = 2*np.pi*(k + .5*(k % 2)*.5)/ribs
            m = self.placed(self.cube((.030, r*.44, .018), W), (s*h*.62, r*.56, 0))
            c, d = np.cos(a), np.sin(a)
            m.vertices = m.vertices @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]).T
            q.append(m)
        for k in range(ribs//2):
            a = 2*np.pi*(k + .3)/(ribs//2)
            q.append(self.lathe([(0, 0), (.020, 0), (.020, .004), (0, .005)] if s > 0 else [(0, 0), (.020, 0), (.020, -.004), (0, -.005)], W, (s*h*.50, r*.60*np.cos(a), r*.60*np.sin(a)), segments=7))
        return [self.placed(m, at) for m in q]

    def sprocket(self, at, s):
        z, y, r = self.SPROCKET
        q = [self.lathe([(0, -.055), (r, -.055), (r, -.030), (r*.55, -.02), (r*.55, .02), (r, .030), (r, .055), (0, .055)], W, segments=26), self.lathe([(0, 0), (r*.95, 0), (r*.98, s*.09), (r*.80, s*.095), (r*.55, s*.07), (r*.32, s*.075), (r*.28, s*.115), (0, s*.12)][::s], W, segments=26)]
        for k in range(8):
            a = 2*np.pi*k/8
            q.append(self.lathe([(0, 0), (.018, 0), (.018, s*.006), (0, s*.007)][::1 if s > 0 else 1], G, (s*.084, r*.68*np.cos(a), r*.68*np.sin(a)), segments=8))
        n = 13
        for k in range(n):
            a = 2*np.pi*k/n
            c, d = np.cos(a), np.sin(a)
            for e in (1, -1):
                m = self.placed(self.cube((.022, .05, .042), K), (e*.043, r + .012, 0))
                m.vertices = m.vertices @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]).T
                q.append(m)
        return [self.placed(m, at) for m in q]

    def running(self):
        out = {"link_l0": self.shoe(np.add(self.NODES["link_l0"], (TX, 0, 0)))}
        for k, s in (("l", 1), ("r", -1)):
            w = lambda n: np.add(self.NODES[f"{n}_{k}" if n[-1] not in "0" else n], (s*TX, 0, 0))
            out[f"road_{k}0"] = self.disc((s*TX, self.RADIUS, self.AXLES[0]), s, ROAD, .19)
            out[f"idler_{k}"] = self.disc((s*TX, self.IDLER[1], self.IDLER[0]), s, self.IDLER[2], .18, 6)
            out[f"sprocket_{k}"] = self.sprocket((s*TX, self.SPROCKET[1], self.SPROCKET[0]), s)
        out["roller_l0"] = [self.lathe([(.055, k*.022), (.094, k*.022), (.094, k*.080), (.055, k*.085), (.055, k*.022)][::k], R, (TX, .767, self.ROLLERS[0]), segments=18) for k in (1, -1)]
        out["roller_l0"].append(self.lathe([(0, -.092), (.030, -.092), (.035, -.078), (.057, -.078), (.057, .078), (.035, .078), (.030, .092), (0, .092)], W, (TX, .767, self.ROLLERS[0]), segments=14))
        return out

    # --- kadłub
    def f(self, z):
        """Wydłużenie: przód przesunięty do przodu, tył do tyłu, środek rozciągnięty."""
        return z + np.interp(z, [-1.4, 1.1], [-self.REAR, self.FRONT])

    def side_x(self, z):
        """Połowa szerokości boku nad gąsienicą."""
        return float(np.interp(z, [self.f(1.115), self.f(2.79)], [1.31, 1.009]))

    def glacis(self, x, z, lift=0.):
        """Punkt na pochylonej płycie przedniej."""
        k = .2656/.923
        n = np.array([0, 1, k])/np.hypot(1, k)
        return np.array([x, 1.495 - k*(z - self.f(2.215)), z]) + n*lift

    def hull(self):
        f = self.f
        def ring(z, x, top, bevel, low, deck=None):
            d = x - .045 if deck is None else deck
            h = [(d, top), (x, bevel), (x, low)]
            return [(a, b, z) for a, b in h] + [(-a, b, z) for a, b in h[::-1]] + [(d, top, z)]
        rows = [ring(f(-.10), 1.31, 1.495, 1.435, .995), ring(f(1.115), 1.31, 1.495, 1.435, .995), ring(f(2.215), 1.112, 1.495, 1.43, .97), ring(f(2.79), 1.009, 1.330, 1.30, .96), ring(f(2.93), .757, 1.289, 1.27, 1.075), ring(f(3.138), .012, 1.232, 1.226, 1.215, .010)]
        # tył: dwie skrzynie nad gąsienicami, między nimi wnęka z pokrywą silnika i skośnym włazem desantu
        box = lambda z, top, bevel, low, d: [(NOTCH, top, z), (d, top, z), (1.31, bevel, z), (1.31, low, z), (NOTCH, low, z), (NOTCH, top, z)]
        out = [self.loft(rows, P)] + self.both(self.loft([box(f(-2.283), 1.118, 1.10, 1.0, 1.29), box(f(-1.989), 1.495, 1.435, .995, 1.265), box(f(-.10), 1.495, 1.435, .995, 1.265)], P))
        out.append(self.plate([(f(a), c) for a, c in ((-.10, .995), (-.10, 1.495), (-.47, 1.495), (-.77, FLOOR), (-1.70, FLOOR), (-2.283, 1.005), (-2.283, .985))], 2*NOTCH - .004, P, bevel=.001))
        ring2 = lambda z, x, lo, hi: [(x, hi, z), (x, lo, z), (-x, lo, z), (-x, hi, z), (x, hi, z)]
        body = [ring2(f(-2.25), 1.054, .72, 1.02), ring2(f(-2.21), 1.054, .442, 1.02), ring2(f(1.877), 1.054, .442, 1.02), ring2(f(2.358), 1.035, .598, 1.02), ring2(f(2.79), .995, .945, 1.02)]
        out.append(self.loft(body, P))
        # dziób: rant łączący płyty
        rim = [(1.009, 1.313, f(2.79)), (.757, 1.278, f(2.93)), (0, 1.226, f(3.138)), (-.757, 1.278, f(2.93)), (-1.009, 1.313, f(2.79))]
        out.append(self.tube(rim, .010, T, 5))
        out += self.both(self.tube([(1.013, .965, f(2.785)), (1.013, 1.31, f(2.79)), (1.116, 1.432, f(2.215)), (1.313, 1.437, f(1.115)), (1.313, 1.437, f(-1.98))], .007, T, 5))
        # błotniki nad gąsienicą z przodu i z tyłu
        guard = [(1.05, .985), (1.90, .955), (2.20, .915), (2.42, .80), (2.44, .72), (2.425, .72), (2.40, .785), (2.19, .895), (1.90, .935), (1.05, .965)]
        out += self.both(self.plate([(f(a), b) for a, b in guard], .275, T, x=1.185, bevel=.003), self.box((1.185, .93, f(-2.29)), (.26, .16, .012), R, (-8, 0, 0)))
        for z in self.AXLES:                                                          # wahacze
            y, zz = .50, z + .356
            out += self.both(self.tube([(1.075, self.RADIUS, z), (1.075, y, zz)], .030, T, 8), self.lathe([(0, 1.0), (.055, 1.0), (.055, 1.10), (.03, 1.115), (0, 1.115)], T, (0, y, zz), segments=14))
        for z in self.AXLES[1:]:
            out += self.both(self.box((1.075, .74, z), (.06, .13, .08), T, (14, 0, 0), .015))
        out += self.both(*[self.lathe([(0, 1.0), (.035, 1.0), (.035, 1.12), (0, 1.12)], T, (0, .767, z), segments=10) for z in self.ROLLERS])
        out += self.both(self.lathe([(0, 1.0), (.10, 1.0), (.10, 1.09), (0, 1.09)], T, (0, self.IDLER[1], self.IDLER[0]), segments=16), self.lathe([(0, 1.0), (.13, 1.0), (.12, 1.09), (0, 1.09)], T, (0, self.SPROCKET[1], self.SPROCKET[0]), segments=16))
        return out + self.deck() + self.stern() + self.bow()

    def dots(self, centres, normal, r, material):
        """Otwory blachy perforowanej: płaskie sześciokąty na powierzchni."""
        from forge.mesh import Mesh
        a = np.pi*np.arange(6)/3
        n = np.asarray(normal, float)
        u = np.array([1., 0, 0])
        w = np.cross(n, u)
        ring = r*(np.cos(a)[:, None]*u + np.sin(a)[:, None]*w)
        v = np.vstack([c + ring for c in centres])
        t = np.vstack([np.array([(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 5, 4)]) + 6*i for i in range(len(centres))])
        if np.cross(v[t[0, 1]] - v[t[0, 0]], v[t[0, 2]] - v[t[0, 0]]) @ n < 0:
            t = t[:, ::-1]
        z = np.zeros(len(t), int)
        return Mesh(v, t, z, z.copy(), [material], ["body"])

    def scope(self, x, y, z, yaw=0., w=.17):
        """Peryskop pod pancernym daszkiem."""
        t = (0, yaw, 0)
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        return [self.box((x, y + .038, z), (w, .085, .10), P, t, .012), self.box((x + .051*s, y + .040, z + .051*c), (w*.80, .050, .006), L, t, .002)]

    def lid(self, outline, y, m=P, thick=.030):
        """Pokrywa włazu z uszczelką i rantem: obrys (x, z)."""
        a = np.asarray(outline, float)
        c = a.mean(0)
        return [self.slab((c + (a - c)*1.05).tolist(), y + .006, .016, T, .003), self.slab(a.tolist(), y + thick*.5 + .012, thick, m, .010)]

    def deck(self):
        f, y = self.f, 1.495
        out = []
        # właz desantu: część płaska i skośna z wziernikiem, zawiasy z drążkiem
        out += [self.box((0, y + .012, f(-.285)), (1.16, .030, .345), P, bevel=.010)] + self.both(self.box((.42, y + .045, f(-.075)), (.10, .06, .09), T, bevel=.012)) + [self.tube([(-.62, y + .05, f(-.06)), (.66, y + .05, f(-.06))], .014, T, 6)]
        h, d = 1.495 - FLOOR, .30*(1 + (f(-.47) - f(-.77) - .30)/.30)
        up = np.degrees(np.arctan2(h, d))
        on = lambda x, u, w: np.array([x, FLOOR + h*u, f(-.77) + d*u]) + w*np.array([0, d, -h])/np.hypot(h, d)
        flat = lambda x, u, size, m, w, b=.006: self.box(on(x, u, w), size, m, (-up, 0, 0), b)
        out += [flat(0, .53, (1.16, .030, .84*np.hypot(h, d)), P, .010, .010), flat(-.18, .55, (.17, .020, .17), T, .032, .008), flat(-.18, .55, (.10, .012, .06), L, .044, .002), flat(.20, .80, (.12, .025, .025), G, .032)]
        out += self.both(flat(.50, .14, (.07, .05, .05), T, .020), flat(.40, .14, (.035, .05, .05), T, .020))
        # dno wnęki: pokrywa silnika z przetłoczeniami, za nią skośna płyta z dwiema kratami
        out += self.lid(self.round_corners([(-.56, f(-1.63)), (.56, f(-1.63)), (.56, f(-.88)), (-.56, f(-.88))], .09), FLOOR, thick=.024)
        for x in (-.39, -.195, 0, .195, .39):
            out.append(self.box((x, FLOOR + .038, f(-1.255)), (.165, .024, .62), P, bevel=.011))
        out.append(self.box((0, FLOOR + .004, f(-1.70)), (1.20, .014, .05), T, bevel=.004))
        k = (FLOOR - 1.005)/.583
        n = np.array([0, 1, -k])/np.hypot(1, k)
        ramp = lambda x, z, w: np.array([x, FLOOR + k*(z + 1.70), f(z)]) + n*w
        tilt = -np.degrees(np.arctan(k))
        for q in (1, -1):
            out.append(self.box(ramp(q*.135, -1.985, .004), (.25, .014, .34), T, (tilt, 0, 0), .005))
            c = [ramp(q*.135 + .029*(i - 3.5 + .5*(j % 2) - .25), -1.985 + .034*(j - 4), .0125) for i in range(8) for j in range(9)]
            out.append(self.dots(c, n, .0095, G))
        bolts = [ramp(x, z, 0) for z in (-1.76, -2.235) for x in (-.56, -.28, 0, .28, .56)] + [ramp(s*.585, -2.0, 0) for s in (1, -1)] + [np.array([s*.59, FLOOR, f(z)]) for s in (1, -1) for z in (-1.60, -1.25, -.90)]
        out += [self.box(c + n*.006, (.034, .014, .020), T, (tilt, 0, 0), .003) for c in bolts]
        for s in (1, -1):
            out += [self.box((s*.955, y + .004, f(-1.74)), (.65, .020, .46), T, bevel=.006), self.box((s*.955, y + .008, f(-1.74)), (.60, .018, .40), G, bevel=.002)]
            for k in range(9):
                out.append(self.box((s*.955, y + .018, f(-1.74) - .18 + .045*k), (.60, .012, .010), T, bevel=.002))
            for x, z in ((.86, -1.14), (.92, -.93), (1.02, -1.02)):
                out.append(self.lathe([(0, 0), (.075, 0), (.075, .012), (.045, .020), (.040, .012), (0, .014)], T, (s*x, y, f(z)), "y", 14))
        # wlot powietrza po prawej, podstawa anteny po lewej, zawiasy do systemu spadochronowego
        out += [self.box((-1.05, y + .035, f(-.70)), (.44, .07, .44), P, bevel=.02), self.lathe([(0, 0), (.115, 0), (.115, .03), (.09, .045), (0, .045)], T, (-1.13, y + .065, f(-.70)), "y", 20)]
        for z in (-.52, .655):
            out += self.both(*[self.box((1.325, 1.42, f(z) + .048*k), (.035, .13, .022), T, bevel=.005) for k in (-1, 0, 1)])
        # boczne strzelnice z klapkami
        out += self.both(self.lathe([(0, 1.30), (.072, 1.30), (.072, 1.322), (.045, 1.332), (0, 1.332)], T, (0, 1.30, f(-1.05)), segments=20))
        return out

    def bow_crew(self):
        """Dwa włazy strzelców, peryskopy i kaemy kursowe."""
        f, y, out = self.f, 1.495, []
        for s in (1, -1):
            a = np.radians(np.linspace(-90, 90, 13))
            lid = np.vstack([np.column_stack([.25*np.sin(a), .20*np.cos(a)]), [(.25, -.06), (-.25, -.06)]])
            t = np.radians(-s*58)
            turn = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
            out += self.lid(lid @ turn.T*[1, 1] + (s*.93, f(1.33)), y)
            out += [self.lathe([(0, 0), (.165, 0), (.165, .018), (.125, .045), (.05, .055), (0, .055)], P, (s*.72, y, f(1.77)), "y", 22)] + self.scope(s*.72, y + .04, f(1.77), 0, .14) + self.scope(s*.90, y, f(1.66), s*78, .15) + self.scope(s*.60, y, f(1.52), s*68, .15)
            # kula i lufa PKT
            out += [self.lathe([(0, -.05), (.060, -.03), (.066, .02), (.045, .06), (0, .07)], T, (s*1.09, 1.435, f(2.20)), "z", 16), self.lathe([(0, .02), (.018, .03), (.018, .22), (.024, .225), (.024, .30), (0, .30)], G, (s*1.09, 1.435, f(2.20)), "z", 10)]
        return out

    def driver(self):
        f, y = self.f, 1.495
        a = 2*np.pi*np.arange(28)/28
        out = self.lid(np.column_stack([.25*np.cos(a), f(1.80) + .25*np.sin(a)]), y + .02, thick=.05)
        return out + self.scope(0, y + .01, f(2.13)) + self.scope(.215, y + .01, f(2.06), 32) + self.scope(-.215, y + .01, f(2.06), -32) + [self.box((0, y + .012, f(2.20)), (.62, .035, .02), T)]

    def bow(self):
        f, out = self.f, []
        up = np.degrees(np.arctan2(.2656, .923))
        # falochron złożony na płycie, żaluzje chłodnicy
        c = self.glacis(0, f(2.58), .016)
        out += [self.box(c, (1.36, .018, .56), P, (up, 0, 0), .006), self.box(self.glacis(0, f(2.84), .028), (1.30, .022, .07), T, (up, 0, 0), .006)]
        for k in range(7):
            for s in (1, -1):
                out.append(self.box(self.glacis(s*.18, f(2.40) + .055*k, .030), (.30, .008, .026), G, (up + 16, 0, 0), .002))
        out += self.both(self.box(self.glacis(.52, f(2.34), .034), (.09, .03, .06), T, (up, 0, 0), .008))
        for s in (1, -1):
            # reflektory: w gnieździe dziobu i na boku
            at = np.array([s*.885, 1.235, f(2.835)])
            out += [self.placed(self.lathe([(0, -.05), (.10, -.05), (.105, .012), (.092, .024), (.084, .010), (0, .010)], T, segments=20, axis="z"), at, (0, s*28, 0)), self.placed(self.lathe([(0, 0), (.082, .010), (.05, .026), (0, .030)], L, segments=18, axis="z"), at, (0, s*28, 0))]
            z = f(2.10)
            x = self.side_x(z) + .085
            out += [self.lathe([(0, -.13), (.05, -.12), (.082, -.05), (.088, .02), (.080, .03), (0, .025)], T, (s*x, 1.33, z), "z", 20), self.lathe([(0, .02), (.076, .026), (.045, .040), (0, .043)], L if s > 0 else G, (s*x, 1.33, z), "z", 18), self.box((s*(x - .07), 1.30, z - .04), (.09, .035, .06), T)]
            out += [self.tube([(s*(x - .02), 1.255, z - .02), (s*(self.side_x(f(1.9)) + .02), 1.20, f(1.86)), (s*(self.side_x(f(1.7)) + .012), 1.22, f(1.66))], .007, G, 5)]
            # łopata i uchwyty na boku
            q = lambda u: (s*(self.side_x(u) + .024), 1.10, u)
            if s > 0:
                out += [self.tube([q(f(1.35)), q(f(2.30))], .015, "wood", 7), self.box(np.add(q(f(2.42)), (0, 0, 0)), (.012, .16, .24), G, (0, -9.6, 0), .004)]
            else:
                out += [self.tube([q(f(1.30)), q(f(2.48))], .013, G, 7)]
            out += [self.box((s*.70, .50, f(2.12)), (.13, .10, .06), T, (-20, 0, 0), .012), self.tube([(s*.70, .52, f(2.14)), (s*.70, .48, f(2.24)), (s*.70, .56, f(2.27)), (s*.70, .60, f(2.23))], .016, G, 7, 8)]
        return out

    def stern(self):
        f, z, out = self.f, self.f(-2.283), []
        for s in (1, -1):
            # klapy pędników wodnych z dźwignią, światła
            out += [self.lathe([(0, .02), (.165, .02), (.165, -.005), (.14, -.022), (.125, -.012), (.10, -.03), (0, -.034)][::-1], T, (s*.79, .84, z + .03), "z", 24), self.box((s*.79, .75, z - .02), (.028, .26, .022), G), self.lathe([(0, -.02), (.035, -.02), (.035, .02), (0, .02)], T, (s*.79, .63, z - .01), "z", 10)]
            k = lambda u: (1.118 + (1.495 - 1.118)*u, z + (f(-1.989) - z)*u)
            y1, z1 = k(.70)
            out += [self.lathe([(0, .02), (.032, .02), (.032, -.035), (0, -.038)][::-1], "rear", (s*1.22, y1, z1), "z", 12), self.box((s*.74, y1, z1 - .005), (.10, .12, .03), T, (38, 0, 0), .01), self.box((s*1.0, k(.86)[0], k(.86)[1] - .01), (.05, .05, .04), T, (38, 0, 0)), self.tube([(s*.655, k(.95)[0], k(.95)[1] - .012), (s*.655, k(.55)[0], k(.55)[1] - .03)], .022, T, 7),
                    self.tube([(s*.45, .56, z + .05), (s*.45, .52, z - .02), (s*.45, .60, z - .05), (s*.45, .64, z - .01)], .016, G, 7, 8)]
        out += [self.box((0, .47, z + .045), (2.02, .075, .05), T), self.box((0, .70, z + .01), (.12, .17, .05), T, bevel=.012), self.tube([(0, .74, z - .02), (0, .74, z - .09), (0, .66, z - .10), (0, .64, z - .03)], .018, G, 7, 8)]
        # lina holownicza ułożona na rufie
        t = np.linspace(-1, 1, 15)
        out.append(self.tube(np.column_stack([.56*t, .95 - .10*(1 - t*t), np.full(15, z - .012)]), .011, G, 6))
        return out
