"""Prompt 4, Iteration I — Tactical Infantry Environment for Eisenbrück 1985:
- Independent gameplay property registry (cover, concealment, blocksLos, collision, passability, building role)
  aligned with simulation/engine/terrain_los.js and simulation/design/maps/eisenbruck.json.
- 3D volumetric concealment vegetation (tall grass, river reeds, ferns, brambles, saplings) in 14 named
  organic belts (riverbanks, Stadtpark, railyard margins, industrial verges, garden hedgerows, forest edges)
  respecting roads, bridges, driveways, open plazas, and helicopter LZs.
- Natural urban physical cover clusters (concrete kerbs, timber stacks, cargo palettes, abandoned/evacuation
  civilian vehicles) with zero repetitive cover rows."""
import math
import numpy as np

import eb_terrain as eb


# Independent gameplay properties per asset category.
# Cover & concealment use simulation/engine/terrain_los.js 0..100 scale.
# NOTE: Current MatchEngine v0.9 evaluates cover/concealment/blocksLos at site level;
# per-building entry points and interior capacities are exported as preparatory integration data.
ASSET_GAMEPLAY_REGISTRY = {
    # --- Buildings ---
    "old_town": {
        "coverClass": "hard", "coverValue": 75, "concealmentValue": 45, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 2,
        "simStatus": "abstract_site_cover_only",
    },
    "block": {
        "coverClass": "hard", "coverValue": 80, "concealmentValue": 50, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 3,
        "simStatus": "abstract_site_cover_only",
    },
    "workers": {
        "coverClass": "hard", "coverValue": 65, "concealmentValue": 35, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 1,
        "simStatus": "abstract_site_cover_only",
    },
    "villas": {
        "coverClass": "hard", "coverValue": 65, "concealmentValue": 35, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 2,
        "simStatus": "abstract_site_cover_only",
    },
    "industrial": {
        "coverClass": "hard", "coverValue": 75, "concealmentValue": 40, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 3,
        "simStatus": "abstract_site_cover_only",
    },
    "civic": {
        "coverClass": "hard", "coverValue": 75, "concealmentValue": 40, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 2,
        "simStatus": "abstract_site_cover_only",
    },
    "school": {
        "coverClass": "hard", "coverValue": 75, "concealmentValue": 40, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "entry_ready", "maxSquads": 3,
        "simStatus": "abstract_site_cover_only",
    },
    "vantage": {
        "coverClass": "hard", "coverValue": 70, "concealmentValue": 30, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "recon_vantage_ready", "maxSquads": 1,
        "simStatus": "abstract_site_cover_only",
    },
    "rail_wagon": {
        "coverClass": "hard", "coverValue": 55, "concealmentValue": 40, "blocksLos": True,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "blocking_cover", "maxSquads": 0,
        "simStatus": "abstract_site_cover_only",
    },
    "outbuilding": {
        "coverClass": "partial", "coverValue": 35, "concealmentValue": 25, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "blocking_cover", "maxSquads": 0,
        "simStatus": "abstract_site_cover_only",
    },
    # --- Physical Urban Cover (separate from concealment!) ---
    "concrete_kerb": {
        "coverClass": "hard", "coverValue": 60, "concealmentValue": 10, "blocksLos": False,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": True,
        "buildingRole": "ambient_cover",
    },
    "stone_wall": {
        "coverClass": "hard", "coverValue": 60, "concealmentValue": 15, "blocksLos": False,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": True,
        "buildingRole": "ambient_cover",
    },
    "shipping_container": {
        "coverClass": "hard", "coverValue": 65, "concealmentValue": 35, "blocksLos": True,
        "collision": "solid", "vehiclePassable": False, "infantryPassable": False,
        "buildingRole": "blocking_cover",
    },
    "fallenwood": {
        "coverClass": "partial", "coverValue": 35, "concealmentValue": 15, "blocksLos": False,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": True,
        "buildingRole": "ambient_cover",
    },
    "civilian_vehicle": {
        "coverClass": "partial", "coverValue": 35, "concealmentValue": 15, "blocksLos": False,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": True,
        "buildingRole": "ambient_cover",
    },
    "barricade": {
        "coverClass": "hard", "coverValue": 65, "concealmentValue": 15, "blocksLos": False,
        "collision": "vehicle_blocking", "vehiclePassable": False, "infantryPassable": True,
        "buildingRole": "ambient_cover",
    },
    # --- Volumetric Concealment Vegetation (concealment WITHOUT hard cover or vehicle barrier!) ---
    "tac_grass_tall": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 35, "blocksLos": False,
        "collision": "none", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    "tac_reed_tall": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 50, "blocksLos": False,
        "collision": "none", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    "tac_fern_colony": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 30, "blocksLos": False,
        "collision": "none", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    "tac_bramble": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 55, "blocksLos": False,
        "collision": "infantry_passable", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    "tac_sapling": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 65, "blocksLos": True,
        "collision": "infantry_passable", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    "hedge": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 45, "blocksLos": False,
        "collision": "infantry_passable", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "concealment_only",
    },
    # --- Decorative street furniture (collision without meaningful ballistic cover) ---
    "street_sign_or_lamp": {
        "coverClass": "none", "coverValue": 0, "concealmentValue": 0, "blocksLos": False,
        "collision": "decorative", "vehiclePassable": True, "infantryPassable": True,
        "buildingRole": "decorative",
    },
}


def build_building_registry(buildings):
    """Build per-building tactical metadata (role, cover, preparatory entry point) without altering sim rules."""
    summary = {}
    entries = []
    for idx, b in enumerate(buildings):
        cat = b.get("category", "civic")
        if b.get("type") == "outbuilding":
            reg_key = "outbuilding"
        elif cat == "rail_wagon":
            reg_key = "rail_wagon"
        elif cat in ASSET_GAMEPLAY_REGISTRY:
            reg_key = cat
        else:
            reg_key = "civic"
        spec = ASSET_GAMEPLAY_REGISTRY[reg_key]
        role = spec["buildingRole"]
        summary[role] = summary.get(role, 0) + 1
        if role in ("entry_ready", "recon_vantage_ready"):
            ang = b.get("angle", 0.0)
            bd = b.get("d", b.get("radius", 5.0) * 2.0)
            ex = round(b["x"] + math.sin(-ang) * (bd * 0.5 + 1.2), 1)
            ez = round(b["z"] + math.cos(-ang) * (bd * 0.5 + 1.2), 1)
            entries.append({
                "id": f"bldg_{idx}",
                "name": b.get("name", f"{cat}_{idx}"),
                "category": cat,
                "role": role,
                "coverValue": spec["coverValue"],
                "maxSquads": spec.get("maxSquads", 1),
                "entryPoint": [ex, ez],
            })
    return {
        "simIntegrationNote": (
            "MatchEngine v0.9 evaluates cover/concealment/blocksLos at sector/site level; "
            "per-building entry points and squad capacities are exported as preparatory data."
        ),
        "roleCounts": summary,
        "entryReadyCount": len(entries),
        "sampleEntries": entries[:24],
    }


def generate_tactical_layer(roads, highways, rails, buildings, zones, sample_y, seed=19850927):
    """Generate 3D concealment vegetation belts and natural urban/industrial physical cover clusters."""
    rng = np.random.default_rng(seed)
    import city_layout as cl

    road_lines = [(r["points"], r["widthM"] * 0.5 + 2.2) for r in roads if r["class"] != "park_path"]
    for lane in highways["lanes"]:
        road_lines.append((lane, 9.5))
    for ramp in highways["ramps"]:
        road_lines.append((ramp, 7.0))
    road_segs, road_half = cl._segs_from_lines(road_lines)
    rail_segs, rail_half = cl._segs_from_lines([(t["points"], 3.6) for t in rails])

    # Pre-collect building bounding circles for fast exclusion
    b_xy = np.array([[b["x"], b["z"]] for b in buildings], dtype=float)
    b_rad = np.array([
        (b["radius"] + 2.0) if b.get("radius") else (math.hypot(b["w"], b["d"]) * 0.52 + 1.4)
        for b in buildings
    ], dtype=float)

    def _clear(px, pz, allow_near_rail=False, allow_near_river=False):
        if px < 25 or px > 2175 or pz < 25 or pz > 1475:
            return False
        # Never clutter helicopter LZ field, Marktplatz, or school sports fields
        for zkey in ("helipad_field", "marktplatz", "school_n_field", "school_e_field"):
            zx, zz, zrx, zrz = zones[zkey]
            if abs(px - zx) < zrx - 4.0 and abs(pz - zz) < zrz - 4.0:
                return False
        # Keep out of open river water (unless placing reeds right on the wet bank!)
        rx = float(eb.river_x(pz))
        rhw = float(eb.river_half_width(pz))
        dist_river = abs(px - rx) - rhw
        if dist_river < (0.8 if allow_near_river else 4.5):
            return False
        # Keep out of Stadtpark pond water
        px_p, pz_p, prx, prz = zones["park_pond"]
        p_norm = ((px - px_p) / max(prx, 1.0)) ** 2 + ((pz - pz_p) / max(prz, 1.0)) ** 2
        if p_norm < (0.98 if allow_near_river else 1.12):
            return False
        # Keep clear of roads and bridges
        if len(road_segs):
            ax, az, bx, bz = road_segs[:, 0], road_segs[:, 1], road_segs[:, 2], road_segs[:, 3]
            dx, dz = bx - ax, bz - az
            t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
            if np.any((px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2 < road_half ** 2):
                return False
        if not allow_near_rail and len(rail_segs):
            ax, az, bx, bz = rail_segs[:, 0], rail_segs[:, 1], rail_segs[:, 2], rail_segs[:, 3]
            dx, dz = bx - ax, bz - az
            t = np.clip(((px - ax) * dx + (pz - az) * dz) / np.maximum(dx * dx + dz * dz, 1e-6), 0.0, 1.0)
            if np.any((px - (ax + t * dx)) ** 2 + (pz - (az + t * dz)) ** 2 < rail_half ** 2):
                return False
        if len(b_xy):
            d2 = (b_xy[:, 0] - px) ** 2 + (b_xy[:, 1] - pz) ** 2
            if np.any(d2 < b_rad ** 2):
                return False
        return True

    # 1. 14 Named Volumetric Concealment Vegetation Belts (grass_tall, reed_tall, fern_colony, bramble, sapling)
    # Format per species list: [x, y, z, yaw, scale]
    veg = {
        "tac_grass_tall": [],
        "tac_reed_tall": [],
        "tac_fern_colony": [],
        "tac_bramble": [],
        "tac_sapling": [],
    }
    belt_counts = {}

    def add_veg(belt_name, kind, vx, vz, scale_range=(0.85, 1.25)):
        veg[kind].append([
            round(float(vx), 2), round(sample_y(vx, vz), 2), round(float(vz), 2),
            round(float(rng.uniform(0.0, math.tau)), 3),
            round(float(rng.uniform(*scale_range)), 2),
        ])
        belt_counts[belt_name] = belt_counts.get(belt_name, 0) + 1

    # Belts 1-4: River Eisen natural banks (reeds + riverside bramble & tall grass — skipping concrete bridge abutments)
    bridge_zs = (128.0, 420.0, 755.0, 1018.0, 1080.0)
    for side, bname in ((-1.0, "riverbank_west"), (1.0, "riverbank_east")):
        for z_pos in np.linspace(55.0, 1455.0, 260):
            if any(abs(z_pos - bz) < 26.0 for bz in bridge_zs):
                continue
            rx = float(eb.river_x(z_pos))
            rhw = float(eb.river_half_width(z_pos))
            # Natural wild bank zones (heavier north/south of Old Town, lighter along downtown promenades)
            in_old_town = 580.0 < z_pos < 920.0
            if in_old_town and rng.random() > 0.32:
                continue
            # Wet reed strip right at the water edge
            off_reed = rhw + float(rng.uniform(1.6, 4.2))
            vx = rx + side * off_reed
            vz = z_pos + float(rng.uniform(-2.2, 2.2))
            if _clear(vx, vz, allow_near_river=True):
                add_veg(bname, "tac_reed_tall", vx, vz, (0.90, 1.35))
            # Upper bank bramble / tall grass / sapling
            if rng.random() < (0.35 if in_old_town else 0.78):
                off_up = rhw + float(rng.uniform(4.8, 10.5))
                ux = rx + side * off_up
                uz = z_pos + float(rng.uniform(-2.8, 2.8))
                if _clear(ux, uz, allow_near_river=True):
                    kind = str(rng.choice(["tac_grass_tall", "tac_grass_tall", "tac_bramble", "tac_sapling"]))
                    add_veg(bname, kind, ux, uz, (0.85, 1.30))

    # Belt 5: Stadtpark Pond reeds & marsh fringe
    px_p, pz_p, prx, prz = zones["park_pond"]
    for ang in np.linspace(0.0, math.tau, 84, endpoint=False):
        if rng.random() < 0.22:
            continue  # natural open viewing gaps around the pond
        rad_mul = float(rng.uniform(1.02, 1.14))
        vx = px_p + math.cos(ang) * prx * rad_mul
        vz = pz_p + math.sin(ang) * prz * rad_mul
        if _clear(vx, vz, allow_near_river=True):
            add_veg("stadtpark_pond", "tac_reed_tall", vx, vz, (0.90, 1.30))
            if rng.random() < 0.45:
                add_veg("stadtpark_pond", "tac_bramble", vx + rng.uniform(-3, 3), vz + rng.uniform(-3, 3), (0.8, 1.15))

    # Belt 6: Stadtpark wooded groves & understory (keeping central lawn meadows open!)
    park_groves = [
        (1535, 365, 52), (1605, 575, 58), (1835, 365, 54), (1855, 545, 56), (1715, 605, 44),
    ]
    for gx, gz, gr in park_groves:
        for _ in range(52):
            a = float(rng.uniform(0.0, math.tau))
            r = math.sqrt(float(rng.uniform(0.0, 1.0))) * gr
            vx, vz = gx + math.cos(a) * r, gz + math.sin(a) * r
            if _clear(vx, vz):
                kind = str(rng.choice(["tac_fern_colony", "tac_bramble", "tac_grass_tall", "tac_sapling"]))
                add_veg("stadtpark_understory", kind, vx, vz, (0.85, 1.35))

    # Belts 7-8: Railway embankments & Railyard industrial weeds (authentic used/neglected gravel verges)
    for t in rails:
        pts = np.asarray(t["points"], dtype=float)
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            L = float(np.linalg.norm(p1 - p0))
            if L < 12.0:
                continue
            d_vec = (p1 - p0) / L
            n_vec = np.array([-d_vec[1], d_vec[0]])
            cur = float(rng.uniform(6.0, 18.0))
            while cur < L - 6.0:
                side = float(rng.choice([-1.0, 1.0]))
                off = float(rng.uniform(4.2, 8.8))
                pos = p0 + d_vec * cur + n_vec * (side * off)
                if _clear(pos[0], pos[1], allow_near_rail=True):
                    kind = str(rng.choice(["tac_grass_tall", "tac_grass_tall", "tac_bramble", "tac_sapling"]))
                    add_veg("rail_verges", kind, pos[0], pos[1], (0.80, 1.20))
                cur += float(rng.uniform(16.0, 38.0))

    # Belts 9-10: Industrial brownfield edges around Eisenwerk & Altes Werk West
    for bname, box_area, count in (
        ("eisenwerk_verge", (1420, 2060, 1385, 1465), 115),
        ("altes_werk_verge", (40, 240, 620, 910), 95),
    ):
        x0, x1, z0, z1 = box_area
        for _ in range(count):
            vx, vz = float(rng.uniform(x0, x1)), float(rng.uniform(z0, z1))
            if _clear(vx, vz, allow_near_rail=True):
                kind = str(rng.choice(["tac_grass_tall", "tac_bramble", "tac_sapling"]))
                add_veg(bname, kind, vx, vz, (0.85, 1.25))

    # Belt 11: Villenviertel & Arbeitersiedlung garden scrub / property corner shrubs
    for b in buildings:
        if b.get("category") not in ("villas", "workers") or b.get("type") == "outbuilding":
            continue
        if rng.random() > 0.55:
            continue
        for _ in range(int(rng.integers(1, 3))):
            a = float(rng.uniform(0.0, math.tau))
            r = float(rng.uniform(9.0, 16.0))
            vx, vz = b["x"] + math.cos(a) * r, b["z"] + math.sin(a) * r
            if _clear(vx, vz):
                kind = str(rng.choice(["tac_bramble", "tac_grass_tall", "tac_fern_colony"]))
                add_veg("residential_gardens", kind, vx, vz, (0.75, 1.12))

    # Belts 12-14: Outer hillside woods, Autobahn A9 embankments & western cemetery edge
    outer_belts = [
        ("autobahn_north_verge", (80, 2120, 45, 225), 240),
        ("south_hills_edge", (80, 1380, 1395, 1470), 140),
        ("east_approach_scrub", (1960, 2160, 240, 640), 120),
        ("west_cemetery_woods", (65, 315, 340, 610), 110),
    ]
    for bname, (x0, x1, z0, z1), count in outer_belts:
        for _ in range(count):
            vx, vz = float(rng.uniform(x0, x1)), float(rng.uniform(z0, z1))
            if _clear(vx, vz):
                kind = str(rng.choice(["tac_fern_colony", "tac_bramble", "tac_grass_tall", "tac_sapling"]))
                add_veg(bname, kind, vx, vz, (0.90, 1.38))

    # 2. Natural Physical Urban Cover Clusters (concrete kerbs, fallenwood/timber, abandoned/damaged 1985 vehicles)
    # Format: [x, y, z, yaw, glb_key, coverClass]
    cover_props = []

    def add_cover(cx, cz, yaw_rad, key, cover_cls):
        cover_props.append([
            round(float(cx), 2), round(sample_y(cx, cz), 2), round(float(cz), 2),
            round(float(yaw_rad), 3), key, cover_cls,
        ])

    # Concrete retaining kerbs & loading blocks (Eisenwerk, Railyard ramps, bridge flanks, Altes Werk)
    kerb_spots = [
        (1580, 1244, 0.0), (1584, 1244, 0.05), (1710, 1244, 0.0), (1714, 1244, -0.04),
        (1640, 1356, 0.1), (1825, 1358, -0.05), (1492, 1082, 1.57), (1492, 1086, 1.52),
        (1060, 434, 0.12), (1162, 408, -0.10), (1106, 738, 0.08), (1222, 770, -0.08),
        (1098, 1064, 0.10), (1204, 1094, -0.06), (222, 725, 1.57), (2008, 728, 1.57),
    ]
    for kx, kz, kyaw in kerb_spots:
        add_cover(kx, kz, kyaw, "tac_concrete_kerb", "hard")

    # Timber logs & fallen wood (Altes Werk sawmill yard, Stadtpark edge, riverside)
    wood_spots = [
        (110, 742, 0.04), (110, 746, -0.02), (172, 808, 1.48),
        (1560, 385, 0.65), (1815, 495, -0.42), (1035, 315, 0.25), (1235, 1265, -0.35),
    ]
    for wx, wz, wyaw in wood_spots:
        add_cover(wx, wz, wyaw, "tac_fallenwood", "partial")

    # Individual environmental storytelling cover vehicles (4 distinct states — never blocking main lanes!)
    # 1) Evacuation W123 with roof luggage near Alte Brücke west approach
    add_cover(1072, 764, 1.42, "veh_w123_evac", "partial")
    add_cover(1069, 766, 0.35, "prop_luggage", "none")
    # 2) Ditched Golf I off the shoulder of Nordzubringer near Tankstelle
    add_cover(658, 412, 0.55, "veh_golf1_ditch", "partial")
    add_cover(661, 415, 0.20, "inc_sign_bent", "none")
    # 3) Interrupted mechanic repair: VW T3 with raised bonnet at Altes Werk / Villenviertel edge
    add_cover(335, 765, 1.57, "veh_t3_service", "partial")
    add_cover(338, 767, 0.15, "inc_spill_crate", "partial")
    # 4) Damaged/burnt Golf II on the eastern railyard approach verge
    add_cover(1432, 1070, 2.25, "veh_golf2_burnt", "partial")
    add_cover(1428, 1066, 0.40, "inc_fence_broken", "none")

    total_veg = sum(len(v) for v in veg.values())
    return {
        "vegetation": veg,
        "coverProps": cover_props,
        "beltCounts": belt_counts,
        "totalVegetation": total_veg,
        "totalCoverProps": len(cover_props),
        "assetGameplayRegistry": ASSET_GAMEPLAY_REGISTRY,
        "buildingRegistry": build_building_registry(buildings),
    }
