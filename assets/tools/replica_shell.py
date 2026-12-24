"""Poszycie o dowolnej krzywiźnie: okna i drzwi wycinane z siatki, szwy, napisy i łaty układane na powierzchni.

Kierunki rzutowania: "l"/"r" = burta lewa/prawa, punkty (z, y); "f"/"a" = przód/tył, punkty (x, y); "t"/"b" = góra/dół, punkty (x, z).
"""
import numpy as np

WAY = {"l": ((1, 0, 0), (2, 1)), "r": ((-1, 0, 0), (2, 1)), "f": ((0, 0, 1), (0, 1)), "a": ((0, 0, -1), (0, 1)), "t": ((0, 1, 0), (0, 2)), "b": ((0, -1, 0), (0, 2))}


def skin(rows, material, close=False):
    """Siatka z przekrojów (n x m x 3) z gładkimi normalnymi; `close` = przekroje zamknięte w pętlę."""
    P = np.asarray(rows, float)
    n, m = P.shape[:2]
    k = m if close else m - 1
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    a, b, c, d = i*m + j, (i + 1)*m + j, (i + 1)*m + (j + 1) % m, i*m + (j + 1) % m
    T = np.stack([np.stack([a, b, c], -1), np.stack([a, c, d], -1)], 2).reshape(-1, 3)
    V = P.reshape(-1, 3)
    return Shell(V, T, material=material).oriented()


class Shell:
    def __init__(self, v, t, n=None, material="paint"):
        self.v, self.t, self.material = np.asarray(v, float), np.asarray(t, int), material
        area = np.linalg.norm(np.cross(self.v[self.t[:, 1]] - self.v[self.t[:, 0]], self.v[self.t[:, 2]] - self.v[self.t[:, 0]]), axis=1)
        self.t = self.t[area > 1e-9]
        self.normals = self.smooth() if n is None else n

    def smooth(self):
        """Normalne ważone polem, wspólne dla punktów w tym samym miejscu."""
        _, key = np.unique(np.round(self.v*1e5).astype(np.int64), axis=0, return_inverse=True)
        key = key.reshape(-1)
        f = np.cross(self.v[self.t[:, 1]] - self.v[self.t[:, 0]], self.v[self.t[:, 2]] - self.v[self.t[:, 0]])
        total = np.zeros((key.max() + 1, 3))
        for k in range(3):
            np.add.at(total, key[self.t[:, k]], f)
        n = total[key]
        return n/np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def oriented(self):
        """Ściany na zewnątrz od osi przekroju."""
        c = self.v[self.t].mean(1)
        f = np.cross(self.v[self.t[:, 1]] - self.v[self.t[:, 0]], self.v[self.t[:, 2]] - self.v[self.t[:, 0]])
        if (f*(c - self.v.mean(0))).sum() < 0:
            self.t, self.normals = self.t[:, ::-1], -self.normals
        return self

    def mesh(self, material=None, lift=0.):
        from forge.mesh import Mesh
        z = np.zeros(len(self.t), int)
        m = Mesh(self.v + self.normals*lift, self.t, z, z.copy(), [material or self.material], ["body"], normals=self.normals.copy())
        m.fixed = True                                                                # eksport zostawia te normalne
        return m

    # ---------------------------------------------------------------- wycinanie
    def _clip(self, way, polygon, facing=.02):
        axis, (a, b) = WAY[way]
        q = np.asarray(polygon, float)
        if np.sum(q[:, 0]*np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1)*q[:, 1]) < 0:
            q = q[::-1]
        p = self.v[:, [a, b]]
        face = np.cross(self.v[self.t[:, 1]] - self.v[self.t[:, 0]], self.v[self.t[:, 2]] - self.v[self.t[:, 0]]) @ np.asarray(axis, float)
        box = p[self.t]
        hit = (face > 0) & (box.max(1) > q.min(0)).all(1) & (box.min(1) < q.max(0)).all(1)
        v, n = [*self.v], [*self.normals]
        inside, outside = [], [*self.t[~hit]]
        for tri in self.t[hit]:
            ring = [int(i) for i in tri]
            rest = []
            for k in range(len(q)):
                s, e = q[k], q[(k + 1) % len(q)]
                out = np.array([e[1] - s[1], s[0] - e[0]])
                d = [float((v[i][[a, b]] - s) @ out) for i in ring]
                keep, cut = [], []
                for j in range(len(ring)):
                    i, u, di, du = ring[j], ring[(j + 1) % len(ring)], d[j], d[(j + 1) % len(ring)]
                    (cut if di > 0 else keep).append(i)
                    if (di > 0) != (du > 0):
                        f = di/(di - du)
                        m = n[i] + (n[u] - n[i])*f
                        v.append(v[i] + (v[u] - v[i])*f)
                        n.append(m/np.linalg.norm(m))
                        keep.append(len(v) - 1)
                        cut.append(len(v) - 1)
                if len(cut) > 2:
                    rest.append(cut)
                ring = keep
                if len(ring) < 3:
                    break
            fan = lambda r: [(r[0], r[i], r[i + 1]) for i in range(1, len(r) - 1)]
            if len(ring) > 2:
                inside += fan(ring)
                for r in rest:
                    outside += fan(r)
            else:
                outside.append(tri)
        pick = lambda t: Shell(np.array(v), np.array(t, int).reshape(-1, 3), np.array(n), self.material).packed() if len(t) else None
        return pick(inside), pick(outside)

    def packed(self):
        used, t = np.unique(self.t, return_inverse=True)
        self.v, self.normals, self.t = self.v[used], self.normals[used], t.reshape(-1, 3)
        return self

    def take(self, way, polygon):
        """Wyjmuje wypukły wielokąt z poszycia i zwraca go jako osobne poszycie; w poszyciu zostaje otwór."""
        inside, outside = self._clip(way, polygon)
        if inside is None:
            raise ValueError(f"wielokąt poza poszyciem: {way} {np.asarray(polygon)[0]}")
        self.v, self.t, self.normals = outside.v, outside.t, outside.normals
        return inside

    def patch(self, way, polygon, material, lift=.003):
        """Łata farby na powierzchni (krzyż, tabliczka)."""
        inside, _ = self._clip(way, polygon)
        return inside.mesh(material, lift)

    # ---------------------------------------------------------------- rzuty na powierzchnię
    def drop(self, way, points):
        """Najbardziej zewnętrzne punkty powierzchni i normalne dla rzutów."""
        axis, (a, b) = WAY[way]
        axis = np.asarray(axis, float)
        tri = self.v[self.t]
        A, B, C = (tri[:, k][:, [a, b]] for k in range(3))
        den = (B[:, 1] - C[:, 1])*(A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0])*(A[:, 1] - C[:, 1])
        ok = abs(den) > 1e-12
        out, nor = [], []
        for p in np.asarray(points, float):
            with np.errstate(all="ignore"):
                u = ((B[:, 1] - C[:, 1])*(p[0] - C[:, 0]) + (C[:, 0] - B[:, 0])*(p[1] - C[:, 1]))/den
                w = ((C[:, 1] - A[:, 1])*(p[0] - C[:, 0]) + (A[:, 0] - C[:, 0])*(p[1] - C[:, 1]))/den
                hit = np.flatnonzero(ok & (u > -1e-6) & (w > -1e-6) & (u + w < 1 + 1e-6))
            if not len(hit):                                                          # tuż za krawędzią albo w otworze: najbliższy wierzchołek
                c = self.v[:, [a, b]]
                side = self.v @ axis > np.median(self.v @ axis) if way in "lr" else np.ones(len(self.v), bool)
                i = np.flatnonzero(side)[np.argmin(((c[side] - p)**2).sum(1))]
                q = self.v[i].copy()
                q[[a, b]] = p
                out.append(q)
                nor.append(self.normals[i])
                continue
            k = np.array([1 - u[hit] - w[hit]]).T
            q = u[hit][:, None]*tri[hit, 0] + w[hit][:, None]*tri[hit, 1] + k*tri[hit, 2]
            best = int(np.argmax(q @ axis))
            t = self.t[hit[best]]
            m = u[hit[best]]*self.normals[t[0]] + w[hit[best]]*self.normals[t[1]] + k[best]*self.normals[t[2]]
            out.append(q[best])
            nor.append(m/np.linalg.norm(m))
        return np.array(out), np.array(nor)

    def line(self, way, points, width=.008, material="seam", lift=.004, step=.10, closed=False):
        """Pasek po powierzchni: szew, rama okna, kreska litery."""
        from forge.mesh import Mesh
        p = np.asarray(points, float)
        if closed:
            p = np.vstack([p, p[:1]])
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            k = max(1, int(np.ceil(np.linalg.norm(b - a)/step)))
            q += [a + (b - a)*(i + 1)/k for i in range(k)]
        at, n = self.drop(way, q)
        way3 = np.gradient(at, axis=0)
        if closed:
            way3[0] = way3[-1] = at[1] - at[-2]
        side = np.cross(n, way3)
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        v = np.vstack([at + n*lift - side*width/2, at + n*lift + side*width/2])
        k = len(at)
        i = np.arange(k - 1)
        t = np.vstack([np.column_stack([i, i + k + 1, i + 1]), np.column_stack([i, i + k, i + k + 1])])
        f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        if (f*n[t[:, 0] % k]).sum() < 0:
            t = t[:, ::-1]
        z = np.zeros(len(t), int)
        m = Mesh(v, t, z, z.copy(), [material], ["body"], normals=np.vstack([n, n]))
        m.fixed = True
        return m

    def text(self, way, string, at, height, material, width=.6, stroke=.17, gap=.26, lift=.005, slope=0.):
        """Napis szablonowy; `at` = środek, litery czytane z zewnątrz, `slope` = pochylenie wiersza."""
        out, w = [], width*height
        full = len(string)*w + (len(string) - 1)*gap*height
        sign = {"l": -1, "r": 1, "f": 1, "a": -1, "t": 1, "b": -1}[way]
        x = -full/2
        for c in string:
            for stroke_ in STROKES.get(c, ()):
                p = np.array(stroke_, float)*[w, height] + [x, -height/2]
                p = np.column_stack([p[:, 0], p[:, 1] + slope*p[:, 0]])
                out.append(self.line(way, p*[sign, 1] + np.asarray(at, float), stroke*height, material, lift, .05))
            x += w + gap*height
        return out


a_, b_, c_ = .12, .5, .88
STROKES = {
    "0": [[(.3, 0), (0, .2), (0, .8), (.3, 1)], [(.7, 0), (1, .2), (1, .8), (.7, 1)]], "1": [[(.2, .8), (.55, 1), (.55, 0)]], "2": [[(0, .8), (.25, 1), (.75, 1), (1, .8), (1, .6), (0, 0), (1, 0)]],
    "3": [[(0, .85), (.25, 1), (.75, 1), (1, .8), (1, .6), (.6, .5), (1, .4), (1, .2), (.75, 0), (.25, 0), (0, .15)]], "4": [[(.75, 0), (.75, 1), (0, .3), (1, .3)]],
    "5": [[(1, 1), (.05, 1), (0, .55), (.7, .6), (1, .42), (1, .2), (.7, 0), (0, .05)]], "6": [[(.9, 1), (.3, .9), (0, .5), (0, .2), (.3, 0), (.7, 0), (1, .2), (1, .4), (.7, .56), (0, .45)]], "7": [[(0, 1), (1, 1), (.35, 0)]],
    "8": [[(.5, .52), (.05, .7), (.05, .85), (.3, 1), (.7, 1), (.95, .85), (.95, .7), (.5, .52), (0, .32), (0, .15), (.3, 0), (.7, 0), (1, .15), (1, .32), (.5, .52)]], "9": [[(.1, 0), (.7, .1), (1, .5), (1, .8), (.7, 1), (.3, 1), (0, .8), (0, .6), (.3, .44), (1, .55)]],
    "A": [[(0, 0), (.42, 1), (.58, 1), (1, 0)], [(.18, .3), (.82, .3)]], "C": [[(1, .8), (.7, 1), (.3, 1), (0, .8), (0, .2), (.3, 0), (.7, 0), (1, .2)]], "D": [[(.05, 0), (.05, 1), (.65, 1), (1, .75), (1, .25), (.65, 0), (.05, 0)]],
    "E": [[(1, 1), (.05, 1), (.05, 0), (1, 0)], [(.05, .52), (.8, .52)]], "I": [[(.5, 0), (.5, 1)]], "M": [[(0, 0), (0, 1), (.5, .35), (1, 1), (1, 0)]], "N": [[(.05, 0), (.05, 1), (.95, 0), (.95, 1)]], "R": [[(.05, 0), (.05, 1), (.75, 1), (1, .82), (1, .65), (.75, .48), (.05, .48)], [(.55, .48), (1, 0)]],
    "K": [[(.05, 0), (.05, 1)], [(.95, 1), (.05, .42)], [(.35, .62), (1, 0)]], "P": [[(.05, 0), (.05, 1), (.75, 1), (1, .82), (1, .65), (.75, .48), (.05, .48)]], "W": [[(0, 1), (.25, 0), (.5, .6), (.75, 0), (1, 1)]],
    "S": [[(1, .82), (.75, 1), (.25, 1), (0, .82), (0, .65), (.2, .54), (.8, .46), (1, .35), (1, .18), (.75, 0), (.25, 0), (0, .18)]], "T": [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]], "U": [[(.02, 1), (.02, .2), (.3, 0), (.7, 0), (.98, .2), (.98, 1)]], "Y": [[(0, 1), (.5, .48), (1, 1)], [(.5, .48), (.5, 0)]], "-": [[(.15, .5), (.85, .5)]],
}
