"""Urban dressing & RTS tactical cover generator for Eisenbrück 1985:
- Street lamps along arterials, promenades, and Ringstraße
- 1980s civilian parked cars along curbs, Hauptbahnhof, housing lots, and Ostmarkt
- Property hedges & low garden walls around villas, workers' yards, and cemetery
- Industrial shipping containers & steel stacks in the railyard, Eisenwerk, and Altes Werk West
- Military tents & sandbag/concrete barricades at US:HOME (Altes Werk) & VDV:HOME (Ostmarkt)."""
import math
import numpy as np

import eb_terrain as eb


def generate_dressing(roads, buildings, sample_y, seed=198509):
    rng = np.random.default_rng(seed)
    lamps = []       # [x, y, z, yaw]
    cars = []        # [x, y, z, yaw, color_idx]
    hedges = []      # [x, y, z, yaw, length_m, kind]  (kind: 0=hedge, 1=stone_wall)
    containers = []  # [x, y, z, yaw, color_idx]
    tents = []       # [x, y, z, yaw, side]            (side: 0=US olive, 1=VDV khaki)
    barricades = []  # [x, y, z, yaw]

    # 1. Street lamps & curb-parked 1980s civilian cars along urban roads
    for r in roads:
        cls = r["class"]
        if cls == "park_path":
            continue
        pts = np.asarray(r["points"], dtype=float)
        if len(pts) < 2:
            continue
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        s = np.r_[0.0, np.cumsum(seg)]
        total = float(s[-1])
        hw = r["widthM"] * 0.5

        # Street lamps along arterials, avenues, and Ringstrasse
        if cls in ("arterial", "avenue"):
            step = 38.0
            cur = 18.0
            side_i = 0
            while cur < total - 18.0:
                i = min(int(np.searchsorted(s, cur, side="right")) - 1, len(pts) - 2)
                frac = (cur - s[i]) / max(seg[i], 1e-6)
                pos = pts[i] + frac * (pts[i + 1] - pts[i])
                rx = float(eb.river_x(pos[1]))
                if abs(pos[0] - rx) > float(eb.river_half_width(pos[1])) + 6.0:
                    t = pts[i + 1] - pts[i]
                    tl = max(float(np.linalg.norm(t)), 1e-6)
                    tx, tz = t[0] / tl, t[1] / tl
                    side = 1.0 if side_i % 2 == 0 else -1.0
                    nx, nz = -tz * side, tx * side
                    lx = float(pos[0] + nx * (hw + 1.4))
                    lz = float(pos[1] + nz * (hw + 1.4))
                    lamps.append([round(lx, 2), round(sample_y(lx, lz), 2), round(lz, 2),
                                  round(math.atan2(nz, nx), 3)])
                side_i += 1
                cur += step

    # 1b. Authentic 1985 Austrian civilian vehicle fleet (GLB from Waldpass civil_vehicles + Steyr truck)
    # Format: [x, y, z, yaw, glb_key]  (note: civil_vehicles nose faces +Z, so yaw=atan2(dx, dz))
    glb_vehicles = []
    sedan_keys = ["veh_golf1", "veh_golf2", "veh_golf2_forest", "veh_w123", "veh_w123_forest", "veh_t3", "veh_t3_beige"]

    def add_veh(vx, vz, yaw_rad, key):
        glb_vehicles.append([round(float(vx), 2), round(sample_y(vx, vz), 2), round(float(vz), 2),
                             round(float(yaw_rad), 3), key])

    # Park cars cleanly along residential/collector streets (respecting river & bridges)
    for r in roads:
        cls = r["class"]
        if cls not in ("street", "collector", "avenue"):
            continue
        pts = np.asarray(r["points"], dtype=float)
        if len(pts) < 2:
            continue
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        s = np.r_[0.0, np.cumsum(seg)]
        total = float(s[-1])
        hw = r["widthM"] * 0.5
        if total < 65.0:
            continue
        cur = float(rng.uniform(20.0, 48.0))
        while cur < total - 24.0:
            if rng.random() < 0.34:
                i = min(int(np.searchsorted(s, cur, side="right")) - 1, len(pts) - 2)
                frac = (cur - s[i]) / max(seg[i], 1e-6)
                pos = pts[i] + frac * (pts[i + 1] - pts[i])
                rx = float(eb.river_x(pos[1]))
                if abs(pos[0] - rx) > float(eb.river_half_width(pos[1])) + 18.0:
                    t = pts[i + 1] - pts[i]
                    tl = max(float(np.linalg.norm(t)), 1e-6)
                    tx, tz = t[0] / tl, t[1] / tl
                    side = float(rng.choice([-1.0, 1.0]))
                    nx, nz = -tz * side, tx * side
                    cx = float(pos[0] + nx * (hw - 1.15))
                    cz = float(pos[1] + nz * (hw - 1.15))
                    # Nose faces +Z in local mesh: Godot rotation.y = atan2(dx, dz)
                    vyaw = math.atan2(tx, tz) + (0.0 if side > 0 else math.pi)
                    add_veh(cx, cz, vyaw, str(rng.choice(sedan_keys)))
            cur += float(rng.uniform(36.0, 82.0))

    # Park family cars in villa & worker driveways (natural residential life)
    for b in buildings:
        drv = b.get("driveway")
        if not drv or b.get("type") == "outbuilding":
            continue
        if rng.random() < 0.28:
            p0, p1 = drv[0], drv[1]
            # Mid-point of driveway near house
            vx = p0[0] * 0.38 + p1[0] * 0.62
            vz = p0[1] * 0.38 + p1[1] * 0.62
            vyaw = math.atan2(p0[0] - p1[0], p0[1] - p1[1])
            key = str(rng.choice(["veh_w123", "veh_golf2", "veh_golf1", "veh_golf2_forest", "veh_w123_forest"]))
            add_veh(vx, vz, vyaw, key)

    # Curated civic, transit & industrial vehicles:
    # 2 iconic yellow ÖBB/Post Postbuses at Hauptbahnhof & Oststadt stops (clean clearance from parked cars)
    add_veh(892.5, 903.5, math.pi * 0.5, "veh_postbus")
    add_veh(1418, 746.5, math.pi * 0.5, "veh_postbus")
    # Hauptbahnhof forecourt parking bay cars
    for i, key in enumerate(["veh_golf2", "veh_w123", "veh_t3", "veh_golf1", "veh_w123_forest"]):
        add_veh(854 + i * 4.6, 902.5, 0.0, key)
    # Marktplatz civic parking & yellow Post T3 van
    add_veh(928, 714.5, 0.0, "veh_w123")
    add_veh(934, 714.5, 0.0, "veh_golf1")
    add_veh(941, 714.5, 0.0, "veh_t3")
    # Tankstelle (fuel station) customers
    add_veh(622, 398, math.pi * 0.5, "veh_golf2")
    add_veh(630, 393, math.pi * 0.5, "veh_w123_forest")
    # Steyr 91 trucks at Eisenwerk, Railyard freight sheds, Ostmarkt & Altes Werk West
    for tx, tz, tyaw in (
        (1620, 1272, math.pi * 0.5), (1795, 1364, 0.0), (1680, 1068, math.pi * 0.5),
        (2038, 756, -math.pi * 0.5), (165, 752, math.pi * 0.5),
    ):
        add_veh(tx, tz, tyaw, "veh_truck_steyr")

    # 1c. Authentic 1985 Austrian Street Infrastructure, Public Spaces, Shops & Backyard Props (GLB)
    # Format: [x, y, z, yaw, glb_key]
    glb_props = []

    def add_prop(px, pz, yaw_rad, key):
        glb_props.append([round(float(px), 2), round(sample_y(px, pz), 2), round(float(pz), 2),
                          round(float(yaw_rad), 3), key])

    def snap_shop_to_facade(target_x, target_z, key):
        best = None
        best_d2 = 1e9
        for b in buildings:
            if b.get("category") != "old_town" or b.get("radius"):
                continue
            d2 = (b["x"] - target_x) ** 2 + (b["z"] - target_z) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best = b
        if best is None:
            add_prop(target_x, target_z, 0.0, key)
            return target_x, target_z
        ang = -best["angle"]
        # Mount flush on the south-facing (+Z) facade of the townhouse
        sx = best["x"] + math.sin(ang) * (best["d"] * 0.5 + 0.1)
        sz = best["z"] + math.cos(ang) * (best["d"] * 0.5 + 0.1)
        add_prop(sx, sz, ang, key)
        return sx, sz

    # 4 major urban intersections with 3-aspect Austrian traffic lights (Ampeln)
    for ix, iz in ((1102, 754), (1238, 754), (910, 910), (1415, 754)):
        add_prop(ix - 7.5, iz - 7.5, 0.0, "prop_traffic_light")
        add_prop(ix + 7.5, iz + 7.5, math.pi, "prop_traffic_light")

    # 6 regional Postbus stops (bus shelter + litter bin + street sign)
    bus_stops = [
        (892, 898.5, 0.0),      # Hauptbahnhof
        (962, 744.5, 0.0),      # Marktplatz / Altstadt
        (1258, 744.5, 0.0),     # Altstadt Ost / Alte Brücke
        (1418, 739.5, 0.0),     # Oststadt / Volksschule
        (845, 486.0, 0.0),      # Nordstadt Plattenbau
        (540, 742.5, 0.0),      # Villenviertel Hauptstrasse
    ]
    for bx, bz, byaw in bus_stops:
        add_prop(bx, bz, byaw, "prop_bus_shelter")
        add_prop(bx + 2.3, bz + 0.2, byaw, "prop_litter_bin")
        add_prop(bx - 2.4, bz + 0.4, byaw, "prop_sign_street")

    # 6 curated local businesses & civic services (snapped flush onto real building facades!)
    # 1) Bäckerei Gruber (Old Town townhouse facing Marktplatz)
    bx, bz = snap_shop_to_facade(936, 694, "prop_shop_bakery")
    add_prop(bx - 2.6, bz + 1.4, 0.2, "prop_produce")
    add_prop(bx + 2.8, bz + 1.4, 0.0, "prop_bike_stand")
    add_prop(bx + 2.4, bz + 1.7, 0.15, "prop_bike")
    # 2) Stadt-Apotheke (Hauptstrasse / Altstadt)
    ax, az = snap_shop_to_facade(1022, 732, "prop_shop_apotheke")
    add_prop(ax + 3.0, az + 1.4, 0.0, "prop_bench")
    add_prop(ax + 4.8, az + 1.4, 0.0, "prop_litter_bin")
    # 3) Gasthof zur Eisenbrücke (Alte Brücke west approach)
    gx, gz = snap_shop_to_facade(1084, 732, "prop_shop_gasthof")
    add_prop(gx - 3.6, gz + 1.8, 0.0, "prop_picnic")
    add_prop(gx + 3.6, gz + 1.8, 0.1, "prop_picnic")
    add_prop(gx + 6.2, gz + 1.4, 0.0, "prop_bike_stand")
    add_prop(gx + 6.5, gz + 1.7, -0.1, "prop_bike")
    # 4) Postamt Eisenbrück (mounted flush on Hauptbahnhof south wall z=895.5)
    add_prop(872, 895.6, 0.0, "prop_shop_post")
    add_prop(868, 898.2, 0.0, "prop_post_box")
    add_prop(865, 898.2, 0.0, "prop_phone_box")
    # 5) Tankstelle & Kfz-Werkstatt (Nordzubringer / A9 road)
    add_prop(626, 396, 0.0, "prop_canopy_tankstelle")
    add_prop(622, 396, math.pi * 0.5, "prop_pump_island")
    add_prop(630, 396, math.pi * 0.5, "prop_pump_island")
    add_prop(637, 392, 0.0, "prop_tools")
    add_prop(639, 394, 0.3, "prop_delivery")
    # 6) Tabak-Trafik Kiosks (Marktplatz & Hauptbahnhof)
    add_prop(956, 738, 0.0, "prop_kiosk")
    add_prop(960, 738, 0.0, "prop_phone_box")
    add_prop(953, 738, 0.0, "prop_post_box")
    add_prop(904, 898, 0.0, "prop_kiosk")

    # Marktplatz public benches, bins & market produce stalls (clear of parking bay at z=714.5!)
    for mx, mz, myaw in ((936, 728, 0.0), (946, 728, 0.0), (956, 728, 0.0), (944, 723, math.pi)):
        add_prop(mx, mz, myaw, "prop_bench")
    add_prop(933, 728, 0.0, "prop_litter_bin")
    add_prop(959, 728, 0.0, "prop_litter_bin")
    add_prop(946, 735, 0.2, "prop_produce")
    add_prop(950, 735, -0.1, "prop_delivery")

    # Stadtpark benches, picnic tables, playground swings & bike stands
    for px, pz, pyaw in (
        (1652, 462, 0.4), (1668, 456, -0.3), (1715, 438, 0.0), (1745, 438, 0.0),
        (1610, 480, 0.8), (1565, 515, 0.2), (1785, 495, -0.5),
    ):
        add_prop(px, pz, pyaw, "prop_bench")
    for px, pz, pyaw in ((1635, 425, 0.2), (1642, 422, -0.1), (1775, 455, 0.4), (1782, 452, 0.0)):
        add_prop(px, pz, pyaw, "prop_picnic")
    add_prop(1615, 445, 0.3, "prop_play_swing")
    add_prop(1624, 448, 0.1, "prop_play_swing")
    add_prop(1495, 455, 0.0, "prop_bike_stand")
    add_prop(1495, 457, 0.0, "prop_litter_bin")

    # Both schools (Gymnasium Nord & Volksschule Ost): bike racks, bikes, swings & crossing signs
    for sx, sz in ((838, 315), (1452, 780)):
        add_prop(sx, sz, 0.0, "prop_bike_stand")
        add_prop(sx + 0.5, sz + 0.3, 0.1, "prop_bike")
        add_prop(sx - 0.4, sz + 0.3, -0.1, "prop_bike")
        add_prop(sx + 8.0, sz + 4.0, 0.0, "prop_play_swing")
        add_prop(sx + 4.0, sz + 2.0, 0.0, "prop_bench")
        add_prop(sx - 4.0, sz - 6.0, 0.0, "prop_sign_crossing")

    # Road signs (speed 50, crossing, direction) & cast-iron red fire hydrants along arterials
    for hx, hz in (
        (450, 745), (650, 745), (840, 745), (1040, 745), (1280, 745), (1520, 745), (1760, 745), (1950, 745),
        (1048, 520), (1092, 680), (1105, 960), (1218, 660), (1210, 960), (880, 902),
    ):
        add_prop(hx, hz, 0.0, "prop_hydrant")
    for sx, sz, skey in (
        (360, 744, "prop_sign_speed"), (1920, 744, "prop_sign_speed"),
        (1095, 744, "prop_sign_crossing"), (1245, 744, "prop_sign_crossing"),
        (878, 904, "prop_sign_crossing"), (1055, 412, "prop_sign_direction"),
        (1095, 1072, "prop_sign_direction"), (612, 388, "prop_sign_direction"),
    ):
        add_prop(sx, sz, 0.0, skey)

    # Backyard greenhouses in Villenviertel gardens & playground swings in Plattenbau courtyards
    gh_count = 0
    for b in buildings:
        if b.get("category") == "villas" and b.get("type") != "outbuilding" and gh_count < 16:
            if rng.random() < 0.18:
                ang = b["angle"]
                gx = b["x"] + math.sin(ang) * (b["d"] * 0.5 + 5.2)
                gz = b["z"] - math.cos(ang) * (b["d"] * 0.5 + 5.2)
                add_prop(gx, gz, ang, "prop_greenhouse")
                gh_count += 1
    for px, pz in ((795, 405), (905, 425), (1565, 895), (1795, 895)):
        add_prop(px, pz, 0.2, "prop_play_swing")
        add_prop(px + 5.0, pz, 0.0, "prop_bench")
        add_prop(px + 7.2, pz, 0.0, "prop_litter_bin")

    # Wooden utility poles along outer suburban/approach roads
    for ux in range(280, 720, 55):
        add_prop(ux, 595, 0.0, "prop_utility_pole")
    for ux in range(1520, 1980, 60):
        add_prop(ux, 265, 0.0, "prop_utility_pole")

    # 2. Property hedges & garden walls around villas and worker houses (never crossing roads or driveways!)
    import city_layout as cl
    road_lines = [(r["points"], r["widthM"] * 0.5 + 1.4) for r in roads if r["class"] != "park_path"]
    road_segs, road_half = cl._segs_from_lines(road_lines)

    def _hedge_clear(hx, hz, hyaw, hlen):
        ca, sa = math.cos(hyaw), math.sin(hyaw)
        for u in np.linspace(-hlen * 0.48, hlen * 0.48, max(3, int(hlen / 5.0))):
            px, pz = hx + u * ca, hz + u * sa
            if len(road_segs):
                ax, az, bxx, bzz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
                dx, dz = bxx - ax, bzz - az
                t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
                if np.any((px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2 < road_half ** 2):
                    return False
        return True

    for b in buildings:
        cat = b.get("category")
        if cat not in ("villas", "workers") or b.get("radius") or b.get("type") == "outbuilding":
            continue
        if rng.random() > (0.72 if cat == "villas" else 0.45):
            continue
        bx, bz, bw, bd, ang = b["x"], b["z"], b["w"], b["d"], b["angle"]
        ca, sa = math.cos(ang), math.sin(ang)
        drv = b.get("driveway")
        for side_s in (-1.0, 1.0):
            if rng.random() > 0.62:
                continue
            off = bd * 0.5 + float(rng.uniform(4.2, 6.8))
            hx = bx - sa * off * side_s
            hz = bz + ca * off * side_s
            if drv:
                mx, mz = (drv[0][0] + drv[1][0]) * 0.5, (drv[0][1] + drv[1][1]) * 0.5
                if (hx - mx) ** 2 + (hz - mz) ** 2 < (bw * 0.55) ** 2:
                    continue
            hlen = bw + float(rng.uniform(3.0, 7.0))
            if not _hedge_clear(hx, hz, ang, hlen):
                continue
            kind = 1 if (cat == "villas" and rng.random() < 0.35) else 0
            hedges.append([round(hx, 2), round(sample_y(hx, hz), 2), round(hz, 2),
                           round(ang, 3), round(hlen, 1), kind])

    # Cemetery perimeter stone wall (checked against nearby roads)
    for (wx, wz, wang, wlen) in (
        (180.0, 384.0, 0.0, 136.0), (180.0, 536.0, 0.0, 136.0),
        (108.0, 460.0, math.pi * 0.5, 144.0), (242.0, 460.0, math.pi * 0.5, 144.0),
    ):
        if _hedge_clear(wx, wz, wang, wlen):
            hedges.append([wx, round(sample_y(wx, wz), 2), wz, round(wang, 3), wlen, 1])

    # 3. Industrial shipping containers & cargo stacks (Railyard, Eisenwerk, Altes Werk West)
    container_zones = [
        (1465, 1595, 1218, 1236, 12),   # Railyard south loading apron
        (1655, 1885, 1218, 1236, 18),   # Railyard container yard
        (1520, 1615, 1365, 1390, 10),   # Eisenwerk west yard
        (1715, 1865, 1368, 1390, 12),   # Eisenwerk central yard
        (85, 185, 720, 740, 8),         # US:HOME Altes Werk timber/supply yard
        (85, 185, 780, 800, 8),         # US:HOME Altes Werk south yard
    ]
    for x0, x1, z0, z1, count in container_zones:
        for _ in range(count):
            cx = float(rng.uniform(x0, x1))
            cz = float(rng.uniform(z0, z1))
            yaw = float(rng.choice([0.0, 0.05, -0.05, math.pi * 0.5]))
            containers.append([round(cx, 2), round(sample_y(cx, cz), 2), round(cz, 2),
                               round(yaw, 3), int(rng.integers(0, 5))])

    # 4. Military field fortifications (1985 Cold War atmosphere at both bases & bridge checkpoints!)
    for tx, tz, tyaw in ((125, 725, 0.0), (155, 725, 0.0), (125, 788, 0.0), (160, 788, 0.0)):
        tents.append([tx, round(sample_y(tx, tz), 2), tz, tyaw, 0])
    for tx, tz, tyaw in ((2045, 754, 0.0), (2080, 754, 0.0), (2112, 754, 0.0)):
        tents.append([tx, round(sample_y(tx, tz), 2), tz, tyaw, 1])

    for bx, bz, byaw in (
        (225, 742, 1.57), (225, 762, 1.57), (2015, 745, 1.57), (2015, 766, 1.57),
        (1062, 412, 1.57), (1158, 428, 1.57),
        (1118, 746, 1.57), (1216, 764, 1.57),
        (1100, 1072, 1.57), (1198, 1088, 1.57),
    ):
        barricades.append([bx, round(sample_y(bx, bz), 2), bz, byaw])

    return {
        "lamps": lamps,
        "cars": [],
        "glb_vehicles": glb_vehicles,
        "glb_props": glb_props,
        "hedges": hedges,
        "containers": containers,
        "tents": tents,
        "barricades": barricades,
    }
