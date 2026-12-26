"""Bake Eisenbruck: a world of Kuźnia Assetów planned by world.json, turned into the map's contract, ground, buildings and things.

    python bake.py --skills ../../../../Skills            # everything
    python bake.py --data-only --write                    # ground, contract and placements, models as they are

The layout is the recipe world.json (forge.gen.settlement.build_world); forge.gen.plan_world makes it data for a game. This file adds what
belongs to WWIII: the sites and routes of the contract, the game's own trees and cars in place of the forge's, cover and visibility."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import pickle
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WWIII = ROOT.parents[1]
MAPS = WWIII / "simulation/design/maps"
HERE = Path(__file__).parent
WALDPASS = WWIII / "godot/waldpass/source"          # the game's models and measurements, shared by its maps


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def write_json(path, value, **kw):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, **kw) + "\n", encoding="utf-8")


def baked_world(recipe, altitude, skills, cache):
    """The world of the recipe `altitude` metres above the sea. Its plan is kept beside the bake while neither the recipe nor the
    forge changes; the scene is composed each time, since materials made for a scene live in the process that made it."""
    from forge.gen.compose import compose_scene
    from forge.gen.plan_scene import scene_recipe
    from forge.gen.plan_world import game_world, raised
    from forge.gen.settlement import build_world
    source = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode())
    for f in sorted([*(skills / "asset-forge/forge").rglob("*.py"), *(skills / "asset-forge/recipes").rglob("*.json")]):
        source.update(f.read_bytes())
    key = source.hexdigest()
    kept = None
    if cache.exists():
        with open(cache, "rb") as f:
            if pickle.load(f) == key:
                kept = pickle.load(f)
    if kept is None:
        kept = scene_recipe(*build_world(recipe))
        with open(cache, "wb") as f:
            pickle.dump(key, f)
            pickle.dump(kept, f)
    return raised(game_world(compose_scene(kept, progress=False, tree_cache_mb=256)), altitude)


# ---- contract -----------------------------------------------------------------------------------------------------
def contract(W, spec):
    """(the contract, its routes with the points of the road they follow)."""
    from forge.gen.plan_world import road_net
    from forge.gen.terrain_roads import nearest_on_road, road_path
    net, cell = road_net(W), W.world["cell"]
    level = lambda at: round(float(W.heights[round(at[1] / cell), round(at[0] / cell)]))
    sites = []
    for s in spec["sites"]:
        off = nearest_on_road(net, s["at"])[2]
        if off > 1.5:
            raise ValueError(f"{s['id']}: {off:.1f} m from the nearest road")
        sites.append({"id": s["id"], "x": s["at"][0], "y": s["at"][1], "elevationM": level(s["at"]), "radiusM": s["radiusM"], "terrain": s["terrain"], "cover": 0, "concealment": 0,
                      "vehiclePassable": s.get("vehicle", True), **{k: s.get(k, False) for k in ("landingEligible", "fobEligible", "blocksLos")}, "role": s["role"],
                      **{k: s[k] for k in ("sector", "extractionObjectiveId") if k in s}})
    where, routes, drawn = {s["id"]: s for s in sites}, [], []
    for r in spec["routes"]:
        a, b = where[r["from"]], where[r["to"]]
        found = road_path(net, (a["x"], a["y"]), (b["x"], b["y"]))
        if found is None:
            raise ValueError(f"{r['from']} -> {r['to']}: no way on the roads")
        P = np.asarray(found["points"], float)
        P[0], P[-1] = ([q["x"], q["elevationM"], q["y"]] for q in (a, b))              # from one site exactly to the other
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
        row = {"from": r["from"], "to": r["to"], "distanceM": 0, "surface": r["surface"], "vehiclePassable": a["vehiclePassable"] and b["vehiclePassable"], "infantryPassable": True}
        routes.append(row)
        drawn.append({**row, **spec["surfaces"][r["surface"]], "roads": found["roads"], "points": P.round(3).tolist()})
    wide, deep = (int((n - 1) * cell) for n in W.world["grid"])
    homes = [s["id"] for s in sites if s["role"] == "home"]
    return {"schema": 1, "id": spec["id"], "name": spec["name"], "stage": spec["stage"], "modes": ["conquer", "extraction"], "symmetricControl": False,
            "dimensions": {"widthM": wide, "heightM": deep}, "spawns": {h.split(":")[0]: {"homeSite": h, "dropZone": h} for h in homes}, "sites": sites, "routes": routes}, drawn


# ---- things -------------------------------------------------------------------------------------------------------
def dressed(W, spec):
    """(rows [asset, x, y, z, yaw, scale], assets of the forge they still need): the game's own models where it has them (map.json stand_ins)."""
    from forge.gen.plan_world import standing_crops
    kinds, own, rows, needed = W.world["kinds"], spec["stand_ins"], [], set()
    for i, (key, x, y, z, yaw, scale) in enumerate(W.world["pieces"]):
        k = kinds[key]
        if k["kit"] in spec["left_out"]["kits"]:
            continue
        choice = own.get(f"{k['kit']}:{k['params'].get('species')}") or own.get(k["kit"])
        if not choice:
            needed.add(key)
            rows.append([f"eb_{key}", x, y, z, yaw, scale])
            continue
        tall = k["tall"] * scale
        near = sorted(choice, key=lambda c: abs(math.log(c[1] / tall)))[:3 if len(choice) > 2 else len(choice)]      # some of the closest in height, by turns
        if k["kit"] == "small_car":
            near = [c for c in choice]
        name, height = near[int(abs(math.sin(x * 12.9898 + z * 78.233)) * 9973) % len(near)]
        rows.append([name, x, y, z, yaw, 1 if name.startswith("vehicle") else round(min(1.5, max(0.3, tall / height)), 3)])
    rows += standing_crops(W, spec["crops"]["pieces"])
    return rows, needed


def beyond(W, spec, props):
    """The country round the map, only to be seen (godot/waldpass/surroundings.gd)."""
    from forge.gen.plan_world import mirrored, scenery
    far = scenery(W)
    for way in far["ways"]:
        if way["kind"] == "stream":                    # the water goes on at its level, not at the height of its bed
            x, z = way["points"][0]
            way["surfaceY"] = min(((math.hypot(p[0] - x, p[2] - z), p[1]) for w in W.world["water"] for p in w["mesh"]))[1]
    size = tuple((n - 1) * W.world["cell"] for n in W.world["grid"])
    q = spec["scene"]["beyond"]
    trees = mirrored([r for r in props if r[0].startswith("tree")], (0, 0, *size), q["wood_m"])
    return {"ways": far["ways"], "farms": [[*f[:3], f"eb_{f[3]}"] for f in far["farms"]], "relief": q["relief"], "wood": trees}


# How near the camera of the game comes (waldpass.gd: 24 m, 49 degrees) on a 1440p screen: the models are no finer than that shows.
VIEW = {"closest_m": 24, "fov_deg": 49, "viewport_px": 1440}


def model_digest(scene):
    """What the file of a model depends on: its shapes, their paint and the code that writes them (not the world it stands in)."""
    import forge
    from forge.materials import get_material
    h, names = hashlib.sha256(repr(sorted(VIEW.items())).encode()), set()
    for f in sorted(Path(forge.__file__).parent.glob("*.py")):
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    for o in scene.objects():
        for a in (o.mesh.vertices, o.mesh.triangles, o.mesh.tri_material, scene.world_transform(o.id)):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(f"{o.semantic} {o.mesh.materials}".encode())
        names |= set(o.mesh.materials)
    h.update(repr([(n, get_material(n).ramps) for n in sorted(names)]).encode())
    return h.hexdigest()[:16]


def export_models(models, W, needed, used, crops):
    """The forge's things of this map (eb_*) and the game's own that stand on it; {asset: files}."""
    import dressing
    import kits
    from tactical import BOXES, FOLIAGE
    from tactical_assets import model
    from forge.parallel import fork_map
    from forge.scene_glb import export_scene_glb
    from assets import export
    models.mkdir(parents=True, exist_ok=True)
    shelf, library, stale = kits.Shelf(models), {}, []
    for key in sorted(needed | {b["asset"] for b in W.world["buildings"]}):
        name = f"eb_{key}"
        digest = model_digest(W.models[key])
        library[name] = {"filename": f"{name}.glb"}
        if not shelf.fresh(name, digest, [f"{name}.glb"]):
            stale.append((name, digest, key))

    def write(job):
        name, _, key = job
        export_scene_glb(W.models[key], models / f"{name}.glb", patterns=True, impostors=False, navigation=None, audit="off", pack=True, **VIEW,
                         merge=W.world["kinds"][key]["role"] != "building")
    for n, ((name, digest, _), _) in enumerate(zip(stale, fork_map(write, stale), strict=True)):
        shelf.keep({name: digest})
        if n % 20 == 19:
            print(f"  {n + 1} of {len(stale)} models", flush=True)
    library |= kits.export_vegetation(models, used) | kits.export_crops(models, {k: {"crop": crop, "size": size} for crop, pieces in crops.items() for k, *size in pieces})
    for key in sorted(used & (FOLIAGE.keys() | BOXES.keys())):
        export(model(key), models / f"{key}.glb", patterns=False)
        library[key] = {"filename": f"{key}.glb"}
    world = {"assets": library}
    for key in sorted(used - library.keys()):
        dressing.export_kind(models, world, key)
    return world["assets"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skills", type=Path, default=WWIII.parent / "Skills")
    parser.add_argument("--out", type=Path, default=ROOT / "baked")
    parser.add_argument("--jobs", type=int, help="Processes that write the models (default: the cores)")
    parser.add_argument("--data-only", action="store_true", help="Ground, contract and placements; keep the models of the last bake")
    parser.add_argument("--write", action="store_true", help="Write the simulation's contract and visibility grid of this map")
    args = parser.parse_args()
    skills = args.skills.resolve()
    if args.jobs:
        os.environ["FORGE_WORKERS"] = str(args.jobs)
    sys.path[:0] = [str(WALDPASS), *(str(skills / m) for m in ("asset-forge", "terrain-forge"))]
    import contract_sync
    import visibility
    from dressing import VEHICLE_BOXES
    from tactical import FOLIAGE
    from forge.gen import landscape_world as lw
    from forge.gen.crops import CROPS

    start, out, spec = time.monotonic(), args.out, read("map.json")
    (out / "maps").mkdir(parents=True, exist_ok=True)
    (out / ".gdignore").touch()                     # the game reads these files itself; the editor would import thousands of them
    W = baked_world(read("world.json"), spec["altitude_m"], skills, out / "plan.pkl")
    w, kinds = W.world, W.world["kinds"]
    map_, routes = contract(W, spec)
    props, needed = dressed(W, spec)

    (out / "heights.f32").write_bytes(W.heights.tobytes())
    (out / "carriageways.f32").write_bytes(W.ways.tobytes())
    limits = [math.floor(W.heights.min() / 50) * 50 - 50, math.ceil(W.heights.max() / 50) * 50 + 50]
    lw.height_image(W.heights, limits).save(out / "maps/height.png")
    for picture, name in ((W.ground, "terrain-mask"), (W.moisture, "hydrology"), (W.crops, "crops"), (W.canopy, "canopy")):
        picture.save(out / f"{name}.png")
    surfaces, coloured = lw.surface_index(W.heights, w["cell"], W.ground, W.moisture, W.crops)
    surfaces.save(out / "surface-index.png")
    coloured.save(out / "maps/surfaces.png")

    cover = {f"eb_{key}": grade for key, k in kinds.items() if (grade := spec["cover"].get(k["kit"], "none")) != "none"}
    boxes = {f"eb_{key}": [kinds[key]["size"][0], kinds[key]["tall"], kinds[key]["size"][2]] for key in needed if f"eb_{key}" in cover}
    boxes |= {r[0]: VEHICLE_BOXES[r[0].split("__")[1]] for r in props if r[0].startswith("vehicle__")}
    hiding = {k: v for k, v in FOLIAGE.items() if any(r[0] == k for r in props)}
    for crop, pieces in spec["crops"]["pieces"].items():
        tall = CROPS[crop]["height"]
        hiding |= {name: [round(math.hypot(long, wide) / 2, 2), tall] for name, long, wide in pieces if tall > 0.8}      # a man lies down in it
    houses = [{**{k: v for k, v in b.items() if k != "access"}, "asset": f"eb_{b['asset']}", "door": b.get("access", {}).get("door"),       # its steps are part of the model
               "facadeRGB": kinds[b["asset"]]["params"].get("facade", [207, 202, 189])} for b in w["buildings"]]
    where = {s["id"]: (s["x"], s["y"]) for s in map_["sites"]}
    views = {n: [*where[v["site"]], v["distance"], v["heading"], v["pitch"]] for n, v in spec["scene"]["views"].items()}
    world = {"schema": 1, "map": map_, "routes": routes, "buildings": houses, "props": props, "decks": w["decks"], "walks": w["walks"],
             "carriageways": {"file": "carriageways.f32", "triangles": len(W.ways)}, "lookouts": [], "assets": {}, "rows": w["grid"][1], "columns": w["grid"][0],
             "cell": w["cell"], "diagonal": w["diagonal"], "chunkCells": 50, "heightEncodingM": limits, "water": w["water"],
             "surfaceCatalog": [{"id": name, "color": color} for name, color in lw.SURFACES],
             "scene": {"title": spec["scene"]["title"], "sign": spec["scene"]["sign"], "shelled": spec["scene"]["shelled"], "entry": [*where[spec["scene"]["entry"]]], "views": views,
                       "surroundings": beyond(W, spec, props)},
             "tactical": {"props": [], "visualConcealment": hiding, "coverClasses": {"building": "physical", **cover}, "collisionBoxes": boxes}}
    sites, lengths = contract_sync.measure(world)
    world["map"], _ = contract_sync.apply(map_, sites, lengths)
    for route, measured in zip(world["routes"], world["map"]["routes"], strict=True):
        route["distanceM"] = measured["distanceM"]
    for s in world["map"]["sites"]:
        print(f"  {s['id']:<18} ({s['x']}, {s['y']}) {s['elevationM']} m  cover {s['cover']}  concealment {s['concealment']}  {sites[s['id']]['fractions']}")
    for r in world["map"]["routes"]:
        print(f"  {r['from']:<16} {r['to']:<16} {r['distanceM']} m {r['surface']}")
    bad = contract_sync.check_elevations(world, W.heights)
    if bad:
        raise SystemExit("Terrain does not match contract elevations: " + ", ".join(bad))
    target = MAPS / f"{spec['id']}.json"
    if args.write:
        write_json(target, world["map"], indent=2)
    elif not target.exists() or json.loads(target.read_text(encoding="utf-8")) != world["map"]:
        raise SystemExit(f"{target.name} differs from the bake; run bake.py --write and commit it if the map was changed on purpose")
    world["contractSha256"] = hashlib.sha256(target.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if args.write:
        (MAPS / f"{spec['id']}.visibility.json").write_text(json.dumps(visibility.bake(world, W.heights), indent=1) + "\n", encoding="utf-8")
    if args.data_only:
        old = out / "world.json"
        world["assets"] = json.loads(old.read_text(encoding="utf-8"))["assets"] if old.exists() else {}
    else:
        world["assets"] = export_models(out / "models", W, needed, {r[0] for r in props if not r[0].startswith("eb_")}, spec["crops"]["pieces"])
    write_json(out / "world.json", world, separators=(",", ":"))
    lw.save_plan(out / "audit", W.plan, W.heights, w["cell"], diagonal=w["diagonal"])
    print(f"{spec['name']}: {len(houses)} buildings, {len(props)} things, {len(w['decks'])} bridges, {len(world['assets'])} assets. Bake: {time.monotonic() - start:.0f} s")
    audit_world(skills, out / "audit")


def audit_world(skills, directory):
    """The forge's audit of the baked world: a finding not let be in world.json (`accepted`, with its reason) fails the bake."""
    sys.path.insert(0, str(skills / "asset-forge/tools"))
    import audit_world as tool
    if tool.main([str(directory / "plan.json"), "--height", str(directory / "ground.npz"), "--out", str(directory)]):
        raise SystemExit(f"The world has audit findings: {directory / 'audit.png'}")


if __name__ == "__main__":
    main()
