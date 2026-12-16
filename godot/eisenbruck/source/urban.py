"""Urban, rail, industrial, and agricultural blockout generator for Eisenbrück.
Deterministic from plan.json seed. Produces streets, rail tracks, buildings with OBB collision
avoidance, agricultural parcel mosaic, and blockout integrity audit."""
import math
from pathlib import Path

import numpy as np

import eb_terrain as eb

wp = eb.wp

STREET_WIDTH = {"main": 7.6, "local": 5.6, "lane": 3.8, "service": 6.0}
STREET_COLOR = {"main": "#474a49", "local": "#646765", "lane": "#837e72", "service": "#5b5d5c"}


def _catmull_2d(pts, spacing=6.0):
    arr = np.asarray(pts, dtype=float)
    if len(arr) < 2:
        return arr
    if len(arr) == 2:
        dist = float(np.linalg.norm(arr[1] - arr[0]))
        n = max(2, int(round(dist / spacing)))
        return np.linspace(arr[0], arr[1], n + 1)
    return wp._catmull_rom(arr, spacing=spacing)


def build_streets(plan):
    streets = []
    for st in plan["streets"]:
        pts = _catmull_2d(st["points"], spacing=5.0)
        cls = st["class"]
        streets.append({
            "name": st["name"],
            "class": cls,
            "typology": st.get("typology"),
            "widthM": STREET_WIDTH.get(cls, 5.4),
            "points": pts.round(2).tolist(),
        })
    return streets


def build_rails(plan):
    rails = plan["rails"]
    tracks = []
    main_pts = _catmull_2d(rails["mainline"], spacing=6.0)
    tracks.append({"name": "Hauptstrecke", "kind": "main", "points": main_pts.round(2).tolist()})

    yard = rails["yard"]
    x0, x1, z0, n, pitch = yard["x0"], yard["x1"], yard["z0"], yard["tracks"], yard["pitch"]
    for i in range(n):
        zi = z0 + i * pitch
        # Lead-in and lead-out switch curves tying each siding back into the main throat.
        throat = 38.0 + i * 7.5
        pts = [
            [x0 - throat, z0],
            [x0 - throat * 0.45, z0 + (zi - z0) * 0.42],
            [x0, zi],
            [x1, zi],
            [x1 + throat * 0.45, z0 + (zi - z0) * 0.42],
            [x1 + throat, z0 + 6.0],
        ]
        tracks.append({"name": f"Gleis {i + 1}", "kind": "yard", "points": _catmull_2d(pts, spacing=6.0).round(2).tolist()})

    for spur in rails["spurs"]:
        tracks.append({"name": spur["name"], "kind": "spur", "points": _catmull_2d(spur["points"], spacing=5.5).round(2).tolist()})
    return tracks


def _poly_dist_sq(px, pz, segments):
    """Minimum squared distance from point (px, pz) to an array of segments (N, 4) [ax, az, bx, bz]."""
    if len(segments) == 0:
        return float("inf")
    ax, az, bx, bz = segments[:, 0], segments[:, 1], segments[:, 2], segments[:, 3]
    dx, dz = bx - ax, bz - az
    denom = dx * dx + dz * dz
    t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(denom, 1e-6), 0.0, 1.0)
    rx = px - (ax + t * dx)
    rz = pz - (az + t * dz)
    return float(np.min(rx * rx + rz * rz))


def _segments_from_lines(lines):
    segs = []
    widths = []
    for pts, w in lines:
        arr = np.asarray(pts, dtype=float)
        if len(arr) < 2:
            continue
        for a, b in zip(arr, arr[1:]):
            segs.append([a[0], a[1], b[0], b[1]])
            widths.append(w)
    if not segs:
        return np.empty((0, 4)), np.empty((0,))
    return np.asarray(segs, dtype=float), np.asarray(widths, dtype=float)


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
    """Separating Axis Theorem test for two rectangles (cx, cz, w, d, angle)."""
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


def _point_in_rect(x, z, rect, margin=0.0):
    x0, z0 = rect[0]
    x1, z1 = rect[1]
    return (x0 - margin <= x <= x1 + margin) and (z0 - margin <= z <= z1 + margin)


def _inside_plant(x, z, plan, margin=12.0):
    xs = [p[0] for p in plan["plant"]["fence"]]
    zs = [p[1] for p in plan["plant"]["fence"]]
    return (min(xs) - margin <= x <= max(xs) + margin) and (min(zs) - margin <= z <= max(zs) + margin)


def build_buildings(plan, routes, streets, rails, river, size, mf_districts=None):
    rng = np.random.default_rng(plan["seed"])
    buildings = []
    placed_obbs = []  # (cx, cz, w, d, angle)
    mf_districts = mf_districts or []

    # Clearance segments: main routes, service streets, Kuźnia Map district roads, and rail tracks.
    road_lines = [([[p[0], p[2]] for p in r["points"]], r["widthM"] * 0.5 + 3.0) for r in routes]
    road_lines += [(s["points"], s["widthM"] * 0.5 + 2.4) for s in streets]
    for d in mf_districts:
        for r in d["roads"]:
            rw = 4.2 if r["class"] in ("highway", "road") else (3.4 if r["class"] == "street" else 2.2)
            road_lines.append((r["points"], rw))
    road_segs, road_half = _segments_from_lines(road_lines)

    rail_lines = [(t["points"], 5.5) for t in rails]
    rail_segs, rail_half = _segments_from_lines(rail_lines)

    strip = plan["airfield"]["strip"]
    strip_segs, _ = _segments_from_lines([(strip, 18.0)])

    def register(b):
        buildings.append(b)
        if b.get("radius"):
            r = b["radius"] * 2.0
            placed_obbs.append((b["x"], b["z"], r, r, 0.0))
        else:
            placed_obbs.append((b["x"], b["z"], b["w"], b["d"], b["angle"]))

    # 1. Authored industrial, rail, airfield, and historic civic landmarks.
    for src, category in (
        (plan["plant"]["buildings"], "industrial"),
        (plan["rails"]["buildings"], "rail"),
        (plan["airfield"]["buildings"], "airfield"),
    ):
        for item in src:
            entry = {
                "name": item["name"],
                "category": category,
                "type": item["type"],
                "x": float(item["c"][0]),
                "z": float(item["c"][1]),
                "h": float(item["h"]),
                "angle": float(item.get("angle", 0.0)),
                "source": "authored",
            }
            if "radius" in item:
                entry["radius"] = float(item["radius"])
            else:
                entry["w"] = float(item["size"][0])
                entry["d"] = float(item["size"][1])
            register(entry)

    # 2. Kuźnia Map audited district buildings (already verified for door access, yards, and fences).
    for d in mf_districts:
        for b in d["buildings"]:
            register(b)

    def clear_for_building(cx, cz, w, d, angle, pad=1.4, allow_plant=False):
        if cx < 40 or cx > size["widthM"] - 40 or cz < 40 or cz > size["heightM"] - 40:
            return False
        if not allow_plant and _inside_plant(cx, cz, plan, margin=10.0):
            return False
        if not bool(eb.culvert_mask(cz, river)):
            rx = float(eb.river_x(cz, river))
            hw = float(eb.river_half_width(cz, river))
            if abs(cx - rx) < hw + river["bankM"] + max(w, d) * 0.55 + 4.0:
                return False
        if _poly_dist_sq(cx, cz, strip_segs) < (24.0 + max(w, d) * 0.5) ** 2:
            return False
        corners = _obb_corners(cx, cz, w + 1.0, d + 1.0, angle)
        sample_pts = np.vstack([corners, [[cx, cz]]])
        for px, pz in sample_pts:
            if len(road_segs):
                ax, az, bx, bz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
                dx, dz = bx - ax, bz - az
                t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
                d2 = (px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2
                if np.any(d2 < road_half ** 2):
                    return False
            if len(rail_segs):
                ax, az, bx, bz = rail_segs[:, 0], rail_segs[:, 1], rail_segs[:, 2], rail_segs[:, 3]
                dx, dz = bx - ax, bz - az
                t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
                d2 = (px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2
                if np.any(d2 < rail_half ** 2):
                    return False
        cand = (cx, cz, w, d, angle)
        for obb in placed_obbs:
            if _obb_overlap(cand, obb, pad=pad):
                return False
        return True

    # Altstadt civic anchors placed cleanly in the Old Town edge if clear.
    for civic in (
        {"name": "Pfarrkirche St. Barbara", "category": "civic", "type": "church", "x": 1440.0, "z": 1640.0, "w": 26.0, "d": 14.0, "h": 24.0, "angle": 0.08, "source": "authored"},
        {"name": "Rathaus Eisenbrueck", "category": "civic", "type": "townhall", "x": 1525.0, "z": 1642.0, "w": 22.0, "d": 13.0, "h": 15.0, "angle": 0.06, "source": "authored"},
    ):
        if clear_for_building(civic["x"], civic["z"], civic["w"], civic["d"], civic["angle"], pad=1.0):
            register(civic)

    def populate_line(pts, half_w, typo_name, label, sides=(-1, 1)):
        spec = plan["typologies"][typo_name]
        arr = np.asarray(pts, dtype=float)
        if len(arr) < 2:
            return
        seg_len = np.linalg.norm(np.diff(arr, axis=0), axis=1)
        s = np.r_[0.0, np.cumsum(seg_len)]
        total = float(s[-1])
        idx = 0
        for side in sides:
            cursor = float(rng.uniform(12.0, 22.0))
            while cursor < total - 14.0:
                w = float(rng.uniform(*spec["w"]))
                d = float(rng.uniform(*spec["d"]))
                h = float(rng.uniform(*spec["h"]))
                i = min(int(np.searchsorted(s, cursor, side="right")) - 1, len(arr) - 2)
                frac = (cursor - s[i]) / max(seg_len[i], 1e-6)
                pos = arr[i] + frac * (arr[i + 1] - arr[i])
                tang = arr[i + 1] - arr[i]
                tlen = float(np.linalg.norm(tang))
                if tlen < 1e-6:
                    cursor += w + 8.0
                    continue
                tx, tz = tang[0] / tlen, tang[1] / tlen
                nx, nz = -tz * side, tx * side
                ang = math.atan2(tz, tx)
                setback = spec["setback"] + float(rng.uniform(-0.8, 1.4))
                offset = half_w + max(2.8, setback) + d * 0.5
                cx, cz = float(pos[0] + nx * offset), float(pos[1] + nz * offset)
                if clear_for_building(cx, cz, w, d, ang, pad=2.0):
                    idx += 1
                    register({
                        "name": f"{label}_{idx}",
                        "category": typo_name,
                        "type": typo_name,
                        "x": round(cx, 2),
                        "z": round(cz, 2),
                        "w": round(w, 2),
                        "d": round(d, 2),
                        "h": round(h, 2),
                        "angle": round(ang, 4),
                        "roof": spec["roof"],
                        "source": "ribbon",
                    })
                cursor += w + float(rng.uniform(*spec["gap"]))

    # 3. Light industrial/commercial ribbons around railyard & airfield service roads.
    for st in streets:
        if st["typology"] == "gewerbe":
            populate_line(st["points"], st["widthM"] * 0.5, "gewerbe", st["name"].replace(" ", "_"))

    # 4. Connecting urban frontage along main arteries between West-Town, Arbeiter, Altstadt & Steelworks.
    route_by_key = {f"{r['from']}->{r['to']}": r for r in routes}
    for key, t0, t1, typo, label in (
        ("eb-west-town->eb-steelworks", 0.18, 0.72, "einfamilien", "Werkstrasse"),
        ("eb-steelworks->eb-south-bridge", 0.25, 0.85, "altstadt", "Uferstrasse"),
    ):
        r = route_by_key.get(key)
        if not r:
            continue
        pts = np.asarray([[p[0], p[2]] for p in r["points"]], dtype=float)
        i0, i1 = int(len(pts) * t0), int(len(pts) * t1)
        if i1 - i0 >= 2:
            populate_line(pts[i0:i1], r["widthM"] * 0.5 + 1.2, typo, label)

    # 5. Allotment garden huts (Schrebergärten) along northern riverside terrace.
    gaerten = next((d for d in plan["districts"] if d["id"] == "gaerten"), None)
    if gaerten:
        gx, gz = gaerten["center"]
        for ix in range(-3, 4):
            for iz in range(-4, 5):
                hx = gx + ix * 32.0 + float(rng.uniform(-4.0, 4.0))
                hz = gz + iz * 28.0 + float(rng.uniform(-4.0, 4.0))
                if ((hx - gx) / gaerten["radius"][0]) ** 2 + ((hz - gz) / gaerten["radius"][1]) ** 2 > 0.92:
                    continue
                if clear_for_building(hx, hz, 4.2, 3.4, 0.05, pad=3.5):
                    register({
                        "name": f"Garten_{ix}_{iz}",
                        "category": "allotment",
                        "type": "hut",
                        "x": round(hx, 2),
                        "z": round(hz, 2),
                        "w": 4.2,
                        "d": 3.4,
                        "h": 2.9,
                        "angle": 0.05,
                        "roof": "gable_tile",
                        "source": "allotment",
                    })

    return buildings


def build_fields(size, seed):
    """WARNO-style elongated agricultural strip fields arranged in valley-aligned macro-blocks,
    with varied crop tones and hedgerows along selected field margins."""
    rng = np.random.default_rng(seed + 77)
    W, H = size["widthM"], size["heightM"]
    fields = []
    palette = [
        ("meadow_light", (126, 138, 86)),
        ("meadow_dark",  (102, 118, 72)),
        ("stubble",      (166, 148, 92)),
        ("ploughed",     (122, 102, 78)),
        ("clover",       (110, 130, 80)),
        ("pasture",      (138, 142, 92)),
        ("wheat_late",   (174, 152, 88)),
    ]
    # Divide valley into ~600x550m macro-blocks, each with its own strip orientation (Styrian valley grain).
    bx = -100.0
    while bx < W + 100.0:
        bw = float(rng.uniform(480.0, 720.0))
        bz = -100.0
        while bz < H + 100.0:
            bh = float(rng.uniform(420.0, 620.0))
            orient = float(rng.choice([-0.22, -0.09, 0.04, 0.14, 0.26]))
            ca, sa = math.cos(orient), math.sin(orient)
            bcx, bcz = bx + bw * 0.5, bz + bh * 0.5
            # Subdivide macro-block into elongated strips (65-115 m wide x 150-260 m long).
            u = -bw * 0.55
            while u < bw * 0.55:
                sw = float(rng.uniform(62.0, 118.0))
                v = -bh * 0.55
                while v < bh * 0.55:
                    sh = float(rng.uniform(130.0, 240.0))
                    kind, rgb = palette[int(rng.integers(0, len(palette)))]
                    jitter = rng.integers(-9, 10, size=3)
                    color = tuple(int(np.clip(c + j, 45, 220)) for c, j in zip(rgb, jitter))
                    cu, cv = u + sw * 0.5, v + sh * 0.5
                    hw, hh = sw * 0.5 - 1.5, sh * 0.5 - 1.5
                    local = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
                    poly = [[round(bcx + (cu + lu) * ca - (cv + lv) * sa, 1),
                             round(bcz + (cu + lu) * sa + (cv + lv) * ca, 1)] for lu, lv in local]
                    fields.append({
                        "kind": kind, "color": color, "poly": poly,
                        "hedgerow": bool(rng.random() < 0.38),
                    })
                    v += sh
                u += sw
            bz += bh
        bx += bw
    return fields


def audit_blockout(contract, routes, bridges, buildings, rails, river, mf_audit=None):
    """Verify spatial contract, Kuźnia Map district audits, bridges, and blockout integrity."""
    issues = []
    unexpected = [b for b in bridges if b.get("unexpected")]
    if unexpected:
        issues.append(f"Unexpected open-river crossings: {[b['id'] for b in unexpected]}")
    real_bridges = [b for b in bridges if not b.get("unexpected")]
    if len(real_bridges) != 2:
        issues.append(f"Expected 2 open-river bridges, found {len(real_bridges)}")
    water_hits = 0
    for b in buildings:
        if not bool(eb.culvert_mask(b["z"], river)):
            rx = float(eb.river_x(b["z"], river))
            hw = float(eb.river_half_width(b["z"], river))
            if abs(b["x"] - rx) < hw:
                water_hits += 1
    if water_hits:
        issues.append(f"{water_hits} buildings overlap open river channel")
    for canon, built in zip(contract["routes"], routes):
        if built["geometryLengthM"] > canon["distanceM"] * 1.18:
            issues.append(f"Route {canon['from']}->{canon['to']} geometry {built['geometryLengthM']}m >> contract {canon['distanceM']}m")
    if mf_audit:
        for did, meta in mf_audit.items():
            if meta.get("findings", 0) > 0:
                issues.append(f"Kuźnia Map audit findings in {did}: {meta['findings']}")
    counts = {}
    for b in buildings:
        counts[b["category"]] = counts.get(b["category"], 0) + 1
    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "bridges": len(real_bridges),
        "buildingsTotal": len(buildings),
        "buildingsByCategory": counts,
        "railTracks": len(rails),
        "kuzniaMapDistricts": mf_audit or {},
    }

