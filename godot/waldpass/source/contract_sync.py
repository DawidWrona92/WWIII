"""Derive the simulation's map numbers from the baked terrain: one source of truth.

The contract (simulation/design/maps/<map id>.json) keeps authored *inputs* (site positions,
roles, elevations the terrain is pinned to, route topology). The bake owns the *measurements*:

- route ``distanceM``: length of the graded route polyline;
- site ``cover``: how easily a squad finds hard or partial cover inside the site radius;
- site ``concealment``: how much of the site hides a squad (forest, foliage, buildings);
- site ``elevationM`` is checked against the terrain, never rewritten (the terrain obeys it).

``python contract_sync.py --check`` fails when the contract drifts from the bake;
``--write`` updates the contract in place.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT.parents[1] / "simulation/design/maps"
GRID_M = 2.0
DITCH_COVER = 0.5
COVER_REACH_M = 12.0      # a bound to the nearest wall, log pile, ditch, vehicle or building
FOREST_REACH_M = 12.0
FOREST_TRUNKS = 3
FOLIAGE_REACH_M = 4.0
BUILDING_REACH_M = 6.0
# Cover and concealment are 0..100 scores read by engine/terrain_los.js. The weights map the
# measured fractions onto the range the authored terrain classes used (open 15, forest 65/80,
# urban 75/60) so the combat model keeps its calibration.
COVER = {"base": 8, "hard": 55, "forest": 40, "building": 60, "max": 90}
CONCEALMENT = {"base": 8, "forest": 72, "foliage": 30, "building": 140, "max": 90}
FOLIAGE = ("understory", "reed_tall", "grass_tall", "bramble", "fern_colony", "sapling")


def _raster(width, height):
    return Image.new("L", (int(width / GRID_M) + 1, int(height / GRID_M) + 1))


def _dilate(image, reach):
    size = 2 * int(round(reach / GRID_M)) + 1
    return np.asarray(image.filter(ImageFilter.MaxFilter(size))) > 0


def _box_sum(counts, reach):
    radius = int(round(reach / GRID_M))
    padded = np.pad(counts, radius).cumsum(0).cumsum(1)
    padded = np.pad(padded, ((1, 0), (1, 0)))
    k = 2 * radius + 1
    return padded[k:, k:] - padded[:-k, k:] - padded[k:, :-k] + padded[:-k, :-k]


def layers(world):
    dims = world["map"]["dimensions"]
    width, height = dims["widthM"], dims["heightM"]
    hard, foliage, built = (_raster(width, height) for _ in range(3))
    trunks = np.zeros(hard.size[::-1], dtype=np.int32)
    tactical = world.get("tactical", {})
    grades = tactical.get("coverClasses", {})
    props = list(world["props"])
    for group in world.get("dressing", {}).values():
        props += group["props"]
    props += tactical.get("props", [])
    pen_hard, pen_foliage, pen_built = (ImageDraw.Draw(i) for i in (hard, foliage, built))
    for key, x, _, z, *_ in props:
        a, b = x / GRID_M, z / GRID_M
        kind = "rock" if key.startswith(("scree", "outcrop")) else key
        if key.startswith("tree"):
            row, col = int(round(b)), int(round(a))
            if 0 <= row < trunks.shape[0] and 0 <= col < trunks.shape[1]:
                trunks[row, col] += 1
        elif key.startswith(FOLIAGE):
            pen_foliage.point((a, b), 255)
        elif grades.get(kind) or key.startswith("vehicle__"):
            pen_hard.ellipse((a - 1, b - 1, a + 1, b + 1), 255)
    for building in world["buildings"]:
        outline = [(x / GRID_M, z / GRID_M) for x, z in building["footprint"]]
        pen_hard.polygon(outline, 255)
        pen_built.polygon(outline, 255)
    ditch = _raster(width, height)
    pen_ditch = ImageDraw.Draw(ditch)
    for line in world.get("ditches", []):
        pen_ditch.line([(x / GRID_M, z / GRID_M) for x, z in line], 255, 1)
    # A roadside ditch shelters a prone rifleman only: it counts as half of a hard bound.
    hard_near = _dilate(hard, COVER_REACH_M)
    return {
        "hard": np.maximum(hard_near, DITCH_COVER * _dilate(ditch, COVER_REACH_M)),
        "forest": _box_sum(trunks, FOREST_REACH_M) >= FOREST_TRUNKS,
        "foliage": _dilate(foliage, FOLIAGE_REACH_M),
        "built": _dilate(built, BUILDING_REACH_M),
    }


def measure(world):
    """Measured cover, concealment and route lengths for every site and route of the bake."""
    grids = layers(world)
    rows, cols = grids["hard"].shape
    zz, xx = np.mgrid[0:rows, 0:cols] * GRID_M
    sites = {}
    for site in world["map"]["sites"]:
        inside = (xx - site["x"]) ** 2 + (zz - site["y"]) ** 2 <= site["radiusM"] ** 2
        f = {key: float(grid[inside].mean()) for key, grid in grids.items()}
        cover = (COVER["base"] + COVER["hard"] * f["hard"] + COVER["forest"] * f["forest"]
                 + COVER["building"] * f["built"])
        hidden = (CONCEALMENT["base"] + CONCEALMENT["forest"] * f["forest"]
                  + CONCEALMENT["foliage"] * f["foliage"] + CONCEALMENT["building"] * f["built"])
        sites[site["id"]] = {"cover": int(round(min(COVER["max"], cover))),
                             "concealment": int(round(min(CONCEALMENT["max"], hidden))),
                             "fractions": {k: round(v, 3) for k, v in f.items()}}
    routes = {}
    for route in world["routes"]:
        pts = np.asarray(route["points"], dtype=float)
        routes[(route["from"], route["to"])] = int(round(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()))
    return sites, routes


def apply(contract, sites, routes):
    """The contract with measured fields replaced; returns (updated, list of changes)."""
    updated = json.loads(json.dumps(contract))
    changes = []
    for site in updated["sites"]:
        for key in ("cover", "concealment"):
            value = sites[site["id"]][key]
            if site[key] != value:
                changes.append(f"{site['id']}.{key}: {site[key]} -> {value}")
                site[key] = value
    for route in updated["routes"]:
        value = routes[(route["from"], route["to"])]
        if route["distanceM"] != value:
            changes.append(f"{route['from']} -> {route['to']}.distanceM: {route['distanceM']} -> {value}")
            route["distanceM"] = value
    return updated, changes


def check_elevations(world, heights):
    cell = world["cell"]
    errors = []
    for site in world["map"]["sites"]:
        col, row = int(site["x"] // cell), int(site["y"] // cell)
        if np.abs(heights[row:row + 2, col:col + 2] - site["elevationM"]).max() > 0.009:
            errors.append(site["id"])
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bake", type=Path, default=ROOT / "baked")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    world = json.loads((args.bake / "world.json").read_text())
    heights = np.fromfile(args.bake / "heights.f32", "<f4").reshape(world["rows"], world["columns"])
    path = MAPS / f"{world['map']['id']}.json"
    contract = json.loads(path.read_text())
    sites, routes = measure(world)
    updated, changes = apply(contract, sites, routes)
    for site_id, row in sites.items():
        print(f"{site_id:<20} osłona {row['cover']:>3}  ukrycie {row['concealment']:>3}  {row['fractions']}")
    bad = check_elevations(world, heights)
    if bad:
        raise SystemExit("Terrain does not match contract elevations: " + ", ".join(bad))
    if args.write and changes:
        path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n")
    print("\n".join(changes) or "Kontrakt zgodny z wypiekiem")
    if args.check and changes:
        raise SystemExit(f"{len(changes)} measured fields differ from the bake; run contract_sync.py --write")


if __name__ == "__main__":
    main()
