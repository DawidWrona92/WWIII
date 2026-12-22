"""Furnishings of streets, farms and roadsides: their collision boxes and models."""

BOXES = {
    "bus_shelter": [2.95, 2.26, 1.48], "phone_box": [1.01, 2.46, 1.02],
    "kiosk": [2.72, 2.39, 1.88], "greenhouse": [2.28, 1.93, 3.08], "post_box": [.40, 1.44, .31],
    "play_swing": [3.25, 2.4, 1.7], "utility_pole": [.25, 7.24, .26],
    "shrine": [.45, 2.15, .41], "tools": [1.76, 1.03, .7], "pump_island": [1.21, 1.47, .94],
    "civil_board": [.10, 2.38, .11], "civil_direction": [.10, 2.38, .11],
    "civil_street": [.10, 2.38, .11], "civil_stop": [.10, 2.38, .11], "civil_speed": [.10, 2.38, .11],
    "crossing_sign": [.10, 2.38, .11],
    "forest_gate": [3.2, 1.02, .13], "farm_gate": [3.65, .95, .15],
    "guardrail": [4.1, .61, .15], "forest_shelter": [3.1, 2.25, 1.90],
    "privy": [1.13, 2.12, 1.17], "feed_rack": [1.85, 1.5, .99],
    "hay_stack": [1.64, 1.47, 1.64], "trough": [1.89, .54, .62], "timber_trailer": [1.6, 1.35, 3.2],
    "mesh_fence": [4.0, 2.0, .12], "picket_fence": [4.0, 1.0, .14],
    "fence_broken": [2.78, .67, .38], "roadworks": [2.22, 1.03, .17],
}
VEHICLE_BOXES = {
    "golf1": [1.61, 1.38, 3.7], "golf2": [1.67, 1.39, 3.99], "w123": [1.79, 1.42, 4.73],
    "t3": [1.84, 1.95, 4.57], "postbus": [2.48, 3.02, 10.45], "tractor": [1.72, 2.23, 3.34],
}

# Footprints (x, z) of what has no collision box here; the length of LONG_Z runs along local z.
SIZES = {"woodpile": (1.7, 0.9), "barrels": (1.1, 1.2), "spill_crate": (1.0, 1.0), "branch_pile": (3.0, 1.6), "bench": (1.9, 0.6),
         "gardenbed": (1.1, 2.5), "washline": (4.8, 0.4), "rainbarrel": (0.8, 0.8), "outcrop": (5.2, 2.8), "scree0": (1.3, 1.1),
         "scree1": (2.2, 1.3), "lightpole": (0.4, 0.4), "road_post": (0.2, 0.2), "road_town": (1.7, 0.2), "cutstump": (0.8, 0.8), "fountain": (2.6, 2.6)}
LONG_Z = {"logs", "fallenwood", "timber_trailer"}
PLANTS = ("understory0", "understory1", "tuft")


def pieces():
    """What the pieces of this game are, for forge.gen.landscape_dress."""
    from forge.gen.crops import build_crop

    from tactical import CROPS, FOLIAGE, SEATED
    boxes = {k: (b[0], b[2]) for k, b in BOXES.items()}
    table = {"any": {"size": (0.8, 0.8)}, **{k: {"size": s} for k, s in {**boxes, **SEATED, **SIZES}.items()}}
    for k, seat in SEATED.items():
        table[k]["seat"] = seat
    for k in LONG_Z:
        table[k]["long"] = "z"
    for k, (w, _, d) in VEHICLE_BOXES.items():            # wheels hold to 25%, walls, logs and stacks to 45%
        table[f"vehicle__{k}"] = {"size": (w, d), "seat": (w, d), "long": "z", "max_grade": 0.25}
    for k in (*FOLIAGE, *PLANTS):
        table[k] = {"size": (0.8, 0.8), "plant": True}
    for k, crop in CROPS.items():
        size = tuple(build_crop(crop).meta["size"])
        table[k] = {"size": size, "seat": size, "plant": True}
    table["hatchback"]["max_grade"] = 0.25
    for k in ("scree0", "scree1", "outcrop"):
        table[k]["vary"] = (0.85, 1.15)
    table["outcrop"]["sink"] = 0.2
    table["lightpole"]["face"], table["road_post"]["face"] = "road", "traffic"
    return table


def export_kind(directory, world, kind):
    from forge.scene import Scene, SceneObject

    from assets import export
    from civil_vehicles import vehicle
    from dressing_assets import civil, incident, rural

    def export_merged(scene, name, filename):
        model = Scene()
        model.add(SceneObject(name, scene.merged_mesh()))
        export(model, directory / filename, patterns=False)

    if kind.startswith("vehicle__"):
        mesh = vehicle(kind)
    elif kind in {"fence_broken", "sign_bent", "bin_fallen", "spill_crate", "service_jack", "car_scraps"}:
        mesh = incident(kind)
    elif kind in {"forest_gate", "farm_gate", "guardrail", "forest_shelter", "privy",
                  "feed_rack", "hay_stack", "trough", "timber_trailer", "wood_bridge",
                  "trail_board", "trail_marker", "sawbench", "branch_pile", "culvert"}:
        mesh = rural(kind)
    else:
        mesh = civil(kind)
    filename = f"{kind}.glb"
    export_merged(mesh, kind, filename)
    world["assets"][kind] = {"filename": filename}
    if kind.startswith("vehicle__"):
        far = f"{kind}-far.glb"
        export_merged(vehicle(kind, detailed=False), kind, far)
        world["assets"][kind]["lod"] = far
