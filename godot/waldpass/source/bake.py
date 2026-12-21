"""Bake the Waldpass scene and review maps. Requires a sibling Skills checkout."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from access import author_access, front_layout
from character import paving_repairs
from dressing import assemble, export_dressing
from hydrology import profile, save_masks
from roadside import roadside_instances, ROAD_FURNITURE
from surfaces import surface_layers
from contract_sync import apply as apply_measurements, measure
from tactical import bake_tactical, export_tactical, settle, settle_rules
from terrain import (CONTRACT, DITCH, ROOT, distance_field, ditch_lines, forest_cover, grade_terrain, grid,
                     heightmap_png, load_inputs, map_layers, route_specs, smoothstep)

SETTLEMENT = Path(__file__).with_name("settlement.json")
WATERSHEDS = Path(__file__).with_name("watersheds.json")
SCENE = Path(__file__).with_name("scene.json")  # title, camera views and the ways beyond the map's edge
CHARACTER = Path(__file__).with_name("character.json")


def contract_sha256():
    """The map contract's SHA-256 with LF line ends, so a Windows checkout (CRLF) gives the same digest."""
    return hashlib.sha256(CONTRACT.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")


def sample(field, x, z, cell):
    x, z = np.asarray(x) / cell, np.asarray(z) / cell
    ix = np.clip(np.floor(x).astype(int), 0, field.shape[1] - 2)
    iz = np.clip(np.floor(z).astype(int), 0, field.shape[0] - 2)
    u, v = x - ix, z - iz
    a, b = field[iz, ix], field[iz, ix + 1]
    c, d = field[iz + 1, ix], field[iz + 1, ix + 1]
    # The Godot terrain uses the same diagonal (north-east to south-west).
    return np.where(u + v <= 1, a + u * (b - a) + v * (c - a), d + (1 - u) * (c - d) + (1 - v) * (b - d))


def min_road_distance(x, z, routes):
    result = np.full(np.shape(x), np.inf)
    for route in routes:
        distance, _ = distance_field(np.atleast_1d(x), np.atleast_1d(z), route["points"], 50)
        result = np.minimum(result, distance.reshape(result.shape) - route["widthM"] / 2)
    return result


def building_footprint(x, z, yaw, width, depth):
    theta = np.radians(yaw)
    return [(x + u * np.cos(theta) + v * np.sin(theta), z - u * np.sin(theta) + v * np.cos(theta))
            for u, v in ((-width / 2, -depth / 2), (width / 2, -depth / 2),
                         (width / 2, depth / 2), (-width / 2, depth / 2))]


def prepare_settlement(heights, contract, layout, routes, settlement):
    x_grid, z_grid = grid(contract, layout["cellM"])
    cell = layout["cellM"]
    placement = []
    for index, (name, kit, x, z, yaw) in enumerate(settlement["buildings"]):
        spec = settlement["buildingKits"][kit]
        rng = np.random.default_rng(layout["seed"] + index)
        width = spec["width"] * rng.uniform(0.92, 1.08)
        depth = spec["depth"] * rng.uniform(0.92, 1.08)
        foot = building_footprint(x, z, yaw, width, depth)
        guard = building_footprint(x, z, yaw, width + 1.4, depth + 1.4)
        checks = [tuple(a * (1 - t) + b * t for a, b in zip(a, b))
                  for a, b in zip(guard, guard[1:] + guard[:1]) for t in (0, 0.25, 0.5, 0.75)]
        px, pz = np.array(checks).T
        if min_road_distance(px, pz, routes).min() < 0:
            raise ValueError(f"{name} intersects a contract corridor")
        angle = np.radians(yaw)
        dx, dz = x_grid - x, z_grid - z
        local_x = dx * np.cos(angle) - dz * np.sin(angle)
        local_z = dx * np.sin(angle) + dz * np.cos(angle)
        outside = np.hypot(np.maximum(0, abs(local_x) - width / 2),
                           np.maximum(0, abs(local_z) - depth / 2))
        area = outside < 12
        level = float(sample(heights, x, z, cell))
        protection = smoothstep((min_road_distance(x_grid[area], z_grid[area], routes) - 3) / 9)
        weight = (1 - smoothstep((outside[area] - cell * 0.9) / 7.5)) * protection
        heights[area] += (level - heights[area]) * weight
        placement.append({
            "name": name, "kit": kit, "asset": f"building{index:02}", "at": [x, level - 0.08, z],
            "yaw": yaw, "footprint": foot, "width": width, "depth": depth,
            "wallHeight": spec.get("ground_h", 2.7) + (spec["storeys"] - 1) * spec.get("upper_h", 2.45)
        })
    return placement


def grade_local_lanes(heights, contract, layout, routes, lanes):
    x, z = grid(contract, layout["cellM"])
    for lane in lanes:
        points = np.asarray(lane["points"])
        natural = sample(heights, *points.T, layout["cellM"])
        profile = natural.copy()
        for i, step in enumerate(np.linalg.norm(np.diff(points, axis=0), axis=1), start=1):
            run = step * 0.18
            profile[i] = np.clip(natural[i], profile[i - 1] - run, profile[i - 1] + run)
        distance, level = distance_field(x, z, np.column_stack((points[:, 0], profile, points[:, 1])), 64)
        area = distance < 63
        shoulder = np.maximum(0, distance[area] - 4.5)
        ground = heights[area]
        maximum_offset = 0.27 * shoulder + 0.002 * shoulder ** 2
        fitted = np.clip(ground, level[area] - maximum_offset, level[area] + maximum_offset)
        weight = (1 - smoothstep((shoulder - 13) / 45))
        weight *= smoothstep((min_road_distance(x[area], z[area], routes) - 0.5) / 12)
        for site in contract["sites"]:
            weight *= smoothstep((np.hypot(x[area] - site["x"], z[area] - site["y"]) - 27) / 12)
        heights[area] = ground + (fitted - ground) * weight


def grade_aprons(heights, contract, layout, routes, buildings):
    x, z = grid(contract, layout["cellM"])
    for building in buildings:
        edge, front, length, width, threshold = front_layout(building)
        u = (x - edge[0]) * front[0] + (z - edge[1]) * front[1]
        v = (x - edge[0]) * front[1] - (z - edge[1]) * front[0]
        distance = np.hypot(u - length / 2, v)
        area = (distance < 7.5) & (u > -4)
        weight = (1 - smoothstep((distance[area] - width / 2) / 5.7))
        weight *= smoothstep((min_road_distance(x[area], z[area], routes) - 0.8) / 4.0)
        for site in contract["sites"]:
            weight *= smoothstep((np.hypot(x[area] - site["x"], z[area] - site["y"]) - 7) / 8)
        bed = threshold - np.clip(0.10 + u[area] * 0.066, 0.09, 0.28)
        heights[area] += (bed - heights[area]) * weight


def terrain_mask(out, contract, layout, routes, forests, settlement, buildings):
    from PIL import ImageFilter
    width, length = (contract["dimensions"][key] for key in ("widthM", "heightM"))
    size = width + 1, length + 1
    ss = 2
    hi_size = size[0] * ss, size[1] * ss
    mask_hi = Image.new("RGB", hi_size)
    draw = ImageDraw.Draw(mask_hi)
    def S(pts):
        return [(p[0] * ss, p[1] * ss) for p in pts]
    for meadow in settlement["meadows"]:
        draw.polygon(S(meadow["outline"]), fill=(0, 0, meadow["tone"]))
    for feature in settlement["properties"]:
        if feature["type"] == "lane":
            surface = feature.get("surface", "road")
            lane_color = (235, 0, 0) if surface == "road" else (0, 177 if surface == "dirt" else 123, 0)
            draw.line(S(feature["points"]), fill=lane_color, width=round(feature["width"] * ss), joint="curve")
        elif feature["type"] in ("yard", "field", "orchard"):
            x, z = feature["center"]
            w, l = feature["size"]
            color = (0, 145, 0) if feature["type"] == "yard" else (0, 0, 92)
            draw.rectangle(((x - w / 2) * ss, (z - l / 2) * ss, (x + w / 2) * ss, (z + l / 2) * ss), fill=color)
    for building in buildings:
        approach = building["access"]
        points = approach["points"]
        if len(points) > 1:
            coords = [(p[0], p[2]) for p in [approach["door"], *points]]
            color = (0, 172, 0) if approach["kind"] == "vehicle" else (0, 110, 0)
            draw.line(S(coords), fill=color, width=round(approach["widthM"] * ss), joint="curve")
    for route in sorted(routes, key=lambda route: route["surface"] == "road"):
        coords = [(p[0], p[2]) for p in route["points"]]
        draw.line(S(coords), fill=(0, 120, 0), width=round((route["widthM"] + 3.4) * ss), joint="curve")
        shade = {"road": (255, 0, 0), "dirt": (0, 220, 0),
                 "offroad": (0, 105, 0), "mountain_trail": (0, 152, 0)}
        color = shade[route["surface"]]
        draw.line(S(coords), fill=color, width=round(route["widthM"] * ss), joint="curve")
    r_ch, g_ch, b_ch = mask_hi.split()
    r_ch = r_ch.filter(ImageFilter.GaussianBlur(1.1)).resize(size, Image.Resampling.LANCZOS)
    g_ch = g_ch.filter(ImageFilter.GaussianBlur(1.4)).resize(size, Image.Resampling.LANCZOS)
    b_ch = b_ch.filter(ImageFilter.GaussianBlur(1.2)).resize(size, Image.Resampling.BILINEAR)
    alpha = Image.fromarray(np.uint8(forests * 255)).resize(size, Image.Resampling.BILINEAR)
    mask = Image.merge("RGBA", (r_ch, g_ch, b_ch, alpha))
    mask.save(out / "terrain-mask.png")


def placement_points(contract, layout, heights, routes, settlement, buildings, watersheds, wetness, water_depth, original_ground, character):
    rng = np.random.default_rng(layout["seed"])
    cell = layout["cellM"]
    width, length = (contract["dimensions"][key] for key in ("widthM", "heightM"))
    x, z = np.meshgrid(np.arange(5, width - 5, 7.5), np.arange(5, length - 5, 7.5))
    x = x.ravel() + rng.uniform(-3.3, 3.3, x.size)
    z = z.ravel() + rng.uniform(-3.3, 3.3, z.size)
    y = sample(heights, x, z, cell)
    original_y = sample(original_ground, x, z, cell)
    dz, dx = np.gradient(original_ground, cell)
    steepness = np.hypot(sample(dx, x, z, cell), sample(dz, x, z, cell))
    stands = forest_cover(x, z, layout)
    drainage = 0.74 + 0.26 * np.sin(x / 92 + z / 85) ** 2
    distance = min_road_distance(x, z, routes)
    allowed = distance > 7
    submerged = sample(water_depth, x, z, cell) > 0.04
    for site in contract["sites"]:
        radius = 30 if site["landingEligible"] else 13
        allowed &= np.hypot(x - site["x"], z - site["y"]) > radius
    village_site = next(s for s in contract["sites"] if s["id"] == "wp-pass-village")
    depot_site = next(s for s in contract["sites"] if s["id"] == "wp-east-depot")
    allowed &= np.hypot(x - village_site["x"], z - village_site["y"]) > 160
    allowed &= np.hypot(x - depot_site["x"], z - depot_site["y"]) > 78
    for building in buildings:
        allowed &= np.hypot(x - building["at"][0], z - building["at"][2]) > max(building["width"], building["depth"]) * 0.7 + 4
    for feature in settlement["properties"]:
        if "center" in feature:
            allowed &= (abs(x - feature["center"][0]) > feature["size"][0] / 2 + 5) | (
                abs(z - feature["center"][1]) > feature["size"][1] / 2 + 5)
    age = rng.beta(3.1, 2.2, x.size)
    tree = allowed & (steepness < 0.72) & (rng.random(x.size) < np.power(stands, 0.82) * drainage)
    rock = allowed & ~tree & (steepness > 0.44) & (rng.random(x.size) < 0.055 + 0.075 * (original_y > 890))
    shrub = allowed & ~tree & ~rock & (rng.random(x.size) < 0.22 * stands + 0.014)
    entries = []
    for index in np.flatnonzero(tree | rock | shrub):
        if tree[index]:
            broad = original_y[index] < 835 and rng.random() < 0.25
            kind = f"tree{int(rng.integers(6, 8) if broad else rng.integers(0, 6))}"
            height = 0.28 + age[index] * 1.12
        elif rock[index]:
            kind = "outcrop" if steepness[index] > 0.65 and rng.random() < 0.24 else f"scree{rng.integers(0, 2)}"
            height = float(rng.uniform(0.56, 1.38))
        else:
            kind = f"understory{rng.integers(0, 2)}"
            height = float(rng.uniform(0.62, 1.6))
        yaw = round(float(rng.uniform(0, 360)), 2)
        if not submerged[index]:
            entries.append([kind, round(x[index], 3), round(y[index] - 0.1, 3), round(z[index], 3), yaw, round(height, 3)])
    for feature in settlement["properties"]:
        if feature["type"] != "orchard":
            continue
        cx, cz = feature["center"]
        orchard_width, depth = feature["size"]
        for a in np.arange(cx - orchard_width / 2 + 5, cx + orchard_width / 2, 8.5):
            for b in np.arange(cz - depth / 2 + 4, cz + depth / 2, 8.5):
                yaw = float(rng.uniform(0, 360))
                if min_road_distance(np.array([a]), np.array([b]), routes)[0] < 4.0:
                    continue
                entries.append(["tree7", round(a, 2), round(float(sample(heights, a, b, cell)), 3),
                                round(b, 2), round(yaw, 2), round(float(rng.uniform(0.22, 0.38)), 3)])
    # Local understory in wet and semi-open margins. Spacing is a clustered
    # secondary layer independent of the mature tree lattice.
    rng = np.random.default_rng(layout["seed"] + 82)
    banks = np.argwhere((wetness > 0.20) & (wetness < 0.85) & (water_depth < 0.022))
    selected = banks[rng.choice(len(banks), size=min(325, len(banks)), replace=False)]
    sampled_xz = selected[:, ::-1] * cell + rng.uniform(-0.88, 0.88, selected.shape)
    valid = min_road_distance(sampled_xz[:, 0], sampled_xz[:, 1], routes) >= 10
    for (a, b), clear in zip(sampled_xz, valid):
        if not clear or not (0 < a < width and 0 < b < length):
            continue
        if any(np.hypot(a - tree["at"][0], b - tree["at"][2]) < 8 for tree in buildings):
            continue
        kind = "tuft" if rng.random() < 0.79 else "understory1"
        entries.append([kind, round(a, 2), round(float(sample(heights, a, b, cell)), 3),
                        round(b, 2), round(float(rng.uniform(0, 360)), 2), round(float(rng.uniform(0.58, 1.23)), 3)])
    for band in watersheds["rockBands"]:
        for index, (a, b) in enumerate(np.linspace(band["from"], band["to"], band["axes"])):
            if min_road_distance(np.array(a), np.array(b), routes) < 16:
                continue
            kind = "outcrop" if index % 3 != 1 else "scree0"
            entries.append([kind, round(a, 3), round(float(sample(heights, a, b, cell)) - 0.34, 3),
                            round(b, 3), band["yaw"] + index * 2, 0.74 + 0.22 * np.sin(index * 2.3)])
    for kind, a, b, yaw, scale in character["landmarks"]:
        entries.append([kind, a, round(float(sample(heights, a, b, cell)), 3), b, yaw, scale])
    for kind, a, b, yaw in settlement["props"]:
        entries.append([kind, a, round(float(sample(heights, a, b, cell)), 3), b, yaw, 1])
    return entries


def overlay_placements(overview, out, cell, buildings, placements):
    image = Image.open(overview).convert("RGB")
    draw = ImageDraw.Draw(image)
    for building in buildings:
        points = [(x / cell, z / cell) for x, z in building["footprint"]]
        draw.polygon(points, fill="#bf5b39", outline="#472f20")
    image.save(out / "buildings.png")
    for building in buildings:
        access = building["access"]
        path = [(x / cell, z / cell) for x, _, z in access["points"]]
        draw.line(path, fill="#ecdaa5" if access["kind"] == "foot" else "#8ecac8", width=1)
        draw.point(path[0], fill="#fff5c3")
    image.save(out / "property-access.png")
    image = Image.open(out / "forest-stands.png").convert("RGB")
    draw = ImageDraw.Draw(image)
    for kind, x, _, z, _, _ in placements:
        if kind.startswith(("tree", "understory")) or kind == "tuft":
            draw.point((int(x / cell), int(z / cell)), fill="#b5c77a" if kind.startswith("tree") else "#76945e")
    image.save(out / "vegetation.png")
    image = Image.open(out / "navigation-grade.png").convert("RGB")
    draw = ImageDraw.Draw(image)
    for building in buildings:
        draw.polygon([(x / cell, z / cell) for x, z in building["footprint"]], fill="#251e22")
    for kind, x, _, z, _, _ in placements:
        if kind.startswith(("tree", "scree", "outcrop")) or kind in (
                "hatchback", "fence", "logs", "pallets", "barrels", "fountain", "lightpole", "stonewall", "cutstump"):
            draw.point((int(x / cell), int(z / cell)), fill="#352c27")
    image.save(out / "collision-navigation.png")


def _building_hash(item, spec, seed):
    payload = json.dumps({"kit": item["kit"], "spec": spec, "seed": seed}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def export_building(job):
    directory, item, spec, seed = job
    from assets import building, export
    key = item["asset"]
    name = f"{key}.glb"
    report = export(building(item["kit"], spec, seed), directory / name, patterns=True)
    if not report:
        raise ValueError(f"No export report for {key}")
    return key, {"filename": name}


def apply_facade_profiles(buildings, profiles):
    for building in buildings:
        profile = profiles.get(building["name"], {})
        for source, target in (("sign", "sign"), ("plasterRGB", "facadeRGB")):
            if source in profile:
                building[target] = profile[source]
        if profile.get("weatheredFinish"):
            building["finishWear"] = {"age": profile["age"], "moisture": profile["moisture"]}
        else:
            building.pop("finishWear", None)


def building_tasks(directory, buildings, settlement, profiles, seed, changed_only=False):
    tasks = []
    for index, item in enumerate(buildings):
        authored = profiles.get(item["name"], {})
        if changed_only and not authored:
            continue
        spec = {**settlement["buildingKits"][item["kit"]], **authored,
                "width": item["width"], "depth": item["depth"]}
        # Runtime finish uses the same baked textures and geometry.
        spec.pop("weatheredFinish", None)
        tasks.append((directory, item, spec, seed + index))
    return tasks


def export_buildings(tasks, jobs, rebuild=False):
    if not tasks:
        return {}
    directory = tasks[0][0]
    cache_path = directory / ".building-cache.json"
    cache = json.loads(cache_path.read_text()) if (not rebuild and cache_path.exists()) else {}
    library = {}
    pending = []
    cache_dirty = False
    for job in tasks:
        _, item, spec, seed = job
        key = item["asset"]
        name = f"{key}.glb"
        digest = _building_hash(item, spec, seed)
        target = directory / name
        if not rebuild and target.exists() and target.stat().st_size > 12 and (cache.get(key) == digest or key not in cache):
            library[key] = {"filename": name}
            if key not in cache:
                cache[key] = digest
                cache_dirty = True
        else:
            pending.append((job, digest))
    if pending:
        pending_jobs = [job for job, _ in pending]
        if jobs == 1:
            built = dict(map(export_building, pending_jobs))
        else:
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                built = dict(pool.map(export_building, pending_jobs))
        library.update(built)
        for (_, item, _, _), digest in pending:
            cache[item["asset"]] = digest
        cache_dirty = True
    if cache_dirty:
        write_json(cache_path, cache)
    return library


def export_models(directory, buildings, settlement, placements, layout, character, jobs, rebuild=False):
    tasks = building_tasks(directory, buildings, settlement, character["facades"], layout["seed"])
    library = export_buildings(tasks, jobs, rebuild=rebuild)
    export_vegetation(directory, library, {p[0] for p in placements}, rebuild=rebuild)
    export_props(directory, library, settlement, rebuild=rebuild)
    return library


UNPATTERNED_PROPS = {"stonewall"}


def export_props(directory, library, settlement, rebuild=False):
    from forge.scene import Scene, SceneObject
    from assets import export, prop
    # A prop is rebuilt when the code that models it changes, not only when its file is missing.
    source = hashlib.sha256((ROOT / "source/assets.py").read_bytes()).hexdigest()
    cache_path = directory / ".prop-cache.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    for key in sorted({p[0] for p in settlement["props"]} | set(ROAD_FURNITURE)):
        target = directory / f"{key}.glb"
        digest = f"{source}:{key not in UNPATTERNED_PROPS}"
        if not rebuild and target.exists() and target.stat().st_size > 12 and cache.get(key) == digest:
            library[key] = {"filename": f"{key}.glb"}
            continue
        cache[key] = digest
        merged = Scene()
        merged.add(SceneObject(key, prop(key).merged_mesh()))
        # Stone carries its colour in vertex colours; the procedural pattern texture renders it white in Godot.
        export(merged, target, patterns=key not in UNPATTERNED_PROPS)
        library[key] = {"filename": f"{key}.glb"}
    cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n")


def export_vegetation(directory, library, used_assets, rebuild=False):
    from assets import export, export_cards, export_impostor, vegetation_variants
    # Refresh the three LODs together when their common recipe changes.
    digest = hashlib.sha256((ROOT / "source/assets.py").read_bytes()).hexdigest()
    cache_path = directory / ".vegetation-cache.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    for key, source, has_impostor in vegetation_variants():
        if key not in used_assets:
            continue
        refresh = rebuild or cache.get(key) != digest
        target = directory / f"{key}.glb"
        if refresh or not (target.exists() and target.stat().st_size > 12):
            export(source, target, patterns=False)
        library[key] = {"filename": f"{key}.glb"}
        if has_impostor:
            mid_name = f"{key}-mid.glb"
            mid_target = directory / mid_name
            if refresh or not (mid_target.exists() and mid_target.stat().st_size > 12):
                export_cards(source, mid_target)
            library[key]["mid"] = mid_name
            name = f"{key}-far.glb"
            imp_target = directory / name
            if refresh or not (imp_target.exists() and imp_target.stat().st_size > 12):
                export_impostor(source, imp_target)
            library[key]["lod"] = name
        cache[key] = digest
    write_json(cache_path, cache)


def refresh_tactical(world, out, heights, export_models=True):
    size = world["map"]["dimensions"]
    bake_tactical(world, out, lambda x, z: sample(heights, x, z, world["cell"]), min_road_distance,
                  (size["widthM"], size["heightM"]))
    if export_models:
        export_tactical(out / "models", world)
    sync_contract(world)


def sync_contract(world):
    """Measured cover, concealment and route lengths go back into the simulation contract."""
    contract = json.loads(CONTRACT.read_text())
    updated, changes = apply_measurements(contract, *measure(world))
    if changes:
        CONTRACT.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n")
        print(f"Contract: {len(changes)} measured fields updated")
    world["map"] = updated
    for canon, route in zip(updated["routes"], world["routes"], strict=True):
        route["distanceM"] = canon["distanceM"]
    world["contractSha256"] = contract_sha256()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=ROOT.parents[2] / "Skills")
    parser.add_argument("--out", type=Path, default=ROOT / "baked")
    parser.add_argument("--jobs", type=int, default=1, help="Parallel workers for independent building exports")
    parser.add_argument("--rebuild-models", action="store_true", help="Ignore cached building GLBs and re-export all")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--terrain-only", action="store_true", help="Regenerate terrain, placements and diagrams without exporting GLB")
    scope.add_argument("--vegetation-only", action="store_true", help="Refresh vegetation models in an existing bake")
    scope.add_argument("--facades-only", action="store_true", help="Refresh authored facade variants in an existing bake")
    scope.add_argument("--props-only", action="store_true", help="Refresh settlement props in an existing bake")
    scope.add_argument("--dressing-only", action="store_true", help="Refresh world dressing on an existing terrain bake")
    scope.add_argument("--tactical-only", action="store_true", help="Refresh tactical placements on the existing terrain")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    start = time.monotonic()
    sys.path[:0] = [str(args.skills / module) for module in ("asset-forge", "terrain-forge")]
    from heightmap import read_heightmap

    out = args.out
    models, maps = out / "models", out / "maps"
    manifest_path = out / "world.json"
    settlement = json.loads(SETTLEMENT.read_text())
    watersheds = json.loads(WATERSHEDS.read_text())
    character = json.loads(CHARACTER.read_text())
    lookouts = json.loads(Path(__file__).with_name("lookouts.json").read_text())
    if args.tactical_only or args.dressing_only or args.vegetation_only or args.props_only or args.facades_only:
        world = json.loads(manifest_path.read_text())
        if args.tactical_only:
            heights = np.fromfile(out / "heights.f32", "<f4").reshape(world["rows"], world["columns"])
            refresh_tactical(world, out, heights)
        elif args.dressing_only:
            heights = np.fromfile(out / "heights.f32", "<f4").reshape(world["rows"], world["columns"])
            world["dressing"], world["dressingBoxes"] = assemble(world, lambda x, z: sample(heights, x, z, world["cell"]))
            size = world["map"]["dimensions"]
            allowed = settle_rules(world, out, min_road_distance, (size["widthM"], size["heightM"]))
            for group in world["dressing"].values():
                settle(group["props"], lambda x, z: sample(heights, x, z, world["cell"]), allowed)
            export_dressing(models, world)
            if "tactical" in world:
                export_tactical(models, world)
        elif args.facades_only:
            _, layout = load_inputs()
            apply_facade_profiles(world["buildings"], character["facades"])
            tasks = building_tasks(models, world["buildings"], settlement, character["facades"], layout["seed"], changed_only=True)
            world["assets"].update(export_buildings(tasks, args.jobs))
        elif args.vegetation_only:
            export_vegetation(models, world["assets"], {p[0] for p in world["props"]}, rebuild=True)
        else:
            export_props(models, world["assets"], settlement)
        write_json(manifest_path, world)
        return
    models.mkdir(parents=True, exist_ok=True)
    maps.mkdir(parents=True, exist_ok=True)
    contract, layout = load_inputs()
    routes = list(route_specs(contract, layout))
    heights, roads, ditch_depth = grade_terrain(contract, layout, routes)
    graded = heights.copy()
    lanes = [lane for lane in settlement["properties"] if lane["type"] == "lane"]
    grade_local_lanes(heights, contract, layout, routes, lanes)
    buildings = prepare_settlement(heights, contract, layout, routes, settlement)
    grade_aprons(heights, contract, layout, routes, buildings)
    # Lanes and aprons that cross a ditch fill it: keep only the depth that survived as a culvert gap.
    ditch_depth = np.clip(ditch_depth - np.maximum(0, heights - graded), 0, None)
    ditches = ditch_lines(routes, lambda a, b: sample(ditch_depth, a, b, layout["cellM"]))
    x, z = grid(contract, layout["cellM"])
    clearance = 1 - roads.copy()
    for site in contract["sites"]:
        clearance *= smoothstep((np.hypot(x - site["x"], z - site["y"]) - 24) / 18)
    original_ground = heights.copy()
    water, wetness, water_depth = profile(
        watersheds, heights, x, z, lambda a, b: sample(heights, a, b, layout["cellM"]), clearance)
    # Road runoff collects in the ditches: their floors read as damp, darker ground. Only the
    # rendered moisture takes it; vegetation keeps following the stream hydrology.
    damp = np.maximum(wetness, 0.72 * np.clip(ditch_depth / DITCH["depthM"], 0, 1))
    save_masks(out / "hydrology.png", damp, water_depth)
    heightmap_png(heights, layout["heightEncodingM"], maps / "height.png")
    # Use the Kuźnia 16-bit decoder so the review image and the scene reproduce the same heights.
    heights = read_heightmap(maps / "height.png", *layout["heightEncodingM"])
    (out / "heights.f32").write_bytes(np.asarray(heights, dtype="<f4").tobytes())
    x, z = grid(contract, layout["cellM"])
    forest = forest_cover(x, z, layout)
    author_access(buildings, routes, settlement, lambda x, z: sample(heights, x, z, layout["cellM"]))
    terrain_mask(out, contract, layout, routes, forest, settlement, buildings)
    surface_catalog = surface_layers(out, heights, layout["cellM"], ditch_depth)
    paving_repairs(out, contract, routes, character)
    apply_facade_profiles(buildings, character["facades"])
    map_layers(maps, contract, layout, heights, routes, forest, roads)
    placements = placement_points(contract, layout, heights, routes, settlement, buildings, watersheds, wetness, water_depth, original_ground, character)
    placements = [row for row in placements if all(
        (row[1] - lookout["site"][0]) ** 2 + (row[3] - lookout["site"][1]) ** 2 > 12 ** 2
        for lookout in lookouts)]
    placements.extend(roadside_instances(routes, buildings, contract, settlement,
        lambda a, b: sample(heights, a, b, layout["cellM"]), lambda a, b: min_road_distance(a, b, routes)))
    overlay_placements(maps / "roads.png", maps, layout["cellM"], buildings, placements)
    if args.terrain_only:
        library = json.loads(manifest_path.read_text())["assets"] if manifest_path.exists() else {}
    else:
        library = export_models(models, buildings, settlement, placements, layout, character, args.jobs, rebuild=args.rebuild_models)
    world = {
        "schema": 1, "map": contract, "routes": routes, "buildings": buildings,
        "props": placements, "lookouts": lookouts, "assets": library, "rows": heights.shape[0], "columns": heights.shape[1],
        "cell": layout["cellM"], "chunkCells": layout["chunkCells"],
        "contractSha256": contract_sha256(),
        "heightEncodingM": layout["heightEncodingM"], "water": water, "surfaceCatalog": surface_catalog,
        "propertyLanes": lanes, "ditches": ditches, "scene": json.loads(SCENE.read_text()),
    }
    world["dressing"], world["dressingBoxes"] = assemble(world, lambda x, z: sample(heights, x, z, world["cell"]))
    if not args.terrain_only:
        export_dressing(models, world)
    refresh_tactical(world, out, heights, export_models=not args.terrain_only)
    write_json(manifest_path, world)
    print(f"Waldpass: {len(buildings)} buildings, {len(placements)} instances, "
          f"{len(routes)} routes, {len(library)} assets. Bake: {time.monotonic() - start:.1f} s")


if __name__ == "__main__":
    main()
