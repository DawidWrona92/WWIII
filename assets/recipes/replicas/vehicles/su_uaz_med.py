"""UAZ-452A „buchanka", sanitarka. Odczyty z rysunku wymiarowego trzech rzutów (źródła i luki w su_uaz_med.json)."""
import numpy as np
from replica_vehicle import Vehicle
from surface import Skin, polygon, smooth

# wysokość: (pół szerokości, przód na osi, tył na osi), w metrach
LEVELS = {.42: (.862, 1.99, -1.98), .55: (.885, 2.045, -2.0), .70: (.92, 2.07, -2.03), .85: (.94, 2.08, -2.045), 1.0: (.942, 2.08, -2.05), 1.1: (.941, 2.07, -2.052), 1.2: (.937, 2.045, -2.05),
          1.265: (.927, 2.018, -2.047), 1.30: (.912, 1.988, -2.045), 1.322: (.898, 1.955, -2.04), 1.34: (.889, 1.905, -2.036), 1.385: (.886, 1.876, -2.03), 1.6: (.87, 1.765, -1.99), 1.84: (.848, 1.645, -1.928),
          1.872: (.835, 1.655, -1.95), 1.90: (.80, 1.625, -1.935), 1.93: (.71, 1.59, -1.91), 1.955: (.62, 1.56, -1.87), 1.98: (.50, 1.52, -1.80), 1.998: (.35, 1.47, -1.73), 2.008: (.2, 1.44, -1.69), 2.013: (.04, 1.41, -1.65)}
# obrys z góry: udział szerokości -> cofnięcie od przodu; dół i kabina osobno
LOWER = [(0, 0), (.22, .006), (.43, .022), (.64, .062), (.80, .12), (.89, .20), (.955, .35), (.99, .60), (1., .86)]
UPPER = [(0, 0), (.22, .010), (.48, .045), (.71, .10), (.84, .165), (.91, .24), (.96, .37), (.985, .55), (1., .82)]
SIDE = [(.905, 1.365), (1.545, 1.365), (1.345, 1.775), (.905, 1.775)]
WINDOWS = [[(.385, 1.365), (.765, 1.365), (.765, 1.775), (.385, 1.775)], [(-.55, 1.365), (.285, 1.365), (.285, 1.775), (-.55, 1.775)],
           [(-1.475, 1.365), (-.63, 1.365), (-.63, 1.775), (-1.475, 1.775)], [(-1.94, 1.365), (-1.535, 1.365), (-1.535, 1.775), (-1.865, 1.775)]]
SCREEN = [(-.775, 1.39), (.775, 1.39), (.715, 1.785), (0, 1.812), (-.715, 1.785)]
BACK = [(.07, 1.42), (.59, 1.42), (.575, 1.74), (.07, 1.74)]
ARCH_F = [(1.56, .30), (1.52, .50), (1.45, .655), (1.385, .705), (.905, .705), (.855, .665), (.765, .42), (.74, .30)]
ARCH_R = [(-.72, .30), (-.77, .43), (-.85, .63), (-.905, .675), (-1.385, .675), (-1.455, .64), (-1.50, .50), (-1.52, .30)]
KEYS = np.array(sorted(LEVELS))


class Replica(Vehicle):
    RADIUS, WIDTH = .374, .215
    NODES = {"hub_f_l": (.7225, .374, 1.15), "hub_f_r": (-.7225, .374, 1.15), "hub_r_l": (.7225, .374, -1.15), "hub_r_r": (-.7225, .374, -1.15)}
    KEEP = ("exhaust_puff", "smoke_can_l", "smoke_can_r")
    TWO_SIDED = ("paint", "glass", "frost", "seam", "red", "white", "lattice")
    DUST_TO = 1.25
    MATERIALS = dict(paint=dict(color=(84, 92, 62), rough=.62, dust=.62), under=dict(color=(34, 35, 32), rough=.9, dust=.9), steel=dict(color=(74, 81, 56), rough=.6, dust=.55), black=dict(color=(24, 25, 24), rough=.7, dust=.3),
                     tyre=dict(color=(30, 30, 29), rough=.92, dust=.5), glass=dict(color=(26, 34, 34), rough=.08, alpha=.55, dust=.1), frost=dict(color=(176, 182, 176), rough=.35, dust=.25), seam=dict(color=(28, 31, 22), rough=.9, dust=.3),
                     lamp=dict(color=(150, 156, 152), rough=.1, metal=.35, dust=.1), amber=dict(color=(196, 98, 24), rough=.25, dust=.1), rear=dict(color=(142, 26, 20), rough=.25, dust=.1), white=dict(color=(206, 204, 192), rough=.7, dust=.35),
                     red=dict(color=(158, 28, 24), rough=.7, dust=.3), cloth=dict(color=(58, 52, 40), rough=.95, dust=.1), chrome=dict(color=(150, 152, 148), rough=.3, metal=.8, dust=.2), lattice=dict(color=(60, 66, 46), rough=.7, dust=.4))

    # ------------------------------------------------------------------ powierzchnia
    def level(self, y):
        return np.array([np.interp(y, KEYS, [LEVELS[k][i] for k in KEYS]) for i in range(3)])

    def half(self, y):
        """Lewa połowa obrysu na wysokości y: punkty (x, z) od przodu do tyłu."""
        w, f, r = self.level(y)
        t = np.clip((y - 1.30)/.10, 0, 1)
        front = np.array([(u*w, f - ((1 - t)*np.interp(u, *np.array(LOWER).T) + t*np.interp(u, *np.array(UPPER).T))*min(1., w/.8)) for u in np.interp(np.linspace(0, 1, 34), np.linspace(0, 1, len(LOWER)), [p[0] for p in LOWER])])
        front = smooth(front[::3], 34)
        start, end = front[-1, 1], r + .22
        side = np.array([(w, z) for z in np.linspace(start, end, 21)[1:-1]])
        rear = smooth([(w, end), (w*.995, r + .13), (w*.965, r + .055), (w*.90, r + .022), (w*.7, r + .008), (0, r)], 24)
        return front, side, rear

    def ring(self, y):
        f, s, r = self.half(y)
        i, j, k = np.linspace(0, 33, 14).round().astype(int), np.linspace(0, 18, 10).round().astype(int), np.linspace(0, 23, 9).round().astype(int)
        h = np.vstack([f[i], s[j], r[k]])
        whole = np.vstack([h, h[-2:0:-1]*[-1, 1], h[:1]])
        return np.column_stack([whole[:, 0], np.full(len(whole), y), whole[:, 1]])

    def side_at(self, z, y, d=0.):
        """Punkt i normalna lewego boku (albo przodu i tyłu, gdy tam wypada) dla (z, y)."""
        f, s, r = self.half(y)
        h = np.vstack([f, s, r])
        x = np.interp(-z, -h[:, 1], h[:, 0])
        return np.array([x, y, z])

    def front_at(self, x, y):
        f = self.half(y)[0]
        return np.array([x, y, np.interp(abs(x), f[:, 0], f[:, 1])])

    def rear_at(self, x, y):
        r = self.half(y)[2][::-1]
        return np.array([x, y, np.interp(abs(x), r[:, 0], r[:, 1])])

    def on(self, where, points, count=0):
        """Linia (u, y) położona na powierzchni: punkty i normalne."""
        p = np.asarray(points, float)
        p = smooth(p, count) if count else np.vstack([np.column_stack([np.linspace(a[k], b[k], max(2, int(np.linalg.norm(b - a)/.09) + 1))[(1 if i else 0):] for k in (0, 1)]) for i, (a, b) in enumerate(zip(p[:-1], p[1:]))])
        at = np.array([where(u, y) for u, y in p])
        e = 4e-3
        du = np.array([where(u + e, y) - where(u - e, y) for u, y in p])
        dv = np.array([where(u, min(y + e, 2.01)) - where(u, y - e) for u, y in p])
        n = np.cross(du, dv)
        n /= np.linalg.norm(n, axis=1)[:, None]
        centre = np.array([0, 1.1, 0]) if where != self.side_at else np.column_stack([np.zeros(len(at)), at[:, 1], at[:, 2]])
        return at, n*np.sign(((at - centre)*n).sum(1))[:, None]

    def outline(self, corners, r, count=6):
        """Zamknięty obrys wypukły z zaokrąglonymi rogami."""
        p, out = np.asarray(corners, float), []
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            u, v = (a - b)/np.linalg.norm(a - b), (c - b)/np.linalg.norm(c - b)
            k = min(r/np.tan(np.arccos(np.clip(u @ v, -1, 1))/2), .45*min(np.linalg.norm(a - b), np.linalg.norm(c - b)))
            for t in np.linspace(0, 1, count):
                out.append((1 - t)**2*(b + u*k) + 2*t*(1 - t)*b + t*t*(b + v*k))
        return np.array(out + out[:1])

    # ------------------------------------------------------------------ bryły
    def shell(self):
        rows = [.42, .55, .70, .85, 1.0, 1.1, 1.2, 1.265, 1.30, 1.322, 1.34, 1.385, 1.5, 1.6, 1.72, 1.84, 1.872, 1.90, 1.93, 1.955, 1.98, 1.998, 2.008, 2.013]
        skin = Skin(np.array([self.ring(y) for y in rows]))
        sides = [(polygon(p, .05), .7) for p in [SIDE] + WINDOWS]
        arches = [(polygon(p, .012), .0) for p in (ARCH_F, ARCH_R)]
        nose = polygon([(1.50, .30), (1.50, .44), (2.2, .59), (2.2, .30)], 0)
        tail = polygon([(-1.49, .30), (-1.49, .47), (-2.2, .60), (-2.2, .30)], 0)
        screen, back = polygon(SCREEN, .055), polygon(BACK, .07)

        def fields(p):
            x, y, z = p.T
            out = [np.maximum(q(z, y), w - abs(x)) for q, w in sides]
            out += [q(z, y) for q, _ in arches] + [nose(z, y), tail(z, y)]
            out += [np.maximum(screen(x, y), 1.0 - z), np.maximum(back(abs(x), y), z + 1.5)]
            return out
        # brzeg wycięcia: tylko tam, gdzie wycięcie naprawdę przecina blachę
        skin.refine(lambda p: np.min([abs(f) for f in fields(p)], axis=0), .11, .0)
        f = fields(skin.points)
        body = skin.cut([-k for k in f], .012, "paint")
        glass = [skin.cut(f[0], .004, "glass", -.014), skin.cut(f[-2], .004, "glass", -.012)]
        glass += [skin.cut(k, .004, "frost", -.014) for k in (f[1], f[2], f[3], f[4], f[-1])]
        z = np.linspace(1.42, -1.66, 8)                                                            # grzbiet dachu zamyka pasek blachy
        crest = self.ribbon(np.column_stack([0*z, 0*z + 2.0125, z]), np.tile([0, 1., 0], (8, 1)), .09, .0005, "paint")
        return [self.outer(m) for m in [body] + glass] + [crest]

    def seams(self):
        out = []
        door = [(.845, 1.835), (1.43, 1.82), (1.60, 1.42), (1.70, 1.25), (1.765, 1.02), (1.785, .85), (1.79, .515), (1.545, .515), (1.49, .69), (1.43, .745), (.845, .745), (.845, 1.835)]
        for s in (1, -1):
            lines = [door]
            if s < 0:
                lines.append([(.345, 1.835), (.345, .46), (-.60, .46), (-.60, 1.835)])                     # drzwi boczne po prawej
            for k in lines:
                p, n = self.on(self.side_at, k)
                out.append(self.ribbon(p*[s, 1, 1], n*[s, 1, 1], .008, .0015, "seam"))
        for k in ([(-.715, .72), (-.715, 1.83)], [(.715, .72), (.715, 1.83)], [(0, .72), (0, 1.83)], [(-.715, .72), (.715, .72)]):
            p, n = self.on(self.rear_at, k)
            out.append(self.ribbon(p, n, .009, .0015, "seam"))
        # uszczelki szyb
        for k, r in [(SIDE, .05)] + [(w, .05) for w in WINDOWS]:
            p, n = self.on(self.side_at, self.outline(k, r, 4), 0)
            out += self.both(self.tube(p[:-1:1] + n[:-1]*.002, .009, "black", 4))
        out.append(self.tube(self.on(self.front_at, self.outline(SCREEN, .055))[0][:-1], .013, "black", 5))
        out += self.both(self.tube(self.on(self.rear_at, self.outline(BACK, .07))[0][:-1], .009, "black", 5))
        # słupki szyb przesuwnych
        for z in (1.255, -.23, -1.16):
            p, n = self.on(self.side_at, [(z, 1.37), (z, 1.77)])
            out += self.both(self.ribbon(p, n, .016, -.006, "black"))
        # rynienka dachu i przetłoczenia
        ring = self.ring(1.855)
        out.append(self.tube(ring[:-1]*[1.012, 1, 1.004], .011, "paint", 6))
        for z in (.73, .27, -.19, -.645, -1.10, -1.56):
            x = np.linspace(-.80, .80, 13)
            y = np.array([np.interp(-abs(k), [-LEVELS[q][0] for q in KEYS[KEYS >= 1.872]], KEYS[KEYS >= 1.872]) for k in x])
            out.append(self.tube(np.column_stack([x, y - .004, np.full(13, z)]), .013, "paint", 6))
        return out

    def disc(self, where, u, y, r, material, lift, count=20):
        a = 2*np.pi*np.arange(count)/count
        p = np.array([where(u + r*np.cos(k), y + r*np.sin(k)) for k in a])
        c, m = self.on(where, [(u, y), (u + .001, y)])
        return self.fan(np.vstack([c[:1], p]) + m[0]*lift, m[0], material)

    def fan(self, p, n, material):
        from forge.mesh import Mesh
        k = len(p) - 1
        t = np.array([(0, 1 + i, 1 + (i + 1) % k) for i in range(k)])
        if np.cross(p[1] - p[0], p[2] - p[0]) @ n < 0:
            t = t[:, ::-1]
        z = np.zeros(k, int)
        return Mesh(p, t, z, z.copy(), [material], ["body"])

    def cross(self, where, u, y, r):
        out = [self.disc(where, u, y, r, "white", .003)]
        for a, b in (((u - r*.68, y), (u + r*.68, y)), ((u, y - r*.68), (u, y + r*.68))):
            p, n = self.on(where, [a, b])
            out.append(self.ribbon(p, n, r*.42, .0055 if a[1] == b[1] else .0062, "red"))
        return out

    def marks(self):
        out = []
        for s in (1, -1):
            for m in self.cross(self.side_at, -1.08, 1.02, .19):
                out.append(m if s > 0 else self.mirrored(m))
        out += self.cross(self.rear_at, .36, 1.12, .13)
        # krzyż na dachu widać z kamery gry
        top = lambda u, z: np.array([u, np.interp(-abs(u), [-LEVELS[q][0] for q in KEYS[KEYS >= 1.872]], KEYS[KEYS >= 1.872]) + .004, z])
        up = np.array([0, 1., 0])
        a = 2*np.pi*np.arange(28)/28
        c = .04
        out.append(self.fan(np.vstack([top(0, c), [top(.30*np.cos(k), c + .30*np.sin(k)) for k in a]]) + up*.012, up, "white"))
        for w, h, lift in ((.42, .13, .016), (.13, .42, .017)):
            x = np.linspace(-w/2, w/2, 7)
            out.append(self.ribbon([top(k, c) for k in x], np.tile(up, (7, 1)), h, lift + .012 - .004, "red"))
        return out

    def face(self):
        out = []
        # osłona chłodnicy
        frame = [[(-.43, .685), (-.31, .925), (.31, .925), (.43, .685)], [(-.40, .685), (-.292, .905), (.292, .905), (.40, .685)]]
        for k, r in zip(frame, (.014, .008)):
            p, n = self.on(self.front_at, k)
            out.append(self.tube(p, r, "paint", 6))
        p = np.array([self.front_at(x, y) for x, y in ((0, .78), (-.335, .69), (-.345, .73), (-.262, .875), (0, .875), (.262, .875), (.345, .73), (.335, .69), (0, .69))])
        out.append(self.fan(p + [0, 0, .004], np.array([0, 0, 1.]), "black"))
        inside = lambda y: np.interp(y, [.69, .73, .875], [.335, .345, .262])
        for s in (1, -1):
            for c in np.arange(-.44, .45, .052):
                y = np.linspace(.69, .875, 9)
                x = c + s*(y - .78)
                keep = abs(x) < inside(y)
                if keep.sum() > 1:
                    q = np.array([self.front_at(a, b) for a, b in zip(x[keep], y[keep])])[[0, -1]]
                    out.append(self.ribbon(q, np.tile([0, 0, 1.], (2, 1)), .009, .007, "lattice"))
        # klapka nad osłoną
        out.append(self.placed(self.box([0, 0, 0], [.44, .115, .03], "paint", bevel=.012), [0, 1.013, 2.075]))
        for s in (1, -1):
            z = self.front_at(.52, .99)[2]
            out.append(self.lathe([(0, z - .06), (.145, z - .06), (.142, z - .004), (.128, z + .012), (.105, z + .02), (0, z + .02)], "paint", at=[s*.525, .99, 0], axis="z", segments=26))
            out.append(self.lathe([(.093, z), (.099, z + .02), (.099, z + .04), (.09, z + .046), (.086, z + .035), (.086, z)], "chrome", at=[s*.548, .99, 0], axis="z", segments=24))
            out.append(self.lathe([(0, z), (.087, z), (.087, z + .032), (.055, z + .040), (0, z + .043)], "lamp", at=[s*.548, .99, 0], axis="z", segments=22))
            z = self.front_at(.63, .775)[2]
            out.append(self.lathe([(0, z - .05), (.062, z - .05), (.062, z), (.05, z + .012), (0, z + .012)], "black", at=[s*.63, .775, 0], axis="z", segments=18))
            out.append(self.lathe([(0, z), (.043, z), (.043, z + .02), (.028, z + .032), (0, z + .034)], "amber", at=[s*.63, .775, 0], axis="z", segments=16))
        # wycieraczki i znaczek
        for s in (1, -1):
            a, b = self.front_at(s*.47, 1.345), self.front_at(s*.10, 1.415)
            out.append(self.tube([a + [0, 0, .02], b + [0, 0, .03]], .006, "black", 5))
        out.append(self.tube([self.front_at(x, 1.225 + abs(x)*.35) + [0, 0, .006] for x in (-.09, -.045, 0, .045, .09)], .007, "chrome", 5))
        # lampa z krzyżem nad szybą
        out += [self.box([0, 1.945, 1.60], [.26, .12, .09], "white", bevel=.015), self.box([0, 1.945, 1.647], [.075, .024, .006], "red", bevel=.001), self.box([0, 1.945, 1.6475], [.024, .075, .006], "red", bevel=.001)]
        # szperacz przy lewym słupku
        out += [self.lathe([(0, -.07), (.03, -.065), (.068, -.02), (.078, .02), (.07, .03), (0, .034)], "paint", at=[.80, 1.93, 1.36], axis="z", segments=16), self.lathe([(0, .03), (.066, .03), (.05, .042), (0, .046)], "lamp", at=[.80, 1.93, 1.36], axis="z", segments=16)]
        return out

    def trim(self):
        out = []
        # zderzaki
        path = np.array([(.88, 1.80), (.865, 1.88), (.80, 1.965), (.66, 2.045), (.45, 2.085), (.2, 2.108), (0, 2.112)])
        path = smooth(np.vstack([path, path[-2::-1]*[-1, 1]]), 23)
        line = np.column_stack([path[:, 0], np.full(len(path), .62), path[:, 1]])
        c = .035
        out.append(self.sweep(line, [(-c, -.06), (.0, -.06), (.012, -.045), (.012, .045), (.0, .06), (-c, .06)], "steel"))
        for a, b in ((.10, .42), (.52, .88)):
            x = np.linspace(a, b, 5)
            q = np.column_stack([x, np.full(5, .615), -2.135 + .10*(x/.88)**4])
            out += self.both(self.sweep(q, [(-.012, -.045), (.012, -.045), (.012, .045), (-.012, .045)], "steel"))
        out += self.both(self.box([.30, .60, -2.06], [.05, .05, .16], "under"), self.box([.70, .60, -2.05], [.05, .05, .14], "under"))
        # klamki, zawiasy
        for s in (1, -1):
            w = self.side_at(.95, 1.205)[0]
            out += [self.box([s*(w + .004), 1.205, .955], [.014, .075, .14], "steel", bevel=.006), self.tube([[s*(w + .022), 1.205, .90], [s*(w + .03), 1.205, 1.03]], .011, "chrome", 6)]
            for z, y in ((1.728, 1.19), (1.775, .72)):
                out.append(self.box([s*(self.side_at(z, y)[0] + .008), y, z], [.03, .055, .075], "paint", turn=(0, s*20, 0), bevel=.006))
        w = self.side_at(-.45, 1.205)[0]
        out += [self.box([-(w + .004), 1.205, -.45], [.014, .075, .14], "steel", bevel=.006), self.tube([[-(w + .022), 1.205, -.40], [-(w + .03), 1.205, -.53]], .011, "chrome", 6)]
        for y in (1.72, .95):
            out += self.both(self.box([.715, y, self.rear_at(.70, y)[2] - .008], [.12, .055, .022], "paint", bevel=.006))
        out.append(self.tube([[-.05, 1.235, self.rear_at(0, 1.235)[2] - .03], [.09, 1.235, self.rear_at(0, 1.235)[2] - .03]], .011, "chrome", 6))
        # wlewy paliwa
        for s in (1, -1):
            out.append(self.box([s*(self.side_at(-.05, .92)[0] + .001), .915, -.05], [.012, .19, .10], "paint", bevel=.005))
        # lampy tylne, tablica
        for s in (1, -1):
            z = self.rear_at(.80, .88)[2]
            out += [self.box([s*.80, .90, z - .012], [.10, .30, .045], "black", bevel=.012), self.box([s*.80, .97, z - .03], [.075, .075, .03], "rear", bevel=.01), self.box([s*.80, .885, z - .03], [.075, .075, .03], "amber", bevel=.01),
                    self.lathe([(0, 0), (.032, 0), (.028, -.02), (0, -.024)], "rear", at=[s*.80, .79, z - .034], axis="z", segments=14)]
        out.append(self.box([-.42, .83, self.rear_at(.42, .83)[2] - .008], [.30, .16, .012], "black", bevel=.003))
        # lusterka
        for s in (1, -1):
            out += [self.tube([[s*.875, 1.33, 1.57], [s*.93, 1.42, 1.585], [s*1.0, 1.47, 1.56]], .009, "black", 6), self.box([s*1.0, 1.475, 1.54], [.13, .21, .035], "black", bevel=.015), self.box([s*1.0, 1.475, 1.521], [.11, .19, .004], "chrome", bevel=.001)]
            out.append(self.lathe([(0, -.0), (.028, 0), (.028, .02), (.018, .032), (0, .034)] if s > 0 else [(0, 0), (.028, 0), (.028, -.02), (.018, -.032), (0, -.034)], "amber", at=[s*.852, 1.80, .79], segments=12))
        # wywietrznik dachu
        out += [self.box([0, 2.02, .95], [.29, .03, .19], "paint", bevel=.004), self.box([0, 2.045, .95], [.33, .026, .235], "paint", bevel=.012)]
        return out

    def below(self):
        out = [self.box([0, .60, -.18], [1.66, .04, 3.60], "under", bevel=.004), self.box([0, .66, 1.72], [1.40, .10, .30], "under"), self.box([0, .80, .775], [1.70, .40, .03], "under"),
               self.box([0, 1.34, .775], [1.68, .95, .012], "cloth", bevel=.002)]
        out += self.both(self.box([.40, .50, -.02], [.06, .11, 3.86], "under"))
        # wnęki kół
        for z, y in ((1.15, .72), (-1.15, .69)):
            out += self.both(self.box([.70, y, z], [.42, .02, .66], "under", bevel=.003), self.box([.50, y - .12, z], [.02, .26, .70], "under", bevel=.003))
        for z, d in ((1.15, -.23), (-1.15, -.23)):
            out.append(self.lathe([(0, -.62), (.055, -.62), (.055, -.56), (.036, -.52), (.036, -.36), (.075, -.32), (.135, -.25), (.145, -.23), (.135, -.20), (.07, -.10), (.036, -.06), (.036, .52), (.055, .56), (.055, .62), (0, .62)], "under", at=[0, .374, z], segments=14))
            for s in (1, -1):
                q = np.linspace(-.50, .50, 9)
                for k in range(3):
                    out.append(self.sweep(np.column_stack([np.full(9, s*.41), .425 + .008*k + .09*(q/.5)**2*(1 - .06*k), z + q*(1 - .22*k)])[::s], [(-.028, -.0035), (.028, -.0035), (.028, .0035), (-.028, .0035)], "under"))
        out += [self.lathe([(0, -.55), (.03, -.55), (.03, .55), (0, .55)], "under", at=[.10, .40, -.55], axis="z", segments=8), self.box([.05, .43, .25], [.36, .20, .42], "under", bevel=.03), self.box([0, .50, .95], [.42, .22, .60], "under", bevel=.04)]
        out += [self.lathe([(0, -.30), (.075, -.30), (.085, -.27), (.085, .27), (.075, .30), (0, .30)], "under", at=[-.62, .43, -.40], axis="z", segments=14),
                self.tube([(-.62, .43, -.70), (-.60, .47, -.92), (-.58, .72, -1.15), (-.56, .52, -1.52), (-.58, .44, -1.98)], .022, "under", 8, 14)]
        # kabina za szybą
        for s in (1, -1):
            out += [self.box([s*.50, .98, 1.13], [.46, .13, .46], "cloth", bevel=.04), self.box([s*.50, 1.27, .90], [.46, .52, .10], "cloth", turn=(-8, 0, 0), bevel=.04)]
        out += [self.box([0, 1.0, 1.25], [.46, .36, .80], "black", bevel=.05), self.box([0, 1.27, 1.70], [1.50, .12, .20], "black", bevel=.03)]
        a = 2*np.pi*np.arange(17)/16
        ring = np.column_stack([.47 + .20*np.cos(a), 1.36 + .20*np.sin(a)*.52, 1.44 - .20*np.sin(a)*.85*-1])
        out += [self.tube(ring[:-1], .011, "black", 6), self.tube([[.47, 1.36, 1.44], [.47, 1.0, 1.66]], .016, "black", 6), self.tube([[.28, 1.36, 1.44], [.66, 1.36, 1.44]], .009, "black", 5)]
        return out

    def parts(self):
        out = {"hull": self.shell() + self.seams() + self.marks() + self.face() + self.trim() + self.below()}
        for k, at in self.NODES.items():
            s = 1 if k.endswith("_l") else -1
            out["wheel" + k[3:]] = [self.placed(m, at) for m in self.wheel(self.RADIUS, self.WIDTH, .205, out=s)]
        return out
