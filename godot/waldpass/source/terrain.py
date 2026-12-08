"""Full-scale terrain authoring for Waldpass. Coordinate convention: game Y → Godot +Z."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT.parents[1] / "simulation/design/maps/waldpass.json"
LAYOUT = Path(__file__).with_name("layout.json")


def load_inputs():
    return json.loads(CONTRACT.read_text()), json.loads(LAYOUT.read_text())


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def grid(contract, cell):
    size = contract["dimensions"]
    return np.meshgrid(np.arange(0, size["widthM"] + cell, cell),
                       np.arange(0, size["heightM"] + cell, cell))


def relief(x, z):
    # The east–west saddle drains to both borders. The north is a connected limestone
    # massif, with angled ribs and erosion gullies running down towards the road.
    saddle = 612 + 154 * np.exp(-((x - 1540) / 850) ** 2)
    spine = 230 + 48 * np.sin(x / 430) - 30 * np.cos(x / 210)
    north = (243 + 52 * np.sin(x / 720)) * np.exp(-((z - spine) / 396) ** 2)
    south = 47 * np.exp(-((z - 1820 - 85 * np.sin(x / 370)) / 333) ** 2)
    shoulder = 46 * np.exp(-((x - 710) / 400) ** 2 - ((z - 1660) / 365) ** 2)
    apron = -66 * np.exp(-((x - 1690) / 580) ** 2 - ((z - 1500) / 440) ** 2)
    # Asymmetric catchments. Each headcut bends and tapers independently as its
    # drainage disperses at the foot of the scarp. Two gullies branch upstream.
    gullies = np.zeros(x.shape)
    for begin, end, head, mouth, width, deep, bend in (
        (320, 715, 285, 425, 49, 25, -31),
        (189, 698, 710, 836, 35, 41, 58),
        (370, 695, 1130, 1000, 62, 33, -29),
        (235, 795, 1320, 1510, 47, 48, 82),
        (390, 769, 1740, 1519, 29, 22, 38),
        (150, 742, 1960, 2034, 55, 39, -113),
        (280, 620, 2330, 2390, 72, 26, 44),
        (304, 845, 2720, 2570, 47, 42, -55),
        (195, 608, 2948, 3085, 58, 24, 21),
    ):
        t = np.clip((z - begin) / (end - begin), 0, 1)
        channel = head + (mouth - head) * t + bend * np.sin(np.pi * t)
        envelope = smoothstep(t / 0.30) * (1 - smoothstep((t - 0.44) / 0.56))
        reach = width * (0.53 + 0.78 * t)
        gullies -= deep * envelope * np.exp(-((x - channel) / reach) ** 2)
    bedding = 9 * np.sin((z + 0.18 * x + 24 * np.sin(x / 198)) / 22) * np.exp(-((z - spine) / 149) ** 2)
    gravel_fans = 13 * np.exp(-((z - 703 - 48 * np.cos(x / 198)) / 128) ** 2) * np.sin(x / 128 + z / 193) ** 2
    grain = 3.2 * np.sin(x / 39 + z / 48) * np.sin(z / 25 - x / 98)
    return saddle + north + south + shoulder + apron + gullies + bedding + grain + gravel_fans



def route_specs(contract, layout):
    sites = {s["id"]: s for s in contract["sites"]}
    for edge, bends in zip(contract["routes"], layout["routeBendsM"], strict=True):
        a, b = [sites[edge[key]] for key in ("from", "to")]
        start = np.array([a["x"], a["y"]], dtype=float)
        finish = np.array([b["x"], b["y"]], dtype=float)
        delta = finish - start
        length = np.linalg.norm(delta)
        normal = np.array([-delta[1], delta[0]]) / length
        # Cubic curve with hand-authored lateral controls; densely sampled before grading.
        t = np.linspace(0, 1, int(length / 6) + 2)
        offset = 3 * t * (1 - t) * ((1 - t) * bends[0] + t * bends[1])
        points = start + t[:, None] * delta + offset[:, None] * normal
        chainage = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        grade_run = chainage[-1] - 48
        progress = smoothstep((chainage - 24) / grade_run)
        elevations = a["elevationM"] + (b["elevationM"] - a["elevationM"]) * progress
        surface = layout["surfaces"][edge["surface"]]
        yield {**edge, **surface, "points": np.column_stack((points[:, 0], elevations, points[:, 1])).round(5).tolist(),
               "geometryLengthM": round(float(chainage[-1]), 2),
               "maxAxisGrade": round(float(np.max(np.abs(np.diff(elevations) / np.diff(chainage)))), 4)}


def distance_field(x, z, points, reach):
    """Distance to a polyline and interpolated Y of the nearest segment."""
    distances = np.full(x.shape, np.inf)
    elevations = np.zeros(x.shape)
    for a, b in zip(points, points[1:]):
        if x.ndim == 2:
            columns = np.flatnonzero((x[0] >= min(a[0], b[0]) - reach) & (x[0] <= max(a[0], b[0]) + reach))
            rows = np.flatnonzero((z[:, 0] >= min(a[2], b[2]) - reach) & (z[:, 0] <= max(a[2], b[2]) + reach))
            if not len(columns) or not len(rows):
                continue
            region = np.s_[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
        else:
            region = np.s_[:]
        dx, dz = b[0] - a[0], b[2] - a[2]
        px, pz = x[region] - a[0], z[region] - a[2]
        t = np.clip((px * dx + pz * dz) / (dx * dx + dz * dz), 0, 1)
        squared = (px - t * dx) ** 2 + (pz - t * dz) ** 2
        closer = squared < distances[region]
        distances[region][closer] = squared[closer]
        elevations[region][closer] = (a[1] + t * (b[1] - a[1]))[closer]
    return np.sqrt(distances), elevations


def grade_terrain(contract, layout, routes):
    x, z = grid(contract, layout["cellM"])
    heights = relief(x, z)
    for site in contract["sites"]:
        d = np.hypot(x - site["x"], z - site["y"])
        level_radius = 25 if site["id"] == "wp-north-ridge" else (42 if site["landingEligible"] else 23)
        influence = 1 - smoothstep((d - level_radius) / (site["radiusM"] * 0.82))
        heights += (site["elevationM"] - heights) * influence

    nearest = np.full(x.shape, np.inf)
    road_mask = np.zeros(x.shape)
    route_height = np.zeros(x.shape)
    shoulder_weights = np.zeros(x.shape)
    shoulder_height = np.zeros(x.shape)
    cut_envelope = np.full(x.shape, np.inf)
    for route in routes:
        width, shoulder = route["widthM"], route["gradeShoulderM"]
        reach = width + shoulder * 2.8
        cut_reach = 225.0 if route["vehiclePassable"] else 145.0
        distance, elevation = distance_field(x, z, route["points"], max(reach, cut_reach))
        # A graded verge rises gently away from the carriageway. Blend it
        # back into the hillside as the existing terrain converges with it.
        cross_grade = 0.32 if route["vehiclePassable"] else 0.48
        available = np.maximum(0, distance - width * 0.6 - layout["cellM"])
        verge_level = elevation + cross_grade * available + 0.0014 * available ** 2
        fade = 1 - smoothstep((distance - cut_reach * 0.55) / (cut_reach * 0.45))
        excess = np.maximum(0, heights - verge_level)
        graded_cut = np.where((excess > 0) & (fade > 0), heights - excess * fade, np.inf)
        cut_envelope = np.minimum(cut_envelope, graded_cut)
        normalized = np.maximum(0, distance - width * 0.6 - layout["cellM"]) / shoulder
        closer = normalized < nearest
        nearest[closer] = normalized[closer]
        route_height[closer] = elevation[closer]
        # Broad cut-and-fill shoulders are limited to places requiring a large
        # vertical correction. Blending with distance avoids terrace-shaped walls.
        cut = np.abs(elevation - heights)
        earthwork = 0.72 * smoothstep((cut - 9) / 48) * (1 - smoothstep(distance / reach))
        stronger = earthwork > shoulder_weights
        shoulder_weights[stronger] = earthwork[stronger]
        shoulder_height[stronger] = elevation[stronger]
        road_mask = np.maximum(road_mask, 1 - smoothstep((distance - width / 2) / 13))
    influence = 1 - smoothstep(nearest)
    heights += shoulder_weights * (1 - influence) * (shoulder_height - heights)
    # Pad the match anchors and the driveable surfaces independently of the
    # surrounding shaping. A nearby verge cannot lower another route bed.
    protection = np.ones(x.shape)
    for site in contract["sites"]:
        radius = 30 if site["landingEligible"] else 9
        distance = np.hypot(x - site["x"], z - site["y"])
        protection *= smoothstep((distance - radius) / 18)
    heights -= np.maximum(0, heights - cut_envelope) * protection
    heights += influence * (route_height - heights)
    return heights, road_mask


def forest_cover(x, z, layout):
    cover = np.zeros(np.shape(x))
    for stand in layout["forestStands"]:
        angle = np.radians(stand["rotation"])
        u, v = x - stand["center"][0], z - stand["center"][1]
        a = (u * np.cos(angle) - v * np.sin(angle)) / stand["radius"][0]
        b = (u * np.sin(angle) + v * np.cos(angle)) / stand["radius"][1]
        edge = np.hypot(a, b) + 0.10 * np.sin(x / 45 + z / 68) * np.cos(z / 51)
        cover = np.maximum(cover, stand["density"] * (1 - smoothstep((edge - 0.67) / 0.42)))
    for clearing in layout["clearings"]:
        d = np.hypot(x - clearing["center"][0], z - clearing["center"][1])
        cover *= smoothstep((d - clearing["radius"]) / 22)
    return cover


def heightmap_png(heights, limits, target):
    low, high = limits
    scaled = (heights - low) / (high - low)
    if np.min(scaled) < 0 or np.max(scaled) > 1:
        raise ValueError(f"Terrain elevation outside PNG range: {heights.min():.2f}–{heights.max():.2f} m")
    Image.fromarray(np.rint(scaled * 65535).astype(np.uint16)).save(target)


def map_layers(out, contract, layout, heights, routes, forests, road_mask):
    dz, dx = np.gradient(heights, layout["cellM"])
    shadow = np.clip((dx + dz) * 0.51, -0.22, 0.22)
    base = np.array([123, 132, 93]) + (heights[..., None] - 700) * [0.09, 0.06, 0.13]
    base = (1 - forests[..., None] * 0.72) * base + forests[..., None] * 0.72 * [49, 77, 60]
    topo = np.clip(base * (1 + shadow[..., None]), 0, 255)
    contours = np.mod(heights, 25) < (np.hypot(dx, dz) * layout["cellM"] + 0.22)
    topo[contours] *= 0.72
    topo = Image.fromarray(topo.astype(np.uint8))
    topo.save(out / "topography.png")

    def layer(filename, sites=False, ground=None):
        image = topo.copy() if ground is None else ground
        draw = ImageDraw.Draw(image)
        scale = layout["cellM"]
        for route in routes:
            coords = [(p[0] / scale, p[2] / scale) for p in route["points"]]
            draw.line(coords, fill=route["mapColor"], width=2)
        if sites:
            for site in contract["sites"]:
                x, z, r = (site[k] / scale for k in ("x", "y", "radiusM"))
                draw.ellipse((x - r, z - r, x + r, z + r), outline="#f2d5a5", width=1)
                draw.text((x + 5, z - 7), site["id"].removeprefix("wp-"), fill="white", stroke_width=2, stroke_fill="#333a31")
        image.save(out / filename)

    layer("roads.png")
    layer("sectors.png", sites=True)
    colors = np.array([24, 35, 29]) + forests[..., None] * [83, 158, 70]
    Image.fromarray(colors.astype(np.uint8)).save(out / "forest-stands.png")
    walkable = np.degrees(np.arctan(np.hypot(dx, dz))) <= 32
    colors = np.where(walkable[..., None], [80, 107, 81], [116, 68, 51])
    colors = np.where((road_mask > 0.85)[..., None], [182, 170, 123], colors)
    layer("navigation-grade.png", True, Image.fromarray(colors.astype(np.uint8)))
