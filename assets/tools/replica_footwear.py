"""Obuwie budowane ze zdjęć wzorców (źródła: assets/recipes/replicas/footwear.json) na kopycie zmierzonym ze stopy postaci.

`install("moskva")` zwraca opis kopyta dla przepisu, a szczegóły (panele, język, dziurki, sznurówki, paski, szwy) dokłada do każdego buta
jako siatkę leżącą na jego powierzchni. Kuźnia dalej liczy zasłoniętą skórę, wagi i nogawki.
Z kopyta kuźni bierze się obrys stopy i obwody nogi, sama skorupa jest własna. Wymiary w metrach.
"""
import numpy as np

SLOTS = ("upper", "sole", "welt", "heel", "lining", "cap", "tongue", "laces", "tab", "seam", "outsole", "stripe")


class Shoe:
    """Skorupa: podeszwa z obrysu kopyta, przyszwa od obrysu do otworu, cholewka z obwodów nogi, kołnierz i wnętrze.

    `P` (wiersze, kolumny): cholewka od krawędzi podeszwy po kołnierz; kolumna 0 biegnie środkiem od noska przez podbicie w górę."""

    N = 64

    def __init__(self, last, spec, shape):
        self.last, self.spec, self.parts, self.n = last, spec, [], self.N
        n, g = self.N, last.y_g
        sole, height = float(spec["sole"]), float(spec["height"])
        toe, instep, rise = shape["toe"], shape["instep"], shape.get("heel_rise", 0.)
        # obrys kopyta (nosek -> zewnątrz -> pięta -> wewnątrz), równo co do długości łuku
        z, w, c = last.zg, last.w, last.xc
        ok = w > 1e-4
        right, left = np.stack([c + w, z], 1)[ok][::-1], np.stack([c - w, z], 1)[ok]
        ring = np.vstack([[[c[-1], z[-1]]], right, [[c[ok][0], z[ok][0] - .001]], left, [[c[-1], z[-1]]]])
        for _ in range(3):
            ring[1:-1] = (ring[:-2] + 2*ring[1:-1] + ring[2:])/4
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
        # tyle kolumn z przodu co z tyłu: połowa łuku zawsze wypada na pięcie
        t = np.linspace(0, 1, n + 1)[:-1]
        half = np.interp(z[ok][0], ring[1:len(right) + 1][::-1, 1], arc[1:len(right) + 1][::-1])
        at = np.where(t < .5, t*2*half, half + (t - .5)*2*(arc[-1] - half))
        out = np.stack([np.interp(at, arc, ring[:, i]) for i in (0, 1)], 1)
        self.out, phi = out, 2*np.pi*t
        way = np.roll(out, -1, 0) - np.roll(out, 1, 0)
        nrm = np.stack([-way[:, 1], way[:, 0]], 1)/np.linalg.norm(way, axis=1)[:, None]
        nrm *= np.sign((nrm*(out - out.mean(0))).sum())
        lift = lambda zz: float(spec["toe_spring"])*np.clip((zz - last.z_ball + .01)/(last.z_front - last.z_ball), 0, 1)**1.8
        self.lift = lift

        def flat(q, y):
            return np.stack([q[:, 0], g + y + lift(q[:, 1]), q[:, 1]], 1)
        # otwór: elipsa wokół kostki na wysokości kołnierza (półbut) albo zgięcia (cholewka)
        self.high = height > .16
        bend = .104 if self.high else height
        y = g + bend
        ys = last.ys
        ax = np.interp(y, ys, last.ax_s) + .001
        zf, zb = np.interp(y, ys, last.zf_s), np.interp(y, ys, last.zb_s)
        zb = max(zb, z[ok][0] + .006)
        zf = min(max(zf, zb + .075), zb + .105)
        mid = np.array([np.interp((zf + zb)/2, z, c), (zf + zb)/2])
        hole = mid + np.stack([ax*np.sin(phi), (zf - zb)/2*np.cos(phi)], 1)
        dip = 0. if self.high else shape.get("dip", .014)
        top = bend - dip*np.sin(phi)**2 + shape.get("tongue_up", 0.)*np.clip(np.cos(phi), 0, 1)**6
        # przyszwa: wznos wzdłuż drogi od obrysu do otworu
        far = np.linalg.norm(hole - out, axis=1)
        reach = np.minimum(far, .034)
        knots = [zb, last.z_ball - .075, last.z_ball - .02, last.z_front - .045, last.z_front]
        ridge = lambda zz: np.interp(zz, knots, [instep + .012, instep, (instep*.55 + toe*.45), toe, toe*.94]) - sole
        rows = []
        T = np.linspace(0, 1, 13)**1.7
        for k in T:
            q = out + (hole - out)*k
            q = q - nrm*(.0035*np.clip(k*8, 0, 1)*0)
            d = np.clip(far*k/reach, 0, 1)
            dome = (1 - (1 - d)**2.6)**(1/2.2)
            want = ridge(q[:, 1])
            end = np.clip(k, 0, 1)**2
            rows.append(flat(q, sole + dome*(want*(1 - end) + (top - sole)*end)))
        if self.high:
            for v in np.linspace(0, 1, 11)[1:]:
                yy = bend + (height - bend)*v
                sz = lambda a: np.interp(g + yy, ys, a)
                r, f, b = sz(last.ax_s) + .002, sz(last.zf_s) + .002, sz(last.zb_s) - .002
                q = np.stack([mid[0] + r*np.sin(phi), (f + b)/2 + (f - b)/2*np.cos(phi)], 1)
                rows.append(np.stack([q[:, 0], np.full(n, g + yy) - .008*(1 - np.cos(phi))/2*v, q[:, 1]], 1))
        P = np.array(rows)
        for _ in range(6 if self.high else 2):                                         # miękkie przejścia, krawędzie zostają
            P[1:-1] = (P[:-2] + 2*P[1:-1] + P[2:])/4
        self.P, self.K = P, len(P)
        du, dv = np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)
        d = np.cross(dv, du)
        d /= np.linalg.norm(d, axis=2)[..., None] + 1e-12
        self.d = d*np.sign((d*(P - P.mean((0, 1)))).sum())
        self.z, self.y = P[:, 0, 2], P[:, 0, 1]
        # podeszwa: bieżnik, otok i ranty; `sole_rows` = [(udział wysokości, odsadzka, gniazdo)] od ziemi w górę
        sides = [flat(out + nrm*e, np.full(n, max(h*sole, 0.)) + rise*0) for h, e, _ in shape["sole_rows"]]
        for i, (a_, b_) in enumerate(zip(sides[:-1], sides[1:])):
            self.surface(np.array([a_, b_]), shape["sole_rows"][i + 1][2])
        lugs = shape.get("lugs", 0)
        for j in range(0, n, 2) if lugs else ():                                       # klocki bieżnika na krawędzi
            q = [j, (j + 1) % n]
            box = np.array([sides[0][q] - [0, .0002, 0], sides[1][q]*[1, .0, 1] + [0, g + sole*.5, 0] + 0*sides[1][q]])
            box[1, :, 1] += lift(sides[1][q][:, 2])
            self.slab((box, np.broadcast_to(np.stack([nrm[q][:, 0], [0, 0], nrm[q][:, 1]], 1), box.shape)), "outsole", .0022, .001)
        self.surface(np.array([sides[-1], P[0]]), "welt")
        self.fan(sides[0], "outsole", -1)
        self.surface(P, "upper")
        # kołnierz i wnętrze
        inn = P[-1].mean(0) - P[-1]
        inn /= np.linalg.norm(inn*[1, 0, 1], axis=1)[:, None]
        inn[:, 1] = 0
        rim = float(spec["rim"])
        lip = [P[-1]] + [P[-1] + inn*rim*(1 - np.cos(a)) + [0, rim*np.sin(a), 0] for a in np.linspace(0, np.pi, 5)[1:]]
        self.surface(np.array(lip), "tab" if shape.get("soft_rim") else "upper")
        deep = [lip[-1], lip[-1] - [0, .012, 0], lip[-1] - [0, .026, 0]]
        self.surface(np.array(deep), "lining")
        self.fan(deep[-1], "lining", 1)

    def surface(self, p, slot):
        m, n = p.shape[:2]
        v, t = p.reshape(-1, 3), []
        for i in range(m - 1):
            for j in range(n):
                a, b, c, d = i*n + j, i*n + (j + 1) % n, (i + 1)*n + (j + 1) % n, (i + 1)*n + j
                t += [(a, b, c), (a, c, d)]
        t = np.array(t)
        self.parts.append((v, t if self._out(v, t) else t[:, [0, 2, 1]], slot))

    def _out(self, v, t):
        """Kolejność narożników jest ta sama w całym bucie: wiersze rosną w górę, kolumny od noska na zewnątrz."""
        return True

    def fan(self, ring, slot, up):
        n = len(ring)
        t = [(j, (j + 1) % n, n) if up > 0 else ((j + 1) % n, j, n) for j in range(n)]
        self.parts.append((np.vstack([ring, ring.mean(0)]), np.array(t), slot))

    def ring_at(self, *, z=None, y=None):
        """Ułamkowy wiersz, w którym środek przodu ma dane z (podbicie) albo wysokość y nad ziemią (tył: kolumna pięty)."""
        k = np.arange(self.K)
        if z is not None:
            return float(np.interp(-z, -self.z, k))
        return float(np.interp(y + self.last.y_g, self.P[:, self.n//2, 1], k))

    def on(self, k, th):
        """Punkt i normalna: k, th (stopnie) dowolnych, zgodnych kształtów."""
        k, th = np.broadcast_arrays(np.clip(np.asarray(k, float), 0, self.K - 1.001), np.asarray(th, float))
        j = (th % 360)/360*self.n
        a, i = np.floor(j).astype(int), np.floor(k).astype(int)
        u, v = (j - a)[..., None], (k - i)[..., None]

        def mix(g):
            return (1 - v)*((1 - u)*g[i, a % self.n] + u*g[i, (a + 1) % self.n]) + v*((1 - u)*g[i + 1, a % self.n] + u*g[i + 1, (a + 1) % self.n])
        q = mix(self.P)
        n = mix(self.d)
        return q, n/np.linalg.norm(n, axis=-1, keepdims=True)

    def side(self, z, y, s):
        """Punkt na boku buta (s = +1 zewnątrz, -1 przyśrodkowo) przy danym z i wysokości y nad ziemią."""
        z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float))
        if not hasattr(self, "_fine"):
            kk, tt = np.meshgrid(np.linspace(0, self.K - 1.01, 12*self.K), np.linspace(3, 177, 700), indexing="ij")
            self._fine = {1: (kk.ravel(), tt.ravel(), self.on(kk, tt)[0].reshape(-1, 3)), -1: (kk.ravel(), -tt.ravel(), self.on(kk, -tt)[0].reshape(-1, 3))}
        kk, tt, p = self._fine[s]
        at = [int(np.argmin((p[:, 2] - a)**2 + (p[:, 1] - self.last.y_g - b)**2)) for a, b in zip(z.ravel(), y.ravel())]
        return self.on(kk[at].reshape(z.shape), tt[at].reshape(z.shape))

    def slab(self, at, slot, lift=.0012, sink=.0015):
        """Płat leżący na powierzchni: siatka (m, n) punktów i normalnych, zamknięta brzegiem."""
        p, nrm = at
        m, n = p.shape[:2]
        v = np.concatenate([(p + nrm*lift).reshape(-1, 3), (p - nrm*sink).reshape(-1, 3)])
        t, c = [], m*n
        for i in range(m - 1):
            for j in range(n - 1):
                a, b, d, e = i*n + j, i*n + j + 1, (i + 1)*n + j + 1, (i + 1)*n + j
                t += [(a, b, d), (a, d, e)]
        rim = [i*n for i in range(m)] + [(m - 1)*n + j for j in range(1, n)] + [i*n + n - 1 for i in range(m - 2, -1, -1)] + [j for j in range(n - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            t += [(a, b, b + c), (a, b + c, a + c)]
        t = np.array(t)
        q = v[t]                                                                       # zwrot na zewnątrz według normalnych wierzchu
        flat = np.cross(q[:2*(m - 1)*(n - 1), 1] - q[:2*(m - 1)*(n - 1), 0], q[:2*(m - 1)*(n - 1), 2] - q[:2*(m - 1)*(n - 1), 0])
        if (flat*np.repeat(nrm[:-1, :-1].reshape(-1, 3), 2, 0)).sum() < 0:
            t = t[:, [0, 2, 1]]
        self.parts.append((v, t, slot))

    def cord(self, p, r, slot, sides=5):
        p = np.asarray(p, float)
        way = np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None] + 1e-12
        u = np.cross(way, [.3, .9, .2])
        u /= np.linalg.norm(u, axis=1)[:, None]
        w = np.cross(way, u)
        a = 2*np.pi*np.arange(sides)/sides
        v = (p[:, None] + r*(np.cos(a)[None, :, None]*u[:, None] + np.sin(a)[None, :, None]*w[:, None])).reshape(-1, 3)
        t = []
        for i in range(len(p) - 1):
            for j in range(sides):
                A, B, C, D = i*sides + j, i*sides + (j + 1) % sides, (i + 1)*sides + (j + 1) % sides, (i + 1)*sides + j
                t += [(A, B, C), (A, C, D)]
        self.parts.append((v, np.array(t), slot))

    def seam(self, k, th, r=.0007, slot="seam", off=.0003):
        p, n = self.on(k, th)
        self.cord(p + n*off, r, slot, 4)

    def eyelet(self, k, th, r, slot):
        p, n = self.on(k, th)
        u = np.cross(n, [0, 0, 1.])
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        a = 2*np.pi*np.arange(8)/8
        ring = np.cos(a)[:, None]*u + np.sin(a)[:, None]*w
        v = np.vstack([p + ring*r - n*.001, p + ring*r + n*.0013, [p + n*.0006]])
        t = [q for j in range(8) for q in ((j, (j + 1) % 8, 8 + (j + 1) % 8), (j, 8 + (j + 1) % 8, 8 + j), (16, 8 + j, 8 + (j + 1) % 8))]
        self.parts.append((v, np.array(t), slot))

    def lacing(self, k0, k1, rows, half, lace=.0022, eyelets=None, stay=0., tongue=26., bow=True, metal="outsole"):
        """Język, listwy z dziurkami, krzyżowane sznurówki i kokardka między pierścieniami k0 (niżej) i k1."""
        ks = np.linspace(k0, k1, 13)
        self.slab(self.on(ks[:, None], np.linspace(-tongue, tongue, 9)[None]), "tongue", .0004)
        if stay:
            for s in (1, -1):
                self.slab(self.on(np.linspace(k0 - .6, k1, 13)[:, None], s*np.linspace(half - 5, half + stay, 4)[None]), "upper", .0018)
        row = np.linspace(k0 + .5, k1 - .4, rows)
        for i, k in enumerate(row):
            for s in (1, -1):
                if eyelets:
                    self.eyelet(k, s*half, eyelets, metal)
                q = np.linspace(-1, 1, 9)
                to = row[i + 1] if i + 1 < rows else k
                p, n = self.on(k + (to - k)*(q + 1)/2, s*half*q)
                self.cord(p + n*(.0024 + .0012*(1 - q**2) + (.0008 if s > 0 else 0))[:, None], lace/2, "laces")
        if bow:
            c, n = self.on(row[-1], 0.)
            for s in (1, -1):
                a = np.linspace(0, np.pi, 9)
                side, _ = self.on(row[-1], s*half*1.5)
                way = (side - c)/np.linalg.norm(side - c)
                fwd = np.cross(way, n)*s
                self.cord(c + n*.005 + way*(.030*np.sin(a))[:, None] + fwd*(.007*(1 - np.cos(a)) - .004)[:, None] - [0, 1, 0]*(.010*np.sin(a)**2)[:, None], lace/2, "laces")
                q = np.linspace(0, 1, 5)
                self.cord(c + n*.005 + way*(.024*q)[:, None] + fwd*(.030*q)[:, None] - [0, 1, 0]*(.014*q**2)[:, None], lace/2, "laces")


# ====================================================================== wzory: kopyto, bryła, kolory, szczegóły
def moskva(b):
    """Adidasy „Moskva” i ich radzieckie podróbki: zamszowa cholewka, jasna podeszwa, dwa jasne paski, język i zapiętek."""
    z = b.last.z_front
    b.lacing(b.ring_at(z=z - .088), b.K - 1.4, 6, 27, stay=12, tongue=22)
    for s in (1, -1):
        mid = (b.last.z_heel_s + z)/2 + .004
        for i in range(2):                                                           # dwa pochyłe paski jak w podróbkach
            t = np.linspace(0, 1, 7)[:, None]
            w = np.linspace(-.0052, .0052, 3)[None]
            b.slab(b.side(mid + .014 - i*.021 - t*.022 + w, .024 + t*(.032 + .004*i), s), "stripe")
        q = np.linspace(0, 1, 13)                                                     # szew noska
        p, n = b.side(z - .066 + .006*q, .022 + .020*q, s)
        b.cord(p + n*.0003, .0007, "seam", 4)
    b.slab(b.on(np.linspace(5, b.K - 1.1, 6)[:, None], 180 + np.linspace(-30, 30, 9)[None]), "tab")


def kedy(b):
    """Trampki: płótno do kostki, gumowy nosek i otok z paskiem, białe sznurówki, taśma na pięcie."""
    z = b.last.z_front
    b.lacing(b.ring_at(z=z - .072), b.K - 1.4, 7, 25, eyelets=.0028, stay=14, tongue=20, lace=.0028, metal="stripe")
    q = np.linspace(-62, 62, 25)                                                      # gumowy nosek
    edge = b.ring_at(z=z - .044)
    b.slab(b.on(np.linspace(0, 1, 9)[:, None]*(edge*(1 - .55*(abs(q)/62)**2.2))[None], q[None]), "cap", .0016)
    b.slab(b.on(np.linspace(4, b.K - 1.1, 7)[:, None], 180 + np.linspace(-9, 9, 4)[None]), "tab")
    for s in (1, -1):                                                                 # okrągła łatka kostki
        b.eyelet(b.K - 3., s*96, .013, "tab")


def dms_us(b):
    """Czarne buty US DMS z lat 80.: gładki nosek, sznurowanie w pętelkach, zszyta przyszwa, zapiętek i kołnierz."""
    z = b.last.z_front
    b.lacing(b.ring_at(z=z - .098), b.K - 1.5, 9, 23, eyelets=.0036, stay=14, tongue=19, lace=.0032, metal="tab")
    for s in (1, -1):
        q = np.linspace(0, 1, 15)
        for off in (0, .0035):                                                        # szew przyszwy
            p, n = b.side(z - .094 - .080*q + off, .027 + .055*q**1.3, s)
            b.cord(p + n*.0004, .0007, "seam", 4)
        p, n = b.side(b.last.z_heel_s + .066 - .030*q**2, .027 + .070*q, s)           # szew zapiętka
        b.cord(p + n*.0004, .0007, "seam", 4)
    b.slab(b.on(np.linspace(3, b.K - 1.2, 15)[:, None], 180 + np.linspace(-8, 8, 4)[None]), "upper", .0014)
    b.slab(b.on(np.linspace(b.K - 2.6, b.K - 1.05, 3)[:, None], np.linspace(26, 334, 41)[None]), "upper", .0014)


def vdv_boot(b):
    """Buty skoczka WDW z juchtu: dziesięć dziurek, naszyty nosek, gruba podeszwa, kołnierz z miękkiej skóry."""
    z = b.last.z_front
    b.lacing(b.ring_at(z=z - .100), b.K - 1.6, 10, 22, eyelets=.0030, stay=15, tongue=18, lace=.0034, metal="tab")
    q = np.linspace(-64, 64, 25)                                                      # naszyty nosek
    edge = b.ring_at(z=z - .062)
    b.slab(b.on(np.linspace(0, 1, 9)[:, None]*(edge*(1 - .45*(abs(q)/64)**2.2))[None], q[None]), "upper", .0016)
    b.seam(edge - .15, np.linspace(-40, 40, 17), off=.0018)
    for s in (1, -1):
        q = np.linspace(0, 1, 15)
        p, n = b.side(b.last.z_heel_s + .072 - .030*q**2, .031 + .070*q, s)
        b.cord(p + n*.0004, .0007, "seam", 4)
    b.slab(b.on(np.linspace(b.K - 2.8, b.K - 1.05, 4)[:, None], np.linspace(25, 335, 41)[None]), "tab", .0026)
    b.slab(b.on(np.linspace(3, b.K - 3, 13)[:, None], 180 + np.linspace(-8, 8, 4)[None]), "upper", .0014)


BLACK = (27, 26, 25)
# nazwa: szczegóły, wymiary kopyta (słownik kuźni), bryła, kolory; `sole_rows` = (udział wysokości podeszwy, odsadzka, gniazdo)
KINDS = {
    "moskva": (moskva, {"height": .082, "sole": .020, "toe_spring": .009, "rim": .0030, "material": "cloth", "sole_material": "rubber"},
               {"toe": .050, "instep": .078, "dip": .016, "tongue_up": .008, "soft_rim": True, "sole_rows": [(0, -.001, "outsole"), (.12, .0022, "outsole"), (.55, .0034, "sole"), (.9, .0028, "sole"), (1., .0016, "sole")]},
               {"upper": (44, 58, 92), "sole": (190, 178, 146), "outsole": (150, 136, 104), "stripe": (206, 204, 194), "tongue": (186, 184, 172), "laces": (206, 204, 196), "tab": (206, 204, 194), "seam": (30, 40, 66), "lining": (170, 168, 156), "welt": (180, 168, 136)}),
    "kedy": (kedy, {"height": .118, "sole": .026, "toe_spring": .005, "rim": .0022, "material": "cloth", "sole_material": "rubber"},
             {"toe": .054, "instep": .086, "dip": .004, "sole_rows": [(0, 0., "outsole"), (.10, .0024, "outsole"), (.62, .0030, "sole"), (.74, .0033, "stripe"), (1., .0026, "sole")]},
             {"upper": (46, 54, 88), "sole": (190, 184, 166), "outsole": (150, 96, 60), "cap": (190, 184, 166), "stripe": (142, 40, 34), "tongue": (54, 62, 96), "laces": (204, 200, 188), "tab": (142, 40, 34), "seam": (142, 40, 34), "lining": (160, 154, 140), "welt": (184, 178, 160)}),
    "dms_us": (dms_us, {"height": .250, "sole": .024, "toe_spring": .008, "rim": .0030, "top_ease": .010, "material": "leather", "sole_material": "rubber"},
               {"toe": .058, "instep": .092, "sole_rows": [(0, 0., "outsole"), (.08, .0030, "outsole"), (.62, .0042, "sole"), (.92, .0044, "sole"), (1., .0032, "welt")]},
               {"upper": BLACK, "sole": (22, 22, 21), "outsole": (18, 18, 18), "tongue": (24, 24, 23), "laces": (20, 20, 20), "tab": (58, 58, 55), "seam": (15, 15, 15), "lining": (34, 32, 29), "welt": (32, 31, 29), "stripe": BLACK}),
    "vdv_boot": (vdv_boot, {"height": .235, "sole": .028, "toe_spring": .007, "rim": .0040, "top_ease": .012, "material": "leather", "sole_material": "rubber"},
                 {"toe": .062, "instep": .096, "lugs": 1, "sole_rows": [(0, -.001, "outsole"), (.45, .0030, "outsole"), (.90, .0050, "sole"), (1., .0040, "welt")]},
                 {"upper": (34, 30, 27), "sole": (24, 23, 22), "outsole": (20, 19, 18), "tongue": (30, 27, 24), "laces": (28, 26, 24), "tab": (46, 40, 35), "seam": (18, 16, 15), "lining": (48, 40, 32), "welt": (40, 36, 31), "stripe": (34, 30, 27)}),
}


def install(spec):
    """`spec` = nazwa albo {"kind": nazwa, "colors": {gniazdo: rgb}, parametry kopyta}. Zwraca wpis `footwear` dla kuźni."""
    from forge.gen import mh_shoes as F
    from forge.gen.humanoid import _mat
    spec = {"kind": spec} if isinstance(spec, str) else dict(spec)
    build, last, shape, colors = KINDS[spec.pop("kind")]
    colors = {**colors, **{k: tuple(v) for k, v in spec.pop("colors", {}).items()}}
    last = {**last, **spec}
    if not hasattr(F, "_own_parts"):
        F._own_parts = (F._side_mesh, F.footwear_layer)
    layer = F._own_parts[1]

    def own_side(res, sp, idx):
        shoe = Shoe(res["last"], sp, shape)
        build(shoe)
        V, T, M, J, W, off = [], [], [], [], [], 0
        for v, t, slot in shoe.parts:
            if not np.isfinite(v).all():
                raise ValueError(f"{build.__name__}: dodatek „{slot}” ma niepoliczalne punkty")
            t = t[np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) > 1e-10]
            j, w = F._weights(v, sp, res["last"], idx)
            V.append(v), T.append(t + off), M.append(np.full(len(t), SLOTS.index(slot), np.int32)), J.append(j), W.append(w)
            off += len(v)
        return {"V": np.concatenate(V), "T": np.concatenate(T), "mat": np.concatenate(M), "J": np.concatenate(J), "W": np.concatenate(W)}

    def own_layer(body, sp):
        el = layer(body, sp)
        soft = {"laces": "cloth", "stripe": "cloth" if last["material"] == "cloth" else "leather", "sole": "rubber", "welt": "rubber", "heel": "rubber", "outsole": "rubber", "cap": "rubber" if "cap" in colors else last["material"]}
        full = {"cap": colors["upper"], "heel": colors["sole"], "outsole": tuple(int(c*.7) for c in colors["sole"]), **colors}
        el["mesh"].materials = [_mat(soft.get(s, last["material"]), tuple(full[s])) for s in SLOTS]
        return el
    F._side_mesh, F.footwear_layer = own_side, own_layer
    import forge.gen.makehuman as body_module
    if hasattr(body_module, "footwear_layer"):
        body_module.footwear_layer = own_layer
    return {"kind": "shoes", "lacing": None, "laces": 0, "tongue": False, **{k: v for k, v in last.items()}}
