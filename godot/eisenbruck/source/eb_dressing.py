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

    # 2. Property hedges & garden walls around villas and worker houses (organic urban scale!)
    for b in buildings:
        cat = b.get("category")
        if cat not in ("villas", "workers") or b.get("radius"):
            continue
        if rng.random() > (0.72 if cat == "villas" else 0.42):
            continue
        bx, bz, bw, bd, ang = b["x"], b["z"], b["w"], b["d"], b["angle"]
        ca, sa = math.cos(ang), math.sin(ang)
        # Place a neat hedge or low stone wall framing one or two sides of the lot
        for side_s in (-1.0, 1.0):
            if rng.random() > 0.58:
                continue
            off = bd * 0.5 + float(rng.uniform(4.5, 7.5))
            hx = bx - sa * off * side_s
            hz = bz + ca * off * side_s
            hlen = bw + float(rng.uniform(4.0, 9.0))
            kind = 1 if (cat == "villas" and rng.random() < 0.35) else 0
            hedges.append([round(hx, 2), round(sample_y(hx, hz), 2), round(hz, 2),
                           round(ang, 3), round(hlen, 1), kind])

    # Cemetery perimeter stone wall (x=108..252, z=384..536)
    for (wx, wz, wang, wlen) in (
        (180.0, 384.0, 0.0, 144.0), (180.0, 536.0, 0.0, 144.0),
        (108.0, 460.0, math.pi * 0.5, 152.0), (252.0, 460.0, math.pi * 0.5, 152.0),
    ):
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
