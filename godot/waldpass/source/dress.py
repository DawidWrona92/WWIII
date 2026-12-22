"""Props and cover of a generated map, placed by rules (dressing.json) on ground that is still free.

A one-metre occupancy grid knows roads, water, yards' ways, buildings and everything placed before; a piece that does not fit
or could not rest on its ground is left out. No coordinates are authored: a new layout gets its cover by itself."""
import math

import numpy as np

from dressing import BOXES as KIT_BOXES, VEHICLE_BOXES
from tactical import FOLIAGE, SEATED, seat_gap

SIZES = {"woodpile": (1.7, 0.9), "barrels": (1.1, 1.2), "spill_crate": (1.0, 1.0), "branch_pile": (3.0, 1.6), "bench": (1.9, 0.6),
         "gardenbed": (1.1, 2.5), "washline": (4.8, 0.4), "rainbarrel": (0.8, 0.8), "outcrop": (5.2, 2.8), "scree0": (1.3, 1.1),
         "scree1": (2.2, 1.3), "lightpole": (0.4, 0.4), "road_post": (0.2, 0.2), "road_town": (1.7, 0.2), "cutstump": (0.8, 0.8), "fountain": (2.6, 2.6)}
LONG_Z = {"logs", "fallenwood", "timber_trailer"}     # kits whose length runs along local Z
SEAT_LIMIT_M = 0.07


def size_of(kind):
    if kind in SIZES:
        return SIZES[kind]
    if kind in SEATED:
        return SEATED[kind]
    if kind.startswith("vehicle__"):
        w, _, d = VEHICLE_BOXES[kind.split("__")[1]]
        return w, d
    if kind in KIT_BOXES:
        return KIT_BOXES[kind][0], KIT_BOXES[kind][2]
    return 0.8, 0.8


class Ground:
    """What is free: one cell per metre."""

    def __init__(self, blocked, height):
        self.free, self.height, self.rows = ~blocked, height, []
        self.kept = []                                    # [(x, z, radius)] open ground: landing places
        self.dropped = {}

    def _cells(self, x, z, yaw, w, d, margin):
        nx, nz = (max(2, int(math.ceil(v + 2 * margin)) + 1) for v in (w, d))
        u, v = np.meshgrid(np.linspace(-w / 2 - margin, w / 2 + margin, nx), np.linspace(-d / 2 - margin, d / 2 + margin, nz))
        a = math.radians(yaw)
        px = np.rint(x + u * math.cos(a) + v * math.sin(a)).astype(int)
        pz = np.rint(z - u * math.sin(a) + v * math.cos(a)).astype(int)
        inside = (px >= 2) & (pz >= 2) & (px < self.free.shape[1] - 2) & (pz < self.free.shape[0] - 2)
        return (pz.ravel(), px.ravel()) if inside.all() else None

    def reserve(self, x, z, radius):
        self.kept.append((x, z, radius))
        r = int(math.ceil(radius))
        zz, xx = np.mgrid[-r:r + 1, -r:r + 1]
        on = xx ** 2 + zz ** 2 <= radius ** 2
        pz = (zz[on] + int(round(z))).clip(0, self.free.shape[0] - 1)
        px = (xx[on] + int(round(x))).clip(0, self.free.shape[1] - 1)
        self.free[pz, px] = False

    def reserved(self, x, z):
        return any(math.hypot(x - a, z - b) < r + 2.5 for a, b, r in self.kept)

    def close(self, outline):
        """Nothing more is placed inside a convex outline."""
        Q = np.asarray(outline, float)
        lo, hi = np.floor(Q.min(0)).astype(int), np.ceil(Q.max(0)).astype(int)
        zz, xx = np.mgrid[max(lo[1], 0):hi[1] + 1, max(lo[0], 0):hi[0] + 1]
        T = np.roll(Q, -1, 0) - Q
        side = np.stack([t[0] * (zz - q[1]) - t[1] * (xx - q[0]) for q, t in zip(Q, T)])
        inside = (side >= 0).all(0) | (side <= 0).all(0)
        z, x = zz[inside], xx[inside]
        ok = (z < self.free.shape[0]) & (x < self.free.shape[1])
        self.free[z[ok], x[ok]] = False

    def set_down(self, kind, x, z, yaw, scale=1.0):
        """A piece whose place is known to be right (a fence of the landscape): it takes its cells whoever has them."""
        w, d = size_of(kind)
        cells = self._cells(x, z, yaw, w * scale, d * scale, 0.0)
        if cells is not None:
            self.free[cells] = False
        self.rows.append([kind, round(float(x), 2), round(float(self.height(x, z)), 3), round(float(z), 2), round(float(yaw) % 360, 1), round(float(scale), 3)])

    def put(self, kind, x, z, yaw, scale=1.0, margin=0.3, soft=False, sink=0.0, run=None):
        """Place a piece if its footprint is free and its ground carries it; soft: it may share cells with later pieces.
        run: the cells of the wall or fence it goes on with (a set, filled here): pieces of one run meet end to end."""
        w, d = size_of(kind)
        cells = self._cells(x, z, yaw, w * scale, d * scale, margin)
        flat = None if cells is None else cells[0] * self.free.shape[1] + cells[1]
        free = cells is not None and (self.free[cells] if run is None else self.free[cells] | np.isin(flat, list(run))).all()
        if not free or seat_gap(kind, x, z, yaw, self.height) > SEAT_LIMIT_M:
            self.dropped[kind] = self.dropped.get(kind, 0) + 1
            return False
        if not soft:
            self.free[cells] = False
        if run is not None:
            run.update(flat.tolist())
        self.rows.append([kind, round(float(x), 2), round(float(self.height(x, z)) - sink, 3), round(float(z), 2),
                          round(float(yaw) % 360, 1), round(float(scale), 3)])
        return True


def along_yaw(kind, tangent):
    """Yaw that lays the kit's length along a direction."""
    tx, tz = tangent
    return math.degrees(math.atan2(tx, tz) if kind in LONG_Z or kind.startswith("vehicle__") else math.atan2(-tz, tx))


def boundaries(ground, fields, rules, rng):
    for line in fields:
        rule, P = rules[line.kind], np.asarray(line.points, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        at = lambda q: np.array([np.interp(q, s, P[:, i]) for i in (0, 1)])
        q, joined = 0.0, set()
        while q + rule["step_m"] <= s[-1]:
            a, b = at(q), at(q + rule["step_m"])
            c, t = (a + b) / 2, (b - a) / max(np.hypot(*(b - a)), 1e-6)
            if "piece" in rule:
                ground.put(rule["piece"], *c, along_yaw(rule["piece"], t), margin=-0.05, run=joined)
            else:
                for _ in range(2):
                    off = rng.normal(0, 0.45, 2)
                    ground.put(str(rng.choice(rule["foliage"])), *(c + off), rng.uniform(0, 360), rng.uniform(*rule["scale"]), margin=-0.3, soft=True)
            q += rule["step_m"]


def _pieces(line, long):
    """[(middle, direction, length)]: chords of about `long` m along a line, one ends at every sharp corner."""
    P = np.asarray(line, float)
    T = np.diff(P, axis=0)
    T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]
    corner = [0, *(i + 1 for i in range(len(T) - 1) if T[i] @ T[i + 1] < 0.8), len(P) - 1]
    for i, j in zip(corner, corner[1:]):
        Q = P[i:j + 1]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
        n = max(1, int(round(s[-1] / long)))
        E = np.column_stack([np.interp(np.linspace(0, s[-1], n + 1), s, Q[:, k]) for k in (0, 1)])
        for a, b in zip(E, E[1:]):
            d = float(np.hypot(*(b - a)))
            if d > 0.5:
                yield (a + b) / 2, (b - a) / d, d


def courts(ground, made, rules, rng):
    """The fences of the yards, gardens and paddocks with their open gates, the cars in the bays and what stands in a paddock."""
    for c in made:
        piece = rules["fences"].get(c.fence)
        for run in c.runs if piece else ():
            for at, t, length in _pieces(run, size_of(piece)[0]):
                ground.set_down(piece, *at, along_yaw(piece, t), round(min(max(length / size_of(piece)[0], 0.55), 1.2), 3))
        for q in c.gates:
            leaf = rules["gates"].get(c.fence)
            if q["foot"] or not leaf:
                continue
            a = math.radians(q["yaw_deg"])
            v, u = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
            long = size_of(leaf)[0]
            scale = min(1.0, q["width"] / long)           # the leaf stands open, along the way through, at its post
            ground.set_down(leaf, *(np.asarray(q["at"]) + u * (q["width"] / 2 - 0.1) - v * (long * scale / 2 + 0.1)), along_yaw(leaf, v), scale)
    for c in made:
        for q in c.bays:
            if rng.random() < rules["parked"]:
                cars = rules["cars"].get(c.site, rules["cars"]["any"])
                x, z = q["at"]
                if ground.reserved(x, z):
                    continue
                ground.set_down(str(rng.choice(cars)), x + rng.uniform(-0.15, 0.15), z + rng.uniform(-0.2, 0.2), q["yaw_deg"] + 180 * rng.integers(0, 2) + rng.uniform(-2, 2))
        for kind, count in rules.get(c.kind, ()):
            Q = np.asarray(c.outline)
            for _ in range(count):
                for _ in range(20):
                    f = rng.dirichlet(np.ones(len(Q)))
                    p = Q.mean(0) + (f @ Q - Q.mean(0)) * 1.2
                    if ground.put(kind, *p, rng.uniform(0, 360), margin=1.2):
                        break


def round_site(ground, at, items, rng, faces=None, keep=None):
    """`items` of a site [kind, count, from m, to m]: small groups on a ring, their length across the way in or out."""
    for kind, count, near, far in items:
        placed = tries = 0
        while placed < count and tries < count * 40:
            tries += 1
            a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(near ** 2, far ** 2))
            d = np.array([math.cos(a), math.sin(a)])
            p = np.asarray(at) + d * r
            if keep is not None and not keep(*p):
                continue
            yaw = along_yaw(kind, (-d[1], d[0])) + rng.uniform(-22, 22)
            if ground.put(kind, *p, yaw, rng.uniform(0.85, 1.15) if kind.startswith(("scree", "outcrop")) else 1.0):
                placed += 1


def by_building(ground, b, items, rng):
    """Things of a household: at its walls and behind it (its garden: courts)."""
    x, z = b.at
    a = math.radians(b.yaw_deg)
    u, v = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)])      # along the front, out of the door
    w, d = b.size
    for kind, chance, where, off in items:
        if rng.random() > chance:
            continue
        kw, kd = size_of(kind)
        side = rng.choice((-1, 1))
        for s in (side, -side):
            if where == "side":
                p, yaw = np.array([x, z]) + s * u * (w / 2 + off + kd / 2) + v * rng.uniform(-0.25, 0.2) * d, b.yaw_deg + 90
                if kind in LONG_Z or kind.startswith("vehicle__"):
                    p, yaw = np.array([x, z]) + s * u * (w / 2 + off + kw / 2) - v * rng.uniform(0, 0.2) * d, b.yaw_deg
            elif where == "corner":
                p, yaw = np.array([x, z]) + s * u * (w / 2 - kw / 2 - 0.3) + v * (d / 2 + off + kd / 2), b.yaw_deg
            else:                                     # back
                p, yaw = np.array([x, z]) + s * u * rng.uniform(0, 0.4) * w - v * (d / 2 + off + kd / 2), b.yaw_deg
            if ground.put(kind, *p, yaw):
                break


def beside_roads(ground, net, rules, where, rng):
    """Pieces at intervals beside the roads, on ground of the asked sort (`where(x, z)` -> forest, open or village)."""
    for r in net.roads:
        s = r.s
        T = np.gradient(r.points, axis=0)
        T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]
        for kind, every, gap, place, both in rules.get(r.kind, ()):
            w, d = size_of(kind)
            deep = w if kind in LONG_Z else d
            for q in np.arange(rng.uniform(0.3, 1.0) * every, s[-1] - 4, every):
                k = int(np.searchsorted(s, q + (0 if both else rng.uniform(-0.3, 0.3) * every)).clip(0, len(s) - 1))
                p, t = r.points[k], T[k]
                n = np.array([-t[1], t[0]])
                first = rng.choice((-1, 1))
                for side in (first, -first):
                    c = p + side * n * (r.width / 2 + gap + deep / 2)
                    if place != "any" and where(*c) != place:
                        continue
                    if kind in ("road_post", "lightpole"):   # turned towards the road or against the traffic
                        yaw = math.degrees(math.atan2(-side * n[0], -side * n[1])) if kind == "lightpole" else math.degrees(math.atan2(-t[0], -t[1])) + (180 if side < 0 else 0)
                    else:
                        yaw = along_yaw(kind, t) + rng.uniform(-6, 6)
                    if ground.put(kind, *c, yaw) and not both:
                        break


def scatter(ground, rules, layers, rng):
    """Plants and stones over the map, by the landscape's own layers (0..1, one cell per metre)."""
    area = ground.free.size / 1e4
    for rule in rules:
        n = rng.poisson(rule["per_ha"] * area)
        x, z = rng.uniform(3, ground.free.shape[1] - 3, n), rng.uniform(3, ground.free.shape[0] - 3, n)
        keep = rng.random(n) < layers[rule["layer"]][z.astype(int), x.astype(int)]
        for a, b in zip(x[keep], z[keep]):
            kind = str(rng.choice(rule["kinds"]))
            plant = kind in FOLIAGE or kind.startswith(("understory", "tuft"))
            ground.put(kind, a, b, rng.uniform(0, 360), rng.uniform(*rule["scale"]), margin=0.0 if plant else 0.2, soft=plant,
                       sink=0.2 if kind == "outcrop" else 0.03)
