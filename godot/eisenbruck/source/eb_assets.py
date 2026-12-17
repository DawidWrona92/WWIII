"""Produce the Eisenbrück 3D modular asset library (GLB) through Kuźnia Assetów (Skills/modern-pixel/mpx).
All meshes are normalized to canonical footprints (1x1x1 or explicit unit dimensions recorded in the
asset manifest) with deep stone/concrete plinths (-2.8 m) so buildings seat cleanly on valley slopes."""
import json
from pathlib import Path
import sys

import numpy as np


def _ensure_skills(skills_dir: Path):
    mp = str(skills_dir / "modern-pixel")
    if mp not in sys.path:
        sys.path.insert(0, mp)


def export_library(skills_dir: Path, models_dir: Path, rebuild: bool = False) -> dict:
    _ensure_skills(skills_dir)
    from mpx.gen.architecture import build_house
    from mpx.gen.vegetation import build_tree
    from mpx.materials import variant
    from mpx.mesh import box, cone, cylinder, translate
    from mpx.scene import Scene, SceneObject
    from mpx.scene_glb import export_scene_glb

    models_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = models_dir / "library.json"
    if not rebuild and manifest_path.exists():
        lib = json.loads(manifest_path.read_text())
        if all((models_dir / v["file"]).exists() for v in lib.values()):
            return lib

    # Canonical Austrian/Styrian 1985 material palette via Kuźnia Materiałów
    STONE = variant("stone", (126, 124, 116))
    CONCRETE = variant("stone", (152, 152, 142))
    CONCRETE_DARK = variant("stone", (110, 112, 110))
    ASPHALT = variant("stone", (72, 74, 76))
    BRICK = variant("plaster", (154, 84, 66))
    ROOF_TILE = variant("roof_clay_tiles", (154, 78, 56))
    ROOF_TILE_DARK = variant("roof_clay_tiles", (124, 64, 48))
    ROOF_METAL = variant("metal", (102, 114, 120))
    COPPER = variant("metal", (84, 132, 114))
    STEEL = variant("metal", (86, 92, 98))
    GLASS = variant("metal", (54, 72, 86))
    TIMBER = variant("wood", (108, 80, 56))

    PLASTERS = [
        variant("plaster", (214, 202, 174)),  # warm Viennese cream
        variant("plaster", (206, 182, 146)),  # Styrian ochre
        variant("plaster", (212, 196, 186)),  # muted rose-sand
        variant("plaster", (196, 200, 192)),  # light limestone grey
        variant("plaster", (184, 188, 180)),  # 1970s Plattenbau concrete plaster
    ]

    lib = {}

    def add(sc, name, mesh, pt=(0.0, 0.0, 0.0)):
        sc.add(SceneObject(name, mesh, translate(*pt)))

    def save(key, sc, base_size):
        fn = f"{key}.glb"
        target = models_dir / fn
        if rebuild or not target.exists():
            export_scene_glb(sc, target, patterns=False, impostors=False, navigation=None, audit="off")
        lib[key] = {"file": fn, "baseSize": list(base_size)}

    # --- 1. Historic Old Town Townhouses (4 variants via build_house) ---
    for i in range(4):
        w, d, gh, uh = 14.0, 11.0, 3.8, 3.3
        sc = build_house({
            "width": w, "depth": d, "ground_h": gh, "upper_h": uh, "floors": 3, "roof_h": 3.6,
            "ground_wall": PLASTERS[i], "upper_wall": PLASTERS[i],
            "roof": ROOF_TILE if i % 2 == 0 else ROOF_TILE_DARK,
            "plinth_material": STONE, "timber": TIMBER, "frame": False,
            "windows": True, "shutters": True, "chimney": True, "overhang": 0.65, "gable_overhang": 0.45,
            "win_spacing": 2.6, "lit_windows": 0,
        }, seed=100 + i)
        add(sc, "deep_plinth", box((w + 0.2, 2.8, d + 0.2), STONE), (0, -1.4, 0))
        save(f"old_town_{i}", sc, (w, gh + uh * 2 + 3.6, d))

    # --- 2. Workers' Houses & Villas (2 variants each via build_house) ---
    for i in range(2):
        w, d = 13.0, 9.5
        sc = build_house({
            "width": w, "depth": d, "ground_h": 3.2, "upper_h": 2.9, "floors": 2, "roof_h": 3.0,
            "ground_wall": PLASTERS[(i + 1) % 4], "upper_wall": PLASTERS[(i + 1) % 4],
            "roof": ROOF_TILE, "plinth_material": STONE, "timber": TIMBER, "frame": False,
            "windows": True, "shutters": True, "chimney": True, "overhang": 0.75, "gable_overhang": 0.5,
            "win_spacing": 2.9, "lit_windows": 0,
        }, seed=200 + i)
        add(sc, "deep_plinth", box((w + 0.2, 2.8, d + 0.2), STONE), (0, -1.4, 0))
        save(f"worker_{i}", sc, (w, 9.1, d))

    for i in range(2):
        w, d = 15.0, 11.5
        sc = build_house({
            "width": w, "depth": d, "ground_h": 3.4, "upper_h": 3.0, "floors": 2, "roof_h": 3.2,
            "ground_wall": PLASTERS[0 if i == 0 else 2], "upper_wall": PLASTERS[0 if i == 0 else 2],
            "roof": ROOF_TILE_DARK if i == 1 else ROOF_TILE, "plinth_material": STONE, "timber": TIMBER, "frame": False,
            "windows": True, "shutters": True, "chimney": True, "overhang": 0.95, "gable_overhang": 0.65,
            "win_spacing": 3.2, "lit_windows": 0,
        }, seed=300 + i)
        add(sc, "deep_plinth", box((w + 0.2, 3.0, d + 0.2), STONE), (0, -1.5, 0))
        save(f"villa_{i}", sc, (w, 9.6, d))

    # --- 3. 1960s-80s Plattenbau Residential Blocks (4 variants including L-shaped corner block) ---
    for i in range(4):
        w, h, d = 42.0, 18.0, 12.0
        sc = Scene()
        wall = PLASTERS[3 if i == 0 else (4 if i == 1 else (0 if i == 2 else 2))]
        add(sc, "plinth", box((w + 0.3, 3.2, d + 0.3), CONCRETE_DARK), (0, -1.2, 0))
        add(sc, "body", box((w, h, d), wall), (0, h * 0.5, 0))
        add(sc, "roof_cap", box((w + 0.5, 0.8, d + 0.5), CONCRETE_DARK), (0, h + 0.4, 0))
        add(sc, "stair_penthouse", box((5.2, 2.5, 4.6), CONCRETE_DARK), (0, h + 1.25, -1.5))
        add(sc, "vent_1", box((2.2, 1.4, 2.2), STEEL), (-12.0, h + 0.9, 0.0))
        add(sc, "vent_2", box((2.2, 1.4, 2.2), STEEL), (12.0, h + 0.9, 0.0))
        if i == 3:
            # L-wing for visual variety in housing estates
            add(sc, "wing_plinth", box((12.4, 3.2, 15.0), CONCRETE_DARK), (-15.0, -1.2, 11.0))
            add(sc, "wing_body", box((12.0, h, 14.5), wall), (-15.0, h * 0.5, 11.0))
            add(sc, "wing_cap", box((12.5, 0.8, 15.0), CONCRETE_DARK), (-15.0, h + 0.4, 11.0))
        for fl in range(5):
            y = 2.4 + fl * 3.1
            add(sc, f"win_f_{fl}", box((w - 2.4, 1.35, 0.25), GLASS), (0, y, d * 0.5 + 0.05))
            add(sc, f"win_b_{fl}", box((w - 2.4, 1.35, 0.25), GLASS), (0, y, -d * 0.5 - 0.05))
            if fl >= 1:
                for bx in (-14.0, -4.5, 4.5, 14.0):
                    add(sc, f"balc_{fl}_{bx}", box((4.8, 1.1, 1.4), CONCRETE), (bx, y - 0.55, d * 0.5 + 0.65))
        save(f"block_{i}", sc, (w, h, d))

    # --- 4. Schools, Gym, Rathaus, Market Hall, Stalls ---
    def _civic_box(key, w, h, d, wall_mat, roof_mat, pitched=True):
        sc = Scene()
        add(sc, "plinth", box((w + 0.3, 3.0, d + 0.3), STONE), (0, -1.3, 0))
        add(sc, "body", box((w, h, d), wall_mat), (0, h * 0.5, 0))
        if pitched:
            add(sc, "roof_l", box((w + 0.8, 1.4, d + 0.8), roof_mat), (0, h + 0.6, 0))
            add(sc, "ridge", box((w + 0.4, 1.6, d * 0.55), roof_mat), (0, h + 1.9, 0))
        else:
            add(sc, "parapet", box((w + 0.4, 0.7, d + 0.4), CONCRETE_DARK), (0, h + 0.35, 0))
        for fl in range(max(1, int(h // 3.8))):
            y = 2.4 + fl * 3.5
            add(sc, f"win_f_{fl}", box((w - 2.6, 1.4, 0.25), GLASS), (0, y, d * 0.5 + 0.05))
            add(sc, f"win_b_{fl}", box((w - 2.6, 1.4, 0.25), GLASS), (0, y, -d * 0.5 - 0.05))
        save(key, sc, (w, h, d))

    _civic_box("school", 44.0, 12.5, 15.5, PLASTERS[0], ROOF_METAL, pitched=False)
    _civic_box("gym", 26.0, 9.0, 16.0, PLASTERS[3], ROOF_METAL, pitched=False)
    _civic_box("townhall", 26.0, 16.0, 14.0, PLASTERS[1], ROOF_TILE_DARK, pitched=True)
    _civic_box("market_hall", 62.0, 10.0, 21.0, BRICK, ROOF_METAL, pitched=True)
    _civic_box("stall", 24.0, 4.0, 6.0, TIMBER, ROOF_TILE, pitched=True)
    _civic_box("office", 36.0, 12.0, 15.0, PLASTERS[3], CONCRETE_DARK, pitched=False)
    _civic_box("station", 58.0, 11.5, 16.0, PLASTERS[1], ROOF_TILE_DARK, pitched=True)
    _civic_box("depot", 72.0, 11.0, 22.0, BRICK, ROOF_METAL, pitched=True)
    _civic_box("warehouse", 66.0, 9.5, 20.0, CONCRETE, ROOF_METAL, pitched=True)
    _civic_box("hangar", 26.0, 8.0, 18.0, CONCRETE, ROOF_METAL, pitched=True)

    # Covered Railway Platform
    sc = Scene()
    add(sc, "deck", box((145.0, 1.4, 4.5), CONCRETE), (0, 0.7, 0))
    add(sc, "canopy", box((110.0, 0.35, 4.2), ROOF_METAL), (0, 3.6, 0))
    for px in np.linspace(-50, 50, 9):
        add(sc, f"post_{px}", box((0.35, 3.0, 0.35), STEEL), (float(px), 2.1, 0))
    save("platform", sc, (145.0, 3.8, 4.5))

    # --- 5. Iconic Tall Recon Vantages (clearly readable silhouettes from across the valley!) ---
    # 5a. Parish Church St. Barbara (46m spire, stepped pitched roof, gothic windows, clock & cross)
    sc = Scene()
    add(sc, "plinth", box((30.6, 3.2, 15.6), STONE), (0, -1.4, 0))
    add(sc, "nave", box((24.0, 13.5, 14.0), PLASTERS[0]), (3.0, 6.75, 0))
    add(sc, "apse", cylinder(5.6, 12.0, 10, PLASTERS[0]), (14.5, 0.0, 0))
    add(sc, "apse_roof", cone(6.0, 4.5, 10, ROOF_TILE_DARK), (14.5, 12.0, 0))
    # Stepped gable roof on the nave
    for k, (rw, rh, ry) in enumerate(((14.8, 1.6, 14.2), (11.6, 1.6, 15.8), (8.2, 1.6, 17.4), (4.6, 1.6, 19.0), (1.8, 1.2, 20.4))):
        add(sc, f"nroof_{k}", box((24.8, rh, rw), ROOF_TILE_DARK), (3.0, ry, 0))
    # Tall gothic windows along both sides of nave
    for wx in (-5.0, 0.0, 5.0, 10.0):
        add(sc, f"gwin_f_{wx}", box((1.6, 6.2, 0.35), GLASS), (wx, 7.6, 7.05))
        add(sc, f"gwin_b_{wx}", box((1.6, 6.2, 0.35), GLASS), (wx, 7.6, -7.05))
    add(sc, "portal", box((0.4, 4.8, 3.2), TIMBER), (-15.05, 2.4, 0))
    add(sc, "tower", box((8.2, 32.0, 8.2), PLASTERS[0]), (-11.0, 16.0, 0))
    add(sc, "cornice_1", box((8.8, 0.7, 8.8), STONE), (-11.0, 18.0, 0))
    add(sc, "cornice_2", box((8.8, 0.8, 8.8), STONE), (-11.0, 31.6, 0))
    add(sc, "belfry_f", box((2.6, 4.2, 8.5), GLASS), (-11.0, 27.0, 0))
    add(sc, "belfry_s", box((8.5, 4.2, 2.6), GLASS), (-11.0, 27.0, 0))
    add(sc, "spire", cone(4.8, 13.0, 8, COPPER), (-11.0, 32.0, 0))
    add(sc, "cross_v", box((0.35, 2.8, 0.35), COPPER), (-11.0, 45.6, 0))
    add(sc, "cross_h", box((1.6, 0.35, 0.35), COPPER), (-11.0, 46.2, 0))
    save("church", sc, (30.0, 46.0, 15.0))

    # 5b. Historic Brick Water Tower (Alter Wasserturm, 38m — cylinder/cone origin is at base y=0)
    sc = Scene()
    add(sc, "base", cylinder(6.2, 6.0, 12, STONE), (0, -2.0, 0))
    add(sc, "shaft", cylinder(5.0, 20.0, 12, BRICK), (0, 4.0, 0))
    add(sc, "tank", cylinder(7.6, 8.5, 14, BRICK), (0, 24.0, 0))
    add(sc, "roof", cone(8.2, 5.5, 14, COPPER), (0, 32.5, 0))
    save("water_tower", sc, (17.0, 38.0, 17.0))

    # 5c. 12-story Highrise (Hochhaus, 44m)
    sc = Scene()
    add(sc, "plinth", box((24.4, 3.2, 22.4), CONCRETE_DARK), (0, -1.2, 0))
    add(sc, "core", box((24.0, 42.0, 22.0), PLASTERS[4]), (0, 21.0, 0))
    add(sc, "crown", box((18.0, 3.2, 16.0), CONCRETE_DARK), (0, 43.2, 0))
    for fl in range(12):
        y = 2.6 + fl * 3.3
        add(sc, f"wf_{fl}", box((22.0, 1.4, 22.3), GLASS), (0, y, 0))
        add(sc, f"ws_{fl}", box((24.3, 1.4, 19.6), GLASS), (0, y, 0))
    save("highrise", sc, (24.0, 44.0, 22.0))

    # 5d. Railway Grain Silo (Getreidesilo, 40m)
    sc = Scene()
    add(sc, "plinth", box((22.4, 3.0, 16.4), CONCRETE_DARK), (0, -1.2, 0))
    for sx in (-6.0, 0.0, 6.0):
        for sz in (-3.6, 3.6):
            add(sc, f"tube_{sx}_{sz}", cylinder(3.2, 34.0, 12, CONCRETE), (sx, 0.0, sz))
    add(sc, "headhouse", box((8.0, 8.0, 9.0), CONCRETE_DARK), (0, 36.0, 0))
    save("grain_silo", sc, (22.0, 40.0, 16.0))

    # 5e. Park Lookout Tower (Aussichtsturm, 30m)
    sc = Scene()
    add(sc, "plinth", cylinder(5.2, 5.5, 10, STONE), (0, -2.0, 0))
    add(sc, "shaft", cylinder(3.6, 21.5, 10, STONE), (0, 3.5, 0))
    add(sc, "deck", cylinder(5.4, 1.8, 12, TIMBER), (0, 25.0, 0))
    add(sc, "roof", cone(5.2, 3.8, 12, ROOF_TILE_DARK), (0, 26.8, 0))
    save("lookout_tower", sc, (12.0, 30.0, 12.0))

    # 5f. Airfield Control Tower (24m) & Market Clock Tower (34m)
    sc = Scene()
    add(sc, "plinth", box((12.4, 3.0, 12.4), CONCRETE_DARK), (0, -1.2, 0))
    add(sc, "shaft", box((8.5, 19.0, 8.5), CONCRETE), (0, 9.5, 0))
    add(sc, "cab", box((11.5, 3.8, 11.5), GLASS), (0, 20.8, 0))
    add(sc, "roof", box((12.4, 1.0, 12.4), ROOF_METAL), (0, 23.2, 0))
    save("control_tower", sc, (12.0, 24.0, 12.0))

    sc = Scene()
    add(sc, "plinth", box((11.4, 3.0, 11.4), STONE), (0, -1.2, 0))
    add(sc, "shaft", box((9.2, 26.0, 9.2), PLASTERS[1]), (0, 13.0, 0))
    add(sc, "roof", cone(6.4, 8.0, 4, COPPER), (0, 26.0, 0))
    save("clock_tower", sc, (11.0, 34.0, 11.0))

    # 5g. Tall Factory Chimney (60m)
    sc = Scene()
    add(sc, "base", cylinder(4.5, 10.0, 12, BRICK), (0, -2.0, 0))
    add(sc, "stack", cylinder(2.6, 52.0, 12, BRICK), (0, 8.0, 0))
    add(sc, "band", cylinder(2.85, 4.0, 12, CONCRETE), (0, 50.0, 0))
    save("chimney", sc, (6.8, 60.0, 6.8))

    # --- 6. Steelworks / Eisenwerk Industrial Assets ---
    sc = Scene()
    w, h, d = 120.0, 22.0, 44.0
    add(sc, "plinth", box((w + 0.4, 3.0, d + 0.4), CONCRETE_DARK), (0, -1.2, 0))
    add(sc, "body", box((w, h, d), STEEL), (0, h * 0.5, 0))
    add(sc, "monitor", box((w - 6.0, 4.0, d * 0.35), ROOF_METAL), (0, h + 2.0, 0))
    add(sc, "glaze_f", box((w - 6.0, 3.2, 0.3), GLASS), (0, h * 0.72, d * 0.5 + 0.1))
    add(sc, "glaze_b", box((w - 6.0, 3.2, 0.3), GLASS), (0, h * 0.72, -d * 0.5 - 0.1))
    save("factory_hall", sc, (w, h + 4.0, d))

    sc = Scene()
    add(sc, "base", cylinder(11.0, 18.0, 14, STEEL), (0, -2.0, 0))
    add(sc, "stack", cylinder(7.2, 24.0, 14, CONCRETE_DARK), (0, 16.0, 0))
    add(sc, "top", cylinder(5.0, 8.0, 12, STEEL), (0, 40.0, 0))
    save("furnace", sc, (22.0, 48.0, 22.0))

    sc = Scene()
    add(sc, "tank", cylinder(18.0, 28.0, 18, STEEL), (0, -1.0, 0))
    add(sc, "cap", cone(18.4, 3.5, 18, ROOF_METAL), (0, 27.0, 0))
    save("gasometer", sc, (36.0, 30.0, 36.0))

    # --- 7. Freight Wagons (3 variants for dense railyard infantry cover!) ---
    for wkey, wmat, is_tank in (
        ("wagon_box", BRICK, False),
        ("wagon_green", variant("metal", (72, 94, 70)), False),
        ("wagon_tank", STEEL, True),
    ):
        sc = Scene()
        add(sc, "frame", box((13.4, 0.55, 3.0), CONCRETE_DARK), (0, 0.9, 0))
        for bx in (-4.5, 4.5):
            add(sc, f"bogie_{bx}", box((2.2, 0.7, 2.7), ASPHALT), (bx, 0.35, 0))
        if is_tank:
            add(sc, "barrel", box((11.6, 2.3, 2.6), wmat), (0, 2.35, 0))
        else:
            add(sc, "carbody", box((12.6, 2.6, 2.95), wmat), (0, 2.45, 0))
            add(sc, "roof", box((12.8, 0.3, 3.1), ROOF_METAL), (0, 3.85, 0))
        save(wkey, sc, (13.6, 3.8, 3.2))

    # --- 8. Bridges (City Stone/Concrete, Autobahn Viaduct, Steel Truss Rail Bridge) ---
    for bkey, bw, is_rail in (("bridge_city", 11.0, False), ("bridge_highway", 22.0, False), ("bridge_rail", 9.0, True)):
        bl = 80.0
        sc = Scene()
        add(sc, "deck", box((bl, 1.4, bw), CONCRETE if not is_rail else STEEL), (0, -0.7, 0))
        add(sc, "road", box((bl, 0.16, bw - 1.6), ASPHALT if not is_rail else CONCRETE_DARK), (0, 0.08, 0))
        for side in (-1, 1):
            add(sc, f"parapet_{side}", box((bl, 1.1, 0.55), CONCRETE_DARK if not is_rail else STEEL),
                (0, 0.55, side * (bw * 0.5 - 0.3)))
            if is_rail:
                add(sc, f"truss_top_{side}", box((bl, 0.65, 0.65), STEEL), (0, 5.2, side * (bw * 0.5 - 0.3)))
                for px in np.linspace(-34, 34, 9):
                    add(sc, f"post_{side}_{px}", box((0.5, 5.2, 0.5), STEEL), (float(px), 2.6, side * (bw * 0.5 - 0.3)))
        # Deep piers reaching down into the riverbed
        for px in (-24.0, 0.0, 24.0):
            add(sc, f"pier_{px}", box((3.0, 14.0, bw - 1.2), STONE), (px, -7.8, 0))
        for ax in (-bl * 0.5 + 2.5, bl * 0.5 - 2.5):
            add(sc, f"abut_{ax}", box((6.0, 12.0, bw + 1.2), STONE), (ax, -6.5, 0))
        save(bkey, sc, (bl, 5.5 if is_rail else 2.5, bw))

    # --- 9. Trees via Kuźnia Drzew (mpx.gen.vegetation.build_tree) ---
    for tkey, species, seed in (("tree_broadleaf", "oak", 401), ("tree_conifer", "pine", 402)):
        sc = build_tree({"species": species, "height": 11.0}, seed=seed)
        save(tkey, sc, (7.0, 11.0, 7.0))

    # --- 10. Shared 1985 Austrian Civilian Vehicles & Street Props (reused from Waldpass + urban extensions) ---
    waldpass_src = str(Path(__file__).resolve().parents[2] / "waldpass" / "source")
    if waldpass_src not in sys.path:
        sys.path.append(waldpass_src)
    import civil_vehicles as wp_veh
    import dressing_assets as wp_dress

    # Authentic 1985 civilian vehicles (Golf I/II, Mercedes W123, VW T3, yellow ÖBB/Post Postbus)
    veh_specs = [
        ("veh_golf1", "veh__golf1__parked"),
        ("veh_golf2", "veh__golf2__parked"),
        ("veh_golf2_forest", "veh__golf2__forest"),
        ("veh_w123", "veh__w123__parked"),
        ("veh_w123_forest", "veh__w123__forest"),
        ("veh_t3", "veh__t3__parked"),
        ("veh_t3_beige", "veh__t3__beige"),
        ("veh_postbus", "veh__postbus__parked"),
    ]
    for vkey, wp_key in veh_specs:
        sc = wp_veh.vehicle(wp_key, detailed=False)
        save(vkey, sc, (1.0, 1.0, 1.0))

    # Urban/industrial extension: 1985 Steyr 91 municipal/delivery flatbed truck with canvas tilt
    tk = wp_dress.Kit()
    cab_col = variant("car_paint", (62, 92, 118))
    canvas_col = variant("plaster", (134, 138, 122))
    for s in (-1, 1):
        for z in (-2.0, 1.9):
            tk.rod("tyre", (s * 0.82, 0.48, z), (s * 1.15, 0.48, z), 0.48, wp_dress.BLACK, 12)
            tk.rod("hub", (s * 1.15, 0.48, z), (s * 1.18, 0.48, z), 0.24, "metal", 8)
    tk.board("chassis", (2.1, 0.32, 6.4), (0, 0.78, -0.1), wp_dress.IRON)
    tk.board("cab", (2.15, 1.65, 1.95), (0, 1.72, 2.05), cab_col)
    tk.board("windshield", (1.96, 0.68, 0.08), (0, 2.02, 3.01), "glass")
    tk.board("grille", (1.45, 0.48, 0.08), (0, 1.25, 3.02), wp_dress.IRON)
    tk.board("bed", (2.26, 0.48, 4.15), (0, 1.18, -1.12), wp_dress.WOOD)
    tk.board("canvas", (2.22, 1.55, 4.05), (0, 2.18, -1.12), canvas_col)
    tk.board("plate_f", (0.36, 0.12, 0.03), (0, 0.92, 3.06), wp_dress.IRON)
    save("veh_truck_steyr", tk.scene, (1.0, 1.0, 1.0))

    # Shared 1985 Austrian street furniture & everyday life props from Waldpass
    prop_specs = [
        ("prop_bus_shelter", "bus_shelter"),
        ("prop_phone_box", "phone_box"),
        ("prop_post_box", "post_box"),
        ("prop_hydrant", "hydrant"),
        ("prop_bench", "bench_iron"),
        ("prop_litter_bin", "litter_bin"),
        ("prop_bike_stand", "bike_stand"),
        ("prop_bike", "bike"),
        ("prop_play_swing", "play_swing"),
        ("prop_kiosk", "kiosk"),
        ("prop_pump_island", "pump_island"),
        ("prop_greenhouse", "greenhouse"),
        ("prop_picnic", "picnic"),
        ("prop_sign_speed", "civil_speed"),
        ("prop_sign_street", "civil_street"),
        ("prop_sign_crossing", "crossing_sign"),
        ("prop_sign_direction", "civil_direction"),
        ("prop_produce", "produce"),
        ("prop_delivery", "delivery"),
        ("prop_tools", "tools"),
        ("prop_utility_pole", "utility_pole"),
    ]
    for pkey, wp_kind in prop_specs:
        sc = wp_dress.civil(wp_kind)
        save(pkey, sc, (1.0, 1.0, 1.0))

    # Urban extension: 1985 Austrian 3-aspect intersection traffic light (Ampel)
    tl = wp_dress.Kit()
    tl.rod("post", (0, -0.1, 0), (0, 5.2, 0), 0.08, wp_dress.IRON, 8)
    tl.rod("arm", (0, 5.05, 0), (2.4, 5.05, 0), 0.06, wp_dress.IRON, 8)
    for hx, hy in ((0.18, 3.1), (2.1, 4.7)):
        tl.board("housing", (0.34, 0.92, 0.30), (hx, hy, 0.0), wp_dress.IRON)
        tl.board("red", (0.20, 0.20, 0.04), (hx, hy + 0.28, 0.16), "paint_red")
        tl.board("amber", (0.20, 0.20, 0.04), (hx, hy, 0.16), wp_dress.YELLOW)
        tl.board("green", (0.20, 0.20, 0.04), (hx, hy - 0.28, 0.16), wp_dress.GREEN)
    save("prop_traffic_light", tl.scene, (1.0, 1.0, 1.0))

    # Urban extension: Period shopfront awnings & signage (Bäckerei, Apotheke, Gasthof, Postamt)
    shop_styles = [
        ("prop_shop_bakery", variant("paint_white", (184, 62, 48)), wp_dress.CREAM),
        ("prop_shop_apotheke", variant("steel_painted", (46, 118, 68)), wp_dress.CREAM),
        ("prop_shop_gasthof", variant("paint_white", (128, 44, 42)), wp_dress.YELLOW),
        ("prop_shop_post", wp_dress.YELLOW, wp_dress.IRON),
    ]
    for skey, main_col, trim_col in shop_styles:
        sk = wp_dress.Kit()
        # Ground-seated shopfront frame + glazing + door so every shop stands solidly on the sidewalk
        sk.board("plinth", (4.7, 0.45, 0.35), (0, 0.225, 0.08), STONE)
        sk.board("frame_back", (4.7, 3.3, 0.26), (0, 1.85, 0.04), trim_col)
        sk.board("shop_window", (2.6, 1.85, 0.08), (-0.75, 1.48, 0.16), wp_dress.GLAZE)
        sk.board("shop_door", (1.05, 2.25, 0.08), (1.35, 1.18, 0.16), wp_dress.WOOD)
        sk.board("signboard", (4.7, 0.65, 0.18), (0, 3.35, 0.14), trim_col)
        sk.board("sign_band", (4.25, 0.36, 0.06), (0, 3.35, 0.25), main_col)
        sk.board("awning", (4.8, 0.22, 1.65), (0, 2.78, 0.90), main_col)
        sk.board("valance", (4.8, 0.26, 0.06), (0, 2.58, 1.70), trim_col)
        for sx in (-2.2, 2.2):
            sk.rod("bracket", (sx, 2.2, 0.12), (sx, 2.70, 1.50), 0.03, wp_dress.IRON, 6)
        save(skey, sk.scene, (1.0, 1.0, 1.0))

    # Urban extension: 1985 Tankstelle (fuel station steel canopy)
    ck = wp_dress.Kit()
    for sx in (-4.8, 4.8):
        for sz in (-2.6, 2.6):
            ck.board("pillar", (0.38, 4.6, 0.38), (sx, 2.3, sz), wp_dress.CREAM)
    ck.board("canopy_roof", (12.8, 0.72, 7.6), (0, 4.85, 0), wp_dress.CREAM)
    ck.board("canopy_stripe", (12.95, 0.28, 7.75), (0, 4.95, 0), "paint_red")
    save("prop_canopy_tankstelle", ck.scene, (1.0, 1.0, 1.0))

    # --- 11. Shared Tactical Concealment Vegetation, Urban Cover & Incident Props (reused from Waldpass) ---
    import tactical_assets as wp_tac
    for tkey in ("grass_tall", "reed_tall", "fern_colony", "bramble", "sapling", "concrete_kerb", "fallenwood"):
        save(f"tac_{tkey}", wp_tac.model(tkey), (1.0, 1.0, 1.0))

    # Individual vehicle states (evacuation, ditch, service, burnt) for natural cover & storytelling
    for vkey, wp_key in (
        ("veh_w123_evac", "veh__w123__evacuation"),
        ("veh_golf1_ditch", "veh__golf1__ditch"),
        ("veh_t3_service", "veh__t3__service"),
        ("veh_golf2_burnt", "veh__golf2__burnt"),
    ):
        save(vkey, wp_veh.vehicle(wp_key, detailed=False), (1.0, 1.0, 1.0))

    # Incident props & luggage
    save("prop_luggage", wp_dress.civil("luggage"), (1.0, 1.0, 1.0))
    for ikey in ("fence_broken", "sign_bent", "spill_crate"):
        save(f"inc_{ikey}", wp_dress.incident(ikey), (1.0, 1.0, 1.0))

    manifest_path.write_text(json.dumps(lib, indent=2))
    return lib
