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


def _hash2(ix, iz):
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263) ^ 198509
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def _value_noise(x, z):
    ix = np.floor(x).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fz = z - iz
    ux = fx * fx * (3.0 - 2.0 * fx)
    uz = fz * fz * (3.0 - 2.0 * fz)
    a = _hash2(ix, iz)
    b = _hash2(ix + 1, iz)
    c = _hash2(ix, iz + 1)
    d = _hash2(ix + 1, iz + 1)
    return a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz


def _fbm(x, z, octaves=4):
    total = np.zeros_like(x, dtype=float)
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for _ in range(octaves):
        total += amp * (_value_noise(x * freq, z * freq) * 2.0 - 1.0)
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return total / norm


def relief(x, z):
    # East-west alpine pass (2000 x 1300 m) draining to both borders, framed by a
    # limestone massif to the north and forested foothills to the south.
    saddle = 612.0 + 150.0 * np.exp(-((x - 980.0) / 560.0) ** 2)
    spine = 148.0 + 30.0 * np.sin(x / 280.0) - 18.0 * np.cos(x / 145.0)
    north = (232.0 + 44.0 * np.sin(x / 460.0)) * np.exp(-((z - spine) / 265.0) ** 2)
    south = 46.0 * np.exp(-((z - 1185.0 - 52.0 * np.sin(x / 255.0)) / 245.0) ** 2)
    shoulder = 32.0 * np.exp(-((x - 440.0) / 280.0) ** 2 - ((z - 1060.0) / 260.0) ** 2)
    apron = -42.0 * np.exp(-((x - 1060.0) / 380.0) ** 2 - ((z - 980.0) / 300.0) ** 2)
    # Asymmetric karst gullies running down from the northern scarp into the valley.
    gullies = np.zeros(x.shape)
    for begin, end, head, mouth, width, deep, bend in (
        (190, 460, 210, 290, 38, 22, -22),
        (125, 450, 455, 535, 30, 32, 36),
        (220, 455, 710, 640, 44, 26, -20),
        (150, 505, 830, 945, 38, 36, 48),
        (235, 495, 1110, 975, 26, 18, 24),
        (110, 480, 1255, 1295, 42, 31, -64),
        (185, 440, 1660, 1590, 40, 28, -32),
    ):
        t = np.clip((z - begin) / (end - begin), 0, 1)
        channel = head + (mouth - head) * t + bend * np.sin(np.pi * t)
        envelope = smoothstep(t / 0.30) * (1 - smoothstep((t - 0.44) / 0.56))
        reach = width * (0.55 + 0.78 * t)
        gullies -= deep * envelope * np.exp(-((x - channel) / reach) ** 2)
    # Multi-octave fBM natural relief + ridged karst strata (no regular sin*sin waffle).
    karst = 11.0 * (1.0 - np.abs(_fbm(x / 115.0 + 0.14 * z / 115.0, z / 85.0, 3))) * np.exp(-((z - spine) / 170.0) ** 2)
    undulation = 16.0 * _fbm(x / 210.0, z / 210.0, 4) + 3.2 * _fbm(x / 52.0, z / 52.0, 3)
    return saddle + north + south + shoulder + apron + gullies + karst + undulation


def base_ground(x, z, contract):
    heights = relief(x, z)
    village = next(site for site in contract["sites"] if site["id"] == "wp-pass-village")
    bench = np.hypot((x - village["x"]) / 195, (z - village["y"]) / 145)
    terrace = village["elevationM"] + np.clip((x - village["x"]) * 0.005, -1.8, 1.8)
    # Gentle valley bench with room for parcels on both sides of Passstraße.
    heights += (terrace - heights) * (1 - smoothstep((bench - 0.76) / 1.05))
    # Soft natural farmstead benches for flank hamlets (Riedhof west, Sattelhof east).
    for hx, hz, rx, rz in ((520.0, 792.0, 62.0, 48.0), (1625.0, 678.0, 62.0, 48.0)):
        h_ref = float(relief(np.array([hx]), np.array([hz]))[0])
        hb = np.hypot((x - hx) / rx, (z - hz) / rz)
        heights += (h_ref - heights) * (1 - smoothstep((hb - 0.65) / 0.85)) * 0.88
    for site in contract["sites"]:
        d = np.hypot(x - site["x"], z - site["y"])
        # Flat 28 m pad covers +/-18 m helicopter LZ corners (25.46 m diagonal); 12 m minimum ensures 2x2 grid exactness.
        level_radius = 12 if site.get("local") else (28 if site["landingEligible"] else 14)
        blend_span = max(site["radiusM"] * 1.45, 95.0) if not site.get("local") else 42.0
        influence = 1 - smoothstep((d - level_radius) / blend_span)
        heights += (site["elevationM"] - heights) * influence
    return heights


def align_profile(points, chainage, a, b, edge, contract):
    natural = base_ground(points[:, 0], points[:, 1], contract)
    target = np.convolve(np.pad(natural, 5, mode="edge"), np.hanning(11) / 5, mode="valid")
    # Keep a nearly level forecourt at the village and level runouts at the
    # other gameplay anchors. Fit the intervening profile to the terrain.
    length = chainage[-1]
    def _runout(site):
        if site.get("local"):
            return 12
        if site["id"] == "wp-pass-village":
            return 165 if length > 520 else 105
        return 36 if site["landingEligible"] else 22
    run_a, run_b = _runout(a), _runout(b)
    # Short field connections still need a variable grade between the flat ends.
    if run_a + run_b > length * 0.60:
        factor = length * 0.60 / (run_a + run_b)
        run_a *= factor
        run_b *= factor
    start, finish = a["elevationM"], b["elevationM"]
    travel = np.clip(chainage - run_a, 0, length - run_a - run_b)
    remaining = length - run_a - run_b - travel
    grade = 0.19 if edge["vehiclePassable"] else 0.45
    margin = 1.08 if edge["vehiclePassable"] else 1.03
    grade = max(grade, abs(start - finish) / max(1.0, length - run_a - run_b) * margin)
    lower = np.maximum(start - travel * grade, finish - remaining * grade)
    upper = np.minimum(start + travel * grade, finish + remaining * grade)
    axis = np.clip(target, lower, upper)
    # A two-sided grade envelope gives a continuous profile at every crossing
    # of the terrain-fitting target and the constraints from either end.
    ds = np.diff(chainage)
    for i, step in enumerate(ds, start=1):
        axis[i] = np.clip(axis[i], axis[i - 1] - grade * step, axis[i - 1] + grade * step)
    for i in range(len(ds) - 1, -1, -1):
        axis[i] = np.clip(axis[i], axis[i + 1] - grade * ds[i], axis[i + 1] + grade * ds[i])
    axis = np.convolve(np.pad(axis, 3, mode="edge"), np.hanning(7) / 3, mode="valid")
    axis[0], axis[-1] = start, finish
    return axis


def approach_junction(points, reverse):
    """Blend a side road into a transverse approach to the through street."""
    path = points[::-1].copy() if reverse else points.copy()
    chainage = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    join = int(np.searchsorted(chainage, 95))
    start, end = path[0], path[join]
    separation = chainage[join]
    bearing = np.sign(end[1] - start[1])
    start_derivative = np.array([0.0, bearing * separation * 0.77])
    end_derivative = path[join+1] - path[join-1]
    end_derivative *= separation / np.linalg.norm(end_derivative)
    u = (chainage[:join + 1] / separation)[:, None]
    path[:join + 1] = ((2*u**3 - 3*u**2 + 1) * start + (u**3 - 2*u**2 + u) * start_derivative
                       + (-2*u**3 + 3*u**2) * end + (u**3 - u**2) * end_derivative)
    return path[::-1] if reverse else path


def _catmull_rom(anchors, spacing=6.0):
    anchors = np.asarray(anchors, dtype=float)
    raw = []
    for i, (a, b) in enumerate(zip(anchors, anchors[1:])):
        p = anchors[max(0, i - 1)]
        q = anchors[min(len(anchors) - 1, i + 2)]
        steps = max(4, int(np.ceil(np.linalg.norm(b - a) / 2.0)))
        t = np.linspace(0.0, 1.0, steps, endpoint=False)[:, None]
        raw.extend(0.5 * (2 * a + (b - p) * t + (2 * p - 5 * a + 4 * b - q) * t * t + (-p + 3 * a - 3 * b + q) * t * t * t))
    raw.append(anchors[-1])
    raw = np.asarray(raw)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(raw, axis=0), axis=1))]
    n = max(2, int(round(s[-1] / spacing)))
    u = np.linspace(0.0, s[-1], n + 1)
    return np.column_stack((np.interp(u, s, raw[:, 0]), np.interp(u, s, raw[:, 1])))


def route_specs(contract, layout):
    sites = {s["id"]: s for s in contract["sites"]}
    curves = layout.get("routeCurves", {})
    for i, edge in enumerate(contract["routes"]):
        a, b = [sites[edge[key]] for key in ("from", "to")]
        start = np.array([a["x"], a["y"]], dtype=float)
        finish = np.array([b["x"], b["y"]], dtype=float)
        delta = finish - start
        length = np.linalg.norm(delta)
        key = f"{edge['from']}->{edge['to']}"
        if "via" in edge:
            knots = np.array([start, *(k[:2] for k in edge["via"]), finish])
            points = np.concatenate([
                np.linspace(u, v, max(1, int(np.ceil(np.linalg.norm(v-u) / 5))), endpoint=False)
                for u, v in zip(knots, knots[1:])] + [knots[-1:]])
        elif key in curves:
            anchors = [start, *[np.array(p, dtype=float) for p in curves[key]], finish]
            points = _catmull_rom(anchors, spacing=5.5)
            if a["id"] == "US:HOME" and b["id"] != "wp-pass-village":
                points = approach_junction(points, reverse=False)
            if b["id"] == "VDV:HOME" and a["id"] != "wp-pass-village":
                points = approach_junction(points, reverse=True)
        else:
            bends = layout["routeBendsM"][i]
            normal = np.array([-delta[1], delta[0]]) / length
            # Cubic curve with hand-authored lateral controls; densely sampled before grading.
            t = np.linspace(0, 1, int(length / 6) + 2)
            offset = 3 * t * (1 - t) * ((1 - t) * bends[0] + t * bends[1])
            points = start + t[:, None] * delta + offset[:, None] * normal
            if a["id"] == "US:HOME" and b["id"] != "wp-pass-village":
                points = approach_junction(points, reverse=False)
            if b["id"] == "VDV:HOME" and a["id"] != "wp-pass-village":
                points = approach_junction(points, reverse=True)
        chainage = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        elevations = align_profile(points, chainage, a, b, edge, contract)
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


DITCH = {"depthM": 0.55, "offsetM": 3.2, "halfWidthM": 4.0, "bottomHalfWidthM": 2.0, "junctionClearM": 12.0, "cellM": 4.0}


def ditch_centre(route):
    # Bilinear sampling reaches grid nodes up to one cell diagonal from the axis; the ditch
    # starts beyond that so the carriageway keeps its graded profile.
    return max(route["widthM"] / 2 + DITCH["offsetM"], DITCH["cellM"] * 2 ** 0.5 + DITCH["halfWidthM"])


def roadside_ditches(x, z, routes, cell=4.0):
    """Drainage ditches on both verges of vehicle roads: a shallow V at offsetM beyond the
    carriageway edge. Contract routes share carriageways, so the ditch follows the edge of
    their union; it reaches no carriageway, and trails and field paths cross it on a level
    culvert."""
    vehicle = [r for r in routes if r["vehiclePassable"] and r["surface"] in ("road", "dirt")]
    beyond = np.full(x.shape, np.inf)
    for route in vehicle:
        beyond = np.minimum(beyond, distance_field(x, z, route["points"], 30.0)[0] - ditch_centre(route))
    # A flat bottom one cell wide: a 4 m grid cannot carry a narrower V without aliasing it away.
    bank = DITCH["halfWidthM"] - DITCH["bottomHalfWidthM"]
    profile = np.clip((DITCH["halfWidthM"] - np.abs(beyond)) / bank, 0, 1)
    for other in routes:
        if other not in vehicle:
            od = distance_field(x, z, other["points"], 30.0)[0]
            profile *= smoothstep((od - other["widthM"] / 2 - DITCH["junctionClearM"]) / 6)
    return DITCH["depthM"] * profile


def ditch_lines(routes, depth_at, minimum=0.3, spacing=3.0):
    """Ditch centrelines kept where the graded ditch is still at least `minimum` deep; a verge
    already traced along a shared carriageway is not traced twice."""
    lines, traced = [], np.empty((0, 2))
    for route in routes:
        if not (route["vehiclePassable"] and route["surface"] in ("road", "dirt")):
            continue
        pts = np.asarray(route["points"], dtype=float)[:, [0, 2]]
        tangent = np.gradient(pts, axis=0)
        tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-6)
        normal = tangent[:, ::-1] * [-1, 1]
        for side in (-1, 1):
            line = pts + normal * side * ditch_centre(route)
            keep = depth_at(line[:, 0], line[:, 1]) >= minimum
            if len(traced):
                near = np.min(np.linalg.norm(line[:, None] - traced[None], axis=2), axis=1)
                keep &= near > spacing
            run = []
            for point, ok in zip(line, keep):
                if ok:
                    run.append([round(float(point[0]), 2), round(float(point[1]), 2)])
                elif len(run) > 2:
                    lines.append(run); run = []
                else:
                    run = []
            if len(run) > 2:
                lines.append(run)
            traced = np.vstack([traced, line[keep]])
    return lines


def grade_terrain(contract, layout, routes):
    x, z = grid(contract, layout["cellM"])
    heights = base_ground(x, z, contract)

    road_mask = np.zeros(x.shape)
    verge_weight = np.zeros(x.shape)
    verge_mass = np.zeros(x.shape)
    verge_delta = np.zeros(x.shape)
    core_mass = np.zeros(x.shape)
    core_height = np.zeros(x.shape)
    core_weight = np.zeros(x.shape)
    for route in routes:
        width, shoulder = route["widthM"], route["gradeShoulderM"]
        # Footpaths (offroad) follow natural relief instead of carving competing cuts next to roads.
        if route["surface"] == "offroad":
            distance, _ = distance_field(x, z, route["points"], 30.0)
            road_mask = np.maximum(road_mask, 1 - smoothstep((distance - width / 2) / 10))
            continue
        reach = 240.0 if route["vehiclePassable"] else 180.0
        distance, elevation = distance_field(x, z, route["points"], reach)
        available = np.maximum(0, distance - width * 0.6 - layout["cellM"])
        cross_grade = 0.16 if route["vehiclePassable"] else 0.36
        tolerance = cross_grade * available + 0.0008 * available ** 2
        target = np.clip(heights, elevation - tolerance, elevation + tolerance)
        weight = 1 - smoothstep((distance - reach * 0.35) / (reach * 0.65))
        mass = weight / (1 + (distance / 22) ** 4)
        verge_mass += mass
        verge_delta += (target - heights) * mass
        verge_weight = np.maximum(verge_weight, weight)
        # Smooth weighted blend for road cores prevents discontinuous cliffs where routes converge.
        cw = 1 - smoothstep((available / shoulder) * 1.8)
        cm = cw / (1 + (distance / 6.0) ** 4)
        core_mass += cm
        core_height += elevation * cm
        core_weight = np.maximum(core_weight, cw)
        road_mask = np.maximum(road_mask, 1 - smoothstep((distance - width / 2) / 13))
    ditch = roadside_ditches(x, z, routes)
    protection = np.ones(x.shape)
    for site in contract["sites"]:
        if site.get("local"):
            continue
        radius = 28 if site["landingEligible"] else 10
        distance = np.hypot(x - site["x"], z - site["y"])
        protection *= smoothstep((distance - radius) / 14)
    heights += verge_delta / np.maximum(verge_mass, 1e-8) * verge_weight * protection
    blended_core = core_height / np.maximum(core_mass, 1e-8)
    heights += core_weight * (blended_core - heights) * protection
    ditch *= protection
    heights -= ditch
    # Re-anchor exact site elevation on the immediate 2x2 cell so contract heights stay exact.
    for site in contract["sites"]:
        d = np.hypot(x - site["x"], z - site["y"])
        pin = 1 - smoothstep((d - 6.0) / 8.0)
        heights += (site["elevationM"] - heights) * pin
    return heights, road_mask, ditch


def forest_cover(x, z, layout):
    cover = np.zeros(np.shape(x))
    warp = 0.24 * _fbm(x / 72.0, z / 72.0, 3) + 0.08 * _fbm(x / 24.0, z / 24.0, 2)
    for stand in layout["forestStands"]:
        angle = np.radians(stand["rotation"])
        u, v = x - stand["center"][0], z - stand["center"][1]
        a = (u * np.cos(angle) - v * np.sin(angle)) / stand["radius"][0]
        b = (u * np.sin(angle) + v * np.cos(angle)) / stand["radius"][1]
        edge = np.hypot(a, b) + warp
        cover = np.maximum(cover, stand["density"] * (1 - smoothstep((edge - 0.64) / 0.40)))
    for clearing in layout.get("clearings", []):
        d = np.hypot(x - clearing["center"][0], z - clearing["center"][1]) / max(clearing["radius"], 1.0)
        cover *= smoothstep((d + warp * 0.6 - 0.85) / 0.45)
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
