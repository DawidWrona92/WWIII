"""Ecological placement and classification for the tactical review layer."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from access import rectangle_distance
from dressing import VEHICLE_BOXES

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
    "hatchback": "partial", "woodpile": "partial", "fence": "partial", "timber_trailer": "partial",
    "branch_pile": "partial", "spill_crate": "partial", "hay_stack": "partial",
}
BOXES = {"concrete_kerb": [3.15, 0.95, 0.64], "fallenwood": [0.58, 0.56, 6.4]}
# Footprint of one piece along its run (metres) and whether its long axis is local X or Z.
PIECES = {
    "stonewall": (4.0, "x"), "fence": (4.0, "x"), "concrete_kerb": (3.15, "x"),
    "logs": (4.4, "z"), "fallenwood": (6.4, "z"), "woodpile": (1.7, "x"), "pallets": (1.25, "x"),
    "branch_pile": (3.0, "x"), "timber_trailer": (3.2, "z"), "spill_crate": (1.0, "x"),
}
# Footprint depth across the run (metres), used for the seating test.
DEPTH = {"stonewall": 0.52, "fence": 0.18, "concrete_kerb": 0.64, "logs": 2.56, "fallenwood": 0.58,
         "woodpile": 0.9, "pallets": 0.8, "branch_pile": 1.6, "timber_trailer": 1.6, "spill_crate": 1.0}
MAX_TWIST_M = 0.08  # a planar seat leaves at most this gap under any corner
# Ground classes that never carry built cover: gravel, asphalt, water and the dirt track itself.
NO_COVER_SURFACES = [3, 4, 7, 8, 10]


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


def _yaw(kind, tangent):
    tx, tz = tangent
    if PIECES.get(kind, (0, "x"))[1] == "z" or kind.startswith("vehicle__"):
        return float(np.degrees(np.arctan2(tx, tz)))
    return float(np.degrees(np.arctan2(-tz, tx)))


def _route(world, ends):
    a, b = ends
    for route in world["routes"]:
        if (route["from"], route["to"]) in ((a, b), (b, a)):
            points = np.asarray(route["points"], dtype=float)[:, [0, 2]]
            return points if route["from"] == a else points[::-1]
    raise KeyError(f"No route {a} -> {b}")


def _frame(points, along):
    """Position and unit tangent at chain distance `along` (negative counts from the end)."""
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    chain = np.r_[0, np.cumsum(lengths)]
    along = np.asarray(along, dtype=float)
    along = np.where(along < 0, chain[-1] + along, along)
    i = np.clip(np.searchsorted(chain, along, side="right") - 1, 0, len(lengths) - 1)
    tangent = (points[i + 1] - points[i]) / lengths[i, None]
    return points[i] + tangent * (along - chain[i])[..., None], tangent, chain[-1]


class Clearance:
    """Shared placement rules: off roads and lanes, clear of buildings, doors, landings and water."""

    def __init__(self, world, surfaces, road_distance, dimensions, occupied):
        self.world, self.surfaces, self.road_distance = world, surfaces, road_distance
        self.width, self.length = dimensions
        self.occupied = np.asarray(occupied, dtype=float).reshape(-1, 2)
        self.lanes = [np.asarray(lane["points"], dtype=float) for lane in world.get("propertyLanes", [])]

    def mask(self, x, z, road=2.6, building=2.0, keep=1.4, water=True):
        x, z = np.atleast_1d(np.asarray(x, dtype=float)), np.atleast_1d(np.asarray(z, dtype=float))
        world = self.world
        ok = (x > 3) & (x < self.width - 3) & (z > 3) & (z < self.length - 3)
        ok &= self.road_distance(x, z, world["routes"]) > road
        for lane in self.lanes:
            for a, b in zip(lane, lane[1:]):
                d = b - a
                t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
                ok &= np.hypot(x - a[0] - t * d[0], z - a[1] - t * d[1]) > road
        px = x.round().astype(int).clip(0, self.width)
        pz = z.round().astype(int).clip(0, self.length)
        if water:
            ok &= ~np.isin(self.surfaces[pz, px], NO_COVER_SURFACES)
        for site in world["map"]["sites"]:
            if site["landingEligible"]:
                ok &= (x - site["x"]) ** 2 + (z - site["y"]) ** 2 > 33 ** 2
        for lookout in world["lookouts"]:
            a, b = lookout["site"]
            ok &= (x - a) ** 2 + (z - b) ** 2 > 13 ** 2
        for item in world["buildings"]:
            a, _, b = item["at"]
            ok &= rectangle_distance(x, z, (a, b), item["width"], item["depth"], item["yaw"]) > building
            access = np.asarray(item["access"]["points"])
            ok &= ((x[:, None] - access[:, 0]) ** 2 + (z[:, None] - access[:, 2]) ** 2).min(axis=1) > 3.1 ** 2
        if len(self.occupied) and keep > 0:
            near = np.ones(len(x), dtype=bool)
            for i in range(len(x)):
                near[i] = (((self.occupied - (x[i], z[i])) ** 2).sum(axis=1) > keep ** 2).all()
            ok &= near
        return ok

    def take(self, x, z):
        self.occupied = np.vstack([self.occupied, [[x, z]]])


def _piece_points(kind, center, tangent):
    """Both ends and centre of a piece, for clearance tests over its full length."""
    half = PIECES.get(kind, (1.0, "x"))[0] / 2
    return np.array([center - tangent * half, center, center + tangent * half])


def _twist(kind, center, tangent, sampled_height):
    """Departure of the ground under a footprint from the plane through its corners."""
    if kind.startswith("vehicle__"):
        width, _, length = VEHICLE_BOXES[kind.split("__")[1]]
    else:
        length, width = PIECES.get(kind, (1.0, "x"))[0], DEPTH.get(kind, 1.0)
    normal = np.array([-tangent[1], tangent[0]])
    corners = [center + tangent * a * length / 2 + normal * b * width / 2 for a in (-1, 1) for b in (-1, 1)]
    h = [float(sampled_height(x, z)) for x, z in corners]
    return abs(h[0] + h[3] - h[1] - h[2]) / 4


# Footprints (local X, local Z) of the kinds Godot seats on the ground plane; keep in step with
# PROP_COLLISIONS and the collision boxes in waldpass.gd.
SEATED = {"hatchback": (1.7, 3.9), "fence": (4.0, 0.2), "logs": (2.56, 4.4), "pallets": (1.2, 0.8),
          "stonewall": (4.0, 0.52), "concrete_kerb": (3.15, 0.64), "fallenwood": (0.58, 6.4),
          "fence_broken": (2.78, 0.38), "timber_trailer": (1.6, 3.2), "woodpile": (2.0, 2.0),
          "ladder": (2.0, 2.0)}


MAX_SEAT_GRADE = {"vehicle": 0.25, "other": 0.45}  # wheels hold to 25%; walls, logs and stacks to 45%


def seat_gap(kind, x, z, yaw, sampled_height):
    """Seating error of a footprint as Godot seats it: the corner gap of the least-squares ground
    plane, plus any grade beyond what the object could rest on (a car does not park on a cliff)."""
    if kind.startswith("vehicle__"):
        sx, _, sz = VEHICLE_BOXES[kind.split("__")[1]]
    elif kind in SEATED:
        sx, sz = SEATED[kind]
    else:
        return 0.0
    a = np.radians(yaw)
    ux, uz = np.cos(a), -np.sin(a)      # local X in world XZ
    vx, vz = np.sin(a), np.cos(a)       # local Z in world XZ
    h = [float(sampled_height(x + i * sx / 2 * ux + j * sz / 2 * vx, z + i * sx / 2 * uz + j * sz / 2 * vz))
         for i in (-1, 1) for j in (-1, 1)]
    grade = np.hypot((h[2] + h[3] - h[0] - h[1]) / (2 * sx), (h[1] + h[3] - h[0] - h[2]) / (2 * sz))
    limit = MAX_SEAT_GRADE["vehicle" if kind.startswith("vehicle__") or kind == "hatchback" else "other"]
    return abs(h[0] + h[3] - h[1] - h[2]) / 4 + max(0.0, grade - limit)


def settle(rows, sampled_height, allowed=None, limit=0.07):
    """Nudge seated props (<= 6 m, <= 12 deg) to where the ground under them is planar and level
    enough for every wheel or wall end to touch it. Props that still cannot rest there are removed
    from `rows` (a gap in a fence, a car that was never parked on that slope) and returned."""
    offsets = [(0, 0, 0)] + [(r * np.cos(t), r * np.sin(t), dy) for r in (0.8, 1.6, 2.5, 4.0, 6.0)
                             for t in np.linspace(0, 2 * np.pi, 12, endpoint=False) for dy in (0, -6, 6, -12, 12)]
    unsettled = []
    for row in rows:
        kind, x, _, z, yaw = row[:5]
        if seat_gap(kind, x, z, yaw, sampled_height) <= limit:
            continue
        reach = offsets + ([(r * np.cos(t), r * np.sin(t), dy) for r in (8.0, 11.0, 15.0)
                            for t in np.linspace(0, 2 * np.pi, 16, endpoint=False) for dy in (0, -20, 20)]
                           if kind.startswith("vehicle__") else [])
        options = [o for o in reach if allowed is None or allowed(x + o[0], z + o[1])] or [(0, 0, 0)]
        best = min(options, key=lambda o: seat_gap(kind, x + o[0], z + o[1], yaw + o[2], sampled_height)
                   + 0.01 * np.hypot(o[0], o[1]))
        nx, nz, nyaw = x + best[0], z + best[1], yaw + best[2]
        row[1], row[2], row[3], row[4] = round(nx, 2), round(float(sampled_height(nx, nz)), 3), round(nz, 2), round(nyaw, 1)
        if seat_gap(kind, nx, nz, nyaw, sampled_height) > limit:
            unsettled.append(row[:5])
    rows[:] = [row for row in rows if row[:5] not in unsettled]
    return unsettled


def settle_rules(world, out, road_distance, dimensions):
    """A nudged prop may not move onto a carriageway, into a building or across a doorway."""
    with Image.open(out / "surface-index.png") as img:
        clear = Clearance(world, np.asarray(img), road_distance, dimensions, [])
    return lambda x, z: bool(clear.mask(x, z, road=0.5, building=0.8, keep=0, water=False)[0])


def _place_run(entries, clear, kind, center, tangent, sampled_height, **rules):
    ends = _piece_points(kind, center, tangent)
    if not clear.mask(ends[:, 0], ends[:, 1], **rules).all():
        return False
    if _twist(kind, center, tangent, sampled_height) > MAX_TWIST_M:
        return False
    if seat_gap(kind, float(center[0]), float(center[1]), _yaw(kind, tangent), sampled_height) > MAX_TWIST_M:
        return False
    x, z = float(center[0]), float(center[1])
    entries.append([kind, round(x, 2), round(float(sampled_height(x, z)), 3), round(z, 2),
                    round(_yaw(kind, tangent), 1), 1.0])
    clear.take(x, z)
    return True


def _cover_chains(config, world, clear, sampled_height):
    """Runs of cover beside approach roads: each run is a few pieces laid end to end on the verge,
    alternating sides so a squad can bound from one run to the next."""
    entries, shrubs, report = [], [], []
    for chain in config.get("chains", []):
        points = _route(world, chain["route"])
        _, _, total = _frame(points, 0.0)
        start = chain.get("from_m", 0.0)
        end = total + chain["to_m"] if chain.get("to_m", 0) <= 0 else chain["to_m"]
        pattern = chain["pattern"]
        sides = chain.get("sides", [1, -1])
        placed = 0
        runs = 0
        for k, along in enumerate(np.arange(start, end, chain["every"])):
            run = pattern[k % len(pattern)]
            side = sides[k % len(sides)]
            if run[0] == "shrubs":
                _, length = run
                base, tangent, _ = _frame(points, np.array([along, min(along + length, end)]))
                normal = np.array([-tangent[0][1], tangent[0][0]]) * side
                line = base + normal * (chain["offset"] + 1.5)
                ok = clear.mask(line[:, 0], line[:, 1], keep=0)
                if ok.all():
                    shrubs.append({"name": f"{chain['name']} {k}", "kind": "hedge",
                                   "line": line.round(2).tolist(), "width": 5})
                    runs += 1
                continue
            kind, count = run
            size = PIECES[kind][0]
            done = 0
            for i in range(count):
                position, tangent, _ = _frame(points, along + (i + 0.5) * size * 1.02)
                normal = np.array([-tangent[1], tangent[0]]) * side
                # Shift outward until the whole piece clears the carriageway and its verge.
                for extra in (0.0, 1.5, 3.0):
                    if _place_run(entries, clear, kind, position + normal * (chain["offset"] + extra),
                                  tangent, sampled_height):
                        done += 1
                        break
            placed += done
            runs += done > 0
            if done and chain.get("hedge_behind"):
                # A strip of scrub behind each built run: concealment that leads the eye along the cover.
                base, tangent, _ = _frame(points, np.array([along, along + count * size]))
                normal = np.array([-tangent[0][1], tangent[0][0]]) * side
                line = base + normal * (chain["offset"] + 3.2)
                if clear.mask(line[:, 0], line[:, 1], keep=0).all():
                    shrubs.append({"name": f"{chain['name']} {k}", "kind": "hedge",
                                   "line": line.round(2).tolist(), "width": 4})
        middle, heading, _ = _frame(points, (start + end) / 2)
        report.append({"name": chain["name"], "runs": runs, "pieces": placed,
                       "view": _oblique(f"lancuch-{len(report) + 1}", chain["name"], middle, heading,
                                        back=60, side=18, lift=20)})
    return entries, shrubs, report


def _hull(points):
    points = sorted(map(tuple, points))

    def turn(o, a, b):                   # z of the 2D cross (a - o) x (b - o); NumPy 2.5 no longer crosses 2D vectors
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and turn(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out
    lower, upper = half(points), half(points[::-1])
    return np.asarray(lower[:-1] + upper[:-1])


def _yards(config, world, clear, sampled_height):
    """Enclose each farmstead or depot yard; gaps open where lanes, roads or doors cross the line."""
    entries, report = [], []
    for yard in config.get("yards", []):
        if "site" in yard:
            # Perimeter of a landing or staging area: a broken ring just outside the clear landing disc.
            site = next(s for s in world["map"]["sites"] if s["id"] == yard["site"])
            cx, cz = site["x"], site["y"]
            members = []
            longest = max(PIECES[k][0] for k in yard.get("pattern", [yard["kind"]]) if k)
            angles = np.linspace(0, 2 * np.pi, max(12, int(2 * np.pi * yard["radius"] / (longest * 1.08))), endpoint=False)
            hull = np.c_[cx + yard["radius"] * np.cos(angles), cz + yard["radius"] * np.sin(angles)]
        else:
            cx, cz = yard["center"]
            members = [b for b in world["buildings"]
                       if (b["at"][0] - cx) ** 2 + (b["at"][2] - cz) ** 2 < yard["radius"] ** 2]
            if not members:
                raise ValueError(f"Yard {yard['name']} encloses no building")
            margin = yard.get("margin", 7.0)
            ring = [np.asarray(corner) + margin * np.array([np.cos(a), np.sin(a)])
                    for b in members for corner in b["footprint"] for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
            hull = _hull(ring)
        loop = np.vstack([hull, hull[:1]])
        kind = yard.get("kind", "fence")
        size = max(PIECES[k][0] for k in yard.get("pattern", [kind]) if k)
        pieces = 0
        gaps = 0
        pattern = yard.get("pattern", [kind])
        slot = 0
        for a, b in zip(loop, loop[1:]):
            span = np.linalg.norm(b - a)
            tangent = (b - a) / span
            for i in range(int(span // size)):
                slot += 1
                kind = pattern[slot % len(pattern)]
                if kind is None:
                    continue
                center = a + tangent * (i + 0.5) * span / int(span // size)
                if _place_run(entries, clear, kind, center, tangent, sampled_height, road=2.2, building=1.0, keep=1.2):
                    pieces += 1
                else:
                    gaps += 1
        stores = 0
        for kind, count in yard.get("stores", []):
            done = 0
            for b in members:
                if done >= count:
                    break
                corners = np.asarray(b["footprint"])
                centre = corners.mean(axis=0)
                for edge in range(4):
                    if done >= count:
                        break
                    p, q = corners[edge], corners[(edge + 1) % 4]
                    tangent = (q - p) / np.linalg.norm(q - p)
                    outward = (p + q) / 2 - centre
                    outward /= np.linalg.norm(outward)
                    spot = (p + q) / 2 + outward * 1.6 + tangent * (0.25 * np.linalg.norm(q - p))
                    if _place_run(entries, clear, kind, spot, tangent, sampled_height, road=2.2, building=0.6, keep=1.2):
                        done += 1
            stores += done
        middle = (np.mean([np.asarray(b["footprint"]).mean(axis=0) for b in members], axis=0)
                  if members else np.array([cx, cz]))
        report.append({"view": _oblique(f"obejscie-{len(report) + 1}", yard["name"], middle, np.array([0.6, 0.8]),
                                        back=70, side=25, lift=34),
                       "name": yard["name"], "buildings": len(members), "fence_pieces": pieces,
                       "gates_and_gaps": gaps, "stores": stores})
    return entries, report


def _oblique(file, name, center, tangent, back=42.0, side=24.0, lift=17.0):
    """Camera behind and beside a spot, lifted to RTS height, looking at its centre."""
    normal = np.array([-tangent[1], tangent[0]])
    eye = center - tangent * back + normal * side
    return [file, name, round(float(eye[0]), 1), round(float(eye[1]), 1),
            round(float(center[0]), 1), round(float(center[1]), 1), lift]


def _scenes(config, world, clear, sampled_height):
    """RTS-scale stories anchored on a route: each item sits at (along, lateral) from the anchor."""
    entries, report = [], []
    for index, scene in enumerate(config.get("scenes", [])):
        points = _route(world, scene["route"])
        anchor, heading, _ = _frame(points, scene["at_m"] + 10)
        scene["view"] = _oblique(f"scena-{index + 1}", scene["name"], anchor, heading)
        placed, skipped = 0, []
        for kind, along, lateral, turn in scene["items"]:
            position, tangent, _ = _frame(points, scene["at_m"] + along)
            normal = np.array([-tangent[1], tangent[0]])
            center = position + normal * lateral
            heading = np.array([np.cos(np.radians(turn)), np.sin(np.radians(turn))])
            direction = tangent * heading[0] + normal * heading[1]
            rules = {"road": scene.get("road", 2.0), "building": 1.0, "keep": 1.0,
                     "water": scene.get("surfaces", True)}
            if kind.startswith("vehicle__"):
                rules["keep"] = 2.0
            if _place_run(entries, clear, kind, center, direction, sampled_height, **rules):
                placed += 1
            else:
                skipped.append(kind)
        report.append({"name": scene["name"], "placed": placed, "skipped": skipped, "view": scene["view"]})
    return entries, report


def scene_kinds():
    return {item[0] for scene in spec().get("scenes", []) for item in scene["items"]}


def _foliage(world, out, sampled_height, road_distance, dimensions, config, habitats):
    rng = np.random.default_rng(451985)
    entries = []
    patches = []
    with Image.open(out / "surface-index.png") as img:
        surfaces = np.asarray(img)
    width, length = dimensions
    for habitat in habitats:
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
    return entries, patches


def _layout(world, out, sampled_height, road_distance, dimensions, config):
    """Chains, yards and scenes: built cover placed by rules, not hand-typed coordinates."""
    with Image.open(out / "surface-index.png") as img:
        surfaces = np.asarray(img)
    solid = ("tree", "fence", "stonewall", "logs", "woodpile", "pallets", "vehicle__", "barrels",
             "outcrop", "scree", "concrete_kerb", "fallenwood", "hatchback", "timber_trailer")
    base = [row for row in world["props"] if row[0].startswith(solid)]
    base += [row for group in world.get("dressing", {}).values() for row in group["props"]]
    occupied = [(row[1], row[3]) for row in base] + [(x, z) for _, x, z, _ in config["covers"]]
    clear = Clearance(world, surfaces, road_distance, dimensions, occupied)
    # Scenes first: authored stories get their ground before the rule-based fill.
    scenes, scene_report = _scenes(config, world, clear, sampled_height)
    yards, yard_report = _yards(config, world, clear, sampled_height)
    chains, shrubs, chain_report = _cover_chains(config, world, clear, sampled_height)
    return scenes + yards + chains, shrubs, {"scenes": scene_report, "yards": yard_report, "chains": chain_report}


def export_tactical(directory, world):
    from assets import export
    from dressing import export_kind
    from tactical_assets import model

    for key in FOLIAGE.keys() | BOXES.keys():
        file = f"{key}.glb"
        export(model(key), directory / file, patterns=False)
        world["assets"][key] = {"filename": file}
    # Scene props reuse the dressing kits; export only kinds the base bake did not already ship.
    for key in sorted({row[0] for row in world["tactical"]["props"]} - world["assets"].keys()):
        export_kind(directory, world, key)


def bake_tactical(world, out, sampled_height, road_distance, dimensions):
    config = spec()
    # Seat earlier placements first so the rule-based fill keeps clear of where they end up.
    allowed = settle_rules(world, out, road_distance, dimensions)
    unsettled = settle(world["props"], sampled_height, allowed)
    for group in world.get("dressing", {}).values():
        unsettled += settle(group["props"], sampled_height, allowed)
    built, shrubs, report = _layout(world, out, sampled_height, road_distance, dimensions, config)
    entries, patches = _foliage(world, out, sampled_height, road_distance, dimensions, config,
                                config["habitats"] + shrubs)
    boxes = dict(BOXES)
    for kind in scene_kinds():
        if kind.startswith("vehicle__"):
            boxes[kind] = VEHICLE_BOXES[kind.split("__")[1]]
    report["removed_unseatable"] = unsettled
    used = {row[0] for row in world["props"]} | {b["asset"] for b in world["buildings"]}
    used |= {row[0] for group in world.get("dressing", {}).values() for row in group["props"]}
    used |= {row[0] for row in entries + built}
    world["assets"] = {k: v for k, v in world["assets"].items() if k in used or k in FOLIAGE or k in BOXES}
    world["tactical"] = {"props": entries + built, "visualConcealment": FOLIAGE, "coverClasses": PHYSICAL,
                         "collisionBoxes": boxes, "patches": patches,
                         "views": config["views"] + [row["view"] for part in ("scenes", "yards", "chains")
                                                     for row in report[part]],
                         "layout": report}
