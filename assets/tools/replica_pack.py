"""Łączy żołnierza i broń z Kuźni Replik w jeden lekki GLB do gry: jedna siatka ze skórą, jeden materiał, jeden atlas.

Kuźnia Replik oddaje żołnierza w kilkudziesięciu siatkach, każda z własnym kolorem, normalną i szorstkością. Tu ich obrazy trafiają do
wspólnego atlasu, a siatki do jednej powierzchni. Broń zastępuje bryłę zastępczą w dłoni; części ruchome (magazynek, suwadło) zostają
osobnymi węzłami, bo klipy przesuwają je względem broni, ale korzystają z tego samego materiału.
"""
from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image

KIND = {5120: ("i1", 1), 5121: ("u1", 1), 5122: ("<i2", 2), 5123: ("<u2", 2), 5125: ("<u4", 4), 5126: ("<f4", 4)}
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality=false
compress/normal_map={normal}
mipmaps/generate=true
detect_3d/compress_to=0
"""
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        data = Path(path).read_bytes()
        size = struct.unpack("<I", data[12:16])[0]
        self.doc, self.blob = json.loads(data[20:20 + size]), data[28 + size:]
        self.above = {c: i for i, n in enumerate(self.doc["nodes"]) for c in n.get("children", [])}
        self.index = {n["name"]: i for i, n in enumerate(self.doc["nodes"])}

    def read(self, accessor):
        a = self.doc["accessors"][accessor]
        if "sparse" in a or "bufferView" not in a:
            raise ValueError("rzadkie akcesory nieobsługiwane (eksport bez korekt odzieży)")
        view = self.doc["bufferViews"][a["bufferView"]]
        kind, size = KIND[a["componentType"]]
        wide = WIDTH[a["type"]]
        step, start = view.get("byteStride", size*wide), view.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = np.frombuffer(self.blob, np.uint8, step*(a["count"] - 1) + size*wide, start)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], size*wide), (step, 1)).copy()
        return rows.view(kind).reshape(a["count"], wide)

    def local(self, i):
        n = self.doc["nodes"][i]
        x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        m = np.eye(4)
        m[:3, :3] = [[1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)], [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                     [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]]
        m[:3, :3] = m[:3, :3]*np.asarray(n.get("scale", [1, 1, 1]), float)
        m[:3, 3] = n.get("translation", [0, 0, 0])
        return m

    def world(self, i):
        m = self.local(i)
        while i in self.above:
            i = self.above[i]
            m = self.local(i) @ m
        return m

    def picture(self, slot):
        image = self.doc["images"][self.doc["textures"][slot["index"]]["source"]]
        view = self.doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        return Image.open(BytesIO(self.blob[start:start + view["byteLength"]])).convert("RGB")


def srgb(linear):
    c = np.clip(np.asarray(linear, float), 0, 1)
    return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4) - .055)*255


def linear(c):
    c = np.asarray(c, float)/255
    return np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4)


def shade(rows, *, cell=.007, bias=.014, directions=64, dark=.42):
    """Osłonięcie wierzchołków od nieba i otoczenia (0..1), liczone mapami głębi z wielu kierunków; ciemnieją fałdy, pachy i miejsca pod pasami."""
    clouds = []
    for p in rows:                                          # punkty na trójkątach, gęściej niż oczko mapy
        a, b, c = (p["P"][p["T"][:, k]] for k in range(3))
        size = np.sqrt(np.linalg.norm(np.cross(b - a, c - a), axis=1))
        steps = np.clip(np.ceil(size/cell*1.6), 1, 24).astype(int)
        for n in np.unique(steps):
            own = steps == n
            i, j = (v.ravel() for v in np.meshgrid(np.arange(n + 1), np.arange(n + 1)))
            i, j = i[i + j <= n]/n, j[i + j <= n]/n
            clouds.append((a[own, None]*(1 - i - j)[None, :, None] + b[own, None]*i[None, :, None] + c[own, None]*j[None, :, None]).reshape(-1, 3))
    cloud = np.vstack(clouds)
    P, N = np.vstack([p["P"] for p in rows]), np.vstack([p["N"] for p in rows])
    seen, total = np.zeros(len(P)), np.zeros(len(P))
    for k in range(directions):
        y = 1 - 2*(k + .5)/directions
        turn = k*np.pi*(3 - np.sqrt(5))
        d = np.array([np.cos(turn)*np.sqrt(1 - y*y), y, np.sin(turn)*np.sqrt(1 - y*y)])
        u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        frame = np.stack([u, np.cross(d, u)], 1)
        low = (cloud @ frame).min(0)
        flat = ((cloud @ frame - low)/cell).astype(int)
        wide = flat[:, 0].max() + 1
        depth = np.full(wide*(flat[:, 1].max() + 1), -np.inf)
        np.maximum.at(depth, flat[:, 0] + wide*flat[:, 1], cloud @ d)
        weight = np.clip(N @ d, 0, None)*(1.25 if d[1] > 0 else .75)
        at = np.clip(((P + N*cell) @ frame - low)/cell, 0, [wide - 1, flat[:, 1].max()]).astype(int)
        seen += weight*(P @ d + bias >= depth[at[:, 0] + wide*at[:, 1]])
        total += weight
    open_ = dark + (1 - dark)*np.clip(seen/np.maximum(total, 1e-9)*1.12, 0, 1)
    start = 0
    for p in rows:
        p["AO"] = open_[start:start + len(p["P"])]
        start += len(p["P"])


def surface(glb, material, look, tone=None):
    """(kolor, normalna, ORM) materiału jako obrazy; materiał bez obrazów dostaje małe jednolite pole."""
    m = glb.doc["materials"][material]
    pbr = m.get("pbrMetallicRoughness", {})
    factor = np.asarray(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3], float)
    if tone is not None:                                    # Kuźnia zapisuje kolor jednolitej części w wierzchołkach
        factor = factor*tone
    rough, metal = pbr.get("roughnessFactor", 1.), pbr.get("metallicFactor", 1.)
    over = next((v for k, v in look.items() if k in m["name"]), {})
    if "baseColorTexture" in pbr:
        color = glb.picture(pbr["baseColorTexture"])
        if not np.allclose(factor, 1):
            color = Image.fromarray(np.clip(srgb(linear(np.asarray(color))*factor), 0, 255).round().astype(np.uint8))
    else:
        color = Image.new("RGB", (16, 16), tuple(int(v) for v in srgb(factor).round()))
    if "tint" in over:
        color = Image.fromarray(np.clip(np.asarray(color, float)*over["tint"], 0, 255).astype(np.uint8))
    normal = glb.picture(m["normalTexture"]) if "normalTexture" in m else Image.new("RGB", (16, 16), (128, 128, 255))
    if "metallicRoughnessTexture" in pbr:
        orm = np.asarray(glb.picture(pbr["metallicRoughnessTexture"]), float)
        orm = np.dstack([np.full(orm.shape[:2], 255.), orm[..., 1]*rough, orm[..., 2]*metal])
    else:
        orm = np.tile([255., rough*255, metal*255], (16, 16, 1))
    orm[..., 1] = np.clip(orm[..., 1]*over.get("rough", 1.), 0, 255)
    orm[..., 2] = np.clip(orm[..., 2]*over.get("metal", 1.), 0, 255)
    return color, normal, Image.fromarray(orm.astype(np.uint8)), "baseColorTexture" in pbr


def pieces_of(glb, node, keep_skin):
    n = glb.doc["nodes"][node]
    for prim in glb.doc["meshes"][n["mesh"]]["primitives"]:
        at = prim["attributes"]
        p = glb.read(at["POSITION"]).astype(float)
        piece = dict(glb=glb, material=prim["material"], P=p, N=glb.read(at["NORMAL"]).astype(float), T=glb.read(prim["indices"]).reshape(-1, 3).astype(np.int64),
                     UV=glb.read(at["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in at else np.full((len(p), 2), .5))
        if "COLOR_0" in at:
            color = glb.read(at["COLOR_0"])[:, :3]
            piece["tone"] = (color/np.iinfo(color.dtype).max if color.dtype.kind == "u" else color).mean(0)
        if keep_skin:
            piece.update(name=n["name"].removeprefix("mesh_").rsplit("_", 1)[0], J=glb.read(at["JOINTS_0"]).astype(int), W=glb.read(at["WEIGHTS_0"]).astype(float), skin=n["skin"])
            if glb.doc["accessors"][at["WEIGHTS_0"]]["componentType"] != 5126:
                piece["W"] /= piece["W"].sum(1, keepdims=True)
        yield piece


def moved(piece, m):
    lin = np.linalg.inv(m[:3, :3]).T
    n = piece["N"] @ lin.T
    return dict(piece, P=piece["P"] @ m[:3, :3].T + m[:3, 3], N=n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))


def trimmed(piece, keep):
    tris = piece["T"][keep[piece["T"]].any(1)]
    used, back = np.unique(tris, return_inverse=True)
    return {k: v[used] if k in ("P", "N", "UV", "J", "W") else v for k, v in dict(piece, T=back.reshape(-1, 3)).items()}


def area(piece):
    a, b, c = (piece["P"][piece["T"][:, k]] for k in range(3))
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum()/2)


def shelves(sizes, side):
    """Położenia prostokątów na półkach atlasu `side` x `side` albo None, gdy się nie mieszczą."""
    out, x, y, tall = {}, 0, 0, 0
    for k in sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
        w, h = sizes[k]
        if x + w > side:
            x, y, tall = 0, y + tall, 0
        if w > side or y + h > side:
            return None
        out[k] = (x, y)
        x, tall = x + w, max(tall, h)
    return out


def atlas(pieces, looks, side, share, gutter=4):
    """Jeden atlas z obrazów wszystkich materiałów; każdy dostaje pole według powierzchni i wagi `share` ({fragment nazwy: mnożnik})."""
    keys, group = [], {}
    for p in pieces:
        key = (id(p["glb"]), p["material"])
        if key not in group:
            group[key] = dict(glb=p["glb"], material=p["material"], area=0., tone=p.get("tone"))
            keys.append(key)
        group[key]["area"] += area(p)
        p["key"] = key
    want = {}
    for key in keys:
        g = group[key]
        g["name"] = g["glb"].doc["materials"][g["material"]]["name"]
        g["color"], g["normal"], g["orm"], g["drawn"] = surface(g["glb"], g["material"], looks, g["tone"])
        weight = next((v for k, v in share.items() if k in g["name"]), 1.)
        aspect = np.sqrt(g["color"].width/g["color"].height)
        want[key] = np.sqrt(max(g["area"], 1e-5))*weight*np.array([aspect, 1/aspect])
    low, high = 1., 40000.
    def boxes(scale):
        out = {}
        for key in keys:
            w, h = want[key]*scale if group[key]["drawn"] else (8, 8)
            g = group[key]["color"]
            out[key] = (int(np.clip(w, 8, g.width if group[key]["drawn"] else 8)) + 2*gutter, int(np.clip(h, 8, g.height if group[key]["drawn"] else 8)) + 2*gutter)
        return out
    for _ in range(40):
        middle = (low + high)/2
        low, high = (middle, high) if shelves(boxes(middle), side) else (low, middle)
    sizes = boxes(low)
    places = shelves(sizes, side)
    pages = [np.zeros((side, side, 3), np.uint8) for _ in range(3)]
    pages[1][:] = (128, 128, 255)
    pages[2][:] = (255, 230, 0)
    for key in keys:
        (x, y), (w, h) = places[key], sizes[key]
        for page, slot in zip(pages, ("color", "normal", "orm")):
            tile = np.asarray(group[key][slot].resize((w - 2*gutter, h - 2*gutter), Image.LANCZOS if group[key]["drawn"] else Image.NEAREST))
            page[y:y + h, x:x + w] = np.pad(tile, ((gutter, gutter), (gutter, gutter), (0, 0)), "edge")
    for p in pieces:
        (x, y), (w, h) = places[p["key"]], sizes[p["key"]]
        uv = np.clip(p["UV"], 0, 1) if group[p["key"]]["drawn"] else np.full((len(p["P"]), 2), .5)
        p["UV"] = (np.array([x, y]) + gutter + uv*[w - 2*gutter, h - 2*gutter])/side
    return pages


class Writer:
    def __init__(self):
        self.views, self.accessors = [], []

    def add(self, values, kind, component, target=None):
        values = np.ascontiguousarray(values)
        self.views.append(values.tobytes())
        a = dict(bufferView=len(self.views) - 1, componentType=component, count=len(values), type=kind)
        if component == 5126 and kind in ("VEC3", "SCALAR"):
            flat = values.reshape(len(values), -1)
            a.update(min=flat.min(0).tolist(), max=flat.max(0).tolist())
        self.accessors.append(a)
        return len(self.accessors) - 1

    def mesh(self, P, N, UV, AO, T, J=None, W=None):
        at = dict(POSITION=self.add(P.astype("<f4"), "VEC3", 5126), NORMAL=self.add(N.astype("<f4"), "VEC3", 5126), TEXCOORD_0=self.add(UV.astype("<f4"), "VEC2", 5126))
        gray = np.clip(AO*255, 0, 255).round().astype("u1")
        at["COLOR_0"] = self.add(np.column_stack([gray, gray, gray, np.full(len(gray), 255, "u1")]), "VEC4", 5121)
        self.accessors[-1]["normalized"] = True
        if J is not None:
            at["JOINTS_0"], at["WEIGHTS_0"] = self.add(J.astype("u1"), "VEC4", 5121), self.add(W.astype("<f4"), "VEC4", 5126)
        small = len(P) < 65536
        return dict(attributes=at, indices=self.add(T.reshape(-1, 1).astype("<u2" if small else "<u4"), "SCALAR", 5123 if small else 5125), material=0)

    def save(self, doc, path):
        body, views = bytearray(), []
        for data in self.views:
            body += b"\0"*(-len(body) % 4)
            views.append(dict(buffer=0, byteOffset=len(body), byteLength=len(data)))
            body += data
        body += b"\0"*(-len(body) % 4)
        doc.update(accessors=self.accessors, bufferViews=views, buffers=[dict(byteLength=len(body))])
        head = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
        head += b" "*(-len(head) % 4)
        Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(body)) + struct.pack("<II", len(head), 0x4E4F534A) + head
                               + struct.pack("<II", len(body), 0x004E4942) + bytes(body))


def under(glb, node, skip=()):
    """Węzły z siatką w poddrzewie `node`, bez gałęzi o nazwach `skip`."""
    n = glb.doc["nodes"][node]
    out = [node] if "mesh" in n else []
    for c in n.get("children", []):
        if glb.doc["nodes"][c]["name"] not in skip:
            out += under(glb, c, skip)
    return out


def quaternion(m):
    r, q = m[:3, :3], np.empty(4)
    k = int(np.argmax([r[0, 0], r[1, 1], r[2, 2], np.trace(r)]))
    if k == 3:
        q[:] = r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], 1 + np.trace(r)
    else:
        i, j, l = k, (k + 1) % 3, (k + 2) % 3
        q[i], q[j], q[l], q[3] = 1 + r[i, i] - r[j, j] - r[l, l], r[j, i] + r[i, j], r[l, i] + r[i, l], r[l, j] - r[j, l]
    return q/np.linalg.norm(q)


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)], [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                     [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]])


def between(times, values, t):
    k = int(np.clip(np.searchsorted(times, t) - 1, 0, len(times) - 2))
    u = np.clip((t - times[k])/(times[k + 1] - times[k]), 0, 1)
    a, b = values[k], values[k + 1]
    if len(a) == 4:
        b = b if a @ b >= 0 else -b
        q = a*(1 - u) + b*u
        return q/np.linalg.norm(q)
    return a*(1 - u) + b*u


class Clip:
    """Układy węzłów w świecie w dowolnej chwili klipu."""

    def __init__(self, glb, name):
        a = next(x for x in glb.doc["animations"] if x["name"] == name)
        self.glb, self.rows = glb, {}
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            self.rows[c["target"]["node"], c["target"]["path"]] = glb.read(s["input"])[:, 0].astype(float), glb.read(s["output"]).astype(float)
        self.end = max(t[-1] for t, _ in self.rows.values())

    def world(self, node, t):
        out = np.eye(4)
        while True:
            m = self.glb.local(node)
            if (node, "rotation") in self.rows:
                m[:3, :3] = turn(between(*self.rows[node, "rotation"], t))
            if (node, "translation") in self.rows:
                m[:3, 3] = between(*self.rows[node, "translation"], t)
            out = m @ out
            if node not in self.glb.above:
                return out
            node = self.glb.above[node]


def dropped(clip, held, start, low, side, aside=.25):
    """Broń wypuszczona w chwili `start` (część klipu): spada pod własnym ciężarem i kładzie się na boku. Zwraca (czasy, układy świata).
    `low` = wysokość osi broni nad ziemią, gdy leży; `side` = na który bok (±1)."""
    t0, times = clip.end*start, np.append(np.arange(0, clip.end, 1/30), clip.end)
    first = clip.world(held, t0)
    muzzle = first[:3, 2]*[1, 0, 1]
    muzzle /= np.linalg.norm(muzzle)
    rest = np.eye(4)
    rest[:3, 0], rest[:3, 2] = [0, side, 0], muzzle
    rest[:3, 1] = np.cross(rest[:3, 2], rest[:3, 0])
    right = np.array([-1., 0, 0])
    rest[:3, 3] = first[:3, 3] + right*aside
    rest[1, 3] = low
    fall = np.sqrt(2*max(first[1, 3] - low, .02)/9.81)
    qa, qb = quaternion(first), quaternion(rest)
    qb = qb if qa @ qb >= 0 else -qb
    out = []
    for t in times:
        if t <= t0:
            out.append(clip.world(held, t))
            continue
        u = min((t - t0)/fall, 1)
        m = np.eye(4)
        q = qa*(1 - u) + qb*u
        m[:3, :3] = turn(q/np.linalg.norm(q))
        m[:3, 3] = first[:3, 3]*(1 - u) + rest[:3, 3]*u
        m[1, 3] = first[1, 3] - (first[1, 3] - low)*u*u
        out.append(m)
    return times, out


def pack(soldier, weapon, out, *, moving, looks=None, share=None, cut=None, drop=None, color_px=2048, detail_px=1024):
    """`soldier`: GLB z klipami i węzłem `item_held`; `weapon`: GLB repliki w tym samym układzie co bryła zastępcza;
    `moving` = {węzeł klipów, np. `item_prop_magazine`: węzeł repliki}; `cut` = {fragment nazwy warstwy: wysokość w metrach, poniżej
    której warstwa jest zasłonięta inną i odpada}; `drop` = {klip: {start, low, side}}, w których broń wypada z dłoni. Zwraca raport."""
    g, w = Glb(soldier), Glb(weapon)
    skins = g.doc["skins"]
    joints, ibm, body, rigid = [], {}, [], {}
    for i, n in enumerate(g.doc["nodes"]):
        if "mesh" not in n or "skin" not in n:
            continue
        low = next((v for k, v in (cut or {}).items() if k in n["name"]), None)
        for piece in pieces_of(g, i, True):
            if low is not None:
                piece = trimmed(piece, piece["P"][:, 1] >= low)
                if not len(piece["T"]):
                    continue
            own, mats = skins[n["skin"]]["joints"], g.read(skins[n["skin"]]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
            shift = np.tile(np.eye(4), (len(own), 1, 1))
            for k, j in enumerate(own):
                if j not in ibm:
                    ibm[j] = mats[k]
                    joints.append(j)
                shift[k] = np.linalg.inv(ibm[j]) @ mats[k]
            if not np.allclose(shift, np.eye(4), atol=1e-6):          # wspólna poza wiązania dla wszystkich warstw
                m = np.einsum("nk,nkij->nij", piece["W"], shift[piece["J"]])
                piece["P"] = np.einsum("nij,nj->ni", m[:, :3, :3], piece["P"]) + m[:, :3, 3]
                piece["N"] = np.einsum("nij,nj->ni", m[:, :3, :3], piece["N"])
            piece["J"] = np.array([joints.index(j) for j in own])[piece["J"]]
            body.append(piece)
    held = g.index["item_held"]
    if any(c["target"].get("node") == held for a in g.doc["animations"] for c in a["channels"]):
        raise ValueError("broń zmienia dłoń w klipie: nie można jej przypiąć na stałe do kości")
    ibm[held] = np.linalg.inv(g.world(held))                  # broń na własnej kości: w klipie może wypaść z dłoni
    joints.append(held)
    seat = np.linalg.inv(ibm[held])
    shade(body)
    gun = [(name, moved(p, w.world(i))) for name, i in [(None, i) for i in under(w, 0, set(moving.values()))] +
           [(name, i) for name in moving.values() for i in under(w, w.index[name])] for p in pieces_of(w, i, False)]
    shade([p for _, p in gun], cell=.003, bias=.006)
    for name, piece in gun:
        if name is None:
            piece = moved(piece, seat)
            piece["J"], piece["W"] = np.tile([joints.index(held), 0, 0, 0], (len(piece["P"]), 1)), np.tile([1., 0, 0, 0], (len(piece["P"]), 1))
            body.append(piece)
    for prop, name in moving.items():
        base = np.linalg.inv(w.world(w.index[name]))
        rigid[prop] = [moved(p, base) for own, p in gun if own == name]
    everything = body + [p for rows in rigid.values() for p in rows]
    pages = atlas(everything, looks or {}, color_px, share or {})
    # Obrazy obok GLB, a nie w środku: Godot wyjmuje wbudowane bez kompresji w pamięci karty (32 MB na żołnierza zamiast 5 MB).
    images = []
    for page, side, name in zip(pages, (color_px, detail_px, detail_px), ("color", "normal", "orm")):
        file = Path(out).with_name(f"{Path(out).stem}_{name}.jpg")
        Image.fromarray(page).resize((side, side), Image.BOX if side < color_px else Image.NEAREST).save(file, "JPEG", quality=93, subsampling=0)
        images.append(dict(uri=file.name))
        settings = file.with_name(file.name + ".import")
        if not settings.exists():
            settings.write_text(IMPORT.format(normal=int(name == "normal")), encoding="utf-8")

    # Dokument od nowa: szkielet, gniazda i klipy bez zmian, siatki wymienione.
    writer, keep, remap = Writer(), [], {}
    for i, n in enumerate(g.doc["nodes"]):
        up = g.above.get(i)
        while up is not None and up != held:
            up = g.above.get(up)
        if "mesh" in n or up == held:
            continue
        remap[i] = len(keep)
        keep.append(i)
    nodes = []
    for i in keep:
        n = {k: v for k, v in g.doc["nodes"][i].items() if k in ("name", "translation", "rotation", "scale")}
        kids = [remap[c] for c in g.doc["nodes"][i].get("children", []) if c in remap]
        nodes.append({**n, **({"children": kids} if kids else {})})
    def joined(rows, skinned):
        start, tris = 0, []
        for p in rows:
            tris.append(p["T"] + start)
            start += len(p["P"])
        s = lambda k: np.vstack([p[k] for p in rows])
        return writer.mesh(s("P"), s("N"), s("UV"), np.concatenate([p["AO"] for p in rows]), np.vstack(tris), *((s("J"), s("W")) if skinned else ()))
    meshes = [dict(name="soldier", primitives=[joined(body, True)])]
    nodes.append(dict(name="soldier", mesh=0, skin=0))
    for prop, rows in rigid.items():
        meshes.append(dict(name=prop.removeprefix("item_"), primitives=[joined(rows, False)]))
        nodes.append(dict(name=f"mesh_{prop}", mesh=len(meshes) - 1))
        nodes[remap[g.index[prop]]].setdefault("children", []).append(len(nodes) - 1)
    skin = dict(joints=[remap[j] for j in joints], skeleton=remap[skins[0]["skeleton"]],
                inverseBindMatrices=writer.add(np.array([ibm[j].T for j in joints]).reshape(-1, 16).astype("<f4"), "MAT4", 5126))
    animations, seen = [], {}
    for a in g.doc["animations"]:
        samplers = []
        for s in a["samplers"]:
            row = dict(s)
            for slot in ("input", "output"):
                if s[slot] not in seen:
                    src = g.doc["accessors"][s[slot]]
                    seen[s[slot]] = writer.add(g.read(s[slot]).astype("<f4"), src["type"], 5126)
                row[slot] = seen[s[slot]]
            samplers.append(row)
        channels = [dict(c, target=dict(c["target"], node=remap[c["target"]["node"]])) for c in a["channels"] if c["target"]["node"] in remap]
        if a["name"] in (drop or {}):
            clip = Clip(g, a["name"])
            times, frames = dropped(clip, held, **drop[a["name"]])
            loose = {held: np.eye(4), **{g.index[prop]: np.linalg.inv(clip.world(held, 0)) @ clip.world(g.index[prop], 0) for prop in moving}}
            channels = [c for c in channels if keep[c["target"]["node"]] not in loose]
            at = writer.add(times.astype("<f4").reshape(-1, 1), "SCALAR", 5126)
            for node, place in loose.items():
                local = [np.linalg.inv(clip.world(g.above[node], t)) @ m @ place for t, m in zip(times, frames)]
                turns = np.array([quaternion(m) for m in local])
                for k in range(1, len(turns)):
                    turns[k] *= 1 if turns[k] @ turns[k - 1] >= 0 else -1
                for path, values, kind in (("rotation", turns, "VEC4"), ("translation", np.array([m[:3, 3] for m in local]), "VEC3")):
                    samplers.append(dict(input=at, output=writer.add(values.astype("<f4"), kind, 5126), interpolation="LINEAR"))
                    channels.append(dict(sampler=len(samplers) - 1, target=dict(node=remap[node], path=path)))
        animations.append({**a, "samplers": samplers, "channels": channels})
    asset = {"version": "2.0", "generator": "assets/tools/replica_pack.py"}
    doc = dict(asset=asset, scene=0, images=images, scenes=[dict(name="Character", nodes=[0, len(keep)])], nodes=nodes, meshes=meshes, skins=[skin], animations=animations,
               samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], textures=[dict(sampler=0, source=k) for k in range(3)],
               materials=[dict(name="soldier", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2), metallicFactor=1., roughnessFactor=1.),
                               normalTexture=dict(index=1), doubleSided=True)])
    writer.save(doc, out)
    count = lambda rows: int(sum(len(p["T"]) for p in rows))
    layers = {}
    for p in body:
        layers[p.get("name", "broń")] = layers.get(p.get("name", "broń"), 0) + len(p["T"])
    return dict(triangles=count(everything), layers=layers, soldier=count([p for p in body if p["glb"] is g]), weapon=count([p for p in everything if p["glb"] is w]),
                joints=len(joints), kib=sum(p.stat().st_size for p in [Path(out), *(Path(out).with_name(i["uri"]) for i in images)])//1024)
