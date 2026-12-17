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

        # Parked 1980s cars along collector & residential streets (outside the river)
        if cls in ("street", "collector", "avenue") and total > 60.0:
            cur = float(rng.uniform(16.0, 42.0))
            while cur < total - 22.0:
                if rng.random() < 0.42:
                    i = min(int(np.searchsorted(s, cur, side="right")) - 1, len(pts) - 2)
                    frac = (cur - s[i]) / max(seg[i], 1e-6)
                    pos = pts[i] + frac * (pts[i + 1] - pts[i])
                    rx = float(eb.river_x(pos[1]))
                    if abs(pos[0] - rx) > float(eb.river_half_width(pos[1])) + 16.0:
                        t = pts[i + 1] - pts[i]
                        tl = max(float(np.linalg.norm(t)), 1e-6)
                        tx, tz = t[0] / tl, t[1] / tl
                        side = float(rng.choice([-1.0, 1.0]))
                        nx, nz = -tz * side, tx * side
                        cx = float(pos[0] + nx * (hw - 0.9))
                        cz = float(pos[1] + nz * (hw - 0.9))
                        yaw = math.atan2(tz, tx) + (0.0 if side > 0 else math.pi)
                        cars.append([round(cx, 2), round(sample_y(cx, cz), 2), round(cz, 2),
                                     round(yaw, 3), int(rng.integers(0, 6))])
                cur += float(rng.uniform(28.0, 68.0))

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
        # Place hedge/wall on rear or side of the lot (never across the front driveway or carriageway)
        for side_s in (-1.0, 1.0):
            if rng.random() > 0.62:
                continue
            off = bd * 0.5 + float(rng.uniform(4.2, 6.8))
            hx = bx - sa * off * side_s
            hz = bz + ca * off * side_s
            if drv:
                # Skip the side facing the driveway so gates/entries remain open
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
    # US:HOME (Altes Werk West — olive command tents & sandbag barricades)
    for tx, tz, tyaw in ((125, 725, 0.0), (155, 725, 0.0), (125, 788, 0.0), (160, 788, 0.0)):
        tents.append([tx, round(sample_y(tx, tz), 2), tz, tyaw, 0])
    # VDV:HOME (Fortified Ostmarkt — khaki tents & barricades)
    for tx, tz, tyaw in ((2045, 754, 0.0), (2080, 754, 0.0), (2112, 754, 0.0)):
        tents.append([tx, round(sample_y(tx, tz), 2), tz, tyaw, 1])

    # Sandbag / concrete barricades at base entrances and river bridge approaches
    for bx, bz, byaw in (
        (225, 742, 1.57), (225, 762, 1.57), (2015, 745, 1.57), (2015, 766, 1.57),
        (1062, 412, 1.57), (1158, 428, 1.57),
        (1118, 746, 1.57), (1216, 764, 1.57),
        (1100, 1072, 1.57), (1198, 1088, 1.57),
    ):
        barricades.append([bx, round(sample_y(bx, bz), 2), bz, byaw])

    return {
        "lamps": lamps,
        "cars": cars,
        "hedges": hedges,
        "containers": containers,
        "tents": tents,
        "barricades": barricades,
    }
