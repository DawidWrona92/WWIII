"""Miękkie nakrycia głowy budowane od zera na zmierzonej głowie postaci, ze zdjęć wzorców (źródła: assets/recipes/replicas/headgear.json).

Kuźnia przyjmuje je w miejsce własnych kształtów: `install("panama_su")` podmienia budowę siatki, a włosy, skóra i eksport idą dalej
zwykłą drogą. Każde nakrycie to jeden płaszcz: wiersze od czubka przez otok i rondo do podwinięcia, kolumny wokół głowy (phi = 0 z przodu).
Wymiary w metrach.
"""
import numpy as np

SIDES = 72
WOODLAND, KHAKI, OG = (88, 86, 67), (134, 112, 70), (86, 94, 66)


def turn(phi, r, y, zc):
    return np.stack([r*np.sin(phi), np.broadcast_to(y, np.shape(r)), zc + r*np.cos(phi)], -1)


class Fit:
    """Głowa: promień obwodu `r(y)` w każdym kierunku phi, z zapasem na włosy."""

    def __init__(self, head):
        from forge.gen.mh_geom import hull2d
        self.head, self.zc, self.eye, self.top = head, head.zc, head.ey, head.ytop
        self.phi = np.linspace(-np.pi, np.pi, SIDES, endpoint=False)
        d = np.stack([np.sin(self.phi), np.cos(self.phi)], 1)
        from forge.gen.mh_hair import nearest_index
        ears = np.r_[head.ear_ids, nearest_index(head.P[head.ear_ids]*[-1, 1, 1], head.P)]
        p = head.P[np.setdiff1d(head.head_ids, ears)]
        self.levels = np.r_[np.linspace(self.eye - .01, self.top - .02, 14), self.top - np.array([.013, .007, .003])]
        rows = []
        for y in self.levels:
            s = p[abs(p[:, 1] - y) < .009][:, [0, 2]] - [0, self.zc]
            h = hull2d(s)
            rows.append((h @ d.T).max(0))                      # rozpiętość obwodu wypukłego w kierunku phi
        self.rows = np.array(rows)
        for i in range(len(rows) - 2, -1, -1):                 # głowa nie zwęża się ku dołowi: nakrycie wchodzi od góry
            self.rows[i] = np.maximum(self.rows[i], self.rows[i + 1])

    def radius(self, y):
        """(n,) wysokości -> (n, SIDES)."""
        y = np.atleast_1d(y)
        return np.stack([np.interp(y, np.r_[self.levels, self.top], np.r_[self.rows[:, j], 0.]) for j in range(SIDES)], 1)

    def over(self, r):
        """(n, SIDES) promieni -> wysokość czaszki w tych miejscach."""
        return np.stack([np.interp(r[:, j], np.r_[0., self.rows[::-1, j]], np.r_[self.top, self.levels[::-1]]) for j in range(SIDES)], 1)


def noise(phi, t, seed, waves=3):
    """Gładkie fałdy: suma kilku fal wokół głowy, inna na każdej wysokości."""
    rng = np.random.default_rng(seed)
    out = 0
    for k in range(1, waves + 1):
        a, b, c = rng.uniform(0, 2*np.pi, 3)
        out = out + np.cos(k*phi + a + 2.2*np.sin(2.6*t + b))*np.cos((1.2 + k)*t*2 + c)/k**.6
    return out


class Gear:
    """Składa płaszcz i dodatki; `part(grid, material)` dokłada siatkę wierszy i kolumn."""

    def __init__(self, head):
        self.f, self.V, self.T, self.M, self.names, self.at = Fit(head), [], [], [], [], 0

    def add(self, v, t, material):
        if material not in self.names:
            self.names.append(material)
        self.V.append(np.asarray(v, float))
        self.T.append(np.asarray(t, np.int64) + self.at)
        self.M.append(np.full(len(t), self.names.index(material), np.int32))
        self.at += len(v)

    def grid(self, p, material, closed=True):
        """(wiersze, kolumny, 3): powierzchnia zwrócona na zewnątrz, gdy wiersze idą z góry na dół, a kolumny ku rosnącemu phi."""
        m, n = p.shape[:2]
        t = []
        for i in range(m - 1):
            for j in range(n if closed else n - 1):
                a, b, c, d = i*n + j, i*n + (j + 1) % n, (i + 1)*n + (j + 1) % n, (i + 1)*n + j
                t += [(a, c, b), (a, d, c)]
        v = p.reshape(-1, 3)
        t = np.array(t)
        area = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1)
        self.add(v, t[area > 1e-10], material)

    def cord(self, path, radius, material, sides=6, closed=False):
        p = np.asarray(path, float)
        way = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        up = np.cross(way, [0, 1., 0]) + 1e-9
        up /= np.linalg.norm(up, axis=1)[:, None]
        other = np.cross(way, up)
        a = 2*np.pi*np.arange(sides)/sides
        ring = p[:, None] + radius*(np.cos(a)[None, :, None]*up[:, None] + np.sin(a)[None, :, None]*other[:, None])
        if closed:
            ring = np.concatenate([ring, ring[:1]])
        self.grid(ring[:, ::-1], material)

    def disc(self, at, normal, r, thick, material, sides=10, hole=0.):
        """Krążek, guzik lub oczko położone na powierzchni."""
        n = np.asarray(normal, float)/np.linalg.norm(normal)
        u = np.cross(n, [0, 1., 0]) if abs(n[1]) < .9 else np.cross(n, [1., 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        a = 2*np.pi*np.arange(sides)/sides
        ring = np.cos(a)[:, None]*u + np.sin(a)[:, None]*w
        c = np.asarray(at, float)
        rows = [c + ring*r - n*.001, c + ring*r*.96 + n*thick, c + ring*max(r*hole, 1e-4) + n*thick*(1. if not hole else .7)]
        if hole:
            rows.append(c + ring*r*hole - n*.001)
        self.grid(np.array(rows)[::-1], material)

    def star(self, at, normal, size, material, edge):
        n = np.asarray(normal, float)/np.linalg.norm(normal)
        u = np.cross([0, 1., 0], n)
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        for scale, lift, m in ((1.12, .0022, edge), (1., .0034, material)):
            a = np.pi/2 + np.arange(10)*np.pi/5
            r = np.where(np.arange(10) % 2, .42, 1.)*size/2*scale
            ring = np.asarray(at) + (r*np.cos(a))[:, None]*u + (r*np.sin(a))[:, None]*w
            v = np.vstack([ring + n*lift, ring - n*.001, [np.asarray(at) + n*(lift + size*.10)]])
            t = [(20, k, (k + 1) % 10) for k in range(10)] + [q for k in range(10) for q in ((k, 10 + k, 10 + (k + 1) % 10), (k, 10 + (k + 1) % 10, (k + 1) % 10))]
            self.add(v, t, m)

    # -------------------------------------------------------------- wspólne kawałki
    def base(self, front, back, ease):
        """Linia otoku: wysokość i promień w każdym kierunku."""
        f = self.f
        y = f.eye + back + (front - back)*(.5 + .5*np.cos(f.phi))
        r = np.array([f.radius(v)[0, j] for j, v in enumerate(y)])
        k = np.fft.rfft(r)                                    # materiał napina się na czaszce: gładki owal zamiast wgłębień skroni
        k[5:] = 0
        oval = np.fft.irfft(k, SIDES)
        return y, oval + max(0., np.percentile(r - oval, 90)) + ease

    def crown(self, y0, r0, height, profile, rows, seams=(), puff=.0, fold=.0, seed=1, lean=(0, 0), clear=.007):
        """Główka: `profile` = [(udział wysokości, udział promienia)]; szwy klinów wciągają materiał, między nimi się wydyma."""
        f, t = self.f, np.asarray(rows, float)
        share = np.interp(t, *np.array(profile).T)
        y = y0 + np.outer(t, np.full(SIDES, height)) - np.outer(t, y0 - y0.mean())
        r = np.outer(share, r0)
        if len(seams):
            near = np.min([abs((f.phi - s + np.pi) % (2*np.pi) - np.pi) for s in seams], 0)
            r += puff*np.sin(np.pi*np.clip(t, 0, 1))[:, None]*(1 - 2*np.exp(-(near/.16)**2))
        n = fold*(np.clip(t*1.6, 0, 1)*np.clip(share*1.5, 0, 1))[:, None]*np.array([noise(f.phi, v, seed) for v in t])
        r, y = r + n, y + .6*np.array([noise(f.phi, v + .7, seed + 5) for v in t])*fold*np.clip(t, 0, 1)[:, None]
        r[-1], y[-1] = 1e-5, y[-1].mean()
        side = r > .72*r0                                                              # ścianka odsuwa się w bok, denko w górę
        body = np.array([[f.radius(y[i, j])[0, j] for j in range(SIDES)] for i in range(len(t))])
        r = np.where(side & (body > .03), np.maximum(r, body + min(clear, .003)), r)
        y = np.where(side, y, np.maximum(y, f.over(r) + clear))
        y[-1] = y[-1].max()
        p = turn(f.phi, r, y, f.zc)
        p[..., 0] += lean[0]*t[:, None]**1.6
        p[..., 2] += lean[1]*t[:, None]**1.6
        return p

    def brim(self, ring, width, drop, wave=.0, seed=3, rows=17, ridges=8, height=.0006, curl=0.):
        """Rondo od pierścienia `ring`: `drop` (stopnie w dół, funkcja phi), fale i współśrodkowe przeszycia; potem spód."""
        f = self.f
        s = np.linspace(0, 1, rows)
        out = np.stack([np.sin(f.phi), 0*f.phi, np.cos(f.phi)], 1)
        wide = np.broadcast_to(np.asarray(width(f.phi) if callable(width) else width, float), SIDES)
        down = np.radians(np.broadcast_to(np.asarray(drop(f.phi) if callable(drop) else drop, float), SIDES))
        w = wave*(np.cos(2*f.phi + seed) + .7*np.cos(3*f.phi + 2.1*seed) + .45*np.cos(5*f.phi + 3.7*seed))
        top = []
        for k, v in enumerate(s):
            a = down*(1 - curl*v)
            q = ring + out*(wide*v*np.cos(a))[:, None]
            q[:, 1] += -wide*v*np.sin(a) + w*v**1.5 + (height if k % 2 else -height)*(ridges > 0)
            top.append(q)
        top = np.array(top)
        under = top[[-1, rows*2//3, rows//3, 0]] - [0, .0028, 0]
        under[-1] -= out*.004
        return top, under

    def edge(self, top, radius, material):
        self.cord(top[-1] - [0, .0014, 0], radius, material, 5, closed=True)

    def above(self, p, gap=.006, first=1, point=True):
        """Ostatnie słowo: wiersze od `first` leżą co najmniej `gap` nad czaszką (dolne zostają przy ściance)."""
        f = self.f
        flat = np.linalg.norm(p[first:][..., [0, 2]] - [0, f.zc], axis=2)
        edge = f.rows[0] - .004
        low = f.over(np.minimum(flat + .006, 9)) + gap                         # .006: trójkąt między kolumnami tnie łuk
        p[first:, :, 1] = np.where(flat < edge, np.maximum(p[first:, :, 1], low), p[first:, :, 1])
        if point:
            p[-1, :, 1] = p[-1, :, 1].max()
        return p

    def mesh(self, head):
        from forge.gen.humanoid import _mat
        from forge.mesh import Mesh
        V, T, M = np.concatenate(self.V), np.concatenate(self.T), np.concatenate(self.M)
        mats = [_mat(kind, color) for kind, color in self.names]
        mesh = Mesh(V/head.k, T, M, np.zeros(len(T), np.int32), mats, ["headwear"], None, V.copy(), joints=np.full((len(V), 1), head.names.index("head"), np.int32),
                    weights=np.ones((len(V), 1)), joint_names=list(head.names), attributes={})
        mesh.normals = mesh.vertex_normals()
        return mesh

    def on(self, p, phi, row):
        """Punkt i normalna na siatce główki w kierunku phi i (ułamkowym) wierszu."""
        j = (phi + np.pi)/(2*np.pi)*SIDES
        a, b = int(np.floor(j)) % SIDES, (int(np.floor(j)) + 1) % SIDES
        i = int(np.clip(np.floor(row), 0, len(p) - 2))
        u, v = j - np.floor(j), row - i
        at = (1 - v)*((1 - u)*p[i, a] + u*p[i, b]) + v*((1 - u)*p[i + 1, a] + u*p[i + 1, b])
        n = np.cross(p[i + 1, a] - p[i, a], p[i, b] - p[i, a])
        n /= np.linalg.norm(n)
        return at, n*np.sign(n @ (at - [0, at[1] - .03, self.f.zc]))


# ====================================================================== nakrycia
ROWS = np.r_[0, .04, np.linspace(.12, .88, 9), .94, .98, 1.]


def panama_su(g, color=KHAKI, star=True, seed=2):
    """Panama polowa ZSRR: stożkowa główka z czterech klinów, opadające przeszyte rondo, pasek na dwóch guzikach."""
    cloth, strap, metal = ("cloth", color), ("leather", (52, 56, 34)), ("steel", (66, 70, 44))
    y, r = g.base(.030, .002, .005)
    p = g.crown(y, r, .150, [(0, 1.), (.12, 1.), (.35, .92), (.55, .78), (.72, .59), (.86, .38), (.95, .20), (1, 0)], ROWS, seams=(0, np.pi/2, np.pi, -np.pi/2), puff=.0045, fold=.0050, seed=seed, lean=(.010, -.020))
    top, under = g.brim(p[0], .058, lambda a: 46 - 8*np.cos(a), wave=.0045, seed=seed, height=.0007, curl=.12)
    g.grid(np.concatenate([p[::-1], top]), cloth)
    g.grid(under, cloth)
    g.edge(top, .0016, cloth)
    for s in (0, np.pi/2, np.pi, -np.pi/2):                                             # stębnówka szwów
        g.cord([sum(g.on(p, s, k)[i]*(1., .0004)[i] for i in (0, 1)) for k in np.linspace(.3, len(p) - 2.2, 14)], .0011, cloth, 4)
    for s in (.42, 1.15, 2., 2.72):                                                      # oczka wentylacyjne: dwa rzędy
        for q in (s, -s):
            for k, d in ((4.6, 0.), (8.2, .06)):
                at, n = g.on(p, q + d, k)
                g.disc(at, n, .0036, .0011, metal, 8, .5)
    a = np.linspace(-1.25, 1.25, 25)
    line = np.array([g.on(p, v, 1.2)[0] for v in a])
    out = np.stack([np.sin(a), 0*a, np.cos(a)], 1)
    sag = .004*np.cos(a/1.25*np.pi/2)
    line = line + out*(.0025 + sag)[:, None] - [0, .004, 0]
    g.grid(np.array([line + [0, .0065, 0] - out*.001, line + [0, .0065, 0] + out*.001, line - [0, .0065, 0] + out*.0014, line - [0, .0065, 0] - out*.001]), strap, closed=False)
    for i in (0, -1):
        g.disc(line[i], out[i], .0078, .003, metal, 12)
    if star:
        at, n = g.on(p, 0, 3.3)
        g.star(at + n*.003, n, .034, ("steel", (150, 26, 24)), ("steel", (150, 122, 60)))


def boonie_us(g, color=WOODLAND, seed=4):
    """Boonie USA: niska walcowata główka z płaskim denkiem, taśma z pętelkami, miękkie falujące rondo."""
    cloth, web, mesh = ("cloth", color), ("cloth", (70, 76, 52)), ("cloth", (40, 44, 34))
    y, r = g.base(.028, .002, .005)
    rows = np.r_[0, .05, .2, .4, .6, .78, .88, .925, .955, .98, .99, 1.]
    p = g.crown(y, r, .092, [(0, 1.), (.2, 1.005), (.6, .985), (.88, .955), (.925, .935), (.955, .86), (.98, .55), (.99, .3), (1, 0)], rows, fold=.0040, seed=seed, clear=.004)
    top, under = g.brim(p[0], .058, lambda a: 33 + 7*np.cos(a) - 12*np.exp(-((abs(a) - 1.6)/.5)**2), wave=.0060, seed=seed, height=.0006, curl=.35)
    g.grid(np.concatenate([p[::-1], top]), cloth)
    g.grid(under, cloth)
    g.edge(top, .0018, cloth)
    ring = np.array([g.on(p, a, 7.)[0] for a in g.f.phi])
    g.cord(ring + [0, .0004, 0], .0014, cloth, 4, closed=True)                            # szew denka
    # taśma z pętelkami: przyszyta co ok. 45 stopni, między szwami lekko odstaje
    a = np.linspace(-np.pi, np.pi, 97)[:-1]
    line = np.array([g.on(p, v, 1.85)[0] for v in a])
    out = np.stack([np.sin(a), 0*a, np.cos(a)], 1)
    off = (.0016 + .0042*abs(np.sin(4*a)))[:, None]
    h = np.array([0, .0095, 0])
    g.grid(np.array([line + h, line + h + out*off, line - h + out*off, line - h]), web)
    for s in (1, -1):                                                                    # wywietrzniki z siatki, po dwa z boku
        for d in (1.25, 1.95):
            at, n = g.on(p, s*d, 4.6)
            g.disc(at, n, .0085, .0012, mesh, 12, .55)
            g.disc(at, n, .0050, .0006, ("cloth", (24, 26, 22)), 10)


def visor(g, p, length, half, drop, material, bow=.012, rows=7):
    """Daszek z przodu: łuk phi +-half, wygięty w dół ku bokom."""
    a = np.linspace(-half, half, 25)
    at = np.array([g.on(p, v, .02)[0] for v in a])
    share = np.sqrt(np.clip(1 - (abs(a)/half)**2.6, 0, 1))
    way = np.stack([np.sin(a)*.72, 0*a, np.cos(a)*.35 + .65], 1)
    way /= np.linalg.norm(way, axis=1)[:, None]
    d = np.radians(drop)
    top = np.array([at + way*(length*share*s*np.cos(d))[:, None] - np.array([0, 1, 0])*(length*share*s*np.sin(d) + bow*s*(a/half)**2)[:, None] + [0, .001, 0] for s in np.linspace(0, 1, rows)])
    g.grid(top, material, closed=False)
    g.grid((top - [0, .0032, 0])[::-1], material, closed=False)
    g.cord(top[-1] - [0, .0016, 0], .0018, material, 5)


def cap_bdu(g, color=WOODLAND, seed=6):
    """Czapka polowa BDU: proste ścianki, płaskie denko niższe z tyłu, podwójny otok i krótki daszek."""
    cloth = ("cloth", color)
    y, r = g.base(.030, -.002, .005)
    rows = np.r_[0, .1, .3, .52, .56, .75, .9, .945, .965, .985, 1.]
    p = g.crown(y, r, .088, [(0, 1.02), (.52, 1.02), (.56, .985), (.9, .955), (.945, .94), (.965, .80), (.985, .42), (1, 0)], rows, fold=.0032, seed=seed, clear=.004)
    p[..., 1] += np.interp(np.linspace(0, 1, len(p)), [0, .6, 1], [0, 1, 1])[:, None]*.010*np.cos(g.f.phi)*(np.linalg.norm(p[..., [0, 2]] - [0, g.f.zc], axis=2) > .02)
    g.above(p, .005, 6)
    g.grid(p[::-1], cloth)
    g.grid(np.array([p[0], p[0] - np.stack([np.sin(g.f.phi), 0*g.f.phi, np.cos(g.f.phi)], 1)*.003 + [0, .010, 0]]), cloth)
    ring = np.array([g.on(p, a, 7.)[0] for a in g.f.phi])
    g.cord(ring, .0014, cloth, 4, closed=True)
    visor(g, p, .060, .98, 20, cloth)


def cap_og(g, color=OG, seed=8):
    """Czapka OG-106/107 typu baseballowego: sześć klinów, wysoki przód, guzik na czubku, daszek."""
    cloth = ("cloth", color)
    seams = tuple(np.arange(6)*np.pi/3 - np.pi)
    y, r = g.base(.030, -.002, .005)
    p = g.crown(y, r, .112, [(0, 1.), (.3, 1.), (.5, .95), (.68, .84), (.82, .67), (.92, .44), (.98, .2), (1, 0)], ROWS, seams=seams, puff=.0016, fold=.002, seed=seed, lean=(0, .004))
    g.grid(p[::-1], cloth)
    g.grid(np.array([p[0], p[0] - np.stack([np.sin(g.f.phi), 0*g.f.phi, np.cos(g.f.phi)], 1)*.003 + [0, .010, 0]]), cloth)
    for s in seams:
        g.cord([g.on(p, s, k)[0] for k in np.linspace(0, len(p) - 1.6, 14)], .0011, cloth, 4)
        at, n = g.on(p, s + np.pi/6, 7.6)
        g.disc(at, n, .0036, .001, cloth, 8, .45)
    g.disc(p[-1, 0], [0, 1, 0], .008, .004, cloth, 10)
    visor(g, p, .068, .95, 17, cloth, bow=.016)


def beret_vdv(g, color=(74, 116, 158), seed=9):
    """Beret WDW: skórzany lamówkowy otok, wypchnięty przód z gwiazdą, talerz opada na prawą stronę głowy (x < 0)."""
    felt, trim = ("cloth", color), ("leather", (26, 26, 26))
    y, r = g.base(.034, .012, .004)
    f = g.f
    t = np.r_[0, .1, .22, .36, .43, .5, .57, .64, .71, .78, .85, .92, 1.]
    share, rise = np.interp(t, [0, .22, .36, .5, .78, 1], [1., 1.10, 1.17, 1.12, .62, 0]), np.interp(t, [0, .22, .36, .5, .78, 1], [0, .026, .042, .056, .066, .066])
    side = np.sin(f.phi)                                                                # +1 lewa, -1 prawa
    rr = np.outer(share, r)*(1 + np.outer(np.sin(np.pi*np.clip(t*1.25, 0, 1)), .13*np.clip(-side, 0, 1)))
    yy = y + np.outer(rise, 1 + .30*side + .22*np.cos(f.phi)) - np.outer(np.sin(np.pi*np.clip(t*1.1, 0, 1)), .030*np.clip(-side, 0, 1)**1.4)
    rr += .0022*np.outer(np.sin(np.pi*t), 1 + 0*f.phi)*np.array([noise(f.phi, v, seed) for v in t])
    yy += np.array([noise(f.phi, v + 1, seed) for v in t])*.0022*np.sin(np.pi*np.clip(t, 0, 1))[:, None]
    p = turn(f.phi, rr, yy, f.zc)
    p[..., 0] -= .012*np.sin(np.pi/2*t)[:, None]
    p[-1] = p[-1].mean(0)
    p[1:, :, 1] = np.maximum(p[1:, :, 1], f.over(np.linalg.norm(p[1:][..., [0, 2]] - [0, f.zc], axis=2)) + .007)     # talerz nad czaszką
    p[-1, :, 1] = p[-1, :, 1].max()
    g.above(p, .014, 3)
    g.grid(p[::-1], felt)
    out = np.stack([side, 0*side, np.cos(f.phi)], 1)
    band = np.array([p[0] + [0, .003, 0], p[0] + out*.0028 + [0, .002, 0], p[0] + out*.0028 - [0, .010, 0], p[0] - out*.001 - [0, .010, 0]])
    g.grid(band, trim)
    at, n = g.on(p, .22, 1.7)
    g.star(at + n*.002, n, .034, ("steel", (160, 26, 24)), ("steel", (168, 138, 66)))


def pilotka(g, color=(104, 100, 66), seed=11):
    """Pilotka ZSRR: dwie ścianki zbiegające się w grzbiet, zakładany otok, gwiazda z przodu, lekko na bok."""
    cloth = ("cloth", color)
    y, r = g.base(.040, .016, .004)
    f, t = g.f, np.r_[0, .15, .35, .46, .54, .66, .78, .88, .95, 1.]
    x, z = r*np.sin(f.phi), r*np.cos(f.phi)
    thin, long = np.interp(t, [0, .35, .56, .82, 1], [1., 1., .96, .72, 0.]), np.interp(t, [0, .5, 1], [1., 1.02, .90])
    p = np.stack([np.outer(thin, x), y + np.outer(t*.106, 1 - .10*(z/abs(z).max())**2), f.zc + np.outer(long, z)], -1)
    p[1:, :, 1] = np.maximum(p[1:, :, 1], f.over(np.linalg.norm(p[1:][..., [0, 2]] - [0, f.zc], axis=2)) + .004)
    p[..., 0] -= .10*(p[..., 1] - f.eye - .05)
    g.above(p, .006, 4, point=False)
    g.grid(p[::-1], cloth)
    cuff = np.array([p[0], p[1], p[2], p[3]])
    out = np.stack([np.sin(f.phi), 0*f.phi, np.cos(f.phi)], 1)
    dip = np.array([0, 1, 0])*(.010*np.exp(-(f.phi/.35)**2))[:, None]
    g.grid(np.array([cuff[3] - dip, cuff[3] + out*.0032 - dip, cuff[2] + out*.0036 - dip*.6, cuff[1] + out*.0034, cuff[0] + out*.003, cuff[0]]), cloth)
    at, n = g.on(p, 0, 1.6)
    g.star(at + n*.005, n, .028, ("steel", (156, 26, 24)), ("steel", (160, 130, 62)))


def afghanka(g, color=(112, 104, 70), seed=13):
    """Letnia kepi „afganka” wz. 1984: prosta okrągła główka, wysoki otok z zakładanymi nausznikami, sztywny daszek, gwiazda."""
    cloth = ("cloth", color)
    y, r = g.base(.030, -.002, .005)
    rows = np.r_[0, .1, .3, .48, .52, .72, .88, .935, .96, .985, 1.]
    p = g.crown(y, r, .098, [(0, 1.02), (.48, 1.02), (.52, 1.), (.88, .975), (.935, .955), (.96, .82), (.985, .42), (1, 0)], rows, fold=.0022, seed=seed, clear=.004)
    g.above(p, .005, 6)
    g.grid(p[::-1], cloth)
    out = np.stack([np.sin(g.f.phi), 0*g.f.phi, np.cos(g.f.phi)], 1)
    g.grid(np.array([p[0], p[0] - out*.003 + [0, .010, 0]]), cloth)
    a = abs(g.f.phi)                                                                     # nauszniki: niższe nad czołem, wysokie po bokach
    high = (.030 + .018*np.clip((a - .55)/.35, 0, 1))[:, None]*np.array([0, 1, 0])
    g.grid(np.array([p[0] + high + out*.0004, p[0] + high + out*.0034, p[0] + high*.5 + out*.0042, p[0] + out*.0036 + [0, .001, 0], p[0]]), cloth)
    g.cord(np.array([g.on(p, v, 7.)[0] for v in g.f.phi]), .0013, cloth, 4, closed=True)
    for v in (.95, -.95):
        g.cord([g.on(p, v, 0)[0] + np.array([np.sin(v), 0, np.cos(v)])*.0044 + [0, k, 0] for k in np.linspace(.001, .046, 6)], .0013, cloth, 4)
    visor(g, p, .062, .92, 24, cloth, bow=.013)
    at, n = g.on(p, 0, 4.4)
    g.star(at + n*.004, n, .030, ("steel", (150, 26, 24)), ("steel", (150, 122, 60)))


KINDS = {f.__name__: f for f in (panama_su, boonie_us, cap_bdu, cap_og, beret_vdv, pilotka, afghanka)}


def install(spec):
    """`spec` = nazwa albo {"kind": nazwa, parametry}. Kuźnia dalej liczy włosy i zasłoniętą skórę z tej siatki."""
    from forge.gen import mh_headwear
    from forge.gen.mh_hair import Head
    spec = {"kind": spec} if isinstance(spec, str) else dict(spec)
    build = KINDS[spec.pop("kind")]

    def own(body, _):
        head = Head(body)
        g = Gear(head)
        build(g, **{k: tuple(v) if isinstance(v, list) else v for k, v in spec.items()})
        mesh = g.mesh(head)
        return mesh, head, len(mesh.vertices)
    mh_headwear.build_headwear_mesh = own
