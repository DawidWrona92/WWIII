"""Bake Waldpass: a landscape of Kuźnia Assetów (landscape.json) turned into the map's contract, terrain, buildings, trees and cover.

    python bake.py --skills ../../../../Skills            # everything
    python bake.py --data-only --write                    # terrain, contract and placements, models as they are
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import pickle
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WWIII = ROOT.parents[1]
MAPS = WWIII / "simulation/design/maps"
HERE = Path(__file__).parent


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


LANDING_ROOM_M = 17.5        # from the middle of a landing place to the nearest wall
LANDING_RISE_M = 2.0          # and how far the ground there may stay off its level


# ---- contract -----------------------------------------------------------------------------------------------------
def contract_points(L, spec, rules):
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
            elif s.get("landingEligible"):            # by the place with room for a helicopter, further off only if nothing near will do
                wheels = [q for q in L.roads.roads if q.width >= L.roads.rules["grade"]["min_width_m"]]
                for reach in (s["radiusM"] / 2, s["radiusM"]):
                    spots = [(q, k, far[k]) for q in wheels for far in [np.hypot(*(q.points - place.at).T)] for k in np.flatnonzero(far < reach)]
                    if not spots:
                        continue
                    short = landing_faults(L, np.array([q.points[k] for q, k, _ in spots]), rules).round(1)
                    r, k, _ = spots[min(range(len(spots)), key=lambda i: (short[i], spots[i][2]))]
                    d = float(r.s[k])
                    if short.min() == 0:
                        break
            at[s["id"]] = on(r, d)
    return at


def landing_faults(L, points, rules):
    """Metres each of the points on a road lacks to be a landing place: to the nearest wall, and of ground that cannot be made level for it."""
    from forge.gen._geo import Poly, sample_height_grid
    from forge.gen.landscape_world import may_move
    room = np.min([np.full(len(points), np.inf), *(Poly(np.vstack([b.outline, b.outline[:1]])).field(points[:, 0], points[:, 1])[0] for b in L.buildings)], axis=0)
    height = lambda P: sample_height_grid(L.height, L.extent, P[:, 0], P[:, 1])
    off = np.max([np.abs(height(points + q) - height(points)) - may_move(L, *(points + q).T, rules) for q in itertools.product((-12, 0, 12), repeat=2)], axis=0)
    return np.maximum(LANDING_ROOM_M - room, 0) + np.maximum(off - LANDING_RISE_M, 0)


def contract(L, spec, at, levels, ground, decks):
    from forge.gen.landscape_world import on_deck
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


# ---- the scene ----------------------------------------------------------------------------------------------------
def scene_views(spec, at):
    out = {}
    for name, v in spec["scene"]["views"].items():
        x, z = at[v["site"]] if "site" in v else v["at"]
        out[name] = [round(x, 1), round(z, 1), v["distance"], v["heading"], v["pitch"]]
    return out


def carrying(spots, half, ground, G):
    """(height, x, z) of the free spots level enough for a tower that reaches `half` each way."""
    fit = []
    for x, z in spots:
        cells = G.cells(x, z, 0, 2 * half, 2 * half)
        if cells is not None and G.free[cells].all():
            h = ground(x + np.array([-half, half, -half, half]), z + np.array([-half, -half, half, half]))
            if np.ptp(h) < 1.6:
                fit.append((float(h.mean()), x, z))
    return fit


def lookouts(spec, at, ground, G):
    """Towers near their sites, on the highest free spot that carries them."""
    rows = []
    for k in spec["lookouts"]:
        c = at[k["near"]]
        half = k["width"] / 2 + 1.5
        fit = []
        for r in (22, 30, 38, 48, 60, 72, 84):
            if fit and r > 48:                       # farther off only when the slope around the site carries no tower
                break
            spots = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
            fit += carrying(spots, half, ground, G)
        if not fit:
            raise ValueError(f"lookout {k['id']}: no level ground near {k['near']}")
        _, x, z = max(fit)
        G.reserve(x, z, half + 2)
        rows.append({"id": k["id"], "title": k["title"], "site": [round(x, 1), round(z, 1)], "height": k["height"], "width": k["width"],
                     "view": [round(v, 1) for v in at[k["view"]]]})
    return rows


# ---- bake ---------------------------------------------------------------------------------------------------------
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
    from tactical import BOXES, CROPS, FOLIAGE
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
    library |= kits.export_crops(models, {k: v for k, v in CROPS.items() if k in used}) | export_own(models, own_models)
    world["assets"] = {k: v for k, v in library.items() if k in used or k in kinds}
    for key in sorted(used - library.keys()):
        dressing.export_kind(models, world, key)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skills", type=Path, default=WWIII.parent / "Skills")
    parser.add_argument("--out", type=Path, default=ROOT / "baked")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--data-only", action="store_true", help="Terrain, contract and placements; keep the models of the last bake")
    parser.add_argument("--write", action="store_true", help="Write the simulation's contract and visibility grid of this map")
    args = parser.parse_args()
    skills = args.skills.resolve()
    sys.path[:0] = [str(skills / module) for module in ("asset-forge", "terrain-forge")]
    import contract_sync
    import visibility
    from dressing import BOXES as KIT_BOXES, VEHICLE_BOXES, pieces
    from tactical import BOXES, FOLIAGE, FOLIAGE_CROPS, PHYSICAL
    from heightmap import read_heightmap
    from forge.gen import landscape_dress as dress, landscape_world as lw
    from forge.gen.terrain_crops import canopy_image, crop_image

    start = time.monotonic()
    out = args.out
    (out / "maps").mkdir(parents=True, exist_ok=True)
    (out / ".gdignore").touch()                     # the game reads these files itself; the editor would import thousands of them
    spec, rules = read("map.json"), read("dressing.json")
    building_kits = read("building_kits.json")
    L = landscape(read("landscape.json"), skills, out / "landscape.pkl")

    world_rules = lw.load_world(rules["world"])
    grid, cell = np.asarray(L.height, float).copy(), L.cell
    at = contract_points(L, spec, world_rules)
    landing = {s["id"]: at[s["id"]] for s in spec["sites"] if s.get("landingEligible")}
    levels = lw.level_points(L, grid, at, world_rules, landing)
    limits = [math.floor(grid.min() / 50) * 50 - 50, math.ceil(grid.max() / 50) * 50 + 50]
    lw.height_image(grid, limits).save(out / "maps/height.png")
    grid = read_heightmap(out / "maps/height.png", *limits).astype("<f4")      # the picture and the grid hold the same ground
    ground = lw.Heights(grid, cell)
    (out / "heights.f32").write_bytes(grid.tobytes())

    decks, bridge_rows, bridge_models = lw.bridges(L, ground)
    contract_, routes = contract(L, spec, at, levels, ground, decks)
    depth, wet, features = lw.water(L, ground, world_rules)
    placed = lw.buildings(L, ground, building_kits, spec["buildings"], world_rules)
    mask, blocked, forest = lw.ground_masks(L, placed, depth, world_rules)
    street_models, walks, street_rows, blocked, paved = lw.street_scene(L, ground, blocked)
    moisture = lw.moisture_image(wet, depth, paved)
    moisture.save(out / "hydrology.png")

    rng = np.random.default_rng(L.seed)
    G = dress.Ground(blocked, ground, pieces())
    towers = lookouts(spec, at, ground, G)
    for x, z in landing.values():
        G.reserve(x, z, 33)
    for s in spec["sites"]:
        G.reserve(*at[s["id"]], 6)
    round_sites = [(at[s["id"]], [[k, n, a, min(b, s["radiusM"])] for k, n, a, b in
                                  (rules["chokepoints"] if s["role"] == "chokepoint" else rules["sites"].get(s["terrain"], ()))]) for s in spec["sites"]]
    dress.dress(L, G, rules["dress"], lw.road_ground(L, forest), rng, round_sites)
    built = G.rows
    G.rows = []
    mask = lw.dug(mask, built, "gardenbed", G.pieces.size("gardenbed"), world_rules)
    mask.save(out / "terrain-mask.png")
    fields = crop_image(L)
    fields.save(out / "crops.png")
    canopy_image(L).save(out / "canopy.png")
    surfaces, coloured = lw.surface_index(grid, cell, mask, moisture, fields)
    surfaces.save(out / "surface-index.png")
    coloured.save(out / "maps/surfaces.png")
    dress.scatter(G, rules["scatter"], lw.cover_layers(L, forest, depth, wet), rng)
    clear = lambda x, z: any(math.hypot(x - a, z - b) < 24 for a, b in landing.values()) or any(
        math.hypot(x - t["site"][0], z - t["site"][1]) < t["width"] / 2 + 5 for t in towers)
    stand = lw.stand(L.vegetation.trees(None, rules["trees_density"]), world_rules, ground, clear)
    outside = lw.stand(L.vegetation.trees(None, rules["trees_density"], rules["wood_beyond_m"]), world_rules)
    ways = lw.way_sheets(L, placed, ground, world_rules)
    (out / "carriageways.f32").write_bytes(ways.tobytes())

    world = {"schema": 1, "map": contract_, "routes": routes, "buildings": placed, "props": stand + G.rows + bridge_rows + street_rows, "decks": decks, "walks": walks, "carriageways": {"file": "carriageways.f32", "triangles": len(ways)},
             "lookouts": towers, "assets": {}, "rows": grid.shape[0], "columns": grid.shape[1], "cell": int(cell), "chunkCells": 50,
             "heightEncodingM": limits, "water": features, "surfaceCatalog": [{"id": name, "color": color} for name, color in lw.SURFACES],
             "scene": {"title": spec["scene"]["title"], "sign": spec["scene"]["sign"], "entry": [round(v, 1) for v in at["wp-pass-village"]],
                       "views": scene_views(spec, at), "surroundings": {**lw.scenery(L, world_rules), "relief": spec["scene"]["relief"], "wood": [r for r in outside if r[0].startswith("tree")]}},
             "tactical": {"props": built, "visualConcealment": {**FOLIAGE, **FOLIAGE_CROPS}, "coverClasses": PHYSICAL,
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
    squares = [("site_" + s["id"].replace(":", "_"), (s["x"], s["y"]), s["radiusM"]) for s in world["map"]["sites"]]
    models = {k: (out / "models" / v["filename"]).resolve() for k, v in world["assets"].items()}
    lw.save_plan(out / "audit", lw.world_plan(L, placed, world["props"] + built, world_rules, squares, models, G.pieces), grid, cell)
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
    audit_world(skills, out / "audit")


def audit_world(skills, directory):
    """The forge's strict audit of the baked world: any finding not let be in accepted.json (with its reason) fails the bake."""
    sys.path.insert(0, str(skills / "asset-forge" / "tools"))
    from audit_world import accept, audit, render
    found = accept(audit(directory / "plan.json", directory, directory / "ground.npz"), read("accepted.json"))
    print(render(found))
    if found:
        raise SystemExit(f"The world has {len(found)} audit findings: {directory / 'audit.png'}")


if __name__ == "__main__":
    main()
