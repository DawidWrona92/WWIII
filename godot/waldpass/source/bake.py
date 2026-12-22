"""Bake Waldpass: a landscape of Kuźnia Assetów (landscape.json) turned into the map's contract, terrain, buildings, trees and cover.

    python bake.py --skills ../../../../Skills            # everything
    python bake.py --data-only --write                    # terrain, contract and placements, models as they are
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import pickle
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
WWIII = ROOT.parents[1]
MAPS = WWIII / "simulation/design/maps"
HERE = Path(__file__).parent

ASPHALT = ("pass_road", "road")


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def write_json(path, value, **kw):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, **kw) + "\n", encoding="utf-8")


def landscape(recipe, skills, cache):
    """The landscape of the recipe; kept beside the bake while neither the recipe nor the generators change."""
    from forge.gen.terrain_landforms import build_landscape
    source = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode())
    for f in sorted([*(skills / "asset-forge/forge/gen").glob("*.py"), *(skills / "asset-forge/recipes/terrain").glob("*.json"),
                     *(skills / "asset-forge/recipes/map").glob("*.json")]):
        source.update(f.read_bytes())
    key = source.hexdigest()
    if cache.exists():
        with open(cache, "rb") as f:
            if pickle.load(f) == key:
                return pickle.load(f)
    L = build_landscape(recipe)
    with open(cache, "wb") as f:
        pickle.dump(key, f)
        pickle.dump(L, f)
    return L


class Heights:
    """The height field as Godot draws it (diagonal from north-east to south-west)."""

    def __init__(self, grid, cell):
        self.grid, self.cell = grid, cell

    def __call__(self, x, z):
        x, z = np.asarray(x) / self.cell, np.asarray(z) / self.cell
        ix = np.clip(np.floor(x).astype(int), 0, self.grid.shape[1] - 2)
        iz = np.clip(np.floor(z).astype(int), 0, self.grid.shape[0] - 2)
        u, v = x - ix, z - iz
        a, b, c, d = self.grid[iz, ix], self.grid[iz, ix + 1], self.grid[iz + 1, ix], self.grid[iz + 1, ix + 1]
        return np.where(u + v <= 1, a + u * (b - a) + v * (c - a), d + (1 - u) * (c - d) + (1 - v) * (b - d))


# ---- contract -----------------------------------------------------------------------------------------------------
def contract_points(L, spec):
    """Where each site of the contract stands: on the road that serves its place."""
    from forge.gen.terrain_roads import nearest_on_road, road_path
    places, at = {s.id: s for s in L.sites}, {}
    on = lambda r, s: [round(float(np.interp(s, r.s, r.points[:, i]))) for i in (0, 1)]      # the contract counts whole metres
    homes = [s for s in spec["sites"] if s["role"] == "home"]
    for s in sorted(spec["sites"], key=lambda s: (s["role"] != "home", bool(s.get("between")))):
        if "road" in s:
            r = next(r for r in L.roads.roads if r.id == s["road"])
            at[s["id"]] = on(r, s["share"] * r.length)
        else:
            place = places[s["place"]]
            r, d, _ = nearest_on_road(L.roads, place.at, s.get("vehicle", True))
            if s.get("between"):                      # the point of that road as far from one base as from the other
                from forge.gen.terrain_sites import distance_to
                inside = np.flatnonzero(distance_to(place, r.points[:, 0], r.points[:, 1]) == 0)[::4]
                far = lambda k: [road_path(L.roads, at[h["id"]], r.points[k])["length_m"] for h in homes]
                d = float(r.s[min(inside, key=lambda k: abs(np.subtract(*far(k))))])
            at[s["id"]] = on(r, d)
    return at


LANDING_EASE_M = 60.0                         # from the pad back to the slope: long enough that no path to it gets steeper than its class
LANDING_PAD_M, LANDING_GRADE = 17.0, 0.10      # a helicopter with its rotor and room round it, on ground no steeper than this


def level_sites(grid, cell, at, landing=(), keep=()):
    """The ground of every site brought to a whole metre (the contract counts elevations in metres), eased into its slope; where a
    helicopter lands (`landing`: site ids) a pad that keeps the fall of the ground up to LANDING_GRADE. The ground of buildings
    (`keep`: outlines) stays as it was levelled for them."""
    X, Z = np.meshgrid(np.arange(grid.shape[1]) * cell, np.arange(grid.shape[0]) * cell)
    ease = lambda t: (t := np.clip(t, 0, 1)) * t * (3 - 2 * t)
    built = np.full(grid.shape, np.inf)
    for o in keep:
        o = np.asarray(o, float)
        lo, hi = o.min(0), o.max(0)
        built = np.minimum(built, np.hypot(np.maximum(np.maximum(lo[0] - X, X - hi[0]), 0), np.maximum(np.maximum(lo[1] - Z, Z - hi[1]), 0)))
    free = ease((built - 5.0) / 10.0)
    levels = {}
    ground = Heights(grid, cell)
    for sid, (x, z) in at.items():
        level = round(float(ground(x, z)))
        if sid in landing:
            away = np.hypot(X - x, Z - z)
            on = away < LANDING_PAD_M + cell
            fall = np.linalg.lstsq(np.column_stack((X[on] - x, Z[on] - z, np.ones(on.sum()))), grid[on], rcond=None)[0][:2]
            fall *= min(1.0, LANDING_GRADE / max(float(np.hypot(*fall)), 1e-9))
            pad = level + (X - x) * fall[0] + (Z - z) * fall[1]
            grid += (pad - grid) * ease(1 - (away - LANDING_PAD_M) / LANDING_EASE_M) * free
        col, row = int(x // cell), int(z // cell)
        gap = np.hypot(np.maximum(np.maximum(col * cell - X, X - (col + 1) * cell), 0), np.maximum(np.maximum(row * cell - Z, Z - (row + 1) * cell), 0))
        grid -= (grid[row:row + 2, col:col + 2].mean() - level) * ease(1 - gap / 26.0) * free
        grid += (level - grid) * np.clip(1 - gap / 6.0, 0, 1)
        levels[sid] = int(level)
    return levels


def contract(L, spec, at, levels, ground, decks):
    from forge.gen.terrain_roads import road_path
    x0, z0, x1, z1 = L.extent
    sites, vehicle = [], {}
    for s in spec["sites"]:
        vehicle[s["id"]] = s.get("vehicle", True)
        row = {"id": s["id"], "x": at[s["id"]][0], "y": at[s["id"]][1], "elevationM": levels[s["id"]],
               "radiusM": s["radiusM"], "terrain": s["terrain"], "cover": 0, "concealment": 0, "vehiclePassable": vehicle[s["id"]],
               "landingEligible": s.get("landingEligible", False), "fobEligible": s.get("fobEligible", False),
               "blocksLos": s.get("blocksLos", False), "role": s["role"]}
        row.update({k: s[k] for k in ("sector", "extractionObjectiveId") if k in s})
        if s["role"] == "chokepoint":
            row["local"] = True
        sites.append(row)
    local = {s["id"] for s in sites if s.get("local")}
    routes, drawn = [], []
    for r in spec["routes"]:
        wheels = r["surface"] != "mountain_trail"
        found = road_path(L.roads, at[r["from"]], at[r["to"]], wheels)
        if found is None:
            raise ValueError(f"{r['from']} -> {r['to']}: no way on the road network")
        P = found["points"]
        y = ground(P[:, 0], P[:, 2])
        for d in decks:
            y = np.where(on_deck(d, P[:, 0], P[:, 2]), np.maximum(y, d["a"][1]), y)
        P = np.column_stack((P[:, 0], y, P[:, 2]))
        P[0], P[-1] = ([at[i][0], levels[i], at[i][1]] for i in (r["from"], r["to"]))      # from one site exactly to the other
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
        row = {"from": r["from"], "to": r["to"], "distanceM": 0, "surface": r["surface"],
               "vehiclePassable": wheels and vehicle[r["from"]] and vehicle[r["to"]], "infantryPassable": True}
        if {r["from"], r["to"]} & local:
            q = P[8:-8:10] if len(P) > 30 else P[len(P) // 2:len(P) // 2 + 1]
            row["via"] = [[round(float(v)) for v in (a, c, b)] for a, b, c in q]
        routes.append(row)
        drawn.append({**row, **spec["surfaces"][r["surface"]], "roads": found["roads"],
                      "points": P.round(3).tolist()})
    homes = [s["id"] for s in spec["sites"] if s["role"] == "home"]
    return {"schema": 1, "id": spec["id"], "name": spec["name"], "stage": spec["stage"], "modes": ["conquer", "extraction"],
            "symmetricControl": False, "dimensions": {"widthM": int(x1 - x0), "heightM": int(z1 - z0)},
            "spawns": {h.split(":")[0]: {"homeSite": h, "dropZone": h} for h in homes}, "sites": sites, "routes": routes}, drawn


# ---- water and bridges --------------------------------------------------------------------------------------------
def on_deck(d, x, z):
    a, b = np.array([d["a"][0], d["a"][2]]), np.array([d["b"][0], d["b"][2]])
    u = b - a
    t = ((x - a[0]) * u[0] + (z - a[1]) * u[1]) / (u @ u)
    off = np.abs((x - a[0]) * u[1] - (z - a[1]) * u[0]) / np.hypot(*u)
    return (t >= 0) & (t <= 1) & (off <= d["widthM"] / 2)


def bridges(L, ground):
    """Every crossing on a bridge: its deck (what units drive on) and its model, on the banks of the final terrain."""
    from forge.gen.crossings import build_girder_bridge, build_plank_bridge
    from forge.mesh import translate
    from forge.scene import Scene, SceneObject
    kinds = json.loads((SKILLS / "asset-forge/recipes/map/classes.json").read_text(encoding="utf-8"))["crossing_kinds"]
    decks, rows, models = [], [], {}
    for r in L.roads.roads:
        for i, c in enumerate(r.crossings):
            kind = kinds[c["kind"]]
            if kind["terrain"] != "bridge":
                continue
            a, b = np.array(c["a"]), np.array(c["b"])
            u = (b - a) / np.hypot(*(b - a))
            a, b = a - 0.8 * u, b + 0.8 * u           # the deck reaches firm ground on both banks
            ya, yb = (float(ground(*p)) for p in (a, b))
            width = c["width"] + (0.9 if r.width >= 3 else 0.0)
            mid = (a + b) / 2
            base = min(ya, yb)
            under = lambda x, z: float(ground(x + mid[0], z + mid[1])) - base
            if kind.get("style") == "girder" or r.width >= 3:
                scene = build_girder_bridge(a - mid, b - mid, ya - base + 0.03, yb - base + 0.03, under, width=width, seed=7 + i,
                                            deck=kind.get("deck", "wood"), rail=kind.get("rail", "railing"), depth=0.7)
                y = (ya + 0.03, yb + 0.03)
            else:
                scene = build_plank_bridge(a - mid, b - mid, under, width=width, deck_clear=0.12, seed=7 + i)
                y = (base + scene.meta["deck_y"],) * 2
            key = f"bridge_{r.id}_{i}"
            merged = Scene()
            merged.add(SceneObject(key, scene.merged_mesh(), translate(0, 0, 0)))
            models[key] = merged
            decks.append({"a": [round(float(a[0]), 2), round(y[0], 3), round(float(a[1]), 2)],
                          "b": [round(float(b[0]), 2), round(y[1], 3), round(float(b[1]), 2)], "widthM": round(width, 2)})
            rows.append([key, round(float(mid[0]), 2), round(base, 3), round(float(mid[1]), 2), 0, 1])
    return decks, rows, models


WALK_PART = 24                 # metres of a sidewalk in one piece


def streets(L, ground, blocked):
    """The details of the village's streets (forge.gen.streets): one model of the sidewalks, crossings, drains and the lines of the car parks, the walks'
    heights for whoever stands on them, the furniture as rows of the bake. Their ground is taken for everything else, grass
    included (the last value: where paving lies)."""
    from forge.gen.streets import street_meshes, walk_top
    from forge.gen.terrain_courts import court_marks
    from forge.mesh import translate
    from forge.scene import Scene, SceneObject
    found, walks, rows = L.streets, [], []
    # Short walks: each has its own texture, a long one would stretch it.
    found = {**found, "walks": [{**w, "id": f"{w['id']}_{i}", **{k: w[k][i:i + WALK_PART + 1] for k in ("inner", "outer", "rise")}}
                                for w in found["walks"] for i in range(0, len(w["inner"]) - 1, WALK_PART)]}
    for w in found["walks"]:
        yi, yo = walk_top(w, ground)
        walks.append({k: [[p[0], round(float(y), 3), p[1]] for p, y in zip(w[k], ys)] for k, ys in (("inner", yi), ("outer", yo))})
    for p in found["pieces"]:
        x, z = p["at"]
        rows.append([p["kit"], round(x, 2), round(float(ground(x, z)) + p.get("dy", 0.0), 3), round(z, 2), p["yaw"], 1])
    pen = ImageDraw.Draw(taken := Image.fromarray(np.uint8(blocked) * 255))
    for w in found["walks"]:
        pen.polygon([tuple(p) for p in [*w["inner"], *w["outer"][::-1]]], fill=255)
    paved = Image.new("L", taken.size)                    # grass keeps off it (the third channel of hydrology.png)
    for w in found["walks"]:
        ImageDraw.Draw(paved).polygon([tuple(p) for p in [*w["inner"], *w["outer"][::-1]]], fill=1, outline=1)
    for x, z in (p["at"] for p in found["pieces"]):
        pen.ellipse((x - 1, z - 1, x + 1, z + 1), fill=255)
    meshes = street_meshes(found, ground) + court_marks(L, ground)
    if not meshes:
        return {}, walks, rows, blocked, np.asarray(paved)
    lo, hi = (f([f(m.vertices[:, [0, 2]], 0) for _, m, _ in meshes], 0) for f in (np.min, np.max))
    mid = np.round((lo + hi) / 2)
    base = round(float(ground(*mid)), 2)
    scene = Scene()
    for oid, m, _ in meshes:
        scene.add(SceneObject(oid, m, translate(-mid[0], -base, -mid[1])))
    rows.append(["streets", float(mid[0]), base, float(mid[1]), 0, 1])
    return {"streets": scene}, walks, rows, np.asarray(taken) > 0, np.asarray(paved)


def metres(L):
    x0, z0, x1, z1 = L.extent
    return np.meshgrid(np.arange(int(x1 - x0) + 1, dtype=float), np.arange(int(z1 - z0) + 1, dtype=float))


def water(L, ground):
    """Depth and moisture per metre and the water surfaces. A surface is drawn where the depth map has water."""
    from forge.gen._geo import Poly
    X, Z = metres(L)
    depth, wet, features = np.zeros(X.shape), np.zeros(X.shape), []
    H = ground(X, Z)
    for st in L.water.streams:
        line, P = Poly(st.points), st.points
        lo, hi = np.floor(P.min(0) - 16).astype(int), np.ceil(P.max(0) + 17).astype(int)
        win = np.s_[max(0, lo[1]):max(0, hi[1]), max(0, lo[0]):max(0, hi[0])]
        d, _, s, _, _ = line.field(X[win], Z[win])
        half, deep, level = (np.interp(s, line.s, v) for v in (st.width / 2, st.depth, st.level))
        bed = deep * np.clip(1 - (d / np.maximum(half, 0.3)) ** 2, 0, 1)
        depth[win] = np.maximum(depth[win], np.where(d < half, np.maximum(bed, 0.12), 0))
        wet[win] = np.maximum(wet[win], np.clip(1 - (d - half) / 9.0, 0, 1) ** 1.6)
        T = np.gradient(P, axis=0)
        n = T[:, [1, 0]] * [-1, 1] / np.maximum(np.hypot(*T.T), 1e-9)[:, None]
        w = (st.width / 2 + 0.6)[:, None]
        left, right = (np.column_stack((q[:, 0], st.level, q[:, 1])).round(3).tolist() for q in (P + n * w, P - n * w))
        tri = [p for i in range(len(P) - 1) for p in (left[i], right[i], left[i + 1], right[i], right[i + 1], left[i + 1])]
        features.append({"name": st.id, "kind": "stream", "waterline": st.level.round(4).tolist(), "mesh": tri})
    for i, pond in enumerate(L.water.lakes):
        gap = pond.shore_distance(X, Z)                # metres outside the shore, below 0 in the water
        depth = np.maximum(depth, np.where(gap < 0, np.maximum(np.maximum(pond.level_y - H, 0), np.clip(-gap / 8.0, 0.1, 1) * min(pond.depth, 1.2)), 0))
        wet = np.maximum(wet, np.clip(1 - gap / 12.0, 0, 1) ** 1.6)
        rows, cols = np.nonzero(gap < 2)
        a, b, c, d = cols.min(), cols.max(), rows.min(), rows.max()
        q = [[float(a), pond.level_y, float(c)], [float(a), pond.level_y, float(d)], [float(b), pond.level_y, float(c)], [float(b), pond.level_y, float(d)]]
        q = [[round(float(v), 3) for v in p] for p in q]
        features.append({"name": f"lake_{i}", "kind": "pool", "surfaceY": round(float(pond.level_y), 3), "mesh": [q[0], q[1], q[2], q[2], q[1], q[3]]})
    return depth, np.maximum(wet, 0.07 * upsample(L.layers["floodplain"], L.cell, X, Z)), features


def upsample(grid, cell, X, Z):
    return Heights(grid, cell)(X, Z)


# ---- buildings and ground cover -----------------------------------------------------------------------------------
def buildings(L, ground, kits, looks):
    rows, number = [], 0
    for b in L.buildings:
        spec = kits[b.kind if b.kind in kits else "shed"]
        x, z = b.at
        a = math.radians(b.yaw_deg)
        w, d = b.size
        foot = [[x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a)] for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
        level = max(float(ground(*p)) for p in [b.at, *foot]) if b.kind != "hut" else float(ground(*b.at))
        way = np.asarray(b.way, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
        q = np.linspace(0, s[-1], max(2, int(s[-1] / 1.5) + 1))
        path = np.column_stack([np.interp(q, s, way[:, i]) for i in (0, 1)])
        door = way[0]
        sill = round(level + 0.24, 3)
        number += 1
        home = b.kind in ("house", "cottage", "farm", "inn", "shop", "hall", "school")
        row = {"name": looks["names"].get(b.kind, f"{b.kind} {number}"), "kit": b.kind if b.kind in kits else "shed", "asset": f"{b.kind}_{b.variant}",
               "at": [x, round(level - 0.08, 3), z], "footingM": round(level - min(float(ground(*p)) for p in foot) + 0.2, 1), "yaw": b.yaw_deg, "footprint": foot, "width": w, "depth": d,
               "wallHeight": spec.get("ground_h", 2.7) + (spec["storeys"] - 1) * spec.get("upper_h", 2.45),
               "access": {"kind": b.access, "widthM": 3.4 if b.access == "vehicle" else 1.2, "thresholdY": sill,
                          "door": [round(float(door[0]), 3), sill, round(float(door[1]), 3)],
                          "points": [[round(float(p[0]), 3), round(float(ground(*p)), 3), round(float(p[1]), 3)] for p in path]}}
        if home:
            row["facadeRGB"] = looks["plaster"][(number * 5 + b.variant) % len(looks["plaster"])]
            row["number"] = str(number)
        if b.kind in looks["signs"]:
            row["sign"] = looks["signs"][b.kind]
        if b.kind in looks["weathered"]:
            row["finishWear"] = looks["weathered"][b.kind]
        rows.append(row)
    return rows


VERGE_M = 2.2                                  # gravel beside an asphalt road, both sides together


def carriageways(L, placed, ground, target):
    """Every way as geometry on the game's ground (forge.gen.way_mesh.road_sheet): triangles, three points each, as float32 (x, y, z,
    metres from the centre line, half the width, kind as in terrain.gdshader). The lower lie under the higher where they meet:
    verges, paths, drives, tracks, asphalt. The painted asphalt stays under them."""
    from forge.gen.way_mesh import GroundGrid, road_sheet
    dry = lambda r: [(c["a"], c["b"]) for c in r.crossings if c.get("a") is not None and c["kind"] != "ford"]
    way = lambda r, wider=0.0: {"points": r.points, "width": r.width + wider, "gaps": dry(r)}
    roads, tracks, paths = ([r for r in L.roads.roads if test(r)] for test in (
        lambda r: r.kind in ASPHALT, lambda r: r.kind not in ASPHALT and r.width >= 3, lambda r: r.width < 3 and r.kind not in ASPHALT))
    access = {k: [{"points": np.array(b["access"]["points"])[:, [0, 2]], "width": b["access"]["widthM"]} for b in placed
                  if b["access"]["kind"] == k and len(b["access"]["points"]) > 1] for k in ("foot", "vehicle")}
    kerbs = [[*w["inner"], w["mouth"]] for w in L.streets["walks"] if "mouth" in w]
    drives = {hard: [{"points": np.array(c.way), "width": 3.4} for c in L.courts if len(c.way) > 1 and (c.surface == "asphalt") == hard] for hard in (True, False)}
    areas = {hard: [c.outline for c in L.courts if c.surface and (c.surface == "asphalt") == hard] for hard in (True, False)}
    grid, sheets, count = GroundGrid(ground, L.cell, diagonal=1), [], 0
    for kind, ways, corners, lift, margin, places in ((4, [way(r, VERGE_M) for r in roads], (), 0.012, 0.4, ()), (3, [way(r) for r in paths] + access["foot"], (), 0.016, 0.4, ()),
                                              (5, access["vehicle"] + drives[False], (), 0.020, 0.4, areas[False]), (2, [way(r) for r in tracks], (), 0.026, 0.4, ()), (1, [way(r) for r in roads] + drives[True], kerbs, 0.035, 0.05, areas[True])):
        v, t, across = road_sheet(ways, grid, corners, lift, margin, places)
        t = t[:, ::-1]                                # the game's front faces are clockwise
        sheets.append(np.concatenate((v[t], across[t], np.full((*t.shape, 1), kind)), -1))
        count += len(t)
    target.write_bytes(np.concatenate(sheets).astype("<f4").tobytes())
    return {"file": target.name, "triangles": count}


def ground_masks(L, spec, placed, depth, X, Z):
    """The painted ground (asphalt, gravel, cultivated, wood), what may not be built on and the wood, one cell per metre."""
    ss, (h, w) = 4, X.shape
    colour = Image.new("RGB", (w * ss, h * ss))
    blocked = Image.new("L", (w, h))
    pen, block = ImageDraw.Draw(colour), ImageDraw.Draw(blocked)
    S = lambda P: [tuple((float(v) + 0.5) * ss - 0.5 for v in p[:2]) for p in P]      # the cell i is centred on the metre i
    for r in L.roads.roads:                           # all verges before any carriageway: none lies across the mouth of a side street
        if r.width >= 3:
            pen.line(S(r.points), fill=(0, 118, 0), width=round((r.width + (2.6 if r.kind in ASPHALT else 0.8)) * ss), joint="curve")
    walks = [(np.array(w["inner"]), np.array(w["outer"]), w.get("mouth")) for w in L.streets["walks"]]
    for a, b, _ in walks:                             # a sidewalk takes the place of the verge
        pen.polygon(S([*a, *(b + 2 * (b - a))[::-1]]), fill=(0, 0, 0))
    for c in L.courts:                                # yards, car parks and turning places (forge.gen.terrain_courts)
        if c.surface:
            pen.polygon(S(c.outline), fill=(255, 0, 0) if c.surface == "asphalt" else (0, 172, 0))
        if c.kind in ("parking", "turning"):
            block.polygon([tuple(p) for p in c.outline], fill=255)
        if c.way:
            pen.line(S(c.way), fill=(255, 0, 0) if c.surface == "asphalt" else (0, 172, 0), width=round(3.4 * ss), joint="curve")
            block.line([tuple(p) for p in c.way], fill=255, width=4, joint="curve")
    for b in placed:
        P = [(p[0], p[2]) for p in b["access"]["points"]]
        if len(P) > 1:
            wide = b["access"]["widthM"]
            pen.line(S(P), fill=(0, 172, 0) if b["access"]["kind"] == "vehicle" else (0, 116, 0), width=round(wide * ss), joint="curve")
            block.line(P, fill=255, width=max(2, round(wide + 1)), joint="curve")
        block.polygon([tuple(p) for p in b["footprint"]], fill=255)
    for a, _, mouth in walks:                         # the carriageway reaches the round kerb of a corner
        if mouth:
            pen.polygon(S([*a, mouth]), fill=(255, 0, 0), outline=(255, 0, 0), width=2 * ss)
    for r in sorted(L.roads.roads, key=lambda r: (r.kind in ASPHALT, r.width)):
        wheels = r.width >= 3
        pen.line(S(r.points), fill=(255, 0, 0) if r.kind in ASPHALT else ((0, 220, 0) if wheels else (0, 152, 0)), width=round(max(r.width, 1.5) * ss), joint="curve")
        block.line([tuple(map(float, p)) for p in r.points], fill=255, width=round(r.width + 1.2), joint="curve")
    r, g, b = colour.split()
    r, g, b = (c.filter(ImageFilter.GaussianBlur(s)).resize((w, h), Image.Resampling.LANCZOS) for c, s in ((r, 1.1), (g, 1.4), (b, 1.2)))
    forest = upsample(L.layers["forest"], L.cell, X, Z)
    mask = Image.merge("RGBA", (r, g, b, Image.fromarray(np.uint8(np.clip(forest, 0, 1) * 255))))
    return mask, (np.asarray(blocked) > 0) | (depth > 0.02), forest


def tilled(mask, rows):
    """The ground with the kitchen gardens dug over: a patch round every garden bed."""
    dug = mask.getchannel("B")
    pen = ImageDraw.Draw(dug)
    from dress import size_of
    w, d = (v / 2 + 1.3 for v in size_of("gardenbed"))
    for kind, x, _, z, yaw, _ in rows:
        if kind == "gardenbed":
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            pen.polygon([(x + u * c + v * s, z - u * s + v * c) for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))], fill=215)
    return Image.merge("RGBA", (*mask.split()[:2], dug.filter(ImageFilter.GaussianBlur(0.8)), mask.getchannel("A")))


# ---- the scene beyond the map -------------------------------------------------------------------------------------
def beyond(L):
    """Ways that go on outside the map: the pass road and the streams from where they leave it, winding down their valleys."""
    x0, z0, x1, z1 = L.extent
    road = next(r for r in L.roads.roads if r.ends[0].startswith("edge:") and r.ends[1].startswith("edge:")).points
    road = road if road[0, 0] < road[-1, 0] else road[::-1]

    def on(P, side, reach, sway, phase):              # P: the last points inside, the edge point last
        out = [[round(float(v), 1) for v in p] for p in P]
        x, z = P[-1]
        for d in (110, 235, 375, 540, 695, 860, 1020, 1190, 1340, 1500):
            out.append([round(float(x + side * d), 1), round(float(z + sway * math.sin(d / reach + phase) - sway * math.sin(phase)), 1)])
        return out

    found = {}
    for name, side, edge, P in (("west_road", -1, x0, road[::-1]), ("east_road", 1, x1, road)):
        found[name] = on([P[-16], P[-8], P[-1]], side, 420.0, 90.0, 0.3)
    for name, side, edge in (("west_stream", -1, x0), ("east_stream", 1, x1)):
        ends = [st.points[-1] for st in L.water.streams if st.mouth == "map_edge" and abs(st.points[-1][0] - edge) < 12]
        z = float(ends[0][1]) if ends else found["west_road" if side < 0 else "east_road"][2][1] - 60
        found[name] = on([[edge, z]], side, 420.0, 80.0, 0.5)
    assets = sorted({f"{b.kind}_{b.variant}" for b in L.buildings})      # the map's own houses and barns
    kinds = [[a for a in assets if a.startswith(k)] or assets for k in ("farm", "barn", "house")]
    farms = []
    for name, d in (("west_road", 5), ("east_road", 6)):
        x, z = found[name][3 + d]
        farms += [[x + dx, z + dz, yaw, kinds[k][len(farms) % len(kinds[k])]] for dx, dz, yaw, k in ((0, 46, -10, 0), (34, 52, 6, 1), (-30, 58, 18, 2), (190, 60, 30, 0))]
    return {**found, "farm_groups": farms}


def scene_views(spec, at):
    out = {}
    for name, v in spec["scene"]["views"].items():
        x, z = at[v["site"]] if "site" in v else v["at"]
        out[name] = [round(x, 1), round(z, 1), v["distance"], v["heading"], v["pitch"]]
    return out


def lookouts(spec, at, ground, G):
    """Towers near their sites, on the highest free spot that carries them."""
    rows = []
    for k in spec["lookouts"]:
        c = at[k["near"]]
        spots = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for r in (22, 30, 38, 48) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
        half = k["width"] / 2 + 1.5
        fit = []
        for x, z in spots:
            cells = G._cells(x, z, 0, 2 * half, 2 * half, 0)
            if cells is not None and G.free[cells].all():
                h = ground(x + np.array([-half, half, -half, half]), z + np.array([-half, -half, half, half]))
                if np.ptp(h) < 1.6:
                    fit.append((float(h.mean()), x, z))
        if not fit:
            raise ValueError(f"lookout {k['id']}: no level ground near {k['near']}")
        _, x, z = max(fit)
        G.reserve(x, z, half + 2)
        rows.append({"id": k["id"], "title": k["title"], "site": [round(x, 1), round(z, 1)], "height": k["height"], "width": k["width"],
                     "view": [round(v, 1) for v in at[k["view"]]]})
    return rows


# ---- bake ---------------------------------------------------------------------------------------------------------
def trees(plants, ground=None, clear=lambda x, z: False):
    """Trees of the landscape as the kits of the game; `clear(x, z)`: no tree there (landing grounds, towers). Without a `ground`
    their height is left to the game."""
    heights = (21.5, 17.5, 24.0, 21.0, 14.0, 19.0, 16.0, 19.0)
    rows = []
    for t in plants:
        x, z = t["at"]
        if clear(x, z):
            continue
        if t["kit"] == "bush" or t["height"] < 4.0:
            key, model = f"understory{t['seed'] % 2}", 0.85 + 0.38 * (t["seed"] % 2)
            scale = min(t["height"] / model, 2.6)
        else:                                         # of the kits of its sort, one near its height
            sort = (6, 7) if t["kit"] not in CONIFERS else range(6)
            key = min(sort, key=lambda k: abs(heights[k] - t["height"]) + 6.0 * (((t["seed"] + k * 37) % 11) / 11))
            key, scale = f"tree{key}", t["height"] / heights[key]
        rows.append([key, x, round(float(ground(x, z)) - 0.06, 3) if ground else 0, z, t["yaw_deg"], round(scale, 3)])
    return rows


CONIFERS = ("spruce", "fir", "pine", "larch")


def signs(L, G):
    """A place-name board where each through road enters the village, facing who comes."""
    from forge.gen.terrain_sites import distance_to
    village = next(s for s in L.sites if s.kind == "village")
    for r in L.roads.roads:
        if r.kind not in ASPHALT:
            continue
        inside = np.flatnonzero(distance_to(village, r.points[:, 0], r.points[:, 1]) == 0)
        T = np.gradient(r.points, axis=0)
        T /= np.hypot(*T.T)[:, None]
        for k, way in ((inside[0], 1), (inside[-1], -1)) if len(inside) else ():
            if k in (0, len(T) - 1):                  # a street that begins in the village: nobody drives in there
                continue
            for j in range(0, 60, 3):                 # the first free spot on the way out
                q = int(np.clip(k - way * j, 0, len(T) - 1))
                t = T[q] * way
                n = np.array([-t[1], t[0]])           # right of who drives in
                if G.put("road_town", *(r.points[q] + n * (r.width / 2 + 2.4)), math.degrees(math.atan2(-t[0], -t[1]))):
                    break


def cover_layers(L, spec, X, Z, forest, depth, wet, blocked):
    """Where the scatter of dressing.json grows, 0..1 per metre."""
    up = lambda k: np.clip(upsample(L.layers[k], L.cell, X, Z), 0, 1)
    pasture, floor = up("pasture"), up("floor")
    return {"rock": up("rock"), "scree": up("scree"), "forest": forest, "edge": np.clip(4 * forest * (1 - forest) - 0.15, 0, 1),
            "pasture": pasture * (1 - forest), "meadow": floor * (1 - forest) * (1 - pasture),
            "bank": ((wet > 0.62) & (depth == 0)).astype(float)}


def export_own(models, own_models):
    """Models made for this ground: the bridges and the details of the streets; never kept from an earlier bake."""
    from assets import export
    for key, scene in own_models.items():
        export(scene, models / f"{key}.glb", patterns=key == "streets")
    return {key: {"filename": f"{key}.glb"} for key in own_models}


def export_assets(models, world, jobs, own_models, building_kits):
    import dressing
    import kits
    from assets import export
    from tactical import BOXES, FOLIAGE
    from tactical_assets import model
    models.mkdir(parents=True, exist_ok=True)
    kinds = {b["asset"]: b for b in world["buildings"]}
    footing = {}                                  # one model stands in several places: its foundation reaches the lowest ground of them all
    for b in world["buildings"]:
        footing[b["asset"]] = max(footing.get(b["asset"], 0.0), b["footingM"])
    library = kits.export_buildings(models, {k: (b["kit"], {**building_kits[b["kit"]], "width": b["width"], "depth": b["depth"], "footing": footing[b["asset"]]},
                                                 1985 + sum(map(ord, k)) * 7 + int(k[-1])) for k, b in kinds.items()}, jobs)
    used = {p[0] for p in world["props"] + world["tactical"]["props"]}
    library |= kits.export_vegetation(models, used) | kits.export_props(models, used & (kits.PROPS | kits.STREET_KITS | kits.FENCES.keys()))
    for key in sorted(FOLIAGE.keys() | BOXES.keys()):
        export(model(key), models / f"{key}.glb", patterns=False)
        library[key] = {"filename": f"{key}.glb"}
    library |= export_own(models, own_models)
    world["assets"] = {k: v for k, v in library.items() if k in used or k in kinds}
    for key in sorted(used - library.keys()):
        dressing.export_kind(models, world, key)


def main():
    global SKILLS
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skills", type=Path, default=WWIII.parent / "Skills")
    parser.add_argument("--out", type=Path, default=ROOT / "baked")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--data-only", action="store_true", help="Terrain, contract and placements; keep the models of the last bake")
    parser.add_argument("--write", action="store_true", help="Write the simulation's contract and visibility grid of this map")
    args = parser.parse_args()
    SKILLS = args.skills.resolve()
    sys.path[:0] = [str(SKILLS / module) for module in ("asset-forge", "terrain-forge")]
    import contract_sync
    import dress
    import visibility
    from dressing import BOXES as KIT_BOXES, VEHICLE_BOXES
    from surfaces import heightmap_png, save_masks, surface_layers
    from tactical import BOXES, FOLIAGE, PHYSICAL
    from heightmap import read_heightmap
    from forge.gen.terrain_buildings import corners

    start = time.monotonic()
    out = args.out
    (out / "maps").mkdir(parents=True, exist_ok=True)
    spec, rules = read("map.json"), read("dressing.json")
    building_kits = read("building_kits.json")
    L = landscape(read("landscape.json"), SKILLS, out / "landscape.pkl")

    grid, cell = np.asarray(L.height, float).copy(), L.cell
    at = contract_points(L, spec)
    levels = level_sites(grid, cell, at, [s["id"] for s in spec["sites"] if s.get("landingEligible")],
                         [corners(b.at, b.yaw_deg, b.size) for b in L.buildings])
    limits = [math.floor(grid.min() / 50) * 50 - 50, math.ceil(grid.max() / 50) * 50 + 50]
    heightmap_png(grid, limits, out / "maps/height.png")
    grid = read_heightmap(out / "maps/height.png", *limits).astype("<f4")      # the picture and the grid hold the same ground
    ground = Heights(grid, cell)
    (out / "heights.f32").write_bytes(grid.tobytes())

    decks, bridge_rows, bridge_models = bridges(L, ground)
    contract_, routes = contract(L, spec, at, levels, ground, decks)
    X, Z = metres(L)
    depth, wet, features = water(L, ground)
    placed = buildings(L, ground, building_kits, spec["buildings"])
    mask, blocked, forest = ground_masks(L, spec, placed, depth, X, Z)
    street_models, walks, street_rows, blocked, paved = streets(L, ground, blocked)
    save_masks(out / "hydrology.png", wet, depth, paved)

    rng = np.random.default_rng(L.seed)
    G = dress.Ground(blocked, ground)
    towers = lookouts(spec, at, ground, G)
    landing = [at[s["id"]] for s in spec["sites"] if s.get("landingEligible")]
    for x, z in landing:
        G.reserve(x, z, 33)
    for s in spec["sites"]:
        G.reserve(*at[s["id"]], 6)
    signs(L, G)
    dress.courts(G, L.courts, rules["courts"], rng)
    dress.boundaries(G, L.fields, rules["boundaries"], rng)
    for b in L.buildings:
        dress.by_building(G, b, rules["buildings"].get(b.kind, ()), rng)
    for c in L.courts:                                # what is strewn about keeps off yards, gardens and paddocks
        G.close(c.outline)
    dress.beside_roads(G, L.roads, rules["roads"], road_ground(L, forest), rng)
    for s in spec["sites"]:
        items = rules["chokepoints"] if s["role"] == "chokepoint" else rules["sites"].get(s["terrain"], ())
        dress.round_site(G, at[s["id"]], [[k, n, a, min(b, s["radiusM"])] for k, n, a, b in items], rng)
    built = G.rows
    G.rows = []
    tilled(mask, built).save(out / "terrain-mask.png")
    catalog = surface_layers(out, grid, cell)
    dress.scatter(G, rules["scatter"], cover_layers(L, spec, X, Z, forest, depth, wet, blocked), rng)
    clear = lambda x, z: any(math.hypot(x - a, z - b) < 24 for a, b in landing) or any(
        math.hypot(x - t["site"][0], z - t["site"][1]) < t["width"] / 2 + 5 for t in towers)
    stand = trees(L.vegetation.trees(None, rules["trees_density"]), ground, clear)
    outside = trees(L.vegetation.trees(None, rules["trees_density"], rules["wood_beyond_m"]))

    world = {"schema": 1, "map": contract_, "routes": routes, "buildings": placed, "props": stand + G.rows + bridge_rows + street_rows, "decks": decks, "walks": walks, "carriageways": carriageways(L, placed, ground, out / "carriageways.f32"),
             "lookouts": towers, "assets": {}, "rows": grid.shape[0], "columns": grid.shape[1], "cell": int(cell), "chunkCells": 50,
             "heightEncodingM": limits, "water": features, "surfaceCatalog": catalog,
             "scene": {"title": spec["scene"]["title"], "sign": spec["scene"]["sign"], "entry": [round(v, 1) for v in at["wp-pass-village"]],
                       "views": scene_views(spec, at), "surroundings": {**beyond(L), "wood": [r for r in outside if r[0].startswith("tree")]}},
             "tactical": {"props": built, "visualConcealment": FOLIAGE, "coverClasses": PHYSICAL,
                          "collisionBoxes": {**BOXES, **KIT_BOXES, **{r[0]: VEHICLE_BOXES[r[0].split("__")[1]] for r in built if r[0].startswith("vehicle__")}}}}
    sites, lengths = contract_sync.measure(world)
    world["map"], _ = contract_sync.apply(contract_, sites, lengths)
    for route, measured in zip(world["routes"], world["map"]["routes"], strict=True):
        route["distanceM"] = measured["distanceM"]
    bad = contract_sync.check_elevations(world, grid)
    if bad:
        raise SystemExit("Terrain does not match contract elevations: " + ", ".join(bad))
    target = MAPS / f"{spec['id']}.json"
    if args.write:
        write_json(target, world["map"], indent=2)
    elif not target.exists() or json.loads(target.read_text(encoding="utf-8")) != world["map"]:
        raise SystemExit(f"{target.name} differs from the bake; run bake.py --write and commit it if the map was changed on purpose")
    world["contractSha256"] = hashlib.sha256(target.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if args.data_only:
        old = out / "world.json"
        world["assets"] = json.loads(old.read_text(encoding="utf-8"))["assets"] if old.exists() else {}
        world["assets"] |= export_own(out / "models", bridge_models | street_models)
    else:
        export_assets(out / "models", world, args.jobs, bridge_models | street_models, building_kits)
    write_json(out / "world.json", world, separators=(",", ":"))
    if args.write:
        (MAPS / f"{spec['id']}.visibility.json").write_text(json.dumps(visibility.bake(world, grid), indent=1) + "\n", encoding="utf-8")
    from collections import Counter
    print(f"{spec['name']}: {len(placed)} buildings, {len(stand)} trees, {len(G.rows)} plants and stones, {len(built)} pieces of cover, "
          f"{len(decks)} bridges, {len(world['assets'])} assets. Bake: {time.monotonic() - start:.0f} s")
    print("cover:", dict(Counter(r[0] for r in built)))
    print("no room:", G.dropped)
    for s in world["map"]["sites"]:
        print(f"  {s['id']:<18} ({s['x']:.0f}, {s['y']:.0f}) {s['elevationM']} m  cover {s['cover']}  concealment {s['concealment']}")
    for r in world["map"]["routes"]:
        print(f"  {r['from']:<16} {r['to']:<16} {r['distanceM']} m {r['surface']}")


def road_ground(L, forest):
    """What lies beside a road at a point: forest, village or open."""
    from forge.gen.terrain_sites import distance_to
    village = [s for s in L.sites if s.kind == "village"]

    def where(x, z):
        i, j = (int(np.clip(round(v), 0, n - 1)) for v, n in ((z, forest.shape[0]), (x, forest.shape[1])))
        if any(distance_to(s, np.array([x]), np.array([z]))[0] < 12 for s in village):
            return "village"
        return "forest" if forest[i, j] > 0.5 else "open"
    return where


if __name__ == "__main__":
    main()
