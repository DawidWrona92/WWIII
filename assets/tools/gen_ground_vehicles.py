"""Alpenfront 1985 — Iteration I Geometry Rebuild for ALL 18 Ground Vehicles & Towed Artillery.

Replaces primitive sharp-edged boxes with:
- Multi-station Catmull-Rom superellipse `loft` hoods, rounded Soviet cabs (UAZ-452, GAZ-66),
  curved canvas tarps, contoured engine cowlings, and chamfered shelters.
- `prism` + `with_arches` real wheel-well side silhouettes & boat-nosed amphibious IFV hulls (BMD-1, BTR-D).
- `lathe` (seg=20-24) conical cast turrets, multi-baffle muzzle brakes, conical flash suppressors,
  headlights, exhaust mufflers, spare wheels, and circular gun firing platforms.
- `leaf_spring` visible suspension, treaded off-road tyres, mirrors, wipers, tow shackles, and grab handles.
"""
from __future__ import annotations

import json
from pathlib import Path

from alpen_geometry import beveled_box_part, rounded_tube_lathe

VEHICLES_DIR = Path(__file__).resolve().parents[1] / "recipes" / "vehicles"


_MAT_MAP = {
    "headlight": "lamp_glass",
    "canvas_tan": "cloth_ochre",
    "canvas_olive": "alpen_canvas_weathered",
    "white_paint": "paint_white",
    "red_cross": "paint_red",
    "wood_crate": "wood_pine_aged",
    "olive_drab": "paint",
    "steel_dark": "alpen_gunmetal_worn",
}


def _map_mats(obj, primary_mat: str):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "mat" and isinstance(v, str):
                mapped = _MAT_MAP.get(v, v)
                if mapped == "paint":
                    mapped = primary_mat
                out[k] = mapped
            else:
                out[k] = _map_mats(v, primary_mat)
        return out
    if isinstance(obj, list):
        return [_map_mats(x, primary_mat) for x in obj]
    return obj


def _iter2_micro_details(name: str, is_us: bool) -> list[dict]:
    """Historically grounded Iteration II micro-details: taillights, alpine mud splash skirts, tactical ID markings, pioneer tools."""
    details: list[dict] = []
    if name in ("us_m151",):
        details += [
            {"box": [0.10, 0.06, 0.04], "at": [0.60, 0.62, -1.58], "mirror": True, "mat": "paint_red", "part": "taillight"},
            {"box": [0.22, 0.02, 0.22], "at": [0.0, 1.12, 1.05], "mat": "paint_white", "part": "us_tactical_marking"},
            {"box": [0.05, 0.12, 1.24], "at": [0.75, 0.48, 0.0], "mirror": True, "mat": "alpen_mud_splash", "part": "mud_sill"},
        ]
    elif name == "us_m35":
        details += [
            {"box": [0.12, 0.07, 0.04], "at": [0.90, 1.00, -3.36], "mirror": True, "mat": "paint_red", "part": "taillight"},
            {"box": [0.34, 0.02, 0.34], "at": [0.0, 1.78, 2.30], "mat": "paint_white", "part": "us_hood_marking"},
            {"box": [0.06, 0.14, 3.60], "at": [1.14, 1.04, -1.52], "mirror": True, "mat": "alpen_mud_splash", "part": "mud_skirt"},
            # Pioneer shovel & axe rack on side of bed
            {"cyl": {"r": 0.02, "len": 1.05, "axis": "z", "seg": 10}, "at": [-1.17, 1.38, -0.60], "mat": "wood_pine_aged", "part": "pioneer_handle"},
            {"box": [0.04, 0.18, 0.22], "at": [-1.18, 1.38, -1.16], "mat": "alpen_gunmetal_worn", "part": "pioneer_blade"},
        ]
    elif name == "su_uaz_med":
        details += [
            {"box": [0.10, 0.08, 0.04], "at": [0.74, 0.72, -2.14], "mirror": True, "mat": "paint_red", "part": "taillight"},
            {"box": [0.06, 0.14, 3.60], "at": [0.95, 0.60, 0.0], "mirror": True, "mat": "alpen_mud_splash", "part": "mud_sill"},
        ]
    elif name == "su_gaz":
        details += [
            {"box": [0.12, 0.07, 0.04], "at": [0.88, 1.00, -2.84], "mirror": True, "mat": "paint_red", "part": "taillight"},
            {"box": [0.06, 0.14, 3.20], "at": [1.13, 1.04, -1.18], "mirror": True, "mat": "alpen_mud_splash", "part": "mud_skirt"},
            {"box": [0.28, 0.10, 0.02], "at": [0.0, 1.62, 2.83], "mat": "paint_white", "part": "vdv_tactical_band"},
        ]
    elif name == "su_bmd1":
        details += [
            # External steel tow cable across rear deck
            {"cyl": {"r": 0.022, "len": 1.65, "axis": "x", "seg": 12}, "at": [0.0, 1.24, -2.33], "mat": "alpen_gunmetal_worn", "part": "tow_cable"},
        ]
    elif name == "su_btrd":
        z_rear = -2.92
        details += [
            {"box": [0.08, 0.06, 0.04], "at": [0.92, 0.96, z_rear], "mirror": True, "mat": "paint_red", "part": "taillight"},
            # External steel tow cable looped on rear deck + VDV white tactical hull band
            {"cyl": {"r": 0.022, "len": 1.65, "axis": "x", "seg": 12}, "at": [0.0, 1.24, z_rear + 0.35], "mat": "alpen_gunmetal_worn", "part": "tow_cable"},
            {"box": [0.04, 0.14, 0.42], "at": [1.15, 1.06, 0.75], "mirror": True, "mat": "paint_white", "part": "vdv_hull_num"},
            {"box": [0.32, 0.08, 4.70], "at": [1.12, 0.88, 0.0], "mirror": True, "mat": "alpen_mud_splash", "part": "track_mud"},
        ]
    return details


def _write(name: str, data: dict) -> None:
    VEHICLES_DIR.mkdir(parents=True, exist_ok=True)
    is_us = name.startswith("us_")
    primary_mat = "alpen_us_carc_green" if is_us else "alpen_su_4bo_green"
    out = _map_mats(dict(data), primary_mat)
    out["id"] = out.pop("name", name)
    if isinstance(out.get("paint"), dict):
        out["paint"] = [64, 77, 56] if is_us else [72, 82, 54]
        out["paint2"] = [48, 58, 42] if is_us else [54, 62, 42]
    if "extends" not in out:
        out.setdefault("materials", {"tyre": "tyre", "rim": "paint2", "hub": "alpen_gunmetal_worn"})
        if out.get("kind") == "vehicle":
            out["kind"] = "tracked" if out.get("tracks") else "wheeled"
        extra = _iter2_micro_details(name, is_us)
        if extra and out.get("nodes"):
            out["nodes"][0]["parts"].extend(extra)
    if "params" in out:
        out["params"] = {k: (v if isinstance(v, dict) else {"value": v}) for k, v in out["params"].items()}
    if "tracks" in out:
        fixed_tracks = []
        for tr in out["tracks"]:
            if isinstance(tr.get("road_wheels"), dict):
                rw = tr["road_wheels"]
                dr = tr["drive"]
                idl = tr["idler"]
                fixed_tracks.append({
                    "side": tr["side"],
                    "x": tr["x"],
                    "road_wheels": rw["count"],
                    "road_z": [rw["z_rear"], rw["z_front"]],
                    "radius": rw["radius"],
                    "wheel_width": tr["width"],
                    "sprocket_z": dr["z"],
                    "sprocket_y": dr["y"],
                    "sprocket_r": dr["radius"],
                    "idler_z": idl["z"],
                    "idler_y": idl["y"],
                    "idler_r": idl["radius"],
                    "support_rollers": 4,
                    "roller_r": 0.08,
                    "roller_dy": 0.02,
                    "pitch": 0.14,
                })
            else:
                fixed_tracks.append(tr)
        out["tracks"] = fixed_tracks
    for n in out.get("nodes", []):
        if "at" in n and "pos" not in n:
            n["pos"] = n.pop("at")
        if n.get("parent") is None and "extends" not in out:
            n.setdefault("semantic", "vehicle")
    from gen_vehicle_animations import attach_ground_animations
    attach_ground_animations(name, out)
    (VEHICLES_DIR / f"{name}.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


def _wheeled_physics(mass_kg: float, size: list[float], top_kmh: float, note: str, col_center_y: float = 1.2) -> dict:
    return {
        "mass_kg": mass_kg,
        "size": size,
        "drag_cda": 3.4,
        "rolling_resistance": 0.025,
        "engine": {
            "torque_curve": [[700, 260], [1600, 440], [2600, 410], [3400, 280], [3800, 0]],
            "idle_rpm": 700, "inertia": 0.45, "gears": [5.5, 3.3, 2.0, 1.3, 1.0],
            "reverse": 5.0, "final_drive": 5.1, "efficiency": 0.84,
        },
        "tire": {"mu": 0.85, "cornering_per_load": 8.0, "long_per_load": 16.0, "relaxation_m": 0.3, "inertia": 1.6},
        "suspension": {"frequency_hz": 1.35, "damping_ratio": 0.38, "travel_m": 0.24, "rest_length_m": 0.12, "godot_k_scale": 1.6},
        "steering": {"max_angle_deg": 32, "rate_deg_s": 110},
        "brakes": {"torque_nm": 12000, "bias_front": 0.55},
        "nominal": {"top_speed_kmh": top_kmh, "mass_note": note},
        "sources_note": note,
        "collision_box": {"size": [size[0] * 0.96, size[1] * 0.82, size[2] * 0.96], "center": [0, col_center_y, 0]},
    }


def _tracked_physics(mass_kg: float, size: list[float], top_kmh: float, note: str) -> dict:
    return {
        "mass_kg": mass_kg,
        "size": size,
        "drag_cda": 4.2,
        "rolling_resistance": 0.055,
        "engine": {
            "torque_curve": [[700, 500], [1500, 820], [2400, 740], [2800, 0]],
            "idle_rpm": 700, "inertia": 0.7, "gears": [5.0, 3.0, 1.9, 1.25, 0.9],
            "reverse": 4.5, "final_drive": 4.5, "efficiency": 0.80,
        },
        "tire": {"mu": 0.95, "cornering_per_load": 10.0, "long_per_load": 20.0, "relaxation_m": 0.25, "inertia": 2.2},
        "suspension": {"frequency_hz": 1.6, "damping_ratio": 0.42, "travel_m": 0.22, "rest_length_m": 0.12, "godot_k_scale": 1.8},
        "steering": {"max_angle_deg": 0, "rate_deg_s": 90},
        "brakes": {"torque_nm": 24000, "bias_front": 0.5},
        "nominal": {"top_speed_kmh": top_kmh, "mass_note": note},
        "sources_note": note,
        "collision_box": {"size": [size[0] * 0.95, size[1] * 0.85, size[2] * 0.96], "center": [0, size[1] * 0.5, 0]},
    }


def build_all_ground_vehicles() -> None:
    # =========================================================================
    # 1. USA M151A2 MUTT 1/4-ton 4x4 (3.37 x 1.60 x 1.80 m)
    # =========================================================================
    _write("us_m151", {
        "name": "us_m151",
        "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.37, "wheel_width": 0.19, "track": 1.38, "mass_kg": 1220},
        "datasheet": {
            "sources": {"tm": "TM 9-2320-218-10", "museum": "American GI Museum M151A2"},
            "values": {
                "length_m": {"value": 3.37, "tol": 0.15, "src": "TM 9-2320-218-10"},
                "width_m": {"value": 1.60, "tol": 0.10, "src": "TM 9-2320-218-10"},
                "height_m": {"value": 1.80, "tol": 0.15, "src": "windshield/rollbar"},
                "wheels": {"value": 4, "src": "4x4"},
            },
        },
        "physics": _wheeled_physics(1220, [1.60, 1.80, 3.37], 105, "TM 9-2320-218-10: M151A2 3.37x1.60x1.80m", 0.92),
        "axles": [
            {"name": "f", "z": 1.08, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 1.0, "drive": 1.0, "tread": 0.042},
            {"name": "r", "z": -1.08, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 1.0, "tread": 0.042},
        ],
        "nodes": [{
            "name": "hull", "parent": None, "at": [0, 0, 0],
            "parts": [
                # Lower unibody tub with curved wheel-arch cutouts (top edge -Z -> +Z, closed along bottom by with_arches)
                {"prism": {"profile": [[-1.56, 0.42], [-1.56, 0.96], [-0.55, 0.96], [-0.45, 0.56], [0.50, 0.56], [0.58, 0.96], [1.58, 0.96], [1.62, 0.72], [1.56, 0.42]],
                           "arches": [[1.08, 0.37, 0.44], [-1.08, 0.37, 0.44]], "base_y": 0.42, "width": 1.50}, "mat": "paint", "part": "hull"},
                # Contoured sloped hood (curved superellipse loft)
                {"loft": {"sections": [
                    {"z": 0.48, "a": 0.62, "b": 0.16, "y": 0.98, "p": 4.5},
                    {"z": 1.05, "a": 0.58, "b": 0.15, "y": 0.97, "p": 4.2},
                    {"z": 1.52, "a": 0.52, "b": 0.13, "y": 0.94, "p": 3.8},
                    {"z": 1.62, "a": 0.46, "b": 0.08, "y": 0.90, "p": 3.5},
                ], "n": 20, "subdiv": 1}, "mat": "paint", "part": "hood"},
                # Flared front fenders (curved loft, mirrored)
                {"loft": {"sections": [
                    {"z": 0.55, "a": 0.16, "b": 0.04, "y": 0.88, "p": 4.0},
                    {"z": 1.10, "a": 0.18, "b": 0.045, "y": 0.92, "p": 4.0},
                    {"z": 1.56, "a": 0.15, "b": 0.035, "y": 0.85, "p": 3.5},
                ], "n": 16, "subdiv": 1}, "at": [0.64, 0, 0], "mirror": True, "mat": "paint", "part": "fender"},
                # Horizontal-slotted M151 front grille & recessed headlights
                beveled_box_part((1.06, 0.34, 0.06), bevel=0.015, p=5.0, n=16, mat="paint2", part="grille", at=(0, 0.78, 1.60)),
                {"lathe": rounded_tube_lathe(0.085, 0.07, cap_bevel=0.02), "seg": 20, "axis": "z", "at": [0.46, 0.80, 1.61], "mirror": True, "mat": "headlight", "part": "headlight"},
                {"cyl": {"r": 0.095, "len": 0.04, "axis": "z", "seg": 20}, "at": [0.46, 0.80, 1.59], "mirror": True, "mat": "paint2", "part": "bezel"},
                # Front & rear chamfered bumpers + tow shackles
                beveled_box_part((1.56, 0.12, 0.12), bevel=0.02, p=5.0, n=16, mat="paint2", part="bumper", at=(0, 0.46, 1.64)),
                beveled_box_part((1.52, 0.11, 0.10), bevel=0.02, p=5.0, n=16, mat="paint2", part="bumper", at=(0, 0.48, -1.60)),
                {"cyl": {"r": 0.03, "len": 0.08, "axis": "x", "seg": 12}, "at": [0.42, 0.46, 1.70], "mirror": True, "mat": "steel_dark", "part": "shackle"},
                # Open 4-bar sloped windshield frame + crisp split glass panes + wipers
                {"box": [1.44, 0.055, 0.055], "at": [0, 1.56, 0.36], "rot": [-16, 0, 0], "mat": "paint", "part": "ws_top"},
                {"box": [1.44, 0.055, 0.055], "at": [0, 1.12, 0.48], "rot": [-16, 0, 0], "mat": "paint", "part": "ws_bot"},
                {"box": [0.055, 0.48, 0.055], "at": [0.69, 1.34, 0.42], "rot": [-16, 0, 0], "mirror": True, "mat": "paint", "part": "ws_side"},
                {"box": [0.045, 0.44, 0.058], "at": [0, 1.34, 0.42], "rot": [-16, 0, 0], "mat": "paint", "part": "ws_mid"},
                {"box": [1.32, 0.40, 0.032], "at": [0, 1.34, 0.42], "rot": [-16, 0, 0], "mat": "glass", "part": "windshield"},
                {"box": [0.015, 0.22, 0.02], "at": [0.28, 1.32, 0.45], "rot": [-16, 0, 22], "mirror": True, "mat": "tyre", "part": "wiper"},
                # Side mirrors on stalks
                {"cyl": {"r": 0.01, "len": 0.18, "axis": "x", "seg": 10}, "at": [0.76, 1.24, 0.44], "mirror": True, "mat": "steel_dark", "part": "mirror_arm"},
                {"cyl": {"r": 0.065, "len": 0.025, "axis": "z", "seg": 16}, "at": [0.84, 1.24, 0.44], "mirror": True, "mat": "steel_dark", "part": "mirror"},
                # Curved ROPS tubular roll bar
                {"cyl": {"r": 0.028, "len": 0.84, "axis": "y", "seg": 16}, "at": [0.68, 1.34, -0.42], "mirror": True, "mat": "paint2", "part": "rollbar"},
                {"cyl": {"r": 0.028, "len": 1.38, "axis": "x", "seg": 16}, "at": [0, 1.76, -0.42], "mat": "paint2", "part": "rollbar"},
                {"cyl": {"r": 0.024, "len": 0.94, "axis": "z", "seg": 14}, "at": [0.68, 1.36, -0.92], "rot": [34, 0, 0], "mirror": True, "mat": "paint2", "part": "rollbar_brace"},
                # Contoured seats, steering column & wheel, dash
                beveled_box_part((0.46, 0.12, 0.46), bevel=0.03, p=3.2, n=16, mat="canvas_tan", part="seat", at=(0.34, 0.66, -0.08), mirror=True),
                beveled_box_part((0.44, 0.48, 0.11), bevel=0.03, p=3.2, n=16, mat="canvas_tan", part="seatback", at=(0.34, 0.92, -0.28), rot=(-10, 0, 0), mirror=True),
                {"cyl": {"r": 0.022, "len": 0.52, "axis": "z", "seg": 12}, "at": [0.36, 0.94, 0.30], "rot": [34, 0, 0], "mat": "steel_dark", "part": "steering"},
                {"cyl": {"r": 0.18, "len": 0.025, "axis": "z", "seg": 20}, "at": [0.36, 1.08, 0.10], "rot": [34, 0, 0], "mat": "tyre", "part": "steering_wheel"},
                # Rear spare wheel + jerrycan + whip antenna
                {"lathe": rounded_tube_lathe(0.35, 0.18, cap_bevel=0.04), "seg": 22, "axis": "z", "at": [0.18, 0.88, -1.66], "mat": "tyre", "part": "spare_tyre"},
                {"cyl": {"r": 0.20, "len": 0.19, "axis": "z", "seg": 16}, "at": [0.18, 0.88, -1.66], "mat": "paint", "part": "spare_rim"},
                beveled_box_part((0.17, 0.46, 0.34), bevel=0.025, p=4.0, n=16, mat="paint2", part="jerrycan", at=(-0.44, 0.88, -1.62)),
                {"cyl": {"r": 0.008, "len": 1.65, "axis": "y", "seg": 10}, "at": [-0.66, 1.82, -1.44], "mat": "steel_dark", "part": "antenna"},
                # Underbody coil/suspension arms & exhaust
                {"leaf_spring": {"length": 0.86, "width": 0.055, "leaves": 5, "camber": 0.07}, "at": [0.58, 0.40, -1.06], "mirror": True, "mat": "steel_dark", "part": "suspension"},
                {"cyl": {"r": 0.032, "len": 1.6, "axis": "z", "seg": 12}, "at": [-0.42, 0.36, -0.60], "mat": "steel_dark", "part": "exhaust"},
            ],
        }],
    })

    # =========================================================================
    # 2. USA M35A2 2.5-ton 6x6 + Service + C2 (6.71 x 2.39 x 2.84 m)
    # =========================================================================
    _write("us_m35", {
        "name": "us_m35",
        "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.53, "wheel_width": 0.28, "track": 1.94, "mass_kg": 6100},
        "datasheet": {
            "sources": {"tm": "TM 9-2320-209-10", "wikipedia": "M35 2.5-ton cargo truck"},
            "values": {
                "length_m": {"value": 6.71, "tol": 0.25, "src": "TM 9-2320-209-10"},
                "width_m": {"value": 2.39, "tol": 0.15, "src": "TM 9-2320-209-10"},
                "height_m": {"value": 2.84, "tol": 0.22, "src": "canvas top"},
                "wheels": {"value": 6, "src": "6x6"},
            },
        },
        "physics": _wheeled_physics(6100, [2.39, 2.84, 6.71], 90, "TM 9-2320-209-10: M35A2 6.71x2.39x2.84m", 1.35),
        "axles": [
            {"name": "f", "z": 2.22, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 1.0, "drive": 1.0, "tread": 0.055},
            {"name": "m", "z": -1.08, "track": "$track", "radius": "$wheel_radius", "width": 0.44, "steer": 0.0, "drive": 1.0, "tread": 0.055},
            {"name": "r", "z": -2.30, "track": "$track", "radius": "$wheel_radius", "width": 0.44, "steer": 0.0, "drive": 1.0, "tread": 0.055},
        ],
        "nodes": [{
            "name": "hull", "parent": None, "at": [0, 0, 0],
            "parts": [
                # Heavy ladder chassis rails + crossmembers + leaf springs
                beveled_box_part((0.14, 0.22, 6.20), bevel=0.02, p=5.0, n=14, mat="paint2", part="chassis", at=(0.46, 0.72, -0.05), mirror=True),
                {"leaf_spring": {"length": 1.20, "width": 0.08, "leaves": 7, "camber": 0.10}, "at": [0.76, 0.62, 2.22], "mirror": True, "mat": "steel_dark", "part": "suspension"},
                {"leaf_spring": {"length": 1.48, "width": 0.09, "leaves": 8, "camber": 0.11}, "at": [0.76, 0.62, -1.69], "mirror": True, "mat": "steel_dark", "part": "suspension"},
                # Front heavy bumper + winch drum + brush guards + tow hooks
                beveled_box_part((2.28, 0.22, 0.22), bevel=0.025, p=5.0, n=16, mat="paint2", part="bumper", at=(0, 0.76, 3.24)),
                {"cyl": {"r": 0.13, "len": 0.62, "axis": "x", "seg": 18}, "at": [0, 0.80, 3.16], "mat": "steel_dark", "part": "winch"},
                # Iconic M35A2 rounded butterfly hood (Catmull-Rom loft)
                {"loft": {"sections": [
                    {"z": 1.56, "a": 0.64, "b": 0.34, "y": 1.46, "p": 3.4},
                    {"z": 2.30, "a": 0.60, "b": 0.32, "y": 1.44, "p": 3.2},
                    {"z": 2.98, "a": 0.54, "b": 0.28, "y": 1.40, "p": 3.0},
                    {"z": 3.12, "a": 0.46, "b": 0.20, "y": 1.36, "p": 2.8},
                ], "n": 24, "subdiv": 1}, "mat": "paint", "part": "hood"},
                # Flared curved front fenders over front wheels (mirrored loft)
                {"loft": {"sections": [
                    {"z": 1.54, "a": 0.34, "b": 0.06, "y": 1.24, "p": 4.0},
                    {"z": 2.22, "a": 0.38, "b": 0.07, "y": 1.32, "p": 3.6},
                    {"z": 2.88, "a": 0.34, "b": 0.06, "y": 1.24, "p": 3.6},
                    {"z": 3.06, "a": 0.26, "b": 0.05, "y": 1.06, "p": 3.5},
                ], "n": 18, "subdiv": 1}, "at": [0.80, 0, 0], "mirror": True, "mat": "paint", "part": "fender"},
                # Slatted grille + recessed headlights
                beveled_box_part((1.00, 0.54, 0.08), bevel=0.02, p=4.5, n=16, mat="paint2", part="grille", at=(0, 1.34, 3.10)),
                {"lathe": rounded_tube_lathe(0.10, 0.09, cap_bevel=0.025), "seg": 20, "axis": "z", "at": [0.78, 1.32, 3.04], "mirror": True, "mat": "headlight", "part": "headlight"},
                # Contoured M35A2 cab with rounded roof crown & sloped windshield
                {"loft": {"sections": [
                    {"z": 0.36, "a": 0.98, "b": 0.64, "y": 1.66, "p": 4.8},
                    {"z": 1.28, "a": 0.98, "b": 0.64, "y": 1.66, "p": 4.8},
                    {"z": 1.56, "a": 0.92, "b": 0.56, "y": 1.58, "p": 4.2},
                ], "n": 24, "subdiv": 1}, "mat": "paint", "part": "cab"},
                # Split windshield glass + side door windows + West Coast mirrors
                {"box": [0.76, 0.44, 0.07], "at": [0.42, 1.88, 1.56], "rot": [-12, 0, 0], "mirror": True, "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.42, 0.64], "at": [0.97, 1.88, 0.94], "mirror": True, "mat": "glass", "part": "window"},
                {"box": [0.08, 0.28, 0.04], "at": [1.14, 1.84, 1.32], "mirror": True, "mat": "steel_dark", "part": "mirror"},
                {"cyl": {"r": 0.012, "len": 0.24, "axis": "x", "seg": 10}, "at": [1.04, 1.94, 1.32], "mirror": True, "mat": "steel_dark", "part": "mirror_arm"},
                # Vertical exhaust stack & fuel tank
                {"cyl": {"r": 0.055, "len": 1.72, "axis": "y", "seg": 16}, "at": [-1.02, 1.66, 0.28], "mat": "steel_dark", "part": "exhaust"},
                {"lathe": rounded_tube_lathe(0.24, 0.96, cap_bevel=0.05), "seg": 20, "axis": "z", "at": [0.84, 0.86, 0.62], "mat": "paint2", "part": "fuel_tank"},
                # Cargo bed with chamfered steel sides + rear mudflaps
                beveled_box_part((2.28, 0.66, 3.66), bevel=0.03, p=5.5, n=18, mat="paint", part="bed", at=(0, 1.34, -1.52)),
                {"box": [0.46, 0.44, 0.03], "at": [0.92, 0.54, -3.26], "mirror": True, "mat": "rubber", "part": "mudflap"},
            ],
        },
        {
            "name": "cargo_top", "parent": "hull", "at": [0, 0, 0],
            "parts": [
                # Rounded bowed canvas tarp (Catmull-Rom loft!)
                {"loft": {"sections": [
                    {"z": -3.32, "a": 1.12, "b": 0.56, "y": 2.18, "p": 3.0},
                    {"z": -2.40, "a": 1.14, "b": 0.60, "y": 2.20, "p": 2.9},
                    {"z": -1.50, "a": 1.13, "b": 0.58, "y": 2.19, "p": 2.9},
                    {"z": -0.60, "a": 1.14, "b": 0.60, "y": 2.20, "p": 2.9},
                    {"z": 0.28, "a": 1.12, "b": 0.56, "y": 2.18, "p": 3.0},
                ], "n": 24, "subdiv": 1}, "mat": "canvas_olive", "part": "canopy"},
            ],
        }],
    })

    _write("us_m35_service", {
        "name": "us_m35_service", "extends": "us_m35",
        "nodes": [{
            "name": "cargo_top", "parent": "hull", "at": [0, 0, 0],
            "parts": [
                {"loft": {"sections": [
                    {"z": -3.34, "a": 1.14, "b": 0.72, "y": 2.12, "p": 5.5},
                    {"z": -3.24, "a": 1.17, "b": 0.76, "y": 2.12, "p": 5.5},
                    {"z": 0.20, "a": 1.17, "b": 0.76, "y": 2.12, "p": 5.5},
                    {"z": 0.30, "a": 1.14, "b": 0.72, "y": 2.12, "p": 5.5},
                ], "n": 24, "subdiv": 0}, "mat": "paint", "part": "van_body"},
                beveled_box_part((0.18, 0.48, 1.30), bevel=0.025, p=5.0, n=14, mat="paint2", part="tool_locker", at=(1.18, 1.24, -1.65), mirror=True),
                {"lathe": rounded_tube_lathe(0.30, 0.88, cap_bevel=0.05), "seg": 20, "axis": "z", "at": [0.65, 2.98, -2.10], "mat": "paint2", "part": "drum"},
                {"cyl": {"r": 0.045, "len": 1.4, "axis": "y", "seg": 14}, "at": [-0.95, 2.30, -3.36], "mat": "steel_dark", "part": "ladder"},
            ],
        }],
    })

    _write("us_m35_c2", {
        "name": "us_m35_c2", "extends": "us_m35",
        "nodes": [{
            "name": "cargo_top", "parent": "hull", "at": [0, 0, 0],
            "parts": [
                {"loft": {"sections": [
                    {"z": -3.32, "a": 1.14, "b": 0.76, "y": 2.14, "p": 5.5},
                    {"z": -3.22, "a": 1.18, "b": 0.80, "y": 2.14, "p": 5.5},
                    {"z": 0.18, "a": 1.18, "b": 0.80, "y": 2.14, "p": 5.5},
                    {"z": 0.28, "a": 1.14, "b": 0.76, "y": 2.14, "p": 5.5},
                ], "n": 24, "subdiv": 0}, "mat": "paint", "part": "shelter"},
                beveled_box_part((0.78, 0.36, 0.62), bevel=0.03, p=4.5, n=16, mat="paint2", part="ac_unit", at=(0, 3.06, -0.35)),
                {"cyl": {"r": 0.02, "len": 2.35, "axis": "y", "seg": 12}, "at": [0.94, 3.72, -2.75], "mat": "steel_dark", "part": "antenna_mast"},
                {"cyl": {"r": 0.015, "len": 1.95, "axis": "y", "seg": 12}, "at": [-0.94, 3.55, -0.30], "mat": "steel_dark", "part": "antenna_whip"},
            ],
        }],
    })

    # =========================================================================
    # 3. USA M102 105 mm Light Towed Howitzer (5.18 x 1.96 x 1.59 m)
    # =========================================================================
    _write("us_art", {
        "name": "us_art",
        "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.44, "wheel_width": 0.22, "track": 1.74},
        "datasheet": {
            "sources": {"fm": "FM 6-70", "wikipedia": "M102 howitzer"},
            "values": {
                "width_m": {"value": 1.96, "tol": 0.12, "src": "Wikipedia"},
                "height_m": {"value": 1.59, "tol": 0.20, "src": "Wikipedia"},
                "wheels": {"value": 2, "src": "single axle"},
            },
        },
        "physics": _wheeled_physics(1496, [1.96, 1.59, 5.18], 60, "FM 6-70: M102 105mm towed howitzer, 1496 kg", 0.72),
        "axles": [
            {"name": "main", "z": 0.15, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 0.0, "tread": 0.04},
        ],
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Circular aluminum firing baseplate (lathe)
                    {"lathe": [[0.0, 0.0], [0.58, 0.0], [0.62, 0.08], [0.54, 0.14], [0.0, 0.14]], "seg": 24, "at": [0, 0.06, 0.15], "mat": "paint", "part": "baseplate"},
                    # Torsion axle beam & wheel hubs
                    {"cyl": {"r": 0.065, "len": 1.76, "axis": "x", "seg": 16}, "at": [0, 0.44, 0.15], "mat": "paint2", "part": "axle"},
                    # Tapered box-section aluminum wishbone trail arms (M102 distinctive silhouette)
                    {"frustum": {"bottom": [0.16, 2.55], "top": [0.12, 2.50], "height": 0.20, "shift": [0, 0]}, "at": [0.46, 0.34, -1.05], "rot": [0, 14, 0], "mirror": True, "mat": "paint", "part": "trail"},
                    # Rear firing spade & towing lunette
                    beveled_box_part((0.52, 0.30, 0.22), bevel=0.025, p=4.5, n=16, mat="paint2", part="spade", at=(0, 0.22, -2.30)),
                    {"cyl": {"r": 0.075, "len": 0.04, "axis": "y", "seg": 16}, "at": [0, 0.34, -2.46], "mat": "steel_dark", "part": "lunette"},
                    # Trunnion brackets & handwheels
                    beveled_box_part((0.12, 0.56, 0.42), bevel=0.02, p=4.5, n=14, mat="paint", part="trunnion", at=(0.28, 0.72, 0.10), mirror=True),
                    {"cyl": {"r": 0.13, "len": 0.03, "axis": "x", "seg": 18}, "at": [0.42, 0.76, -0.05], "mirror": True, "mat": "steel_dark", "part": "handwheel"},
                ],
            },
            {
                "name": "gun_cradle", "parent": "hull", "at": [0, 0.94, 0.10],
                "parts": [
                    {"loft": {"sections": [
                        {"z": -0.78, "a": 0.22, "b": 0.20, "p": 3.5},
                        {"z": 0.0, "a": 0.24, "b": 0.22, "p": 3.5},
                        {"z": 0.92, "a": 0.18, "b": 0.17, "p": 3.0},
                    ], "n": 20, "subdiv": 1}, "mat": "paint", "part": "cradle"},
                    {"cyl": {"r": 0.06, "len": 1.35, "axis": "z", "seg": 18}, "at": [0, -0.15, 0.18], "mat": "steel_dark", "part": "recuperator"},
                    # Panoramic sight elbow
                    {"cyl": {"r": 0.04, "len": 0.34, "axis": "y", "seg": 14}, "at": [-0.28, 0.24, -0.18], "mat": "steel_dark", "part": "sight"},
                ],
            },
            {
                "name": "barrel", "parent": "gun_cradle", "at": [0, 0.06, 0.0],
                "parts": [
                    # Multi-stage tapered 105 mm L/32 barrel + breechblock (lathe seg=22)
                    {"lathe": [
                        [0.0, -0.72], [0.13, -0.72], [0.13, -0.40], [0.105, -0.35],
                        [0.095, 0.40], [0.076, 1.40], [0.066, 2.52], [0.076, 2.60], [0.055, 2.64], [0.0, 2.64],
                    ], "seg": 22, "axis": "z", "mat": "steel_dark", "part": "barrel"},
                ],
            },
        ],
    })

    # =========================================================================
    # 4. USSR UAZ-469 + Recon + C2 (extends Skills uaz) & REBUILT UAZ-452 Bukhanka
    # =========================================================================
    _write("su_uaz", {
        "name": "su_uaz", "extends": "uaz",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
    })
    _write("su_uaz_recon", {
        "name": "su_uaz_recon", "extends": "su_uaz",
        "nodes": [{"name": "variant_kit", "parent": "body", "at": [0, 0, 0], "parts": [
            beveled_box_part((0.92, 0.14, 0.88), bevel=0.025, p=4.5, n=16, mat="paint2", part="roof_rack", at=(0, 2.04, -0.18)),
            {"lathe": rounded_tube_lathe(0.11, 0.30, cap_bevel=0.03), "seg": 18, "axis": "y", "at": [0, 2.22, -0.10], "mat": "steel_dark", "part": "recon_optic"},
            {"cyl": {"r": 0.01, "len": 1.65, "axis": "y", "seg": 10}, "at": [-0.66, 2.15, -1.48], "mat": "steel_dark", "part": "antenna"},
        ]}],
    })
    _write("su_uaz_c2", {
        "name": "su_uaz_c2", "extends": "su_uaz",
        "nodes": [{"name": "variant_kit", "parent": "body", "at": [0, 0, 0], "parts": [
            beveled_box_part((0.56, 0.30, 0.64), bevel=0.03, p=4.5, n=16, mat="paint2", part="radio_box", at=(0, 2.14, -0.45)),
            {"cyl": {"r": 0.014, "len": 2.05, "axis": "y", "seg": 10}, "at": [0.66, 2.40, -1.45], "mat": "steel_dark", "part": "antenna_r"},
            {"cyl": {"r": 0.012, "len": 1.80, "axis": "y", "seg": 10}, "at": [-0.66, 2.25, -1.45], "mat": "steel_dark", "part": "antenna_l"},
        ]}],
    })

    # COMPLETE REBUILD: UAZ-452 "Bukhanka" (4.36 x 1.94 x 2.09 m) — iconic rounded loaf van!
    _write("su_uaz_med", {
        "name": "su_uaz_med", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.41, "wheel_width": 0.22, "track": 1.50},
        "datasheet": {
            "sources": {"wiki": "UAZ-452 Bukhanka"},
            "values": {
                "length_m": {"value": 4.36, "tol": 0.22, "src": "UAZ-452"},
                "width_m": {"value": 1.94, "tol": 0.14, "src": "UAZ-452"},
                "height_m": {"value": 2.09, "tol": 0.18, "src": "UAZ-452"},
                "wheels": {"value": 4, "src": "4x4"},
            },
        },
        "physics": _wheeled_physics(1950, [1.94, 2.09, 4.36], 95, "UAZ-452A ambulance 4.36x1.94x2.09m", 1.05),
        "axles": [
            {"name": "f", "z": 1.15, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 1.0, "drive": 1.0, "tread": 0.042},
            {"name": "r", "z": -1.15, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 1.0, "tread": 0.042},
        ],
        "nodes": [{
            "name": "hull", "parent": None, "at": [0, 0, 0],
            "parts": [
                # Iconic rounded UAZ-452 "loaf" body via smooth multi-station superellipse loft!
                {"loft": {"sections": [
                    {"z": -2.14, "a": 0.86, "b": 0.72, "y": 1.32, "p": 3.4},
                    {"z": -1.96, "a": 0.94, "b": 0.78, "y": 1.33, "p": 3.8},
                    {"z": 1.48, "a": 0.95, "b": 0.78, "y": 1.33, "p": 3.8},
                    {"z": 1.94, "a": 0.91, "b": 0.73, "y": 1.30, "p": 3.2},
                    {"z": 2.15, "a": 0.78, "b": 0.56, "y": 1.16, "p": 2.6},
                ], "n": 28, "subdiv": 2}, "mat": "paint", "part": "van_body"},
                # Dark underbody skirt & wheel-arch flares
                beveled_box_part((1.62, 0.24, 3.80), bevel=0.03, p=5.0, n=16, mat="paint2", part="chassis", at=(0, 0.50, 0)),
                {"leaf_spring": {"length": 1.00, "width": 0.06, "leaves": 6, "camber": 0.08}, "at": [0.64, 0.44, -1.15], "mirror": True, "mat": "steel_dark", "part": "suspension"},
                # Curved front & rear bumpers
                beveled_box_part((1.88, 0.14, 0.14), bevel=0.03, p=4.0, n=16, mat="paint2", part="bumper_f", at=(0, 0.54, 2.14)),
                beveled_box_part((1.84, 0.14, 0.12), bevel=0.03, p=4.0, n=16, mat="paint2", part="bumper_r", at=(0, 0.54, -2.14)),
                # Clean framed split windshield (sits cleanly proud of rounded Bukhanka nose with rubber gasket surround)
                beveled_box_part((1.48, 0.42, 0.10), bevel=0.02, p=4.5, n=16, mat="tyre", part="ws_gasket", at=(0, 1.58, 2.11), rot=(-12, 0, 0)),
                {"box": [0.64, 0.34, 0.12], "at": [0.37, 1.58, 2.12], "rot": [-12, 0, 0], "mirror": True, "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.38, 0.13], "at": [0, 1.58, 2.12], "rot": [-12, 0, 0], "mat": "paint", "part": "ws_pillar"},
                beveled_box_part((0.88, 0.24, 0.10), bevel=0.03, p=3.0, n=18, mat="paint2", part="grille", at=(0, 1.00, 2.15)),
                {"lathe": rounded_tube_lathe(0.10, 0.10, cap_bevel=0.025), "seg": 20, "axis": "z", "at": [0.64, 1.02, 2.13], "mirror": True, "mat": "headlight", "part": "headlight"},
                # Side cab & medical compartment windows + mirrors
                {"box": [0.08, 0.38, 0.62], "at": [0.95, 1.60, 1.30], "mirror": True, "mat": "glass", "part": "cab_window"},
                {"box": [0.08, 0.36, 0.54], "at": [0.95, 1.60, -1.28], "mirror": True, "mat": "glass", "part": "med_window"},
                {"box": [0.06, 0.22, 0.04], "at": [1.08, 1.56, 1.66], "mirror": True, "mat": "steel_dark", "part": "mirror"},
                # Red Cross medical panels (sides + roof) + roof ambulance beacon
                {"box": [0.03, 0.56, 0.56], "at": [0.96, 1.46, -0.35], "mirror": True, "mat": "white_paint", "part": "med_panel"},
                {"box": [0.04, 0.40, 0.13], "at": [0.97, 1.46, -0.35], "mirror": True, "mat": "red_cross", "part": "med_cross_v"},
                {"box": [0.04, 0.13, 0.40], "at": [0.97, 1.46, -0.35], "mirror": True, "mat": "red_cross", "part": "med_cross_h"},
                {"lathe": rounded_tube_lathe(0.08, 0.14, cap_bevel=0.03), "seg": 18, "axis": "y", "at": [0, 2.16, 1.45], "mat": "white_paint", "part": "beacon"},
            ],
        }],
    })

    # =========================================================================
    # 5. USSR GAZ-66 4x4 Shishiga + Service + C2 (5.80 x 2.32 x 2.49 m)
    # =========================================================================
    _write("su_gaz", {
        "name": "su_gaz", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.52, "wheel_width": 0.32, "track": 1.82},
        "datasheet": {
            "sources": {"wiki": "GAZ-66"},
            "values": {
                "length_m": {"value": 5.80, "tol": 0.22, "src": "GAZ-66"},
                "width_m": {"value": 2.32, "tol": 0.15, "src": "GAZ-66"},
                "height_m": {"value": 2.49, "tol": 0.20, "src": "GAZ-66"},
                "wheels": {"value": 4, "src": "4x4"},
            },
        },
        "physics": _wheeled_physics(3470, [2.32, 2.49, 5.80], 90, "GAZ-66 4x4 5.80x2.32x2.49m", 1.25),
        "axles": [
            {"name": "f", "z": 1.72, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 1.0, "drive": 1.0, "tread": 0.055},
            {"name": "r", "z": -1.58, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 1.0, "tread": 0.055},
        ],
        "nodes": [{
            "name": "hull", "parent": None, "at": [0, 0, 0],
            "parts": [
                # Ladder chassis + heavy leaf springs + front bumper with winch
                beveled_box_part((0.14, 0.22, 5.45), bevel=0.02, p=5.0, n=14, mat="paint2", part="chassis", at=(0.45, 0.72, 0.05), mirror=True),
                {"leaf_spring": {"length": 1.25, "width": 0.08, "leaves": 7, "camber": 0.10}, "at": [0.72, 0.62, 1.72], "mirror": True, "mat": "steel_dark", "part": "suspension_f"},
                {"leaf_spring": {"length": 1.32, "width": 0.08, "leaves": 8, "camber": 0.10}, "at": [0.72, 0.62, -1.58], "mirror": True, "mat": "steel_dark", "part": "suspension_r"},
                beveled_box_part((2.24, 0.20, 0.20), bevel=0.025, p=5.0, n=16, mat="paint2", part="bumper", at=(0, 0.76, 2.78)),
                # Iconic rounded forward-control GAZ-66 cab (Catmull-Rom loft!)
                {"loft": {"sections": [
                    {"z": 0.88, "a": 1.06, "b": 0.66, "y": 1.74, "p": 4.2},
                    {"z": 2.25, "a": 1.08, "b": 0.68, "y": 1.74, "p": 4.0},
                    {"z": 2.66, "a": 1.02, "b": 0.60, "y": 1.66, "p": 3.4},
                    {"z": 2.82, "a": 0.88, "b": 0.44, "y": 1.50, "p": 2.8},
                ], "n": 26, "subdiv": 2}, "mat": "paint", "part": "cab"},
                # Clean framed split windshield (sits cleanly proud of rounded GAZ-66 cab nose) + side windows + grille + headlights
                beveled_box_part((1.72, 0.48, 0.10), bevel=0.02, p=4.5, n=16, mat="tyre", part="ws_gasket", at=(0, 1.98, 2.72), rot=(-14, 0, 0)),
                {"box": [0.75, 0.40, 0.12], "at": [0.43, 1.98, 2.73], "rot": [-14, 0, 0], "mirror": True, "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.44, 0.13], "at": [0, 1.98, 2.73], "rot": [-14, 0, 0], "mat": "paint", "part": "ws_pillar"},
                {"box": [0.08, 0.40, 0.64], "at": [1.08, 1.98, 1.78], "mirror": True, "mat": "glass", "part": "window"},
                beveled_box_part((1.16, 0.34, 0.10), bevel=0.025, p=3.8, n=16, mat="paint2", part="grille", at=(0, 1.38, 2.82)),
                {"lathe": rounded_tube_lathe(0.105, 0.10, cap_bevel=0.025), "seg": 20, "axis": "z", "at": [0.76, 1.36, 2.80], "mirror": True, "mat": "headlight", "part": "headlight"},
                {"box": [0.07, 0.24, 0.04], "at": [1.22, 1.94, 2.22], "mirror": True, "mat": "steel_dark", "part": "mirror"},
                # Spare tire mounted behind cab (iconic GAZ-66 detail!)
                {"lathe": rounded_tube_lathe(0.46, 0.28, cap_bevel=0.05), "seg": 22, "axis": "z", "at": [0.46, 1.36, 0.62], "mat": "tyre", "part": "spare_tyre"},
                # Wooden/steel cargo bed
                beveled_box_part((2.24, 0.62, 3.30), bevel=0.03, p=5.5, n=18, mat="paint", part="bed", at=(0, 1.32, -1.18)),
            ],
        },
        {
            "name": "cargo_top", "parent": "hull", "at": [0, 0, 0],
            "parts": [
                # Rounded canvas tarp (loft)
                {"loft": {"sections": [
                    {"z": -2.80, "a": 1.10, "b": 0.48, "y": 2.02, "p": 3.0},
                    {"z": -1.80, "a": 1.12, "b": 0.51, "y": 2.04, "p": 2.9},
                    {"z": -0.60, "a": 1.12, "b": 0.51, "y": 2.04, "p": 2.9},
                    {"z": 0.44, "a": 1.10, "b": 0.48, "y": 2.02, "p": 3.0},
                ], "n": 24, "subdiv": 1}, "mat": "canvas_olive", "part": "canopy"},
            ],
        }],
    })
    _write("su_gaz_service", {
        "name": "su_gaz_service", "extends": "su_gaz",
        "nodes": [{"name": "cargo_top", "parent": "hull", "at": [0, 0, 0], "parts": [
            # Iconic Soviet K-66 Kung van with curved upper shoulders (loft)
            {"loft": {"sections": [
                {"z": -2.82, "a": 1.12, "b": 0.72, "y": 2.04, "p": 4.2},
                {"z": -2.70, "a": 1.16, "b": 0.78, "y": 2.06, "p": 4.0},
                {"z": 0.36, "a": 1.16, "b": 0.78, "y": 2.06, "p": 4.0},
                {"z": 0.48, "a": 1.12, "b": 0.72, "y": 2.04, "p": 4.2},
            ], "n": 24, "subdiv": 0}, "mat": "paint", "part": "kung_van"},
            {"box": [0.06, 0.32, 0.46], "at": [1.16, 2.24, -0.75], "mirror": True, "mat": "glass", "part": "kung_win"},
            {"lathe": rounded_tube_lathe(0.26, 0.86, cap_bevel=0.04), "seg": 18, "axis": "z", "at": [-0.58, 2.86, -1.90], "mat": "paint2", "part": "drum"},
        ]}],
    })
    _write("su_gaz_c2", {
        "name": "su_gaz_c2", "extends": "su_gaz",
        "nodes": [{"name": "cargo_top", "parent": "hull", "at": [0, 0, 0], "parts": [
            {"loft": {"sections": [
                {"z": -2.82, "a": 1.12, "b": 0.74, "y": 2.06, "p": 4.2},
                {"z": -2.70, "a": 1.16, "b": 0.80, "y": 2.08, "p": 4.0},
                {"z": 0.36, "a": 1.16, "b": 0.80, "y": 2.08, "p": 4.0},
                {"z": 0.48, "a": 1.12, "b": 0.74, "y": 2.06, "p": 4.2},
            ], "n": 24, "subdiv": 0}, "mat": "paint", "part": "kung_c2"},
            {"box": [0.06, 0.32, 0.46], "at": [1.16, 2.26, -0.80], "mirror": True, "mat": "glass", "part": "kung_win"},
            {"cyl": {"r": 0.022, "len": 2.45, "axis": "y", "seg": 12}, "at": [0.92, 3.65, -2.30], "mat": "steel_dark", "part": "antenna_mast"},
            {"cyl": {"r": 0.015, "len": 1.90, "axis": "y", "seg": 12}, "at": [-0.92, 3.45, -0.35], "mat": "steel_dark", "part": "antenna_whip"},
        ]}],
    })

    # =========================================================================
    # 6. USSR BMD-1 & BMD-1K Airborne IFV (5.41 x 2.53 x 1.97 m)
    # =========================================================================
    _write("su_bmd1", {
        "name": "su_bmd1", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"odin": "ODIN BMD-1", "wikipedia": "BMD-1"},
            "values": {
                "length_m": {"value": 5.41, "tol": 0.15, "of_node": "hull", "src": "ODIN/Wikipedia"},
                "width_m": {"value": 2.53, "tol": 0.12, "src": "ODIN/Wikipedia"},
                "height_m": {"value": 1.97, "tol": 0.15, "src": "ODIN/Wikipedia"},
                "wheels": {"value": 10, "src": "5 road wheels per side"},
            },
        },
        "physics": _tracked_physics(7500, [2.53, 1.97, 5.41], 61, "ODIN/Wikipedia: BMD-1 5.41x2.53x1.97m, 7.5t"),
        "tracks": [
            {"side": "l", "x": 1.10, "width": 0.25, "rubber": "rubber", "steel": "steel_dark",
             "road_wheels": {"count": 5, "z_front": 1.56, "z_rear": -1.56, "radius": 0.25, "y": 0.25},
             "drive": {"z": -2.26, "y": 0.56, "radius": 0.24}, "idler": {"z": 2.26, "y": 0.56, "radius": 0.23}},
            {"side": "r", "x": 1.10, "width": 0.25, "rubber": "rubber", "steel": "steel_dark",
             "road_wheels": {"count": 5, "z_front": 1.56, "z_rear": -1.56, "radius": 0.25, "y": 0.25},
             "drive": {"z": -2.26, "y": 0.56, "radius": 0.24}, "idler": {"z": 2.26, "y": 0.56, "radius": 0.23}},
        ],
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic BMD-1 sharp boat-nosed amphibious hull (prism side silhouette)
                    {"prism": {"profile": [
                        [-2.62, 0.50], [-2.28, 0.34], [2.00, 0.34], [2.66, 0.80],
                        [2.70, 0.92], [1.72, 1.16], [1.05, 1.38], [-1.35, 1.38],
                        [-2.48, 1.18], [-2.68, 0.94],
                    ], "width": 2.26}, "mat": "paint", "part": "hull"},
                    # Sloped upper glacis taper
                    {"frustum": {"bottom": [2.26, 1.80], "top": [1.86, 1.10], "height": 0.28, "shift": [0, -0.25]}, "at": [0, 1.12, 1.72], "mat": "paint", "part": "glacis"},
                    # Split/beveled bow trim vane (wave deflector) + hinge brackets
                    beveled_box_part((1.42, 0.045, 0.36), bevel=0.012, p=4.5, n=12, mat="paint", part="trim_vane", at=(0, 0.99, 2.42), rot=(22, 0, 0)),
                    {"box": [0.06, 0.08, 0.10], "at": [0.52, 0.97, 2.52], "mirror": True, "mat": "steel_dark", "part": "vane_hinge"},
                    # Iconic center glacis air-intake grille: recessed dark frame + 8 crisp louvers sitting flush on upper glacis
                    {"box": [0.78, 0.035, 0.66], "at": [0, 1.245, 1.88], "rot": [15, 0, 0], "mat": "steel_dark", "part": "glacis_grille_well"},
                    *[{"box": [0.74, 0.028, 0.044], "at": [0, 1.325 - i * 0.0195, 1.62 + i * 0.074], "rot": [26, 0, 0], "mat": "paint2", "part": f"glacis_louver_{i}"} for i in range(8)],
                    # Track sponsons / mudguards + front splash flaps + dark shadow rail
                    beveled_box_part((0.30, 0.12, 4.90), bevel=0.02, p=4.5, n=14, mat="paint", part="mudguard", at=(1.10, 0.92, 0.0), mirror=True),
                    {"box": [0.28, 0.20, 0.03], "at": [1.10, 0.78, 2.46], "rot": [-18, 0, 0], "mirror": True, "mat": "paint2", "part": "front_flap"},
                    {"box": [0.04, 0.05, 4.78], "at": [1.24, 0.85, 0.0], "mirror": True, "mat": "steel_dark", "part": "fender_rail"},
                    # Bow corner PKT ball mounts + twin bow machine guns
                    {"lathe": rounded_tube_lathe(0.11, 0.14, cap_bevel=0.03), "seg": 14, "axis": "z", "at": [0.88, 0.95, 2.28], "mirror": True, "mat": "steel_dark", "part": "bow_mg_mount"},
                    {"cyl": {"r": 0.018, "len": 0.46, "axis": "z", "seg": 10}, "at": [0.88, 0.95, 2.48], "mirror": True, "mat": "steel_dark", "part": "bow_mg"},
                    # Front armored headlights with brush guard hoops
                    {"lathe": rounded_tube_lathe(0.085, 0.11, cap_bevel=0.02), "seg": 16, "axis": "z", "at": [1.02, 1.03, 2.04], "mirror": True, "mat": "steel_dark", "part": "headlight_hood"},
                    {"cyl": {"r": 0.068, "len": 0.03, "axis": "z", "seg": 14}, "at": [1.02, 1.03, 2.09], "mirror": True, "mat": "headlight", "part": "headlight"},
                    {"box": [0.16, 0.018, 0.16], "at": [1.02, 1.12, 2.04], "mirror": True, "mat": "steel_dark", "part": "headlight_guard"},
                    # 3 front hatches (driver center + 2 bow gunners) with dark recessed seam rings + periscopes
                    {"cyl": {"r": 0.27, "len": 0.03, "axis": "y", "seg": 20}, "at": [0, 1.385, 1.24], "mat": "steel_dark", "part": "driver_hatch_ring"},
                    {"cyl": {"r": 0.24, "len": 0.055, "axis": "y", "seg": 20}, "at": [0, 1.40, 1.24], "mat": "paint", "part": "driver_hatch"},
                    {"cyl": {"r": 0.21, "len": 0.028, "axis": "y", "seg": 16}, "at": [0.68, 1.355, 1.12], "mirror": True, "mat": "steel_dark", "part": "bow_hatch_ring"},
                    {"cyl": {"r": 0.185, "len": 0.048, "axis": "y", "seg": 16}, "at": [0.68, 1.37, 1.12], "mirror": True, "mat": "paint", "part": "bow_hatch"},
                    # Periscope vision blocks ahead of driver & bow hatches
                    {"box": [0.16, 0.07, 0.09], "at": [0.22, 1.41, 1.56], "mirror": True, "mat": "steel_dark", "part": "periscope_driver"},
                    {"box": [0.15, 0.065, 0.085], "at": [0.68, 1.39, 1.40], "mirror": True, "mat": "steel_dark", "part": "periscope_bow"},
                    # 2 iconic semi-circular side flank hatches beside the turret
                    {"cyl": {"r": 0.26, "len": 0.028, "axis": "y", "seg": 18}, "at": [0.84, 1.375, 0.56], "mirror": True, "mat": "steel_dark", "part": "side_hatch_ring"},
                    {"cyl": {"r": 0.23, "len": 0.05, "axis": "y", "seg": 18}, "at": [0.84, 1.39, 0.56], "mirror": True, "mat": "paint", "part": "side_hatch"},
                    # Rear troop compartment raised deck, side engine boxes, and twin dark louvered cooling grilles
                    beveled_box_part((0.92, 0.05, 0.78), bevel=0.015, p=4.5, n=12, mat="paint", part="troop_hatch", at=(0, 1.40, -0.78)),
                    {"box": [0.96, 0.025, 0.82], "at": [0, 1.385, -0.78], "mat": "steel_dark", "part": "troop_hatch_seam"},
                    beveled_box_part((0.52, 0.16, 1.48), bevel=0.02, p=4.5, n=12, mat="paint", part="rear_sponson", at=(0.82, 1.32, -1.78), mirror=True),
                    {"box": [0.46, 0.03, 0.72], "at": [0.82, 1.395, -2.12], "mirror": True, "mat": "steel_dark", "part": "rear_grille_well"},
                    *[{"box": [0.42, 0.02, 0.045], "at": [0.82, 1.41, -1.84 - i * 0.11], "rot": [-15, 0, 0], "mirror": True, "mat": "paint2", "part": f"rear_louver_{i}"} for i in range(6)],
                    # Center rear deck recess + waterjet nozzles + tail lights
                    {"box": [0.56, 0.04, 0.62], "at": [0, 1.28, -2.02], "mat": "steel_dark", "part": "rear_center_grille"},
                    {"lathe": rounded_tube_lathe(0.14, 0.22, cap_bevel=0.03), "seg": 16, "axis": "z", "at": [0.58, 0.68, -2.62], "mirror": True, "mat": "steel_dark", "part": "waterjet"},
                    {"box": [0.10, 0.06, 0.05], "at": [0.98, 1.12, -2.62], "mirror": True, "mat": "paint_red", "part": "taillight"},
                    # Side stowage / entrenching shovel + tow hooks (D05)
                    {"cyl": {"r": 0.018, "len": 0.92, "axis": "z", "seg": 8}, "at": [1.14, 0.99, 0.78], "rot": [6, 0, 0], "mirror": True, "mat": "paint2", "part": "shovel_handle"},
                    {"box": [0.025, 0.16, 0.22], "at": [1.14, 1.04, 0.26], "mirror": True, "mat": "steel_dark", "part": "shovel_blade"},
                    {"cyl": {"r": 0.035, "len": 0.10, "axis": "x", "seg": 10}, "at": [0.74, 0.80, 2.52], "mirror": True, "mat": "steel_dark", "part": "tow_hook"},
                ],
            },
            {
                "name": "turret", "parent": "hull", "at": [0, 1.38, 0.25],
                "parts": [
                    # Dark shadow collar under turret ring
                    {"cyl": {"r": 0.95, "len": 0.035, "axis": "y", "seg": 26}, "at": [0, 0.015, 0], "mat": "steel_dark", "part": "turret_ring"},
                    # Iconic WARNO/BMD-1 low-profile flat-topped truncated-cone cast turret
                    {"lathe": [
                        [0.0, 0.02], [0.93, 0.02], [0.90, 0.07], [0.74, 0.34], [0.64, 0.39], [0.0, 0.39],
                    ], "seg": 26, "axis": "y", "mat": "paint", "part": "turret"},
                    # Commander/gunner top hatch with recessed dark seam ring
                    {"cyl": {"r": 0.30, "len": 0.025, "axis": "y", "seg": 20}, "at": [-0.08, 0.40, -0.14], "mat": "steel_dark", "part": "cupola_ring"},
                    {"cyl": {"r": 0.27, "len": 0.045, "axis": "y", "seg": 20}, "at": [-0.08, 0.415, -0.14], "mat": "paint", "part": "cupola"},
                    # Raised 1PN22M1 gun sight hood + glass aperture + roof periscope blocks
                    beveled_box_part((0.18, 0.14, 0.22), bevel=0.02, p=4.0, n=12, mat="paint", part="sight_hood", at=(-0.26, 0.44, 0.24)),
                    {"box": [0.12, 0.09, 0.04], "at": [-0.26, 0.44, 0.34], "mat": "steel_dark", "part": "sight_lens"},
                    {"box": [0.14, 0.06, 0.09], "at": [-0.40, 0.41, 0.02], "mat": "steel_dark", "part": "turret_periscope_l"},
                    {"box": [0.14, 0.06, 0.09], "at": [0.08, 0.41, 0.32], "mat": "steel_dark", "part": "turret_periscope_f"},
                    # OU-3GA2M IR searchlight on stalk (right-front roof)
                    {"cyl": {"r": 0.032, "len": 0.14, "axis": "y", "seg": 10}, "at": [0.34, 0.44, 0.22], "mat": "steel_dark", "part": "ir_stalk"},
                    {"lathe": rounded_tube_lathe(0.095, 0.13, cap_bevel=0.02), "seg": 16, "axis": "z", "at": [0.34, 0.53, 0.22], "mat": "steel_dark", "part": "ir_lamp"},
                    {"cyl": {"r": 0.075, "len": 0.02, "axis": "z", "seg": 14}, "at": [0.34, 0.53, 0.29], "mat": "headlight", "part": "ir_lens"},
                    # Rear turret stowage / ventilator cap
                    {"cyl": {"r": 0.08, "len": 0.06, "axis": "y", "seg": 12}, "at": [0.24, 0.41, -0.34], "mat": "steel_dark", "part": "vent_cap"},
                ],
            },
            {
                "name": "gun_cradle", "parent": "turret", "at": [0, 0.21, 0.72],
                "parts": [
                    beveled_box_part((0.36, 0.23, 0.34), bevel=0.03, p=3.6, n=16, mat="paint", part="mantlet"),
                    {"cyl": {"r": 0.095, "len": 0.14, "axis": "z", "seg": 14}, "at": [0, 0.0, 0.16], "mat": "steel_dark", "part": "mantlet_collar"},
                    # Coaxial 7.62mm PKT machine gun barrel beside the 73mm gun
                    {"cyl": {"r": 0.018, "len": 0.48, "axis": "z", "seg": 10}, "at": [0.13, 0.0, 0.28], "mat": "steel_dark", "part": "coax_pkt"},
                ],
            },
            {
                "name": "barrel", "parent": "gun_cradle", "at": [0, 0, 0.14],
                "parts": [
                    # Stepped 73mm 2A28 Grom smoothbore gun with breech sleeve, mid-collar rings & muzzle ring
                    {"lathe": [
                        [0.0, 0.0], [0.082, 0.0], [0.080, 0.32], [0.068, 0.35], [0.066, 0.78],
                        [0.075, 0.80], [0.075, 0.90], [0.062, 0.92], [0.056, 1.55],
                        [0.064, 1.57], [0.064, 1.65], [0.052, 1.67], [0.052, 2.08],
                        [0.062, 2.11], [0.062, 2.18], [0.044, 2.20], [0.0, 2.20],
                    ], "seg": 20, "axis": "z", "mat": "steel_dark", "part": "gun_barrel"},
                ],
            },
            {
                "name": "atgm_rail", "parent": "gun_cradle", "at": [0, 0.18, 0.36],
                "parts": [beveled_box_part((0.055, 0.045, 0.62), bevel=0.01, p=4.5, n=12, mat="steel_dark", part="atgm_rail")],
            },
            {
                "name": "atgm_missile", "parent": "atgm_rail", "at": [0, 0.085, 0.02],
                "parts": [
                    {"lathe": [[0.0, -0.36], [0.058, -0.36], [0.058, 0.18], [0.02, 0.38], [0.0, 0.42]], "seg": 16, "axis": "z", "mat": "olive_drab", "part": "malyutka"},
                    {"box": [0.28, 0.012, 0.16], "at": [0, 0, -0.22], "mat": "steel_dark", "part": "fins_h"},
                    {"box": [0.012, 0.28, 0.16], "at": [0, 0, -0.22], "mat": "steel_dark", "part": "fins_v"},
                ],
            },
        ],
    })
    _write("su_bmd1k", {
        "name": "su_bmd1k", "extends": "su_bmd1",
        "nodes": [{"name": "variant_kit", "parent": "hull", "at": [0, 0, 0], "parts": [
            {"cyl": {"r": 0.014, "len": 2.35, "axis": "y", "seg": 12}, "at": [0.96, 2.48, -1.75], "mat": "steel_dark", "part": "c2_antenna_r"},
            {"cyl": {"r": 0.014, "len": 2.35, "axis": "y", "seg": 12}, "at": [-0.96, 2.48, -1.75], "mat": "steel_dark", "part": "c2_antenna_l"},
            beveled_box_part((0.46, 0.22, 0.42), bevel=0.025, p=4.5, n=14, mat="paint2", part="aux_gen", at=(0.56, 1.48, -1.60)),
        ]}],
    })

    # =========================================================================
    # 7. USSR BTR-D & BTR-D Supply (5.88 x 2.63 x 1.67 m, 6 road wheels/side)
    # =========================================================================
    _write("su_btrd", {
        "name": "su_btrd", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"army_rec": "Army Recognition BTR-D", "odin": "ODIN BTR-D"},
            "values": {
                "length_m": {"value": 5.88, "tol": 0.18, "src": "ODIN/Army Recognition"},
                "width_m": {"value": 2.63, "tol": 0.15, "src": "ODIN/Army Recognition"},
                "height_m": {"value": 1.67, "tol": 0.15, "src": "ODIN/Army Recognition"},
                "wheels": {"value": 12, "src": "6 road wheels per side"},
            },
        },
        "physics": _tracked_physics(8000, [2.63, 1.67, 5.88], 60, "ODIN: BTR-D 5.88x2.63x1.67m, 8.0t"),
        "tracks": [
            {"side": "l", "x": 1.15, "width": 0.26, "rubber": "rubber", "steel": "steel_dark",
             "road_wheels": {"count": 6, "z_front": 1.85, "z_rear": -1.85, "radius": 0.25, "y": 0.25},
             "drive": {"z": -2.52, "y": 0.56, "radius": 0.24}, "idler": {"z": 2.52, "y": 0.56, "radius": 0.23}},
            {"side": "r", "x": 1.15, "width": 0.26, "rubber": "rubber", "steel": "steel_dark",
             "road_wheels": {"count": 6, "z_front": 1.85, "z_rear": -1.85, "radius": 0.25, "y": 0.25},
             "drive": {"z": -2.52, "y": 0.56, "radius": 0.24}, "idler": {"z": 2.52, "y": 0.56, "radius": 0.23}},
        ],
        "nodes": [{
            "name": "hull", "parent": None, "at": [0, 0, 0],
            "parts": [
                # Stretched boat-nosed amphibious APC hull (prism profile!)
                {"prism": {"profile": [
                    [-2.86, 0.50], [-2.52, 0.34], [2.25, 0.34], [2.90, 0.80],
                    [2.94, 0.94], [1.95, 1.24], [1.20, 1.56], [-1.75, 1.56],
                    [-2.74, 1.24], [-2.92, 0.94],
                ], "width": 2.34}, "mat": "paint", "part": "hull"},
                beveled_box_part((1.96, 0.05, 0.34), bevel=0.015, p=4.5, n=14, mat="paint2", part="trim_vane", at=(0, 1.04, 2.60), rot=(22, 0, 0)),
                beveled_box_part((0.30, 0.14, 5.42), bevel=0.025, p=4.5, n=16, mat="paint", part="mudguard", at=(1.15, 0.94, 0.0), mirror=True),
                # Raised troop hatches, commander cupola, bow PKT mounts, waterjets, headlights
                {"cyl": {"r": 0.26, "len": 0.08, "axis": "y", "seg": 18}, "at": [-0.36, 1.60, 0.85], "mat": "paint", "part": "cmd_hatch"},
                beveled_box_part((1.16, 0.07, 1.10), bevel=0.02, p=4.5, n=16, mat="paint", part="troop_hatch", at=(0, 1.59, -0.42)),
                {"cyl": {"r": 0.02, "len": 0.52, "axis": "z", "seg": 12}, "at": [0.78, 1.12, 2.48], "mirror": True, "mat": "steel_dark", "part": "bow_mg"},
                {"lathe": rounded_tube_lathe(0.08, 0.09, cap_bevel=0.02), "seg": 18, "axis": "z", "at": [0.94, 1.08, 2.52], "mirror": True, "mat": "headlight", "part": "headlight"},
                {"lathe": rounded_tube_lathe(0.14, 0.22, cap_bevel=0.03), "seg": 18, "axis": "z", "at": [0.58, 0.68, -2.86], "mirror": True, "mat": "steel_dark", "part": "waterjet"},
                beveled_box_part((1.62, 0.06, 0.88), bevel=0.015, p=4.5, n=14, mat="paint2", part="engine_grille", at=(0, 1.44, -2.14), rot=(-12, 0, 0)),
                {"cyl": {"r": 0.012, "len": 1.65, "axis": "y", "seg": 10}, "at": [-0.95, 2.30, -1.65], "mat": "steel_dark", "part": "antenna"},
            ],
        }],
    })
    _write("su_btrd_supply", {
        "name": "su_btrd_supply", "extends": "su_btrd",
        "nodes": [{"name": "variant_kit", "parent": "hull", "at": [0, 0, 0], "parts": [
            beveled_box_part((0.88, 0.44, 0.72), bevel=0.03, p=4.5, n=16, mat="wood_crate", part="ammo_crate", at=(0.32, 1.80, -0.35)),
            {"loft": {"sections": [
                {"z": -1.35, "a": 0.64, "b": 0.26, "y": 1.78, "p": 3.0},
                {"z": -0.75, "a": 0.66, "b": 0.28, "y": 1.80, "p": 3.0},
                {"z": -0.15, "a": 0.62, "b": 0.24, "y": 1.76, "p": 3.0},
            ], "n": 18, "subdiv": 1}, "at": [-0.26, 0, 0], "mat": "canvas_olive", "part": "supply_tarp"},
            {"lathe": rounded_tube_lathe(0.18, 0.56, cap_bevel=0.04), "seg": 18, "axis": "x", "at": [0.0, 1.76, -1.30], "mat": "paint2", "part": "fuel_drum"},
        ]}],
    })

    # =========================================================================
    # 8. USSR ZU-23-2 Twin 23 mm AA Autocannon (4.57 x 1.83 x 1.22 m)
    # =========================================================================
    _write("vdv_zu", {
        "name": "vdv_zu", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.36, "wheel_width": 0.18, "track": 1.62},
        "datasheet": {
            "sources": {"wiki": "ZU-23-2"},
            "values": {"width_m": {"value": 1.83, "tol": 0.25, "src": "ZU-23-2"}, "height_m": {"value": 1.22, "tol": 0.35, "src": "ZU-23-2"}},
        },
        "physics": _wheeled_physics(950, [1.83, 1.22, 4.57], 60, "ZU-23-2 twin 23mm AA, 950 kg", 0.65),
        "axles": [{"name": "main", "z": 0.0, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 0.0, "tread": 0.038}],
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Triangular 3-jack carriage frame
                    {"lathe": [[0.0, 0.0], [0.46, 0.0], [0.50, 0.12], [0.42, 0.22], [0.0, 0.22]], "seg": 20, "at": [0, 0.18, 0], "mat": "paint", "part": "pedestal"},
                    beveled_box_part((1.58, 0.12, 0.16), bevel=0.02, p=4.5, n=14, mat="paint", part="axle_beam", at=(0, 0.36, 0)),
                    beveled_box_part((0.14, 0.12, 2.25), bevel=0.02, p=4.5, n=14, mat="paint", part="tow_bar", at=(0, 0.36, -1.12)),
                    # 3 leveling screw jacks
                    {"cyl": {"r": 0.10, "len": 0.06, "axis": "y", "seg": 16}, "at": [0.68, 0.04, 0.36], "mirror": True, "mat": "steel_dark", "part": "jack_pad"},
                    {"cyl": {"r": 0.10, "len": 0.06, "axis": "y", "seg": 16}, "at": [0, 0.04, -1.10], "mat": "steel_dark", "part": "jack_pad_r"},
                ],
            },
            {
                "name": "turret", "parent": "hull", "at": [0, 0.44, 0],
                "parts": [
                    beveled_box_part((0.76, 0.32, 0.68), bevel=0.03, p=4.0, n=16, mat="paint", part="traverse_body", at=(0, 0.22, 0)),
                    # Dual contoured gunner seats + handwheels + ZAP-23 optical sight
                    beveled_box_part((0.30, 0.08, 0.32), bevel=0.025, p=3.0, n=14, mat="canvas_tan", part="seat", at=(0.48, 0.26, -0.44), mirror=True),
                    {"cyl": {"r": 0.12, "len": 0.025, "axis": "x", "seg": 16}, "at": [0.42, 0.46, -0.10], "mirror": True, "mat": "steel_dark", "part": "handwheel"},
                    {"lathe": rounded_tube_lathe(0.06, 0.24, cap_bevel=0.02), "seg": 16, "axis": "z", "at": [-0.34, 0.68, 0.10], "mat": "steel_dark", "part": "zap23_sight"},
                ],
            },
            {
                "name": "gun_cradle", "parent": "turret", "at": [0, 0.42, 0.08], "rot": [-15, 0, 0],
                "parts": [
                    beveled_box_part((0.46, 0.24, 0.68), bevel=0.025, p=4.5, n=16, mat="paint2", part="receiver_cradle"),
                    # Dual distinctive outboard 50-round ammo boxes
                    beveled_box_part((0.26, 0.28, 0.44), bevel=0.025, p=4.5, n=14, mat="paint", part="ammo_box", at=(0.42, 0.04, 0.02), mirror=True),
                    # Twin 2A14 23 mm barrels with iconic conical flash suppressors (lathe seg=20!)
                    {"lathe": [
                        [0.0, 0.0], [0.038, 0.0], [0.034, 0.60], [0.026, 1.72],
                        [0.024, 1.82], [0.056, 2.02], [0.048, 2.04], [0.0, 2.04],
                    ], "seg": 20, "axis": "z", "at": [0.13, 0.02, 0.24], "mirror": True, "mat": "steel_dark", "part": "barrel_23mm"},
                ],
            },
        ],
    })

    # =========================================================================
    # 9. USSR D-30 122 mm Towed Howitzer (5.40 x 1.90 x 1.60 m)
    # =========================================================================
    _write("vdv_d30", {
        "name": "vdv_d30", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "params": {"wheel_radius": 0.46, "wheel_width": 0.24, "track": 1.72},
        "datasheet": {
            "sources": {"ws": "Weaponsystems.net D-30", "wiki": "122 mm howitzer 2A18 (D-30)"},
            "values": {"width_m": {"value": 1.90, "tol": 0.18, "src": "D-30"}, "height_m": {"value": 1.60, "tol": 0.20, "src": "D-30"}},
        },
        "physics": _wheeled_physics(3210, [1.90, 1.60, 5.40], 60, "D-30 122mm 2A18 howitzer, 3210 kg", 0.78),
        "axles": [{"name": "main", "z": 0.15, "track": "$track", "radius": "$wheel_radius", "width": "$wheel_width", "steer": 0.0, "drive": 0.0, "tread": 0.045}],
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Central circular firing jack plate + 3-legged tripod trail (iconic D-30 silhouette!)
                    {"lathe": [[0.0, 0.0], [0.46, 0.0], [0.50, 0.10], [0.44, 0.18], [0.0, 0.18]], "seg": 22, "at": [0, 0.05, 0.10], "mat": "paint", "part": "firing_jack"},
                    {"cyl": {"r": 0.07, "len": 1.76, "axis": "x", "seg": 16}, "at": [0, 0.46, 0.15], "mat": "paint2", "part": "axle"},
                    {"frustum": {"bottom": [0.16, 2.70], "top": [0.12, 2.65], "height": 0.20, "shift": [0, 0]}, "at": [0, 0.34, -1.25], "mat": "paint", "part": "trail_center"},
                    {"frustum": {"bottom": [0.15, 2.55], "top": [0.11, 2.50], "height": 0.18, "shift": [0, 0]}, "at": [0.58, 0.34, -1.10], "rot": [0, 26, 0], "mirror": True, "mat": "paint", "part": "trail_side"},
                    beveled_box_part((0.46, 0.28, 0.20), bevel=0.025, p=4.5, n=14, mat="paint2", part="spade", at=(0, 0.22, -2.56)),
                    # Curved sloped gun shield (prism!)
                    {"prism": {"profile": [[0.42, 0.56], [0.50, 0.56], [0.34, 1.48], [0.26, 1.48]], "width": 1.44}, "mat": "paint", "part": "gun_shield"},
                ],
            },
            {
                "name": "gun_cradle", "parent": "hull", "at": [0, 0.96, 0.10],
                "parts": [
                    beveled_box_part((0.40, 0.36, 1.25), bevel=0.03, p=3.8, n=18, mat="paint", part="cradle", at=(0, 0, 0.15)),
                    # Iconic top-mounted cylindrical recoil/recuperator assembly (above barrel!)
                    {"lathe": rounded_tube_lathe(0.11, 1.95, cap_bevel=0.03), "seg": 20, "axis": "z", "at": [0, 0.26, 0.72], "mat": "paint", "part": "recuperator_top"},
                    {"cyl": {"r": 0.04, "len": 0.36, "axis": "y", "seg": 14}, "at": [-0.30, 0.26, -0.15], "mat": "steel_dark", "part": "sight"},
                ],
            },
            {
                "name": "barrel", "parent": "gun_cradle", "at": [0, 0.02, 0.0],
                "parts": [
                    # Tapered 122 mm L/38 barrel + prominent multi-baffle slotted muzzle brake (lathe seg=22!)
                    {"lathe": [
                        [0.0, -0.90], [0.15, -0.90], [0.15, -0.42], [0.115, -0.35],
                        [0.105, 0.60], [0.088, 2.20], [0.078, 3.30],
                        [0.125, 3.34], [0.125, 3.44], [0.092, 3.46], [0.125, 3.48], [0.125, 3.58],
                        [0.092, 3.60], [0.125, 3.62], [0.125, 3.74], [0.072, 3.76], [0.0, 3.76],
                    ], "seg": 22, "axis": "z", "mat": "steel_dark", "part": "barrel_122mm"},
                ],
            },
        ],
    })
