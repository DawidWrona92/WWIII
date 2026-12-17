"""Authentic Austrian/German river-city layout generator for Eisenbrück (2200 x 1500 m, Sept 1985).
Real functional city fabric:
- Autobahn A9 + trumpet interchange (Ausfahrt Eisenbrück) on the north slope
- ÖBB double-track railway through downtown (Hauptbahnhof) + eastern Railyard (110+ freight wagons) & Eisenwerk
- West base (US:HOME) set inside an old industrial depot/sawmill (Altes Werk West) with realistic T-junctions
- East base (VDV:HOME) set in a fortified eastern market square (Ostmarkt / Großmarkt) with stalls & halls
- Smooth transitions between districts (connected streets, tree-lined boulevards, soft terrain blending)
- Strategic high-rise recon vantages across the city (water tower, 12-story Hochhaus, church spire,
  grain silo, park lookout tower, airfield tower, factory chimneys)."""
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
    """Autobahn A9 along the northern valley slope with trumpet interchange at x~540."""
    main_n = _curve([[0, 128], [400, 146], [850, 150], [1070, 145], [1400, 138], [1800, 124], [2200, 112]], 8.0)
    main_s = main_n + np.array([0.0, 13.0])
    ramp_w = _curve([[330, 144], [430, 152], [495, 195], [535, 265], [540, 320]], 5.0)
    ramp_e = _curve([[730, 148], [645, 160], [585, 205], [545, 265], [540, 320]], 5.0)
    loop = _curve([[540, 265], [595, 255], [625, 215], [600, 178], [555, 162], [485, 155]], 5.0)
    return {
        "lanes": [main_n.round(2).tolist(), main_s.round(2).tolist()],
        "ramps": [ramp_w.round(2).tolist(), ramp_e.round(2).tolist(), loop.round(2).tolist()],
    }


def build_railway():
    """ÖBB double-track line through downtown (Hauptbahnhof) to the eastern railyard & Eisenwerk."""
    tracks = []
    main_pts = _curve([
        [0, 912], [260, 922], [580, 932], [860, 938], [1040, 970],
        [1145, 1018], [1260, 1068], [1410, 1110], [1680, 1132], [1980, 1152], [2200, 1185],
    ], 6.0)
    tracks.append({"name": "Hauptstrecke_1", "kind": "main", "points": main_pts.round(2).tolist()})
    tracks.append({"name": "Hauptstrecke_2", "kind": "main", "points": (main_pts + np.array([0.0, 5.5])).round(2).tolist()})

    # Downtown Hauptbahnhof station platform tracks
    for idx, dz in enumerate((-10.0, 14.0)):
        pts = _curve([[720, 935], [760, 936 + dz], [960, 940 + dz], [1005, 956]], 5.0)
        tracks.append({"name": f"Hbf_Gleis_{idx + 1}", "kind": "station", "points": pts.round(2).tolist()})

    # Short industrial siding into the old western depot (US:HOME) for realism!
    tracks.append({"name": "Westwerk_Gleis", "kind": "spur",
                   "points": _curve([[320, 924], [240, 895], [175, 845], [130, 815]], 5.0).round(2).tolist()})

    # Large Eastern Railyard (9 classification tracks)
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

    for idx, spur in enumerate((
        [[1430, 1120], [1480, 1210], [1560, 1280], [1760, 1292], [1920, 1292]],
        [[1480, 1210], [1540, 1320], [1640, 1365], [1860, 1365]],
    )):
        tracks.append({"name": f"Werksgleis_{idx + 1}", "kind": "spur", "points": _curve(spur, 6.0).round(2).tolist()})

    rng = np.random.default_rng(198509)
    wagons = []
    for track_idx, (tx0, tx1, tz) in enumerate(yard_lines):
        if track_idx in (0, 4):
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
    """Connected, realistic European city street network: proper T/4-way intersections (no artificial
    3-way tridents at spawns), continuous streets bridging every district boundary."""
    roads = []

    def add(name, cls, pts, w=None):
        widths = {"arterial": 10.0, "avenue": 8.0, "collector": 6.8, "street": 5.4, "lane": 3.8, "park_path": 3.0}
        roads.append({
            "name": name, "class": cls, "widthM": w or widths[cls],
            "points": _curve(pts, spacing=6.0).round(2).tolist(),
        })

    # --- Major City Arterials (all meeting at realistic perpendicular/sweeping urban intersections!) ---
    add("Westallee", "arterial", [[0, 752], [255, 752], [540, 748], [750, 742], [950, 755], [1165, 755], [1400, 750], [1680, 748], [1995, 755], [2200, 758]])
    add("Nordzubringer", "arterial", [[540, 220], [540, 360], [548, 540], [540, 748], [544, 940], [540, 1120], [534, 1380], [528, 1500]])
    add("Westrandstrasse", "avenue", [[255, 358], [258, 550], [255, 752], [258, 950], [255, 1125], [252, 1390]])
    add("Nordbrueckenstrasse", "arterial", [[0, 358], [255, 358], [540, 360], [740, 388], [940, 412], [1110, 420], [1300, 430], [1445, 445], [1455, 585], [1460, 750]])
    add("Parkrandstrasse", "avenue", [[1445, 445], [1540, 272], [1740, 260], [1925, 335], [1985, 510], [1995, 755]])
    add("Suedbrueckenstrasse", "arterial", [[0, 1125], [255, 1125], [540, 1120], [760, 1105], [980, 1088], [1150, 1080], [1340, 1072], [1520, 1026], [1760, 1022], [1988, 1022], [2200, 1020]])
    add("Ostrandstrasse", "avenue", [[1995, 510], [1995, 755], [1988, 1022], [1985, 1245], [1985, 1480]])
    add("Industriestrasse", "avenue", [[1340, 1072], [1375, 1235], [1540, 1252], [1780, 1255], [1985, 1245], [2200, 1240]])
    # Internal service roads for Eisenwerk factory, airfield hangars, and both military bases
    add("Werksstrasse_Sued", "street", [[1375, 1368], [1560, 1372], [1780, 1374], [1985, 1368]])
    add("Hangarweg", "street", [[540, 310], [470, 310], [415, 310]])
    add("Westwerk_Nord", "lane", [[255, 712], [125, 712]])
    add("Westwerk_Sued", "lane", [[255, 804], [125, 804]])
    add("Ostmarkt_Ring", "lane", [[1995, 712], [2122, 712], [2122, 804], [1995, 804]])
    add("Uferpromenade_West", "avenue", [[1045, 200], [1058, 420], [1095, 590], [1128, 755], [1112, 920], [1096, 1080], [1105, 1300], [1120, 1500]])
    add("Uferpromenade_Ost", "avenue", [[1155, 200], [1165, 420], [1205, 590], [1228, 755], [1214, 920], [1202, 1080], [1215, 1300], [1225, 1500]])

    # --- Historic Old Town (BOTH sides of the river connected by the 3rd central Alte Brücke!) ---
    add("Ringstrasse_Nord", "avenue", [[748, 742], [775, 608], [875, 555], [1005, 555], [1095, 590]])
    add("Ringstrasse_Sued", "avenue", [[748, 742], [785, 865], [880, 908], [1005, 912], [1112, 920]])
    add("Ringstrasse_Ost", "avenue", [[1205, 590], [1315, 575], [1390, 645], [1400, 750], [1385, 855], [1310, 905], [1214, 920]])
    for i, z_s in enumerate((625, 695, 760, 835)):
        add(f"Altstadt_Quer_{i}", "street", [[775, z_s + (i % 2) * 8], [910, z_s - 6], [1025, z_s + 5], [1120, z_s]])
    for i, x_s in enumerate((845, 925, 1005, 1068)):
        add(f"Altstadt_Laengs_{i}", "street", [[x_s, 555], [x_s + (8 if i % 2 else -6), 690], [x_s - 5, 815], [x_s + 4, 912]])
    # Eastern Old Town (Altstadt Ost) interior streets
    for i, z_s in enumerate((635, 695, 820)):
        add(f"Altstadt_Ost_Q_{i}", "street", [[1215, z_s], [1310, z_s + (5 if i % 2 else -5)], [1392, z_s]])
    for i, x_s in enumerate((1278, 1340)):
        add(f"Altstadt_Ost_L_{i}", "street", [[x_s, 580], [x_s + (5 if i % 2 else -5), 750], [x_s, 905]])

    # --- Northern Plattenbau & School District (connected down into Ringstrasse_Nord & across to Nordzubringer!) ---
    for z_s in (260, 340, 495):
        add(f"Nordstadt_EW_{z_s}", "street", [[540, z_s], [740, z_s + 4], [900, z_s + 2], [1065, z_s]])
    for x_s in (742, 845, 945):
        z_end = 562 if x_s > 800 else 742
        add(f"Nordstadt_NS_{x_s}", "collector", [[x_s, 220], [x_s + 4, 385], [x_s, z_end]])

    # --- Eastern Plattenbau, Schools & Workers District (connected cleanly to Uferpromenade_Ost & Ostrandstrasse!) ---
    for z_s in (545, 645, 845, 945):
        x_end = 1455 if z_s < 660 else 1992
        add(f"Oststadt_EW_{z_s}", "street", [[1215, z_s], [(1215 + x_end) * 0.5, z_s - 3], [x_end, z_s + 3]])
    for x_s in (1310, 1415, 1525, 1635, 1745, 1860):
        z_top = 432 if x_s < 1445 else 675
        z_bot = 1085 if x_s < 1445 else 1042
        add(f"Oststadt_NS_{x_s}", "collector", [[x_s, z_top], [x_s + 2, 840], [x_s, z_bot]])

    # --- Western Villenviertel + seamless transition into Old Town & Southern Workers Quarter ---
    for z_s in (630, 880, 1005, 1245, 1365):
        x_end = 768 if z_s < 900 else 1102
        add(f"Villen_EW_{z_s}", "street", [[255, z_s], [450, z_s + 6], [640, z_s - 4], [x_end, z_s + 2]])
    for x_s in (395, 675):
        add(f"Villen_NS_{x_s}", "collector", [[x_s, 360], [x_s - 4, 745], [x_s + 4, 1120], [x_s - 2, 1410]])

    # --- Southern Workers Quarter (Arbeitersiedlung — seamlessly tied to Villen EW streets & Uferpromenade!) ---
    for z_s in (1165, 1265, 1355):
        add(f"Arbeiter_O_EW_{z_s}", "street", [[1208, z_s], [1295, z_s], [1375, z_s]])
    for x_s in (825, 920, 1015):
        add(f"Sued_NS_{x_s}", "street", [[x_s, 955], [x_s + 3, 1160], [x_s - 2, 1390]])
    add("Arbeiter_O_NS", "street", [[1295, 1082], [1298, 1395]])

    # --- Stadtpark (East Woods — sweeping organic park paths) ---
    add("Park_Allee_Ring", "park_path", [[1475, 455], [1555, 315], [1725, 295], [1895, 385], [1915, 545], [1760, 645], [1560, 625], [1475, 455]])
    add("Park_Allee_Cross", "park_path", [[1475, 455], [1645, 468], [1895, 445]])
    add("Park_Allee_NS", "park_path", [[1655, 295], [1645, 468], [1665, 638]])

    # --- Western Cemetery paths ---
    add("Friedhof_Weg", "park_path", [[120, 460], [240, 460]])
    add("Friedhof_NS", "park_path", [[180, 390], [180, 535]])

    return roads


def build_city(contract, highways, rails, wagons, roads, seed=19850918):
    """Populate Eisenbrück with realistic bases (Altes Werk West, Ostmarkt East), historic Old Town,
    Plattenbau estates, Villenviertel, Stadtpark, Railyard, Eisenwerk, and tall Recon Vantage towers."""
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
        "marktplatz": (948.0, 728.0, 42.0, 30.0),
        "stadtpark": (1695.0, 465.0, 238.0, 195.0),
        "park_pond": (1725.0, 395.0, 68.0, 40.0),
        "helipad_field": (525.0, 365.0, 110.0, 76.0),
        "school_n_field": (895.0, 300.0, 48.0, 30.0),
        "school_e_field": (1470.0, 795.0, 52.0, 32.0),
        "cemetery": (180.0, 460.0, 72.0, 76.0),
        "west_depot_yard": (135.0, 760.0, 82.0, 78.0),      # US:HOME old sawmill/depot courtyard
        "east_market_plaza": (2075.0, 758.0, 78.0, 78.0),   # VDV:HOME fortified Ostmarkt plaza
    }

    def register(b):
        buildings.append(b)
        if b.get("radius"):
            r = b["radius"] * 2.0
            placed_obbs.append((b["x"], b["z"], r, r, 0.0))
        else:
            placed_obbs.append((b["x"], b["z"], b["w"], b["d"], b["angle"]))

    def clear(cx, cz, w, d, angle, pad=1.2, allow_rail_near=False):
        if cx < 40 or cx > W - 40 or cz < 185 or cz > H - 40:
            return False
        rx = float(eb.river_x(cz))
        hw = float(eb.river_half_width(cz))
        if abs(cx - rx) < hw + eb.RIVER["bankM"] + max(w, d) * 0.52 + 4.0:
            return False
        for zname, (zx, zz, zrx, zrz) in zones.items():
            if ((cx - zx) / (zrx + max(w, d) * 0.4)) ** 2 + ((cz - zz) / (zrz + max(w, d) * 0.4)) ** 2 < 1.0:
                return False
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

    # 1. Iconic Landmarks, Bases (Old West Sawmill Depot + East Fortified Market), and Tall Recon Vantages!
    landmarks = [
        # --- US:HOME Base: Altes Sägewerk / Depot West ---
        {"name": "Altes_Werk_Halle_N", "category": "industrial", "type": "old_factory", "x": 125, "z": 686, "w": 68, "d": 22, "h": 12, "angle": 0.0},
        {"name": "Altes_Werk_Halle_S", "category": "industrial", "type": "old_factory", "x": 135, "z": 834, "w": 56, "d": 20, "h": 10, "angle": 0.0},
        {"name": "Altes_Werk_Buero", "category": "industrial", "type": "office", "x": 208, "z": 686, "w": 24, "d": 14, "h": 9, "angle": 0.0},
        {"name": "Altes_Werk_Kamin", "category": "vantage", "type": "chimney", "x": 80, "z": 698, "radius": 3.2, "h": 42, "angle": 0.0, "recon": True},

        # --- VDV:HOME Base: Ostmarkt / Großmarkt (clock tower moved cleanly north of Ostallee!) ---
        {"name": "Markthalle_Nord", "category": "civic", "type": "market_hall", "x": 2075, "z": 684, "w": 64, "d": 22, "h": 10, "angle": 0.0},
        {"name": "Markthalle_Sued", "category": "civic", "type": "market_hall", "x": 2075, "z": 830, "w": 60, "d": 20, "h": 10, "angle": 0.0},
        {"name": "Markt_Stand_1", "category": "workers", "type": "stall", "x": 2048, "z": 730, "w": 24, "d": 6, "h": 4, "angle": 0.0},
        {"name": "Markt_Stand_2", "category": "workers", "type": "stall", "x": 2096, "z": 730, "w": 24, "d": 6, "h": 4, "angle": 0.0},
        {"name": "Markt_Stand_3", "category": "workers", "type": "stall", "x": 2048, "z": 786, "w": 24, "d": 6, "h": 4, "angle": 0.0},
        {"name": "Markt_Stand_4", "category": "workers", "type": "stall", "x": 2096, "z": 786, "w": 24, "d": 6, "h": 4, "angle": 0.0},
        {"name": "Ostmarkt_Uhrturm", "category": "vantage", "type": "clock_tower", "x": 2142, "z": 726, "w": 11, "d": 11, "h": 34, "angle": 0.0, "recon": True},

        # --- Strategic Recon Vantage Towers (all clear of streets!) ---
        {"name": "Alter_Wasserturm_West", "category": "vantage", "type": "water_tower", "x": 455, "z": 935, "radius": 8.5, "h": 38, "angle": 0.0, "recon": True},
        {"name": "Hochhaus_Oststadt", "category": "vantage", "type": "highrise", "x": 1365, "z": 666, "w": 24, "d": 22, "h": 44, "angle": 0.0, "recon": True},
        {"name": "Hochhaus_Nordstadt", "category": "vantage", "type": "highrise", "x": 790, "z": 455, "w": 22, "d": 20, "h": 38, "angle": 0.0, "recon": True},
        {"name": "Aussichtsturm_Stadtpark", "category": "vantage", "type": "lookout_tower", "x": 1765, "z": 330, "radius": 6.0, "h": 30, "angle": 0.0, "recon": True},
        {"name": "Getreidesilo_Bahnhof", "category": "vantage", "type": "grain_silo", "x": 1605, "z": 1054, "w": 22, "d": 16, "h": 40, "angle": 0.0, "recon": True},

        # --- Old Town civic landmarks framing Marktplatz ---
        {"name": "Pfarrkirche_St_Barbara", "category": "vantage", "type": "church", "x": 910, "z": 728, "w": 30, "d": 15, "h": 46, "angle": 0.04, "recon": True},
        {"name": "Rathaus_Eisenbrueck", "category": "civic", "type": "townhall", "x": 978, "z": 722, "w": 24, "d": 13, "h": 18, "angle": -0.02},

        # --- Downtown Passenger Railway Station (Hauptbahnhof — clear of Ringstrasse & side streets) ---
        {"name": "Hauptbahnhof", "category": "rail", "type": "station", "x": 886, "z": 889, "w": 46, "d": 13, "h": 12, "angle": 0.02},
        {"name": "Bahnsteig_1", "category": "rail", "type": "platform", "x": 865, "z": 931, "w": 145, "d": 4.5, "h": 3.5, "angle": 0.02},
        {"name": "Bahnsteig_2", "category": "rail", "type": "platform", "x": 865, "z": 946, "w": 145, "d": 4.5, "h": 3.5, "angle": 0.02},

        # --- Two Schools (Gymnasium Nord & Volksschule Ost — clear of Ostallee!) ---
        {"name": "Gymnasium_Nord", "category": "school", "type": "school", "x": 815, "z": 300, "w": 44, "d": 16, "h": 13, "angle": 0.0},
        {"name": "Gymnasium_Turnhalle", "category": "school", "type": "gym", "x": 815, "z": 324, "w": 26, "d": 16, "h": 9, "angle": 0.0},
        {"name": "Volksschule_Ost", "category": "school", "type": "school", "x": 1470, "z": 768, "w": 44, "d": 14, "h": 12, "angle": 0.0},

        # --- Helipad / Aeroclub Hangars + Control Tower (served by Hangarweg) ---
        {"name": "Hangar_1", "category": "airfield", "type": "hangar", "x": 465, "z": 285, "w": 26, "d": 18, "h": 8, "angle": 0.0},
        {"name": "Hangar_2", "category": "airfield", "type": "hangar", "x": 502, "z": 285, "w": 26, "d": 18, "h": 8, "angle": 0.0},
        {"name": "Flugplatz_Turm", "category": "vantage", "type": "control_tower", "x": 430, "z": 288, "w": 12, "d": 12, "h": 24, "angle": 0.0, "recon": True},

        # --- Railyard depot, signal box & freight warehouses (clear of Suedbrueckenstrasse!) ---
        {"name": "Lokschuppen", "category": "rail", "type": "depot", "x": 1525, "z": 1054, "w": 72, "d": 20, "h": 11, "angle": 0.0},
        {"name": "Gueterhalle_1", "category": "rail", "type": "warehouse", "x": 1685, "z": 1054, "w": 66, "d": 20, "h": 9, "angle": 0.0},
        {"name": "Gueterhalle_2", "category": "rail", "type": "warehouse", "x": 1775, "z": 1054, "w": 66, "d": 20, "h": 9, "angle": 0.0},
        {"name": "Stellwerk", "category": "rail", "type": "utility", "x": 1435, "z": 1150, "w": 12, "d": 10, "h": 12, "angle": 0.0},

        # --- Great Factory / Steelworks (Eisenwerk — served by Werksstrasse_Sued!) ---
        {"name": "Walzwerk_Halle", "category": "industrial", "type": "hall", "x": 1630, "z": 1326, "w": 130, "d": 44, "h": 20, "angle": 0.0},
        {"name": "Stahlwerk_Halle", "category": "industrial", "type": "hall", "x": 1790, "z": 1328, "w": 124, "d": 46, "h": 26, "angle": 0.0},
        {"name": "Giesserei", "category": "industrial", "type": "hall", "x": 1645, "z": 1418, "w": 110, "d": 38, "h": 18, "angle": 0.0},
        {"name": "Lager_Ost", "category": "industrial", "type": "warehouse", "x": 1825, "z": 1418, "w": 100, "d": 32, "h": 12, "angle": 0.0},
        {"name": "Werksverwaltung", "category": "industrial", "type": "office", "x": 1500, "z": 1272, "w": 46, "d": 16, "h": 14, "angle": 0.0},
        {"name": "Hochofen_1", "category": "industrial", "type": "furnace", "x": 1915, "z": 1330, "radius": 11, "h": 48, "angle": 0.0},
        {"name": "Hochofen_2", "category": "industrial", "type": "furnace", "x": 1950, "z": 1330, "radius": 11, "h": 48, "angle": 0.0},
        {"name": "Gasometer", "category": "industrial", "type": "tank", "x": 1935, "z": 1412, "radius": 18, "h": 30, "angle": 0.0},
        {"name": "Schornstein_1", "category": "vantage", "type": "chimney", "x": 1882, "z": 1358, "radius": 3.4, "h": 64, "angle": 0.0, "recon": True},
        {"name": "Schornstein_2", "category": "vantage", "type": "chimney", "x": 1715, "z": 1356, "radius": 3.0, "h": 56, "angle": 0.0, "recon": True},
    ]
    for lm in landmarks:
        register(lm)

    def _populate_street_frontage(road_list, region_fn, category, btype, w_rng, d_rng, h_rng,
                                  setback_rng, gap_rng, pad, outbuilding_prob=0.0):
        """Place buildings naturally aligned to real streets with explicit street-to-door driveways
        and optional rear garages/sheds — eliminates artificial cookie-cutter grids!"""
        for r in road_list:
            pts = np.asarray(r["points"], dtype=float)
            if len(pts) < 2:
                continue
            seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
            s = np.r_[0.0, np.cumsum(seg)]
            total = float(s[-1])
            for side in (-1, 1):
                cur = float(rng.uniform(8.0, 16.0))
                while cur < total - 10.0:
                    i = min(int(np.searchsorted(s, cur, side="right")) - 1, len(pts) - 2)
                    frac = (cur - s[i]) / max(seg[i], 1e-6)
                    pos = pts[i] + frac * (pts[i + 1] - pts[i])
                    if not region_fn(pos[0], pos[1]):
                        cur += 14.0
                        continue
                    t = pts[i + 1] - pts[i]
                    tl = max(float(np.linalg.norm(t)), 1e-6)
                    tx, tz = t[0] / tl, t[1] / tl
                    nx, nz = -tz * side, tx * side
                    ang = math.atan2(tz, tx)
                    w = float(rng.uniform(*w_rng))
                    d = float(rng.uniform(*d_rng))
                    h = float(rng.uniform(*h_rng))
                    setback = float(rng.uniform(*setback_rng))
                    off = r["widthM"] * 0.5 + setback + d * 0.5
                    cx, cz = float(pos[0] + nx * off), float(pos[1] + nz * off)
                    if clear(cx, cz, w, d, ang, pad=pad):
                        # Record exact street-to-door driveway for rendering & fence-gate clearance
                        st_x = float(pos[0] + nx * (r["widthM"] * 0.5))
                        st_z = float(pos[1] + nz * (r["widthM"] * 0.5))
                        dr_x = float(pos[0] + nx * (r["widthM"] * 0.5 + setback))
                        dr_z = float(pos[1] + nz * (r["widthM"] * 0.5 + setback))
                        register({
                            "name": f"{category}_{len(buildings)}", "category": category, "type": btype,
                            "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                            "h": round(h, 2), "angle": round(ang, 4),
                            "driveway": [[round(st_x, 1), round(st_z, 1)], [round(dr_x, 1), round(dr_z, 1)]],
                        })
                        # Optional rear garage / shed / courtyard outbuilding
                        if rng.random() < outbuilding_prob:
                            ow, od = float(rng.uniform(4.8, 7.2)), float(rng.uniform(3.8, 5.4))
                            back = off + d * 0.5 + od * 0.5 + float(rng.uniform(3.5, 6.5))
                            shift = float(rng.uniform(-w * 0.35, w * 0.35))
                            ox = float(pos[0] + nx * back + tx * shift)
                            oz = float(pos[1] + nz * back + tz * shift)
                            if clear(ox, oz, ow, od, ang, pad=1.2):
                                register({
                                    "name": f"{category}_out_{len(buildings)}", "category": "workers", "type": "outbuilding",
                                    "x": round(ox, 2), "z": round(oz, 2), "w": round(ow, 2), "d": round(od, 2),
                                    "h": round(float(rng.uniform(3.4, 4.8)), 2), "angle": round(ang, 4),
                                })
                    cur += w + float(rng.uniform(*gap_rng))

    # 2. Historic Old Town (Altstadt — BOTH west and east banks, dense perimeter frontage!)
    _populate_street_frontage(
        [r for r in roads if r["name"].startswith(("Altstadt_", "Ringstrasse_", "Westallee"))],
        lambda px, pz: (755 <= px <= 1125 and 552 <= pz <= 908) or (1215 <= px <= 1395 and 575 <= pz <= 905),
        "old_town", "townhouse", (11.0, 17.5), (9.5, 13.0), (11.0, 17.0), (3.3, 4.2), (0.3, 1.5),
        pad=0.4, outbuilding_prob=0.14,
    )

    # 3. Plattenbau / 1960s-80s Residential Blocks (with explicit street-to-entrance footpaths)
    block_zones = [
        (680, 1035, 225, 540, 0.0),
        (1230, 1445, 455, 575, 0.0),
        (1405, 1945, 685, 1015, 0.02),
        (1230, 1405, 915, 1035, 0.0),
    ]
    for x0, x1, z0, z1, base_ang in block_zones:
        bx = x0 + 18.0
        while bx < x1 - 18.0:
            bz = z0 + 18.0
            while bz < z1 - 18.0:
                orient = base_ang if rng.random() < 0.62 else base_ang + math.pi * 0.5
                w = float(rng.uniform(32.0, 52.0))
                d = float(rng.uniform(11.0, 13.5))
                cx = bx + float(rng.uniform(-6.0, 6.0))
                cz = bz + float(rng.uniform(-6.0, 6.0))
                if clear(cx, cz, w, d, orient, pad=6.0):
                    register({
                        "name": f"Wohnblock_{len(buildings)}", "category": "blocks", "type": "apartment_block",
                        "x": round(cx, 2), "z": round(cz, 2), "w": round(w, 2), "d": round(d, 2),
                        "h": round(float(rng.uniform(15.0, 22.0)), 2), "angle": round(orient, 4),
                    })
                bz += float(rng.uniform(36.0, 50.0))
            bx += float(rng.uniform(48.0, 66.0))

    # 4. Workers' Settlement (street-aligned plots with driveways & backyard sheds — zero grid monotony!)
    _populate_street_frontage(
        [r for r in roads if r["name"].startswith(("Villen_EW_", "Sued_NS_", "Suedbruecken", "Arbeiter_O_", "Oststadt_", "Ostrand"))],
        lambda px, pz: (735 <= px <= 1095 and 965 <= pz <= 1395)
            or (1215 <= px <= 1390 and 1090 <= pz <= 1410)
            or (1860 <= px <= 2005 and 680 <= pz <= 1010)
            or (625 <= px <= 745 and 420 <= pz <= 620),
        "workers", "worker_house", (11.0, 16.5), (8.5, 10.8), (7.8, 10.8), (4.5, 8.0), (5.0, 12.0),
        pad=2.8, outbuilding_prob=0.45,
    )

    # 5. Western Villenviertel (street-aligned spacious villa plots with driveways & garages — zero grid monotony!)
    _populate_street_frontage(
        [r for r in roads if r["name"].startswith(("Villen_", "Westallee", "Westrand", "Nordzubringer", "Suedbruecken"))],
        lambda px, pz: (250 <= px <= 742 and 545 <= pz <= 1410),
        "villas", "villa", (13.0, 19.5), (10.0, 14.0), (7.5, 10.8), (7.5, 14.0), (14.0, 28.0),
        pad=7.0, outbuilding_prob=0.55,
    )

    # 6. Trees: Stadtpark groves, tree-lined boulevards, green buffer belts between districts,
    #    riverbanks, villa gardens, and wooded valley hills!
    trees = []
    park_groves = [
        (1530, 345, 58), (1625, 310, 52), (1835, 355, 62), (1855, 535, 65),
        (1525, 575, 55), (1685, 615, 50), (1775, 470, 38),
    ]
    for gx, gz, gr in park_groves:
        for _ in range(int(gr * 0.85)):
            a = float(rng.uniform(0, math.tau))
            rad = float(gr * math.sqrt(rng.random()))
            tx, tz = gx + math.cos(a) * rad, gz + math.sin(a) * rad
            if ((tx - 1725.0) / 72.0) ** 2 + ((tz - 395.0) / 44.0) ** 2 < 1.0:
                continue
            trees.append([round(tx, 1), round(tz, 1), round(float(rng.uniform(3.5, 6.2)), 1)])

    # Villa gardens & transitional green buffers between districts (e.g. Ringstrasse planty, rail green belt)
    for _ in range(440):
        tx, tz = float(rng.uniform(160, 760)), float(rng.uniform(520, 1430))
        if clear(tx, tz, 4.0, 4.0, 0.0, pad=1.0):
            trees.append([round(tx, 1), round(tz, 1), round(float(rng.uniform(3.0, 5.2)), 1)])
    # Green buffer trees along eastern blocks, railyard fringe, and northern hills
    for bx0, bx1, bz0, bz1, cnt in (
        (1380, 1445, 1085, 1430, 55),  # green buffer between workers & railyard/factory
        (730, 1060, 525, 565, 45),     # Ringstrasse Nord green belt (Planty)
        (1230, 1960, 445, 1020, 140),  # courtyard trees in Plattenbau estates
        (40, 1010, 15, 115, 110),      # northern wooded hills above Autobahn
        (1180, 2160, 15, 110, 120),    # NE wooded hills above Autobahn
    ):
        for _ in range(cnt):
            tx, tz = float(rng.uniform(bx0, bx1)), float(rng.uniform(bz0, bz1))
            if tz < 120 or clear(tx, tz, 4.5, 4.5, 0.0, pad=1.0):
                trees.append([round(tx, 1), round(tz, 1), round(float(rng.uniform(3.2, 5.6)), 1)])

    # Riverside trees
    for z_t in np.arange(200.0, 1460.0, 16.0):
        rx = float(eb.river_x(z_t))
        hw = float(eb.river_half_width(z_t))
        for side in (-1, 1):
            if rng.random() < 0.65:
                trees.append([round(rx + side * (hw + 11.0 + float(rng.uniform(0, 6))), 1),
                              round(z_t + float(rng.uniform(-4, 4)), 1),
                              round(float(rng.uniform(3.2, 5.0)), 1)])

    recon_vantages = [
        {"name": b["name"], "type": b["type"], "x": b["x"], "z": b["z"], "heightM": b["h"]}
        for b in buildings if b.get("recon")
    ]
    return buildings, zones, trees, recon_vantages
