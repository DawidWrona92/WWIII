"""Authored environmental stories and baked terrain-following surface details."""
import json
from pathlib import Path

import numpy as np


GROUPS = ("civil", "incidents", "forest")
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
    "fence_broken": [2.78, .67, .38], "roadworks": [2.22, 1.03, .17],
}
VEHICLE_BOXES = {
    "golf1": [1.61, 1.38, 3.7], "golf2": [1.67, 1.39, 3.99], "w123": [1.79, 1.42, 4.73],
    "t3": [1.84, 1.95, 4.57], "postbus": [2.48, 3.02, 10.45], "tractor": [1.72, 2.23, 3.34],
}
EXISTING = {"planter", "gardenbed", "rainbarrel", "washline", "lightpole", "woodpile", "fence", "logs", "stonewall", "cutstump", "bench", "barrels", "road_warning"}


def source_groups():
    for group in GROUPS:
        path = Path(__file__).with_name(f"dressing-{group}.json")
        if path.exists():
            yield group, json.loads(path.read_text())


def assemble(world, elevation):
    groups = {}
    boxes = dict(BOXES)
    sites = world["map"]["sites"]
    for group, spec in source_groups():
        props = []
        signs = []
        for kind, x, z, yaw, *title in spec["places"]:
            y = float(elevation(x, z))
            key = kind.split("__")
            if key[0] == "vehicle":
                boxes[kind] = VEHICLE_BOXES[key[1]]
            if kind in boxes and any(s["landingEligible"] and (x-s["x"])**2+(z-s["y"])**2 < 33**2 for s in sites):
                raise ValueError(f"{group}: {kind} overlaps landing area at {x}, {z}")
            props.append([kind, x, y, z, yaw, 1.0])
            if title:
                signs.append([kind, x, y, z, yaw, title[0]])
        lines = list(spec.get("surfaces", []))
        for x, z, yaw in spec.get("crossings", []):
            angle = np.deg2rad(yaw)
            for i in range(-2, 4):
                offset = ((i - .5) * 1.06) * np.array([np.sin(angle), np.cos(angle)])
                stripe = np.array([np.cos(angle), -np.sin(angle)]) * 1.55
                p = np.array([x, z]) + offset
                # Stripes run with traffic; nine bars span the carriageway.
                lines.append(["stripe", .53, [(p-stripe).tolist(), (p+stripe).tolist()]])
        if "centreLines" in spec:
            a = next(r for r in world["routes"] if r["from"] == "US:HOME" and r["to"] == "wp-pass-village")
            b = next(r for r in world["routes"] if r["from"] == "wp-pass-village" and r["to"] == "VDV:HOME")
            route = np.array(a["points"] + b["points"][1:])
            for start, end in spec["centreLines"]:
                for x in range(start, end - 3, 6):
                    line = [[p, float(np.interp(p, route[:, 0], route[:, 2]))] for p in (x, x+3)]
                    lines.append(["centre", .115, line])
        groups[group] = {"props": props, "signs": signs, "surfaces": lines,
                         "utility": spec.get("utility", []), "remove": spec.get("remove", []),
                         "cases": spec.get("cases", [])}
    return groups, boxes


def export_dressing(directory, world):
    kinds = {row[0] for group in world["dressing"].values() for row in group["props"]}
    base = {row[0] for row in world["props"]} | {b["asset"] for b in world["buildings"]}
    world["assets"] = {name: asset for name, asset in world["assets"].items() if name in base | kinds}
    for kind in sorted(kinds - EXISTING):
        export_kind(directory, world, kind)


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
