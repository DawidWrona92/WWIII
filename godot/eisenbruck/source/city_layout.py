"""Authentic Austrian/German river-city layout generator for Eisenbrück (2200 x 1500 m, Sept 1985).
Builds a real city first (autobahn + interchange, downtown railway + Hauptbahnhof + eastern railyard
& steelworks, historic Old Town with perimeter blocks & Marktplatz, Plattenbau housing estates with
schools & sports fields, western Villenviertel with wide avenues, eastern Stadtpark with pond,
cemetery, allotments, and river promenades), where tactical POIs sit naturally inside the urban fabric."""
import math
import numpy as np

import eb_terrain as eb

wp = eb.wp


def _curve(pts, spacing=6.0):
    arr = np.asarray(pts, dtype=float)
    if len(arr) <= 2:
        d = float(np.linalg.norm(arr[-1] - arr[0]))
        return np.linspace(arr[0], arr[-1], max(2, int(round(d / spacing))) + 1)
    return wp._catmull_rom(arr, spacing=spacing)


def _obb_corners(cx, cz, w, d, angle):
    ca, sa = math.cos(angle), math.sin(angle)
    hw, hd = w * 0.5, d * 0.5
    return np.array([
        [cx - hw * ca - hd * sa, cz - hw * sa + hd * ca],
        [cx + hw * ca - hd * sa, cz + hw * sa + hd * ca],
        [cx + hw * ca + hd * sa, cz + hw * sa - hd * ca],
        [cx - hw * ca + hd * sa, cz - hw * sa - hd * ca],
    ])


def _obb_overlap(a, b, pad=1.2):
    dx, dz = b[0] - a[0], b[1] - a[1]
    ra = 0.5 * math.hypot(a[2], a[3]) + pad
    rb = 0.5 * math.hypot(b[2], b[3]) + pad
    if dx * dx + dz * dz > (ra + rb) ** 2:
        return False
    ca = _obb_corners(a[0], a[1], a[2] + pad, a[3] + pad, a[4])
    cb = _obb_corners(b[0], b[1], b[2] + pad, b[3] + pad, b[4])
    for ang in (a[4], a[4] + math.pi * 0.5, b[4], b[4] + math.pi * 0.5):
        ax, az = math.cos(ang), math.sin(ang)
        pa = ca[:, 0] * ax + ca[:, 1] * az
        pb = cb[:, 0] * ax + cb[:, 1] * az
        if pa.max() < pb.min() or pb.max() < pa.min():
            return False
    return True


def _segs_from_lines(lines):
    segs, halfs = [], []
    for pts, hw in lines:
        arr = np.asarray(pts, dtype=float)
        for a, b in zip(arr, arr[1:]):
            segs.append([a[0], a[1], b[0], b[1]])
            halfs.append(hw)
    if not segs:
        return np.empty((0, 4)), np.empty((0,))
    return np.asarray(segs, dtype=float), np.asarray(halfs, dtype=float)


def build_autobahn():
    """Autobahn A9 running along the northern valley slope with a trumpet interchange at x~540."""
    main_n = _curve([[0, 128], [400, 146], [850, 150], [1070, 145], [1400, 138], [1800, 124], [2200, 112]], 8.0)
    main_s = main_n + np.array([0.0, 13.0])
    # Trumpet interchange (Ausfahrt Eisenbrück) feeding Nordzubringer (x=540)
    ramp_w = _curve([[330, 144], [430, 152], [495, 195], [535, 265], [540, 320]], 5.0)
    ramp_e = _curve([[730, 148], [645, 160], [585, 205], [545, 265], [540, 320]], 5.0)
    loop = _curve([[540, 265], [595, 255], [625, 215], [600, 178], [555, 162], [485, 155]], 5.0)
    return {
        "lanes": [main_n.round(2).tolist(), main_s.round(2).tolist()],
        "ramps": [ramp_w.round(2).tolist(), ramp_e.round(2).tolist(), loop.round(2).tolist()],
    }


def build_railway():
    """ÖBB double-track line through downtown (with Hauptbahnhof) to the large eastern railyard
    and adjacent Eisenwerk factory sidings, plus realistic strings of parked freight wagons."""
    tracks = []
    # Mainline entering west, passing downtown Hauptbahnhof (x=860, z=935), crossing river on a rail
    # bridge at z=1018, then curving into the eastern railyard and exiting SE.
    main_pts = _curve([
        [0, 910], [260, 922], [580, 932], [860, 938], [1040, 970],
        [1145, 1018], [1260, 1068], [1410, 1110], [1680, 1132], [1980, 1152], [2200, 1185],
    ], 6.0)
    tracks.append({"name": "Hauptstrecke_1", "kind": "main", "points": main_pts.round(2).tolist()})
    tracks.append({"name": "Hauptstrecke_2", "kind": "main", "points": (main_pts + np.array([0.0, 5.5])).round(2).tolist()})

    # Downtown Hauptbahnhof station bypass & 2 platform tracks (x=760..980, z=925..955)
    for idx, dz in enumerate((-10.0, 14.0)):
        pts = _curve([[720, 935], [760, 936 + dz], [960, 940 + dz], [1005, 956]], 5.0)
        tracks.append({"name": f"Hbf_Gleis_{idx + 1}", "kind": "station", "points": pts.round(2).tolist()})

    # Large Eastern Railyard (x=1450..1950, z=1075..1210): 9 parallel classification tracks
    x0, x1, z0, pitch = 1465.0, 1930.0, 1082.0, 13.0
    yard_lines = []
    for i in range(9):
        zi = z0 + i * pitch
        lead = 40.0 + abs(i - 4) * 9.0
        pts = _curve([
            [x0 - lead, 1126.0],
            [x0 - lead * 0.45, 1126.0 + (zi - 1126.0) * 0.55],
            [x0, zi], [x1, zi],
            [x1 + lead * 0.45, 1148.0 + (zi - 1148.0) * 0.55],
            [x1 + lead, 1154.0],
        ], 6.0)
        tracks.append({"name": f"Rangier_Gleis_{i + 1}", "kind": "yard", "points": pts.round(2).tolist()})
        yard_lines.append((x0 + 18.0, x1 - 18.0, zi))

    # Factory spurs branching south from the railyard into Eisenwerk (z=1260..1400)
    for idx, spur in enumerate((
        [[1430, 1120], [1480, 1210], [1560, 1280], [1760, 1292], [1920, 1292]],
        [[1480, 1210], [1540, 1320], [1640, 1365], [1860, 1365]],
    )):
        tracks.append({"name": f"Werksgleis_{idx + 1}", "kind": "spur", "points": _curve(spur, 6.0).round(2).tolist()})

    # Parked freight wagons (dense infantry cover, tight tank lanes in eb-railyard!)
    rng = np.random.default_rng(198509)
    wagons = []
    for track_idx, (tx0, tx1, tz) in enumerate(yard_lines):
        if track_idx in (0, 4):  # keep 2 through-tracks mostly clear
            continue
        cursor = tx0 + float(rng.uniform(8.0, 42.0))
        while cursor < tx1 - 36.0:
            consist_n = int(rng.integers(3, 7))
            for k in range(consist_n):
                wx = cursor + k * 14.8
                if wx > tx1 - 14.0:
                    break
                wagons.append({
                    "name": f"Wagon_{track_idx}_{len(wagons)}",
                    "category": "wagon",
                    "type": str(rng.choice(["boxcar", "flatcar", "tankcar", "gondola"])),
                    "x": round(wx, 2), "z": round(tz, 2),
                    "w": 13.6, "d": 3.2, "h": 3.8, "angle": 0.0,
                })
            cursor += consist_n * 14.8 + float(rng.uniform(28.0, 75.0))
    return tracks, wagons


def build_road_network():
    """Real city street hierarchy: arterials, Old Town Ringstraße & promenades, district avenues,
    and dense local street grid covering the valley."""
    roads = []

    def add(name, cls, pts, w=None):
        widths = {"arterial": 10.0, "avenue": 8.0, "collector": 6.8, "street": 5.4, "lane": 3.8, "park_path": 3.0}
        roads.append({
            "name": name, "class": cls, "widthM": w or widths[cls],
            "points": _curve(pts, spacing=6.0).round(2).tolist(),
        })

    # --- Major City Arterials (real city ring roads & cross-town boulevards — zero StarCraft diagonals!) ---
    add("Westallee", "arterial", [[0, 760], [140, 760], [360, 755], [540, 748], [750, 740], [880, 755], [1010, 760]])
    add("Nordzubringer", "arterial", [[540, 220], [540, 360], [552, 540], [540, 748], [546, 940], [540, 1120], [532, 1380], [525, 1500]])
    add("Westring", "avenue", [[140, 760], [168, 560], [240, 385], [385, 355], [540, 360]])
    add("Suedwestring", "avenue", [[140, 760], [175, 960], [250, 1110], [395, 1125], [540, 1120]])
    add("Nordbrueckenstrasse", "arterial", [[540, 360], [740, 388], [940, 412], [1110, 420], [1300, 430], [1445, 445], [1455, 585], [1460, 740]])
    add("Parkrandstrasse", "avenue", [[1445, 445], [1540, 270], [1740, 255], [1935, 345], [2025, 540], [2060, 760], [2200, 760]])
    add("Suedbrueckenstrasse", "arterial", [[540, 1120], [760, 1105], [980, 1088], [1150, 1080], [1340, 1085], [1520, 1048], [1760, 1035], [1965, 1020], [2040, 910], [2060, 760]])
    add("Ostallee", "arterial", [[1205, 590], [1335, 650], [1460, 740], [1680, 748], [1890, 755], [2060, 760]])
    add("Industriestrasse", "avenue", [[1340, 1085], [1375, 1235], [1540, 1252], [1780, 1255], [2020, 1242], [2200, 1235]])
    add("Uferpromenade_West", "avenue", [[1045, 200], [1058, 420], [1095, 590], [1128, 760], [1112, 920], [1096, 1080], [1105, 1300], [1120, 1500]])
    add("Uferpromenade_Ost", "avenue", [[1155, 200], [1165, 420], [1205, 590], [1228, 760], [1214, 920], [1202, 1080], [1215, 1300], [1225, 1500]])

    # --- Historic Old Town Ringstrasse & interior medieval/baroque streets (x=760..1120, z=560..960) ---
    add("Ringstrasse_Nord", "avenue", [[750, 740], [775, 610], [875, 555], [1005, 555], [1095, 590]])
    add("Ringstrasse_Sued", "avenue", [[750, 740], [785, 865], [880, 908], [1005, 912], [1112, 920]])
    for i, z_s in enumerate((625, 695, 760, 835)):
        add(f"Altstadt_Quer_{i}", "street", [[780, z_s + (i % 2) * 8], [910, z_s - 6], [1025, z_s + 5], [1118, z_s]])
    for i, x_s in enumerate((845, 925, 1005, 1068)):
        add(f"Altstadt_Laengs_{i}", "street", [[x_s, 560], [x_s + (8 if i % 2 else -6), 690], [x_s - 5, 815], [x_s + 4, 908]])

    # --- Northern Plattenbau & School District (x=720..1045, z=220..535) ---
    for z_s in (260, 340, 420, 495):
        add(f"Nordstadt_EW_{z_s}", "street", [[710, z_s], [880, z_s + 4], [1045, z_s]])
    for x_s in (740, 840, 945):
        add(f"Nordstadt_NS_{x_s}", "collector", [[x_s, 220], [x_s + 6, 385], [x_s - 4, 545]])

    # --- Eastern Plattenbau, Schools & Workers District (x=1225..1950, z=440..1020) ---
    for z_s in (545, 645, 745, 845, 945):
        x_end = 1445 if z_s < 660 else 1945
        add(f"Oststadt_EW_{z_s}", "street", [[1225, z_s], [(1225 + x_end) * 0.5, z_s - 4], [x_end, z_s + 4]])
    for x_s in (1310, 1415, 1525, 1635, 1745, 1860):
        z_top = 440 if x_s < 1440 else 685
        add(f"Oststadt_NS_{x_s}", "collector", [[x_s, z_top], [x_s + 3, 840], [x_s - 4, 1025]])

    # --- Western Villenviertel (Rich district — wide tree-lined avenues, large plots, x=210..735, z=580..1420) ---
    for z_s in (630, 755, 880, 1005, 1120, 1245, 1365):
        add(f"Villen_EW_{z_s}", "avenue" if z_s in (755, 1120) else "street",
            [[220, z_s], [420, z_s + 8], [600, z_s - 6], [745, z_s + 4]])
    for x_s in (260, 385, 540, 675):
        add(f"Villen_NS_{x_s}", "collector", [[x_s, 580], [x_s - 6, 860], [x_s + 5, 1120], [x_s - 4, 1400]])

    # --- Southern Workers Quarter (Arbeitersiedlung) ---
    for z_s in (1030, 1150, 1245, 1345):
        add(f"Sued_EW_{z_s}", "street", [[755, z_s], [920, z_s + 4], [1095, z_s]])
    for x_s in (825, 920, 1015):
        add(f"Sued_NS_{x_s}", "street", [[x_s, 975], [x_s + 4, 1160], [x_s - 4, 1380]])
    for z_s in (1165, 1265, 1355):
        add(f"Arbeiter_O_EW_{z_s}", "street", [[1220, z_s], [1300, z_s], [1375, z_s]])
    add("Arbeiter_O_NS", "street", [[1295, 1085], [1298, 1390]])

    # --- Stadtpark (East Woods — sweeping organic park paths) ---
    add("Park_Allee_Ring", "park_path", [[1475, 455], [1555, 315], [1725, 295], [1895, 385], [1915, 545], [1760, 645], [1560, 625], [1475, 455]])
    add("Park_Allee_Cross", "park_path", [[1475, 455], [1645, 468], [1895, 445]])
    add("Park_Allee_NS", "park_path", [[1655, 295], [1645, 468], [1665, 638]])

    # --- Western Cemetery paths ---
    add("Friedhof_Weg", "park_path", [[180, 420], [340, 420]])
    add("Friedhof_NS", "park_path", [[260, 330], [260, 510]])

    return roads


def build_city(contract, highways, rails, wagons, roads, seed=19850918):
    """Populate the entire city with district-appropriate buildings, landmarks, schools, sports
    fields, parks, ponds, factory halls, and trees — all checked for OBB & road/river/rail clearance."""
    rng = np.random.default_rng(seed)
    W, H = contract["dimensions"]["widthM"], contract["dimensions"]["heightM"]
    buildings = list(wagons)
    placed_obbs = [(b["x"], b["z"], b["w"], b["d"], b["angle"]) for b in wagons]

    road_lines = []
    for lane in highways["lanes"]:
        road_lines.append((lane, 8.5))
    for ramp in highways["ramps"]:
        road_lines.append((ramp, 6.0))
    for r in roads:
        if r["class"] == "park_path":
            continue
        road_lines.append((r["points"], r["widthM"] * 0.5 + 2.4))
    road_segs, road_half = _segs_from_lines(road_lines)

    rail_lines = [(t["points"], 5.8) for t in rails]
    rail_segs, rail_half = _segs_from_lines(rail_lines)

    zones = {
        "marktplatz": (948.0, 728.0, 44.0, 32.0),
        "stadtpark": (1695.0, 465.0, 240.0, 195.0),
        "park_pond": (1725.0, 395.0, 68.0, 40.0),
        "helipad_field": (525.0, 365.0, 115.0, 80.0),
        "school_n_field": (895.0, 300.0, 48.0, 30.0),
        "school_e_field": (1470.0, 795.0, 52.0, 32.0),
        "cemetery": (260.0, 420.0, 95.0, 88.0),
        "us_base": (140.0, 760.0, 80.0, 80.0),
        "vdv_base": (2060.0, 760.0, 80.0, 80.0),
    }

    def register(b):
        buildings.append(b)
        if b.get("radius"):
            r = b["radius"] * 2.0
            placed_obbs.append((b["x"], b["z"], r, r, 0.0))
        else:
            placed_obbs.append((b["x"], b["z"], b["w"], b["d"], b["angle"]))

    def clear(cx, cz, w, d, angle, pad=1.2, allow_rail_near=False):
        if cx < 45 or cx > W - 45 or cz < 185 or cz > H - 45:
            return False
        rx = float(eb.river_x(cz))
        hw = float(eb.river_half_width(cz))
        if abs(cx - rx) < hw + eb.RIVER["bankM"] + max(w, d) * 0.52 + 4.0:
            return False
        for zname, (zx, zz, zrx, zrz) in zones.items():
            if ((cx - zx) / (zrx + max(w, d) * 0.4)) ** 2 + ((cz - zz) / (zrz + max(w, d) * 0.4)) ** 2 < 1.0:
                return False
        # Sample building perimeter & interior densely (every ~8m) so long blocks never cross a street!
        ca, sa = math.cos(angle), math.sin(angle)
        nx_s = max(2, int(math.ceil(w / 8.0)) + 1)
        nz_s = max(2, int(math.ceil(d / 8.0)) + 1)
        us = np.linspace(-w * 0.5 - 0.5, w * 0.5 + 0.5, nx_s)
        vs = np.linspace(-d * 0.5 - 0.5, d * 0.5 + 0.5, nz_s)
        sample_pts = [[cx + u * ca - v * sa, cz + u * sa + v * ca] for u in us for v in vs]
        for px, pz in sample_pts:
            if len(road_segs):
                ax, az, bx, bz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
                dx, dz = bx - ax, bz - az
                t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
                if np.any((px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2 < road_half ** 2):
                    return False
            if len(rail_segs) and not allow_rail_near:
                ax, az, bx, bz = rail_segs[:, 0], rail_segs[:, 1], rail_segs[:, 2], rail_segs[:, 3]
                dx, dz = bx - ax, bz - az
                t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
                if np.any((px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2 < rail_half ** 2):
                    return False
        cand = (cx, cz, w, d, angle)
        for obb in placed_obbs:
            if _obb_overlap(cand, obb, pad=pad):
                return False
        return True

    # 1. Iconic Landmarks: Old Town Church & Town Hall, Hauptbahnhof, Schools, Helipad Hangars,
    #    Railyard Depot & Warehouses, and Eastern Steelworks (Eisenwerk).
    landmarks = [
        # Old Town civic landmarks framing Marktplatz
        {"name": "Pfarrkirche St. Barbara", "category": "civic", "type": "church", "x": 910, "z": 728, "w": 30, "d": 15, "h": 28, "angle": 0.04},
        {"name": "Rathaus Eisenbrueck", "category": "civic", "type": "townhall", "x": 988, "z": 725, "w": 26, "d": 14, "h": 16, "angle": -0.02},
        # Downtown Passenger Railway Station (Hauptbahnhof — accessible to citizens!)
        {"name": "Hauptbahnhof", "category": "rail", "type": "station", "x": 865, "z": 902, "w": 58, "d": 16, "h": 11, "angle": 0.02},
        {"name": "Bahnsteig_1", "category": "rail", "type": "platform", "x": 865, "z": 931, "w": 145, "d": 4.5, "h": 3.5, "angle": 0.02},
        {"name": "Bahnsteig_2", "category": "rail", "type": "platform", "x": 865, "z": 946, "w": 145, "d": 4.5, "h": 3.5, "angle": 0.02},
        # Two Schools (Gymnasium Nord & Volksschule Ost) right next to their sports fields
        {"name": "Gymnasium_Nord", "category": "school", "type": "school", "x": 815, "z": 300, "w": 44, "d": 16, "h": 13, "angle": 0.0},
        {"name": "Gymnasium_Turnhalle", "category": "school", "type": "gym", "x": 815, "z": 324, "w": 26, "d": 16, "h": 9, "angle": 0.0},
        {"name": "Volksschule_Ost", "category": "school", "type": "school", "x": 1470, "z": 758, "w": 46, "d": 15, "h": 12, "angle": 0.0},
        # Helipad / Aeroclub Hangars (eb-west-helipad)
        {"name": "Hangar_1", "category": "airfield", "type": "hangar", "x": 465, "z": 285, "w": 26, "d": 18, "h": 8, "angle": 0.0},
        {"name": "Hangar_2", "category": "airfield", "type": "hangar", "x": 502, "z": 285, "w": 26, "d": 18, "h": 8, "angle": 0.0},
        {"name": "Tower_Club", "category": "airfield", "type": "office", "x": 430, "z": 288, "w": 16, "d": 12, "h": 9, "angle": 0.0},
        # Railyard depot, signal box & freight warehouses (eb-railyard)
        {"name": "Lokschuppen", "category": "rail", "type": "depot", "x": 1530, "z": 1052, "w": 76, "d": 22, "h": 11, "angle": 0.0},
        {"name": "Gueterhalle_1", "category": "rail", "type": "warehouse", "x": 1675, "z": 1052, "w": 66, "d": 20, "h": 9, "angle": 0.0},
        {"name": "Gueterhalle_2", "category": "rail", "type": "warehouse", "x": 1765, "z": 1052, "w": 66, "d": 20, "h": 9, "angle": 0.0},
        {"name": "Stellwerk", "category": "rail", "type": "utility", "x": 1435, "z": 1150, "w": 12, "d": 10, "h": 11, "angle": 0.0},
        # Great Factory / Steelworks (Eisenwerk) right beside the railyard on the SE edge
        {"name": "Walzwerk_Halle", "category": "industrial", "type": "hall", "x": 1630, "z": 1326, "w": 130, "d": 44, "h": 20, "angle": 0.0},
        {"name": "Stahlwerk_Halle", "category": "industrial", "type": "hall", "x": 1790, "z": 1328, "w": 124, "d": 46, "h": 26, "angle": 0.0},
        {"name": "Giesserei", "category": "industrial", "type": "hall", "x": 1645, "z": 1412, "w": 110, "d": 38, "h": 18, "angle": 0.0},
        {"name": "Lager_Ost", "category": "industrial", "type": "warehouse", "x": 1825, "z": 1412, "w": 100, "d": 32, "h": 12, "angle": 0.0},
        {"name": "Werksverwaltung", "category": "industrial", "type": "office", "x": 1500, "z": 1272, "w": 46, "d": 16, "h": 14, "angle": 0.0},
        {"name": "Hochofen_1", "category": "industrial", "type": "furnace", "x": 1915, "z": 1330, "radius": 11, "h": 48, "angle": 0.0},
        {"name": "Hochofen_2", "category": "industrial", "type": "furnace", "x": 1950, "z": 1330, "radius": 11, "h": 48, "angle": 0.0},
        {"name": "Gasometer", "category": "industrial", "type": "tank", "x": 1935, "z": 1405, "radius": 18, "h": 30, "angle": 0.0},
        {"name": "Schornstein_1", "category": "industrial", "type": "chimney", "x": 1882, "z": 1365, "radius": 3.0, "h": 64, "angle": 0.0},
        {"name": "Schornstein_2", "category": "industrial", "type": "chimney", "x": 1715, "z": 1372, "radius": 2.6, "h": 56, "angle": 0.0},
    ]
    for lm in landmarks:
        register(lm)

    # 2. Historic Old Town (Altstadt — dense perimeter-block townhouses along streets, x=760..1125, z=555..915)
    old_town_roads = [r for r in roads if r["name"].startswith(("Altstadt_", "Ringstrasse_", "Westallee"))]
    for r in old_town_roads:
        pts = np.asarray(r["points"], dtype=float)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        s = np.r_[0.0, np.cumsum(seg)]
        for side in (-1, 1):
            cur = 8.0
            while cur < s[-1] - 8.0:
                i = min(int(np.searchsorted(s, cur, side="right")) - 1, len(pts) - 2)
                frac = (cur - s[i]) / max(seg[i], 1e-6)
                pos = pts[i] + frac * (pts[i + 1] - pts[i])
                if not (760 <= pos[0] <= 1125 and 555 <= pos[1] <= 905):
                    cur += 14.0
                    continue
                t = pts[i + 1] - pts[i]
                tl = max(float(np.linalg.norm(t)), 1e-6)
                tx, tz = t[0] / tl, t[1] / tl
                nx, nz = -tz * side, tx * side
                ang = math.atan2(tz, tx)
                w, d = float(rng.uniform(11.0, 17.0)), float(rng.uniform(9.5, 12.5))
                off = r["widthM"] * 0.5 + 3.4 + d * 0.5
                cx, cz = float(pos[0] + nx * off), float(pos[1] + nz * off)
                if clear(cx, cz, w, d, ang, pad=0.4):
                    register({
                        "name": f"Altstadt_{len(buildings)}", "category": "old_town", "type": "townhouse",
                        "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                        "h": round(float(rng.uniform(11.0, 16.5)), 2), "angle": round(ang, 4),
                    })
                cur += w + float(rng.uniform(0.3, 1.4))

    # 3. Plattenbau / 1960s-80s Residential Blocks (North & East urban belts)
    block_zones = [
        (730, 1035, 225, 535, 0.0),    # Northern housing estates
        (1235, 1600, 480, 1005, 0.02), # Eastern housing blocks between river, park, and railyard
        (1600, 1950, 705, 995, 0.0),   # Far-east housing blocks south of Stadtpark
    ]
    for x0, x1, z0, z1, base_ang in block_zones:
        bx = x0 + 20.0
        while bx < x1 - 20.0:
            bz = z0 + 18.0
            while bz < z1 - 18.0:
                orient = base_ang if rng.random() < 0.62 else base_ang + math.pi * 0.5
                w = float(rng.uniform(34.0, 56.0))
                d = float(rng.uniform(11.0, 13.5))
                cx = bx + float(rng.uniform(-6.0, 6.0))
                cz = bz + float(rng.uniform(-6.0, 6.0))
                if clear(cx, cz, w, d, orient, pad=6.5):
                    register({
                        "name": f"Wohnblock_{len(buildings)}", "category": "blocks", "type": "apartment_block",
                        "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                        "h": round(float(rng.uniform(15.0, 22.0)), 2), "angle": round(orient, 4),
                    })
                bz += float(rng.uniform(38.0, 54.0))
            bx += float(rng.uniform(52.0, 72.0))

    # 4. Workers' Settlement (Arbeitersiedlung — semi-detached & row houses near rail & south bridge)
    worker_zones = [
        (765, 1085, 975, 1395),
        (1225, 1385, 1095, 1410),
        (1890, 2065, 700, 1020),
    ]
    for x0, x1, z0, z1 in worker_zones:
        for gx in np.arange(x0 + 14.0, x1 - 14.0, 24.0):
            for gz in np.arange(z0 + 14.0, z1 - 14.0, 22.0):
                cx = float(gx + rng.uniform(-3.0, 3.0))
                cz = float(gz + rng.uniform(-3.0, 3.0))
                w, d = float(rng.uniform(11.0, 16.0)), float(rng.uniform(8.5, 10.5))
                ang = float(rng.choice([0.0, 0.04, -0.04]))
                if clear(cx, cz, w, d, ang, pad=3.2):
                    register({
                        "name": f"Arbeiter_{len(buildings)}", "category": "workers", "type": "worker_house",
                        "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                        "h": round(float(rng.uniform(8.0, 10.5)), 2), "angle": round(ang, 4),
                    })

    # 5. Western Villenviertel (Rich district — eb-west-villas: LARGE spacious plots, wide gaps for combined arms!)
    for gx in np.arange(220.0, 735.0, 48.0):
        for gz in np.arange(585.0, 1410.0, 44.0):
            if rng.random() < 0.14:
                continue  # occasional open garden lawn / tennis court
            cx = float(gx + rng.uniform(-8.0, 8.0))
            cz = float(gz + rng.uniform(-8.0, 8.0))
            w, d = float(rng.uniform(13.0, 19.0)), float(rng.uniform(10.0, 14.0))
            ang = float(rng.uniform(-0.12, 0.12))
            if clear(cx, cz, w, d, ang, pad=8.5):
                register({
                    "name": f"Villa_{len(buildings)}", "category": "villas", "type": "villa",
                    "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                    "h": round(float(rng.uniform(7.5, 10.5)), 2), "angle": round(ang, 4),
                })

    # 6. Urban & Park Trees (street trees, Stadtpark groves, villa garden trees, hill fringe woods)
    trees = []
    # Park groves inside Stadtpark (clusters with wide open meadows between them for tanks/helis!)
    park_groves = [
        (1530, 345, 58), (1625, 310, 52), (1835, 355, 62), (1855, 535, 65),
        (1525, 575, 55), (1685, 615, 50), (1775, 470, 38),
    ]
    for gx, gz, gr in park_groves:
        for _ in range(int(gr * 0.85)):
            a = float(rng.uniform(0, math.tau))
            rad = float(gr * math.sqrt(rng.random()))
            tx, tz = gx + math.cos(a) * rad, gz + math.sin(a) * rad
            # Keep out of pond
            if ((tx - 1715.0) / 72.0) ** 2 + ((tz - 395.0) / 48.0) ** 2 < 1.0:
                continue
            trees.append([round(tx, 1), round(tz, 1), round(float(rng.uniform(3.5, 6.2)), 1)])

    # Villa garden & avenue trees + cemetery cypresses + river bank trees
    for _ in range(380):
        tx, tz = float(rng.uniform(160, 740)), float(rng.uniform(560, 1420))
        if clear(tx, tz, 4.0, 4.0, 0.0, pad=1.0):
            trees.append([round(tx, 1), round(tz, 1), round(float(rng.uniform(3.0, 5.2)), 1)])
    for z_t in np.arange(200.0, 1460.0, 16.0):
        rx = float(eb.river_x(z_t))
        hw = float(eb.river_half_width(z_t))
        for side in (-1, 1):
            if rng.random() < 0.65:
                trees.append([round(rx + side * (hw + 11.0 + float(rng.uniform(0, 6))), 1),
                              round(z_t + float(rng.uniform(-4, 4)), 1),
                              round(float(rng.uniform(3.2, 5.0)), 1)])

    return buildings, zones, trees
