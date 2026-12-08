"""Ecological placement and classification for the tactical review layer."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from access import rectangle_distance

FOLIAGE = {
    "reed_tall": [0.98, 1.65], "grass_tall": [1.01, 1.37],
    "bramble": [1.46, 1.58], "fern_colony": [1.02, 0.86],
    "sapling": [1.1, 2.45],
}
PALETTES = {
    "bank": (["reed_tall", "reed_tall", "grass_tall", "fern_colony"], 2.2),
    "rough": (["grass_tall", "grass_tall", "fern_colony", "bramble"], 3.3),
    "hedge": (["bramble", "bramble", "grass_tall", "sapling"], 2.9),
    "scrub": (["bramble", "fern_colony", "grass_tall", "sapling", "sapling"], 4.2),
}
# Collision remains a geometry property. Classes are affordances for inspection.
PHYSICAL = {
    "building": "physical", "rock": "physical", "stonewall": "physical", "concrete_kerb": "physical",
    "fallenwood": "partial", "logs": "partial", "barrels": "partial", "pallets": "partial",
    "hatchback": "partial",
}
BOXES = {"concrete_kerb": [3.15, 0.95, 0.64], "fallenwood": [0.58, 0.56, 6.4]}


def spec():
    return json.loads(Path(__file__).with_name("tactical.json").read_text())


def _habitat_candidates(habitat, rng):
    palette, separation = PALETTES[habitat["kind"]]
    points = np.asarray(habitat["line"], dtype=float)
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    chain = np.r_[0, np.cumsum(lengths)]
    # Traces follow site ecology. Seeded variation controls openings and small clumps.
    along = np.arange(2.0, chain[-1], separation)
    along = np.clip(along + rng.uniform(-0.74, 0.74, len(along)) * separation, 0, chain[-1])
    indices = np.searchsorted(chain[1:], along)
    tangents = (points[indices + 1] - points[indices]) / lengths[indices, None]
    middle = points[indices] + tangents * (along - chain[indices])[:, None]
    normal = tangents[:, [1, 0]] * [-1, 1]
    density = np.clip(0.61 + 0.27 * np.sin(along / 21 + rng.uniform(0, 6.28))
                      + 0.24 * np.cos(along / 9.5), 0.12, 1.0)
    for position, facing, chance in zip(middle, normal, density):
        for _ in range(1 + rng.binomial(4, chance)):
            cross = rng.normal(0.0, habitat["width"] * 0.24)
            x, z = position + facing * cross + rng.uniform(-2.2, 2.2, 2)
            kind = rng.choice(palette)
            yield (str(kind), x, z, rng.uniform(0, 360), rng.uniform(0.69, 1.16))


def bake_tactical(world, out, sampled_height, road_distance, dimensions):
    config = spec()
    rng = np.random.default_rng(451985)
    entries = []
    patches = []
    with Image.open(out / "surface-index.png") as img:
        surfaces = np.asarray(img)
    width, length = dimensions
    for habitat in config["habitats"]:
        samples = list(_habitat_candidates(habitat, rng))
        x = np.array([a[1] for a in samples])
        z = np.array([a[2] for a in samples])
        y = sampled_height(x, z)
        px, pz = x.round().astype(int).clip(0, width), z.round().astype(int).clip(0, length)
        allowed = (x > 3) & (x < width-3) & (z > 3) & (z < length-3)
        allowed &= road_distance(x, z, world["routes"]) > 2.6
        allowed &= ~np.isin(surfaces[pz, px], [3, 4, 7, 8])
        for site in world["map"]["sites"]:
            if site["landingEligible"]:
                allowed &= (x-site["x"])**2 + (z-site["y"])**2 > 33**2
        for lookout in world["lookouts"]:
            a, b = lookout["site"]
            allowed &= (x-a)**2 + (z-b)**2 > 13**2
        for building in world["buildings"]:
            a, _, b = building["at"]
            allowed &= rectangle_distance(x, z, (a, b), building["width"], building["depth"], building["yaw"]) > 2
            access = np.array(building["access"]["points"])
            allowed &= ((x[:, None]-access[:, 0])**2 + (z[:, None]-access[:, 2])**2).min(axis=1) > 3.1**2
        before = len(entries)
        entries.extend([kind, round(float(a), 3), round(float(h), 3), round(float(b), 3), round(yaw, 2), round(s, 3)]
                       for (kind, a, b, yaw, s), h, ok in zip(samples, y, allowed) if ok)
        patches.append({"name": habitat["name"], "kind": habitat["kind"], "count": len(entries) - before})
    for key, x, z, yaw in config["covers"]:
        entries.append([key, x, round(float(sampled_height(x, z)), 3), z, yaw, 1.0])
    world["tactical"] = {"props": entries, "visualConcealment": FOLIAGE, "coverClasses": PHYSICAL,
                         "collisionBoxes": BOXES, "patches": patches, "views": config["views"]}


def export_tactical(directory, world):
    from assets import export
    from tactical_assets import model

    for key in FOLIAGE.keys() | BOXES.keys():
        file = f"{key}.glb"
        export(model(key), directory / file, patterns=False)
        world["assets"][key] = {"filename": file}
