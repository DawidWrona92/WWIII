#!/usr/bin/env python3
"""Replika pojazdu lub działa w metrach: nowe bryły wstawione w szkielet, nazwy węzłów i klipy istniejącego GLB gry.

    python assets/tools/replica_vehicle.py su_uaz_med --forge ../skills-replik          # -> assets/out/<HOME>/<id>.glb

Moduł `assets/recipes/replicas/vehicles/<id>.py` daje klasę z polami BASE, NODES = {węzeł: nowe położenie}, MATERIALS i metodą `parts()` =
{węzeł: siatki we współrzędnych pojazdu}. Układ: przód +Z, góra +Y, lewa strona +X, ziemia y = 0.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DUST = np.array([.30, .24, .16])


def linear(rgb):
    c = np.asarray(rgb, float)/255
    return np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4)


class Vehicle:
    """Narzędzia brył. `lod` skaluje liczbę podziałów."""
    detail, NODES, KEEP = 1., {}, ()
    HOME = "vehicles"                                                                 # katalog w assets/out: vehicles albo air
    PITCH = {}                                                                        # {węzeł: uniesienie lufy w stopniach w spoczynku}
    MORE = {}                                                                         # {nowy węzeł: jego rodzic}, gdy szkielet pojazdu go nie ma
    SHARE = {}                                                                        # {węzeł: węzeł, którego siatkę dzieli} (ogniwa, koła jezdne)

    def motion(self, clip, node, duration):
        """Własny ruch węzła w klipie: (czasy, położenia, kwaterniony) albo None = klip bez zmian."""

    def pose(self, node):
        """Kwaternion spoczynkowy węzła albo None."""

    def n(self, count, least=3):
        return max(least, int(round(count*self.detail)))

    def primitive(self, **k):
        from forge.gen.weapon_model import weapon_mesh
        return weapon_mesh([k])

    def plate(self, polygon, thickness, material, x=0., bevel=.004, segments=1):
        """Płyta z obrysu (z, y), grubość wzdłuż x."""
        return self.primitive(shape="profile", polygon=polygon, thickness=thickness, center=[x, 0, 0], material=material, bevel=bevel, bevel_segments=segments)

    def box(self, at, size, material, turn=(0, 0, 0), bevel=.006):
        """Kostka o ściętych krawędziach; `turn` w stopniach (x, y, z)."""
        w, h, d = np.asarray(size, float)/2
        b = min(bevel, .9*min(w, h, d))
        m = self.primitive(shape="profile", polygon=[(-d, -h), (d, -h), (d, h), (-d, h)], thickness=2*w, center=[0, 0, 0], material=material, bevel=b, bevel_segments=1)
        return self.placed(m, at, turn)

    def placed(self, mesh, at=(0, 0, 0), turn=(0, 0, 0)):
        x, y, z = np.radians(turn)
        c, s = np.cos, np.sin
        r = (np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])
             @ np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]))
        mesh.vertices = mesh.vertices @ r.T + np.asarray(at, float)
        return mesh

    def lathe(self, profile, material, at=(0, 0, 0), axis="x", segments=24, start=0.):
        """Bryła obrotowa: `profile` = (promień, położenie wzdłuż osi), od osi do osi."""
        from surface import closed_mesh
        p = np.asarray(profile, float)
        n = self.n(segments, 8)
        a = start + 2*np.pi*np.arange(n)/n
        on = p[:, 0] < 1e-9
        points, index = [], np.zeros((len(p), n), int)
        for i, (r, s) in enumerate(p):
            ring = np.column_stack([r*np.cos(a), r*np.sin(a), np.full(n, s)])
            index[i] = len(points) if on[i] else len(points) + np.arange(n)
            points += ring[:1].tolist() if on[i] else ring.tolist()
        tris = []
        for i in range(len(p) - 1):
            for j in range(n):
                q, w = index[i], index[i + 1]
                k = (j + 1) % n
                tris += [t for t in ((q[j], q[k], w[k]), (q[j], w[k], w[j])) if len(set(t)) == 3]
        m = closed_mesh(points, tris, material)
        order = {"z": [0, 1, 2], "x": [2, 0, 1], "y": [1, 2, 0]}[axis]
        m.vertices = m.vertices[:, order] + np.asarray(at, float)
        return m

    def tube(self, points, radius, material, segments=8, curve=0):
        from surface import pipe, smooth
        p = smooth(points, curve) if curve else np.asarray(points, float)
        return pipe(p, radius, material, segments)

    def sweep(self, points, section, material, up=(0, 1, 0)):
        """Przekrój [(na zewnątrz, w górę)] prowadzony po linii; na zewnątrz = way × up."""
        from surface import solid
        p = np.asarray(points, float)
        way = np.gradient(p, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        out = np.cross(way, up)
        out /= np.linalg.norm(out, axis=1)[:, None]
        rise = np.cross(out, way)
        return solid([q + np.array([a*o + b*u for a, b in section]) for q, o, u in zip(p, out, rise)], material)

    def ribbon(self, points, normals, width, lift, material):
        """Płaski pasek położony na powierzchni: szew blachy, krata, napis."""
        from forge.mesh import Mesh
        p, n = np.asarray(points, float), np.asarray(normals, float)
        way = np.gradient(p, axis=0)
        side = np.cross(n, way)
        side /= np.linalg.norm(side, axis=1)[:, None]
        v = np.vstack([p + n*lift - side*width/2, p + n*lift + side*width/2])
        k = len(p)
        i = np.arange(k - 1)
        t = np.vstack([np.column_stack([i, i + 1, i + 1 + k]), np.column_stack([i, i + 1 + k, i + k])])
        f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        if (f*n[t[:, 0] % k]).sum() < 0:
            t = t[:, ::-1]
        z = np.zeros(len(t), int)
        return Mesh(v, t, z, z.copy(), [material], ["body"])

    def mirrored(self, mesh):
        from forge.mesh import Mesh
        m = Mesh(mesh.vertices*[-1, 1, 1], mesh.triangles[:, ::-1], mesh.tri_material, mesh.tri_part, mesh.materials, mesh.parts)
        if getattr(mesh, "fixed", False):
            m.normals, m.fixed = mesh.normals*[-1, 1, 1], True
        return m

    def outer(self, mesh):
        """Blacha z `Skin.cut` bez wewnętrznej strony (materiał musi być dwustronny)."""
        from forge.mesh import Mesh
        k = mesh.triangles.min(1) < len(mesh.vertices)//2
        return Mesh(mesh.vertices, mesh.triangles[k], mesh.tri_material[k], mesh.tri_part[k], mesh.materials, mesh.parts)

    def cube(self, size, material):
        """Kostka bez ściętych krawędzi, 12 trójkątów."""
        from surface import closed_mesh
        p = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])*size
        return closed_mesh(p, [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)], material)

    def wall(self, polygon, z, thickness, material, bevel=.004):
        """Płyta stojąca w poprzek pojazdu: obrys (x, y) na głębokości z."""
        return self.placed(self.plate(polygon, thickness, material, bevel=bevel), (0, 0, z), (0, 90, 0))

    def slab(self, polygon, y, thickness, material, bevel=.004):
        """Płyta leżąca: obrys (x, z) na wysokości y."""
        m = self.plate(polygon, thickness, material, bevel=bevel)
        v = m.vertices.copy()
        m.vertices = np.column_stack([v[:, 2], v[:, 0] + y, v[:, 1]])
        return m

    def loft(self, rows, material):
        """Bryła z przekrojów o tej samej liczbie punktów."""
        from surface import solid
        return solid([np.asarray(r, float) for r in rows], material)

    def round_corners(self, corners, r, count=5):
        """Obrys z zaokrąglonymi rogami; `r` jeden albo po kolei dla rogów."""
        p, out = np.asarray(corners, float), []
        rr = np.broadcast_to(r, len(p))
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            u, v = (a - b)/np.linalg.norm(a - b), (c - b)/np.linalg.norm(c - b)
            k = min(rr[i]/np.tan(np.arccos(np.clip(u @ v, -1, 1))/2 + 1e-9), .48*min(np.linalg.norm(a - b), np.linalg.norm(c - b)))
            out += [(1 - t)**2*(b + u*k) + 2*t*(1 - t)*b + t*t*(b + v*k) for t in np.linspace(0, 1, count)]
        return np.array(out)

    def frame(self, outer, inner, place, thickness, material):
        """Rama z otworem: dwa obrysy o tej samej liczbie rogów i punktów (np. z `round_corners`), `place(u, v, w)` = punkt w pojeździe, w = grubość do środka."""
        from surface import closed_mesh
        a, b = np.asarray(outer, float), np.asarray(inner, float)
        n = len(a)
        P = np.array([place(u, v, w) for ring, w in ((a, 0), (b, 0), (b, thickness), (a, thickness)) for u, v in ring])
        T = [t for k in range(4) for i in range(n) for q in [(k*n + i, k*n + (i + 1) % n, (k + 1) % 4*n + (i + 1) % n, (k + 1) % 4*n + i)] for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
        return closed_mesh(P, T, material)

    def pane(self, outline, place, thickness, material):
        """Wypukła szyba lub łata w obrysie."""
        from surface import closed_mesh
        a = np.asarray(outline, float)
        n, c = len(a), a.mean(0)
        P = np.array([place(u, v, w) for w in (0, thickness) for u, v in [c, *a]])
        T = [t for i in range(n) for j in [(i + 1) % n] for t in ((0, 1 + i, 1 + j), (n + 1, n + 2 + j, n + 2 + i), (1 + i, n + 2 + i, n + 2 + j), (1 + i, n + 2 + j, 1 + j))]
        return closed_mesh(P, T, material)

    def cut(self, mesh, point, normal):
        """Połowa siatki po stronie `normal` płaszczyzny; krawędź cięcia zostaje otwarta."""
        from forge.mesh import Mesh
        n = np.asarray(normal, float)
        d = (mesh.vertices - np.asarray(point, float)) @ n
        v, t, m, part = mesh.vertices.tolist(), [], [], []
        for tri, a, b in zip(mesh.triangles, mesh.tri_material, mesh.tri_part):
            side = d[tri] >= 0
            if not side.any():
                continue
            ring = []
            for i in range(3):
                p, q = tri[i], tri[(i + 1) % 3]
                if side[i]:
                    ring.append(int(p))
                if side[i] != side[(i + 1) % 3]:
                    ring.append(len(v))
                    v.append((mesh.vertices[p] + (mesh.vertices[q] - mesh.vertices[p])*d[p]/(d[p] - d[q])).tolist())
            for i in range(1, len(ring) - 1):
                t.append((ring[0], ring[i], ring[i + 1]))
                m.append(a)
                part.append(b)
        v, t = np.array(v), np.array(t, int).reshape(-1, 3)
        used, t = np.unique(t, return_inverse=True)
        return Mesh(v[used], t.reshape(-1, 3), np.array(m, int), np.array(part, int), mesh.materials, mesh.parts)

    def hoop(self, at, r, tube, material, axis="x", spokes=3, knob=True):
        """Pokrętło: obręcz, szprychy, piasta i uchwyt."""
        a = np.linspace(0, 2*np.pi, self.n(20, 10) + 1)
        flat = np.column_stack([0*a, r*np.cos(a), r*np.sin(a)])
        lines = [(flat, tube)] + [(np.array([[0, 0, 0], [0, r*np.cos(b), r*np.sin(b)]]), tube*.8) for b in 2*np.pi*np.arange(spokes)/spokes + .5]
        if knob:
            lines.append((np.array([[0, r, 0], [.07, r, 0]]), tube*1.3))
        order = {"x": [0, 1, 2], "y": [1, 0, 2], "z": [2, 1, 0]}[axis]
        return [self.tube(p[:, order] + np.asarray(at, float), t, material, 6) for p, t in lines]

    def both(self, *meshes):
        return [m for q in meshes for m in (q, self.mirrored(q))]

    def wheel(self, r, w, rim, tyre="tyre", steel="steel", lugs=26, out=1, nuts=5, dish=.35):
        """Koło na osi x w zerze, `out` = strona zewnętrzna. Bieżnik z klocków na przemian, felga z tarczą i nakrętkami."""
        h = w/2
        side = [(rim*.93, -h*.62), (rim*1.02, -h*.74), (rim*1.1, -h*.88), (r*.80, -h), (r*.90, -h*.97), (r*.958, -h*.84)]
        tread = side + [(r*.966, -h*.4), (r*.966, h*.4)] + [(a, -b) for a, b in side[::-1]]
        out_ = [self.lathe(tread + [(rim*.9, h*.5), (rim*.9, -h*.5), tread[0]], tyre, segments=32)]
        n = max(8, int(lugs*self.detail))
        wide = 2*np.pi*r/n*.52
        for k in range(n):
            for s in (-1, 1):
                a = 2*np.pi*(k + (.5 if s > 0 else 0))/n
                b = self.placed(self.cube([h*.86, r*.045, wide], tyre), [s*h*.47, r*.978, 0])
                c, d = np.cos(a), np.sin(a)
                b.vertices = b.vertices @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]).T
                out_.append(b)
        e = out*h
        disc = [(0, e*(dish + .22)), (rim*.2, e*(dish + .22)), (rim*.23, e*(dish + .12)), (rim*.42, e*(dish + .06)), (rim*.5, e*(dish + .10)), (rim*.72, e*(dish - .12)), (rim*.86, e*(dish - .05)),
                (rim*.9, e*.6), (rim*1.0, e*.72), (rim*1.01, e*.78), (rim*.96, e*.78), (rim*.88, e*.62), (rim*.84, e*(dish - .2)), (rim*.5, e*(dish - .15)), (0, e*(dish - .2))]
        out_.append(self.lathe(disc, steel, segments=26))
        for k in range(nuts):
            a = 2*np.pi*k/nuts
            out_.append(self.lathe([(0, 0), (.013, 0), (.013, .016), (0, .018)] if out > 0 else [(0, 0), (.013, 0), (.013, -.016), (0, -.018)], steel,
                                   at=[e*(dish + .08), rim*.34*np.cos(a), rim*.34*np.sin(a)], segments=6))
        return out_


def noise3(p, size, seed=0):
    """Szum przestrzenny 0..1 w punktach."""
    q = np.asarray(p, float)/size
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f*f*(3 - 2*f)
    total = np.zeros(len(q))
    for k in range(8):
        c = np.array([k & 1, k >> 1 & 1, k >> 2])
        h = ((i + c) @ np.array([374761393, 668265263, 2147483647 % 1000003]) + seed*1274126177) & 0xffffffff
        h = ((h ^ (h >> 13))*1274126177) & 0xffffffff
        total += ((h ^ (h >> 16)) & 0xffff)/65535.*np.prod(np.where(c, f, 1 - f), axis=1)
    return total


def shade(points, normals, color, dust, height):
    """Kolor wierzchołka: farba nierówna, przyciemniona od spodu, z kurzem u dołu i na poziomych płaszczyznach."""
    spot = .6*noise3(points, .5, 1) + .4*noise3(points, .12, 2)
    base = np.asarray(color, float)*(.86 + .28*spot)[:, None]*(1 - .35*np.clip(-normals[:, 1], 0, 1))[:, None]
    low = np.clip(1 - points[:, 1]/height, 0, 1)**1.6
    share = dust*np.clip(low*(.55 + .7*spot) + .16*np.clip(normals[:, 1], 0, 1)*spot, 0, .85)
    return np.clip(base*(1 - share[:, None]) + DUST*share[:, None], 0, 1)


def painted(vehicle, given, pivot=0.):
    """Scala siatki jednego węzła: normalne (gotowe albo z podziału na krawędziach) i kolory wierzchołków."""
    from forge.mesh import Mesh, merge
    from model import split
    height, crease = getattr(vehicle, "DUST_TO", 1.1), getattr(vehicle, "CREASE", 38)
    pieces, colors = [], []
    given = [q for q in given if q is not None]
    for q in given:                                                                   # poszycie z gotowymi normalnymi
        if getattr(q, "fixed", False):
            look = vehicle.MATERIALS[q.materials[0]]
            colors.append(shade(q.vertices, q.normals, linear(look["color"]), look.get("dust", .6), height))
            pieces.append(Mesh(q.vertices - pivot, q.triangles, q.tri_material, q.tri_part, q.materials, q.parts, normals=q.normals))
    loose = [q for q in given if not getattr(q, "fixed", False)]
    m = merge(*loose) if loose else Mesh(np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int), np.zeros(0, int), [], [])
    local = Mesh(m.vertices - pivot, m.triangles, m.tri_material, m.tri_part, m.materials, m.parts)
    for k in np.unique(local.tri_material):                                           # kolor zależy od materiału, więc każdy dostaje własne wierzchołki
        t = local.triangles[local.tri_material == k]
        used, t = np.unique(t, return_inverse=True)
        z = np.zeros(len(t.reshape(-1, 3)), int)
        piece, _ = split(Mesh(local.vertices[used], t.reshape(-1, 3), z, z.copy(), [local.materials[k]], ["body"]), crease, 1.)
        look = vehicle.MATERIALS[local.materials[k]]
        colors.append(shade(piece.vertices + pivot, piece.normals, linear(look["color"]), look.get("dust", .6), height))
        pieces.append(piece)
    whole = merge(*pieces)
    whole.normals = np.vstack([p.normals for p in pieces])
    return whole, np.vstack(colors)


def palette(vehicle):
    """Materiały glTF z MATERIALS."""
    return [dict(name=k, doubleSided=k in getattr(vehicle, "TWO_SIDED", ()), pbrMetallicRoughness=dict(baseColorFactor=[1., 1., 1., m.get("alpha", 1.)], metallicFactor=m.get("metal", 0.), roughnessFactor=m.get("rough", .8)),
                 **({"alphaMode": "BLEND"} if m.get("alpha", 1.) < 1 else {}), **({"emissiveFactor": m["glow"]} if "glow" in m else {})) for k, m in vehicle.MATERIALS.items()]


def export_static(vehicle, path):
    """Rekwizyt bez szkieletu: jeden węzeł, tylko użyte materiały."""
    from forge.gltf import GLBBuilder
    g = GLBBuilder()
    whole, colors = painted(vehicle, vehicle.parts())
    g.document["materials"] = [m for m in palette(vehicle) if m["name"] in whole.materials]
    index = {m["name"]: i for i, m in enumerate(g.document["materials"])}
    g.document["nodes"] = [{"name": path.stem, "mesh": g.mesh(whole, index, colors=colors)}]
    g.document["scenes"] = [{"nodes": [0]}]
    path.parent.mkdir(parents=True, exist_ok=True)
    g.save(path)
    return dict(path=str(path), triangles=len(whole.triangles), kb=path.stat().st_size//1024, box=np.ptp(whole.vertices, axis=0).round(3).tolist())


def export(vehicle, base, path):
    from forge.gltf import GLBBuilder
    from replica_pack import Glb
    old = Glb(base)
    g = GLBBuilder()
    doc = g.document
    doc["materials"] = palette(vehicle)
    index = {m["name"]: i for i, m in enumerate(doc["materials"])}
    nodes = json.loads(json.dumps(old.doc["nodes"]))
    names = {n["name"]: i for i, n in enumerate(nodes)}
    above = dict(old.above)
    for name, parent in vehicle.MORE.items():
        if name not in names:
            names[name], above[len(nodes)] = len(nodes), names[parent]
            nodes[names[parent]].setdefault("children", []).append(len(nodes))
            nodes.append({"name": name, "translation": [0., 0., 0.]})
    moved = {}
    for name, at in vehicle.NODES.items():
        n = nodes[names[name]]
        moved[names[name]] = np.asarray(at, float) - np.asarray(n.get("translation", [0, 0, 0]), float)
        n["translation"] = [float(v) for v in at]
    for name, i in names.items():
        if (q := vehicle.pose(name)) is not None:
            nodes[i]["rotation"] = [float(v) for v in q]
    rest = {}
    for name, up in vehicle.PITCH.items():
        a = -np.radians(up)/2
        rest[names[name]] = np.array([np.sin(a), 0, 0, np.cos(a)])
        nodes[names[name]]["rotation"] = [float(v) for v in rest[names[name]]]
    world = lambda i: np.asarray(nodes[i].get("translation", [0, 0, 0]), float) + (world(above[i]) if i in above else 0)
    parts, counts = vehicle.parts(), {}
    if missing := set(parts) - set(names):
        raise SystemExit(f"brak węzłów w {base.name}: {sorted(missing)}")
    kept = {}
    for i, n in enumerate(nodes):
        mesh = n.pop("mesh", None)
        if n["name"] in parts:
            whole, colors = painted(vehicle, parts[n["name"]], world(i))
            n["mesh"] = g.mesh(whole, index, colors=colors)
            counts[n["name"]] = len(whole.triangles)
        elif mesh is not None and n["name"] in vehicle.KEEP:
            if mesh not in kept:
                prims = []
                for p in old.doc["meshes"][mesh]["primitives"]:
                    m = old.doc["materials"][p["material"]]
                    if m["name"] not in index:
                        index[m["name"]] = len(doc["materials"])
                        doc["materials"].append(m)
                    prims.append({"attributes": {k: g.accessor(old.read(v).astype(np.float32), target=34962, bounds=k == "POSITION") for k, v in p["attributes"].items() if k != "TEXCOORD_0"},
                                  "indices": g.accessor(old.read(p["indices"]).reshape(-1), target=34963), "material": index[m["name"]]})
                doc["meshes"].append({"primitives": prims})
                kept[mesh] = len(doc["meshes"]) - 1
            n["mesh"] = kept[mesh]
    for name, source in vehicle.SHARE.items():
        nodes[names[name]]["mesh"] = nodes[names[source]]["mesh"]
        counts[name] = counts[source]
    doc["nodes"], doc["scenes"] = nodes, old.doc["scenes"]
    for a in old.doc.get("animations", []):
        tracks = []
        length = max(float(old.read(s["input"]).max()) for s in a["samplers"])
        for c in a["channels"]:
            s, t = a["samplers"][c["sampler"]], c["target"]
            if t["path"] in ("translation", "rotation") and (own := vehicle.motion(a["name"], nodes[t["node"]]["name"], length)):
                tracks.append(dict(node=t["node"], path=t["path"], times=own[0], values=own[1 if t["path"] == "translation" else 2], interpolation="LINEAR"))
                continue
            values = old.read(s["output"]).astype(float)
            if t["path"] == "translation" and t["node"] in moved:
                values = values + moved[t["node"]]
            if t["path"] == "rotation" and t["node"] in rest:                          # obrót z klipu dokłada się do uniesienia (oba wokół x)
                q, (x, y, z, w) = rest[t["node"]], values.T
                values = np.column_stack([q[3]*x + q[0]*w, q[3]*y - q[0]*z, q[3]*z + q[0]*y, q[3]*w - q[0]*x])
            tracks.append(dict(node=t["node"], path=t["path"], times=old.read(s["input"]).reshape(-1).astype(float), values=values, interpolation=s.get("interpolation", "LINEAR")))
        g.animation(a["name"], tracks)
    path.parent.mkdir(parents=True, exist_ok=True)
    g.save(path)
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()[:16], triangles=sum(counts.values()), parts=counts, kb=path.stat().st_size//1024)


def sidecar(vehicle, path):
    """Położenia i promień kół w <id>.vehicle.json zgodne z nową bryłą."""
    d = json.loads(path.read_text())
    scale = 1.
    for w in d.get("wheels", []):
        if w["hub"] in vehicle.NODES:
            radius = getattr(vehicle, "RADII", {}).get(w["hub"], vehicle.RADIUS)
            scale = radius/w["radius"]
            w.update(pos=[float(v) for v in np.add(vehicle.NODES[w["hub"]], vehicle.NODES.get(w.get("track"), (0, 0, 0)))], radius=radius, width=vehicle.WIDTH)
    for t in d.get("tracks", []):
        t["pitch_m"] = round(vehicle.pitch, 5)
    for c in d.get("clips", {}).values():
        if "distance_m" in c and vehicle.NODES:
            c["distance_m"] = round(c["distance_m"]*scale, 3)
    text = path.read_text()
    path.write_text(json.dumps(d, ensure_ascii=False, indent=None if text.count("\n") < 3 else 1) + ("\n" if text.endswith("\n") else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("id")
    ap.add_argument("--forge", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    forge = args.forge.resolve()
    here = ROOT/"assets/recipes/replicas/vehicles"
    sys.path[:0] = [str(forge/"replica-forge"), str(forge/"asset-forge"), str(ROOT/"assets/tools"), str(here)]
    spec = importlib.util.spec_from_file_location(args.id, here/f"{args.id}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    v = module.Replica()
    home = ROOT/"assets/out"/v.HOME
    out = args.out or home
    print(json.dumps(export(v, home/f"{args.id}.glb", out/f"{args.id}.glb"), ensure_ascii=False, indent=1))
    if out.resolve() == home.resolve() and v.NODES:
        sidecar(v, home/f"{args.id}.vehicle.json")


if __name__ == "__main__":
    main()
