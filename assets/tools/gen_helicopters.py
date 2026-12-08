"""Alpenfront 1985 — Iteration I Geometry Rebuild for ALL 9 Helicopters (USA & USSR).

Every helicopter fuselage is rebuilt with multi-station Catmull-Rom `loft` (n=24, subdiv=2),
every rotor blade, stub wing, horizontal stabilizer, and vertical tail fin uses real NACA
aerofoils (`wing`), and engine nacelles, rocket pods, fuel tanks, hubs, and wheels use `lathe` (seg=20-24).
"""
from __future__ import annotations

import json
from pathlib import Path

from alpen_geometry import beveled_box_part, rounded_tube_lathe
from gen_heli_animations import attach_helicopter_animations

VEHICLES_DIR = Path(__file__).resolve().parents[1] / "recipes" / "vehicles"


_MAT_MAP = {
    "headlight": "lamp_glass",
    "white_paint": "paint_white",
    "red_cross": "paint_red",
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


def _write(name: str, data: dict) -> None:
    VEHICLES_DIR.mkdir(parents=True, exist_ok=True)
    is_us = name.startswith("us_")
    primary_mat = "alpen_heli_skin_us" if is_us else "alpen_heli_skin_su"
    out = _map_mats(dict(data), primary_mat)
    out["id"] = out.pop("name", name)
    if isinstance(out.get("paint"), dict):
        out["paint"] = [54, 64, 48] if is_us else [68, 78, 52]
        out["paint2"] = [38, 44, 34] if is_us else [50, 58, 38]
    if "extends" not in out:
        out.setdefault("materials", {"tyre": "tyre", "rim": "paint2", "hub": "alpen_gunmetal_worn"})
        if out.get("kind") == "vehicle":
            out["kind"] = "wheeled"
        out.setdefault("axles", [
            {"name": "main", "z": 1.6, "track": 2.4, "radius": 0.28, "width": 0.20, "steer": 0.0, "drive": 0.0, "tread": 0.02},
            {"name": "tail", "z": -4.8, "track": 0.16, "radius": 0.16, "width": 0.12, "steer": 1.0, "drive": 0.0, "tread": 0.01},
        ])
    for n in out.get("nodes", []):
        if "at" in n and "pos" not in n:
            n["pos"] = n.pop("at")
        if n.get("parent") is None and "extends" not in out:
            n.setdefault("semantic", "vehicle")
    attach_helicopter_animations(name, out)
    (VEHICLES_DIR / f"{name}.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


def _heli_physics(mass_kg: float, size: list[float], cruise_kmh: float, note: str) -> dict:
    return {
        "mass_kg": mass_kg, "size": size, "drag_cda": 3.0, "rolling_resistance": 0.04,
        "engine": {"torque_curve": [[1000, 1200], [3000, 1800], [4500, 0]], "idle_rpm": 1000, "inertia": 1.0,
                   "gears": [1.0], "reverse": 1.0, "final_drive": 1.0, "efficiency": 0.9},
        "tire": {"mu": 0.8, "cornering_per_load": 6.0, "long_per_load": 10.0, "relaxation_m": 0.3, "inertia": 1.2},
        "suspension": {"frequency_hz": 1.6, "damping_ratio": 0.45, "travel_m": 0.2, "rest_length_m": 0.1, "godot_k_scale": 1.5},
        "steering": {"max_angle_deg": 20, "rate_deg_s": 80},
        "brakes": {"torque_nm": 8000, "bias_front": 0.5},
        "nominal": {"top_speed_kmh": cruise_kmh, "mass_note": note},
        "sources_note": note,
        "collision_box": {"size": [size[0] * 0.9, size[1] * 0.85, size[2] * 0.92], "center": [0, size[1] * 0.45, 0]},
    }


def _naca_rotor_blades(n_blades: int, radius: float, chord: float, y: float = 0.04, mat: str = "steel_dark") -> list[dict]:
    """Generate NACA 0012 airfoil rotor blades with weathered yellow warning tip stripes."""
    import math
    parts = [
        {"lathe": [[0.0, -0.26], [0.22, -0.26], [0.26, -0.10], [0.34, 0.0], [0.34, 0.14], [0.16, 0.24], [0.0, 0.24]],
         "seg": 20, "axis": "y", "at": [0, y, 0], "mat": "steel_dark", "part": "rotor_hub"},
    ]
    for i in range(n_blades):
        ang = 360.0 * i / n_blades
        rad = math.radians(ang)
        parts.append({
            "wing": {"naca": "0012", "chord": chord, "span": radius * 0.92, "taper": 0.92, "twist_deg": -5.5, "n": 12, "segments": 4},
            "at": [0, y + 0.04, 0], "rot": [0, ang, 0], "mat": mat, "part": "rotor_blade",
        })
        # High-visibility yellow rotor tip warning stripe (outer 8% of blade)
        r_tip = radius * 0.92
        parts.append({
            "wing": {"naca": "0012", "chord": chord * 0.92, "span": radius * 0.08, "taper": 0.96, "twist_deg": -0.5, "n": 10, "segments": 1},
            "at": [r_tip * math.cos(rad), y + 0.04, -r_tip * math.sin(rad)], "rot": [0, ang, 0], "mat": "alpen_warning_yellow", "part": "rotor_tip",
        })
    return parts


def _tail_rotor_blades(n_blades: int, radius: float, chord: float = 0.18, x_off: float = 0.0) -> list[dict]:
    """Generate NACA 0012 tail rotor blades spinning around X axis."""
    parts = [{"cyl": {"r": 0.12, "len": 0.24, "axis": "x", "seg": 16}, "at": [x_off, 0, 0], "mat": "steel_dark", "part": "tr_hub"}]
    for i in range(n_blades):
        ang = 360.0 * i / n_blades
        parts.append({
            "wing": {"naca": "0012", "chord": chord, "span": radius, "taper": 0.85, "n": 10, "segments": 2},
            "at": [x_off, 0, 0], "rot": [ang, 0, 90], "mat": "steel_dark", "part": "tr_blade",
        })
    return parts


def build_all_helicopters() -> None:
    # =========================================================================
    # 1. USA UH-60A Black Hawk + C2 + MEDEVAC (15.26m hull, 16.36m rotor, 5.13m H)
    # =========================================================================
    _write("us_uh60", {
        "name": "us_uh60", "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"sikorsky": "Sikorsky Archives UH-60A", "vertipedia": "Vertipedia UH-60A"},
            "values": {
                "length_m": {"value": 15.26, "tol": 0.40, "of_node": "hull", "src": "Sikorsky Archives"},
                "height_m": {"value": 5.13, "tol": 0.30, "src": "overall height"},
            },
        },
        "physics": _heli_physics(7700, [2.36, 5.13, 15.26], 280, "Sikorsky UH-60A Black Hawk: 15.26m hull, 16.36m rotor"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Sleek contoured UH-60A fuselage + tapered tailboom (Catmull-Rom loft n=24 subdiv=2!)
                    {"loft": {"sections": [
                        {"z": -8.25, "a": 0.16, "b": 0.24, "y": 2.38, "p": 2.6},
                        {"z": -5.60, "a": 0.30, "b": 0.38, "y": 2.15, "p": 2.8},
                        {"z": -2.40, "a": 0.56, "b": 0.62, "y": 1.98, "p": 3.2},
                        {"z": -1.20, "a": 1.12, "b": 0.94, "y": 1.88, "p": 3.8},
                        {"z": 1.40, "a": 1.18, "b": 0.98, "y": 1.88, "p": 3.8},
                        {"z": 3.60, "a": 1.16, "b": 0.96, "y": 1.86, "p": 3.6},
                        {"z": 5.15, "a": 0.96, "b": 0.72, "y": 1.66, "p": 3.0},
                        {"z": 6.45, "a": 0.66, "b": 0.44, "y": 1.44, "p": 2.4},
                        {"z": 7.00, "a": 0.20, "b": 0.16, "y": 1.32, "p": 2.0},
                    ], "n": 24, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Curved cockpit windshield & side chin windows (cleanly proud of fuselage nose)
                    {"loft": {"sections": [
                        {"z": 3.45, "a": 1.15, "b": 0.48, "y": 2.38, "p": 3.4},
                        {"z": 5.05, "a": 1.00, "b": 0.42, "y": 2.12, "p": 2.8},
                        {"z": 5.85, "a": 0.76, "b": 0.26, "y": 1.84, "p": 2.4},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "cockpit_glass"},
                    {"box": [0.06, 0.72, 1.85], "at": [1.18, 1.92, 0.80], "mirror": True, "mat": "glass", "part": "cabin_window"},
                    # Twin T700 turbine engine nacelles with HIRSS exhausts (mirrored loft!)
                    {"loft": {"sections": [
                        {"z": -1.60, "a": 0.26, "b": 0.22, "y": 2.94, "p": 2.6},
                        {"z": 0.20, "a": 0.38, "b": 0.32, "y": 2.98, "p": 3.0},
                        {"z": 2.25, "a": 0.36, "b": 0.30, "y": 2.96, "p": 3.0},
                        {"z": 2.85, "a": 0.24, "b": 0.22, "y": 2.92, "p": 2.4},
                    ], "n": 18, "subdiv": 1}, "at": [0.76, 0, 0], "mirror": True, "mat": "paint", "part": "nacelle"},
                    {"lathe": rounded_tube_lathe(0.20, 0.45, cap_bevel=0.04), "seg": 16, "axis": "z", "at": [0.80, 2.96, -1.75], "mirror": True, "mat": "steel_dark", "part": "exhaust"},
                    # Swept vertical tail pylon + low horizontal stabilator (NACA wings!)
                    {"wing": {"naca": "0012", "chord": 1.25, "span": 2.45, "taper": 0.56, "sweep_deg": 32.0, "n": 12, "segments": 3},
                     "at": [0, 2.28, -7.85], "rot": [0, 0, 90], "mat": "paint", "part": "tail_fin"},
                    {"wing": {"naca": "0012", "chord": 0.85, "span": 2.20, "taper": 0.72, "sweep_deg": 8.0, "n": 12, "segments": 3, "sym": True},
                     "at": [0, 2.28, -8.10], "mat": "paint", "part": "stabilator"},
                    # Trailing-arm main landing gear + tail wheel
                    {"cyl": {"r": 0.065, "len": 1.25, "axis": "y", "seg": 14}, "at": [1.26, 0.88, 2.55], "rot": [18, 0, -24], "mirror": True, "mat": "steel_dark", "part": "gear_strut"},
                    {"lathe": rounded_tube_lathe(0.36, 0.26, cap_bevel=0.06), "seg": 20, "axis": "x", "at": [1.38, 0.36, 2.82], "mirror": True, "mat": "rubber", "part": "main_wheel"},
                    {"cyl": {"r": 0.04, "len": 1.10, "axis": "y", "seg": 12}, "at": [0, 1.10, -7.45], "rot": [-18, 0, 0], "mat": "steel_dark", "part": "tail_strut"},
                    {"lathe": rounded_tube_lathe(0.22, 0.16, cap_bevel=0.04), "seg": 18, "axis": "x", "at": [0, 0.22, -7.55], "mat": "rubber", "part": "tail_wheel"},
                    # Rotor mast fairing
                    {"cyl": {"r": 0.16, "len": 0.76, "axis": "y", "seg": 18}, "at": [0, 3.38, 1.35], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {"name": "rotor_main", "parent": "hull", "at": [0, 3.82, 1.35], "parts": _naca_rotor_blades(4, 8.18, 0.52)},
            {"name": "rotor_tail", "parent": "hull", "at": [0.46, 4.35, -8.65], "rot": [0, 0, -20], "parts": _tail_rotor_blades(4, 1.68, 0.24)},
        ],
    })
    _write("us_uh60_c2", {
        "name": "us_uh60_c2", "extends": "us_uh60",
        "nodes": [{"name": "variant_kit", "parent": "hull", "at": [0, 0, 0], "parts": [
            {"lathe": rounded_tube_lathe(0.32, 0.22, cap_bevel=0.06), "seg": 18, "axis": "y", "at": [0, 2.98, -2.20], "mat": "paint2", "part": "satcom_dome"},
            {"cyl": {"r": 0.014, "len": 1.65, "axis": "y", "seg": 10}, "at": [0.44, 2.90, -4.40], "mirror": True, "mat": "steel_dark", "part": "c2_ant"},
            {"lathe": rounded_tube_lathe(0.18, 0.36, cap_bevel=0.05), "seg": 16, "axis": "y", "at": [0, 1.02, 5.85], "mat": "steel_dark", "part": "flir_turret"},
        ]}],
    })
    _write("us_uh60_med", {
        "name": "us_uh60_med", "extends": "us_uh60",
        "nodes": [{"name": "variant_kit", "parent": "hull", "at": [0, 0, 0], "parts": [
            {"box": [0.04, 0.90, 0.90], "at": [1.20, 1.88, -0.35], "mirror": True, "mat": "white_paint", "part": "med_panel"},
            {"box": [0.05, 0.66, 0.22], "at": [1.21, 1.88, -0.35], "mirror": True, "mat": "red_cross", "part": "med_cross_v"},
            {"box": [0.05, 0.22, 0.66], "at": [1.21, 1.88, -0.35], "mirror": True, "mat": "red_cross", "part": "med_cross_h"},
            {"lathe": rounded_tube_lathe(0.15, 0.44, cap_bevel=0.04), "seg": 16, "axis": "z", "at": [1.34, 2.66, 1.65], "mat": "steel_dark", "part": "rescue_hoist"},
        ]}],
    })

    # =========================================================================
    # 2. USA CH-47C Chinook Tandem-Rotor (15.54m hull, twin 18.29m rotors, 5.77m H)
    # =========================================================================
    _write("us_ch47c", {
        "name": "us_ch47c", "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"wiki": "Boeing CH-47 Chinook"},
            "values": {"length_m": {"value": 15.54, "tol": 0.45, "of_node": "hull", "src": "CH-47C"}, "height_m": {"value": 5.77, "tol": 0.35, "src": "CH-47C"}},
        },
        "physics": _heli_physics(15000, [3.78, 5.77, 15.54], 290, "CH-47C Chinook: 15.54m hull, twin 18.29m rotors"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic banana-shaped tandem transport fuselage (Catmull-Rom loft n=26 subdiv=2!)
                    {"loft": {"sections": [
                        {"z": -7.65, "a": 1.04, "b": 0.88, "y": 2.48, "p": 3.4},
                        {"z": -5.40, "a": 1.38, "b": 1.32, "y": 2.28, "p": 3.8},
                        {"z": -1.80, "a": 1.44, "b": 1.36, "y": 2.18, "p": 3.8},
                        {"z": 2.60, "a": 1.44, "b": 1.36, "y": 2.18, "p": 3.8},
                        {"z": 5.40, "a": 1.34, "b": 1.24, "y": 2.08, "p": 3.4},
                        {"z": 7.05, "a": 1.04, "b": 0.88, "y": 1.88, "p": 2.8},
                        {"z": 7.75, "a": 0.38, "b": 0.36, "y": 1.66, "p": 2.2},
                    ], "n": 26, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Huge iconic Chinook side fuel sponsons (mirrored loft!)
                    {"loft": {"sections": [
                        {"z": -5.60, "a": 0.30, "b": 0.38, "y": 1.32, "p": 2.8},
                        {"z": -3.80, "a": 0.56, "b": 0.52, "y": 1.32, "p": 3.2},
                        {"z": 3.80, "a": 0.56, "b": 0.52, "y": 1.32, "p": 3.2},
                        {"z": 5.20, "a": 0.26, "b": 0.34, "y": 1.32, "p": 2.6},
                    ], "n": 18, "subdiv": 1}, "at": [1.56, 0, 0], "mirror": True, "mat": "paint", "part": "sponson"},
                    # Rounded cockpit greenhouse & side portholes
                    {"loft": {"sections": [
                        {"z": 5.30, "a": 1.22, "b": 0.56, "y": 2.38, "p": 3.0},
                        {"z": 6.80, "a": 1.04, "b": 0.46, "y": 2.16, "p": 2.6},
                        {"z": 7.35, "a": 0.72, "b": 0.28, "y": 1.92, "p": 2.2},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "cockpit"},
                    # Forward rotor pylon + tall aft rotor pylon (contoured loft!)
                    {"loft": {"sections": [
                        {"z": 3.40, "a": 0.52, "b": 0.42, "y": 3.62, "p": 3.0},
                        {"z": 5.20, "a": 0.56, "b": 0.56, "y": 3.74, "p": 3.0},
                        {"z": 6.20, "a": 0.32, "b": 0.32, "y": 3.48, "p": 2.4},
                    ], "n": 18, "subdiv": 1}, "mat": "paint", "part": "front_pylon"},
                    {"loft": {"sections": [
                        {"z": -7.80, "a": 0.48, "b": 1.02, "y": 4.02, "p": 3.0},
                        {"z": -6.30, "a": 0.62, "b": 1.18, "y": 4.16, "p": 3.2},
                        {"z": -4.60, "a": 0.42, "b": 0.72, "y": 3.72, "p": 2.8},
                    ], "n": 18, "subdiv": 1}, "mat": "paint", "part": "rear_pylon"},
                    # Twin outboard T55 turbine pods at rear pylon
                    {"lathe": rounded_tube_lathe(0.42, 2.55, cap_bevel=0.14), "seg": 20, "axis": "z", "at": [1.38, 3.08, -5.70], "mirror": True, "mat": "paint2", "part": "t55_pod"},
                    # Quad landing gear struts + twin wheels
                    {"cyl": {"r": 0.07, "len": 0.92, "axis": "y", "seg": 14}, "at": [1.62, 0.72, 3.60], "mirror": True, "mat": "steel_dark", "part": "gear_f"},
                    {"lathe": rounded_tube_lathe(0.36, 0.34, cap_bevel=0.06), "seg": 20, "axis": "x", "at": [1.62, 0.36, 3.60], "mirror": True, "mat": "rubber", "part": "wheel_f"},
                    {"cyl": {"r": 0.07, "len": 0.92, "axis": "y", "seg": 14}, "at": [1.62, 0.72, -4.40], "mirror": True, "mat": "steel_dark", "part": "gear_r"},
                    {"lathe": rounded_tube_lathe(0.36, 0.34, cap_bevel=0.06), "seg": 20, "axis": "x", "at": [1.62, 0.36, -4.40], "mirror": True, "mat": "rubber", "part": "wheel_r"},
                ],
            },
            {"name": "rotor_front", "parent": "hull", "at": [0, 4.48, 4.95], "parts": _naca_rotor_blades(3, 9.14, 0.64)},
            {"name": "rotor_rear", "parent": "hull", "at": [0, 5.42, -6.55], "parts": _naca_rotor_blades(3, 9.14, 0.64)},
        ],
    })

    # =========================================================================
    # 3. USA AH-1S Cobra Attack Helicopter (13.59m hull, 13.41m rotor, 4.12m H)
    # =========================================================================
    _write("us_ah1s", {
        "name": "us_ah1s", "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"wiki": "Bell AH-1 Cobra"},
            "values": {"length_m": {"value": 13.59, "tol": 0.40, "of_node": "hull", "src": "AH-1S"}, "height_m": {"value": 4.12, "tol": 0.30, "src": "AH-1S"}},
        },
        "physics": _heli_physics(4500, [3.15, 4.12, 13.59], 275, "AH-1S Cobra: 13.59m hull, 13.41m 2-blade rotor"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic razor-narrow AH-1S Cobra fuselage + slender tailboom (Catmull-Rom loft!)
                    {"loft": {"sections": [
                        {"z": -7.35, "a": 0.14, "b": 0.22, "y": 1.96, "p": 2.4},
                        {"z": -4.60, "a": 0.24, "b": 0.32, "y": 1.82, "p": 2.6},
                        {"z": -1.60, "a": 0.42, "b": 0.56, "y": 1.66, "p": 3.2},
                        {"z": 1.40, "a": 0.49, "b": 0.68, "y": 1.56, "p": 3.4},
                        {"z": 4.10, "a": 0.48, "b": 0.58, "y": 1.46, "p": 3.2},
                        {"z": 5.55, "a": 0.38, "b": 0.40, "y": 1.28, "p": 2.8},
                        {"z": 6.24, "a": 0.18, "b": 0.18, "y": 1.18, "p": 2.2},
                    ], "n": 22, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Iconic AH-1S flat-plate anti-glint stepped tandem canopy (frustum!)
                    {"frustum": {"bottom": [0.88, 3.20], "top": [0.64, 2.05], "height": 0.72, "shift": [0, -0.30]}, "at": [0, 2.24, 3.15], "mat": "glass", "part": "canopy"},
                    # T53 engine cowling & IR suppressor exhaust
                    {"loft": {"sections": [
                        {"z": -1.40, "a": 0.34, "b": 0.30, "y": 2.26, "p": 2.8},
                        {"z": 0.60, "a": 0.46, "b": 0.42, "y": 2.34, "p": 3.0},
                        {"z": 1.80, "a": 0.42, "b": 0.36, "y": 2.30, "p": 3.0},
                    ], "n": 18, "subdiv": 1}, "mat": "paint", "part": "engine_deck"},
                    # Swept stub wings (NACA 2412 sym!) + TOW quad launchers + 2.75" rocket pods
                    {"wing": {"naca": "2412", "chord": 0.96, "span": 1.62, "taper": 0.72, "sweep_deg": 10.0, "dihedral_deg": -4.0, "n": 12, "segments": 3, "sym": True},
                     "at": [0, 1.54, 1.42], "mat": "paint", "part": "stub_wing"},
                    {"lathe": rounded_tube_lathe(0.20, 1.50, cap_bevel=0.05), "seg": 18, "axis": "z", "at": [1.02, 1.24, 1.42], "mirror": True, "mat": "paint2", "part": "rocket_pod"},
                    beveled_box_part((0.40, 0.38, 1.58), bevel=0.04, p=4.0, n=16, mat="paint", part="tow_pod", at=(1.46, 1.24, 1.46), mirror=True),
                    # Chin M197 20mm rotary cannon turret + M65 TSU TOW nose sight
                    {"lathe": rounded_tube_lathe(0.22, 0.34, cap_bevel=0.06), "seg": 18, "axis": "y", "at": [0, 0.90, 5.10], "mat": "steel_dark", "part": "chin_turret"},
                    {"cyl": {"r": 0.045, "len": 1.15, "axis": "z", "seg": 14}, "at": [0, 0.86, 5.75], "mat": "steel_dark", "part": "m197_cannon"},
                    {"lathe": rounded_tube_lathe(0.18, 0.32, cap_bevel=0.05), "seg": 16, "axis": "z", "at": [0, 1.18, 6.24], "mat": "steel_dark", "part": "tow_sight"},
                    # Swept tail fin + mid-boom horizontal elevator (NACA wings!)
                    {"wing": {"naca": "0012", "chord": 1.05, "span": 1.98, "taper": 0.52, "sweep_deg": 30.0, "n": 12, "segments": 3},
                     "at": [0, 1.95, -7.10], "rot": [0, 0, 90], "mat": "paint", "part": "tail_fin"},
                    {"wing": {"naca": "0012", "chord": 0.62, "span": 1.22, "taper": 0.78, "n": 10, "segments": 2, "sym": True},
                     "at": [0, 1.88, -4.80], "mat": "paint", "part": "elevator"},
                    # Tubular skids with curved upturned toes + cross-tubes
                    {"cyl": {"r": 0.055, "len": 4.30, "axis": "z", "seg": 16}, "at": [1.06, 0.06, 1.75], "mirror": True, "mat": "steel_dark", "part": "skid"},
                    {"cyl": {"r": 0.055, "len": 0.56, "axis": "z", "seg": 14}, "at": [1.06, 0.16, 4.05], "rot": [-28, 0, 0], "mirror": True, "mat": "steel_dark", "part": "skid_toe"},
                    {"cyl": {"r": 0.048, "len": 1.22, "axis": "y", "seg": 14}, "at": [0.80, 0.56, 2.75], "rot": [0, 0, -28], "mirror": True, "mat": "steel_dark", "part": "skid_strut_f"},
                    {"cyl": {"r": 0.048, "len": 1.22, "axis": "y", "seg": 14}, "at": [0.80, 0.56, 0.65], "rot": [0, 0, -28], "mirror": True, "mat": "steel_dark", "part": "skid_strut_r"},
                    {"cyl": {"r": 0.14, "len": 0.88, "axis": "y", "seg": 16}, "at": [0, 2.98, 1.20], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {"name": "rotor_main", "parent": "hull", "at": [0, 3.50, 1.20], "parts": _naca_rotor_blades(2, 6.70, 0.68)},
            {"name": "rotor_tail", "parent": "hull", "at": [0.34, 3.55, -7.50], "parts": _tail_rotor_blades(2, 1.30, 0.22)},
        ],
    })

    # =========================================================================
    # 4. USA OH-58A Kiowa Scout Helicopter (9.80m hull, 10.77m rotor, 2.91m H)
    # =========================================================================
    _write("us_oh58a", {
        "name": "us_oh58a", "kind": "vehicle",
        "paint": {"primary": "olive_drab", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"wiki": "Bell OH-58 Kiowa"},
            "values": {"length_m": {"value": 9.80, "tol": 0.35, "of_node": "hull", "src": "OH-58A"}, "height_m": {"value": 2.91, "tol": 0.25, "src": "OH-58A"}},
        },
        "physics": _heli_physics(1360, [1.97, 2.91, 9.80], 222, "OH-58A Kiowa: 9.80m hull, 10.77m rotor"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic teardrop bubble-nose OH-58A fuselage + tapered tailboom (Catmull-Rom loft!)
                    {"loft": {"sections": [
                        {"z": -5.65, "a": 0.11, "b": 0.15, "y": 1.62, "p": 2.2},
                        {"z": -2.80, "a": 0.22, "b": 0.26, "y": 1.56, "p": 2.4},
                        {"z": -0.60, "a": 0.56, "b": 0.56, "y": 1.52, "p": 2.8},
                        {"z": 0.60, "a": 0.74, "b": 0.72, "y": 1.48, "p": 2.8},
                        {"z": 2.35, "a": 0.72, "b": 0.68, "y": 1.44, "p": 2.6},
                        {"z": 3.55, "a": 0.56, "b": 0.46, "y": 1.24, "p": 2.2},
                        {"z": 4.15, "a": 0.18, "b": 0.18, "y": 1.08, "p": 2.0},
                    ], "n": 24, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Curved panoramic bubble canopy (loft!)
                    {"loft": {"sections": [
                        {"z": 1.60, "a": 0.68, "b": 0.42, "y": 1.72, "p": 2.6},
                        {"z": 2.90, "a": 0.64, "b": 0.38, "y": 1.60, "p": 2.4},
                        {"z": 3.68, "a": 0.44, "b": 0.22, "y": 1.38, "p": 2.0},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "bubble_canopy"},
                    # High skids with curved toes + cross-tubes
                    {"cyl": {"r": 0.042, "len": 3.25, "axis": "z", "seg": 14}, "at": [0.92, 0.045, 1.45], "mirror": True, "mat": "steel_dark", "part": "skid"},
                    {"cyl": {"r": 0.042, "len": 0.42, "axis": "z", "seg": 12}, "at": [0.92, 0.12, 3.20], "rot": [-26, 0, 0], "mirror": True, "mat": "steel_dark", "part": "skid_toe"},
                    {"cyl": {"r": 0.036, "len": 1.04, "axis": "y", "seg": 12}, "at": [0.70, 0.48, 2.25], "rot": [0, 0, -28], "mirror": True, "mat": "steel_dark", "part": "skid_strut_f"},
                    {"cyl": {"r": 0.036, "len": 1.04, "axis": "y", "seg": 12}, "at": [0.70, 0.48, 0.65], "rot": [0, 0, -28], "mirror": True, "mat": "steel_dark", "part": "skid_strut_r"},
                    # Swept tail fin + horizontal stabilizer (NACA wings!)
                    {"wing": {"naca": "0012", "chord": 0.72, "span": 1.56, "taper": 0.58, "sweep_deg": 24.0, "n": 10, "segments": 2},
                     "at": [0, 1.24, -5.50], "rot": [0, 0, 90], "mat": "paint", "part": "tail_fin"},
                    {"wing": {"naca": "0012", "chord": 0.48, "span": 0.92, "taper": 0.80, "n": 10, "segments": 2, "sym": True},
                     "at": [0, 1.62, -3.55], "mat": "paint", "part": "stabilizer"},
                    {"cyl": {"r": 0.10, "len": 0.66, "axis": "y", "seg": 16}, "at": [0, 2.38, 1.10], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {"name": "rotor_main", "parent": "hull", "at": [0, 2.76, 1.10], "parts": _naca_rotor_blades(2, 5.38, 0.33)},
            {"name": "rotor_tail", "parent": "hull", "at": [0.24, 1.72, -5.75], "parts": _tail_rotor_blades(2, 0.82, 0.14)},
        ],
    })

    # =========================================================================
    # 5. USSR Mi-8T Hip + MEDEVAC (18.40m hull, 21.29m 5-blade rotor, 5.50m H)
    # =========================================================================
    _write("su_mi8", {
        "name": "su_mi8", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"culture_ru": "Mi-8T", "wiki": "Mil Mi-8"},
            "values": {"length_m": {"value": 18.40, "tol": 0.50, "of_node": "hull", "src": "Mi-8T"}, "height_m": {"value": 5.50, "tol": 0.40, "src": "Mi-8T"}},
        },
        "physics": _heli_physics(11100, [2.50, 5.50, 18.40], 250, "Mi-8T Hip: 18.40m hull, 21.29m 5-blade rotor"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic bulbous rounded Mi-8T fuselage + high tapered tailboom (Catmull-Rom loft!)
                    {"loft": {"sections": [
                        {"z": -10.50, "a": 0.22, "b": 0.28, "y": 2.92, "p": 2.4},
                        {"z": -6.80, "a": 0.36, "b": 0.42, "y": 2.74, "p": 2.6},
                        {"z": -3.10, "a": 0.62, "b": 0.66, "y": 2.54, "p": 2.8},
                        {"z": -1.60, "a": 1.18, "b": 1.10, "y": 2.08, "p": 3.4},
                        {"z": 1.40, "a": 1.28, "b": 1.18, "y": 2.06, "p": 3.4},
                        {"z": 4.90, "a": 1.24, "b": 1.14, "y": 2.04, "p": 3.2},
                        {"z": 6.80, "a": 1.04, "b": 0.90, "y": 1.88, "p": 2.6},
                        {"z": 7.90, "a": 0.42, "b": 0.38, "y": 1.62, "p": 2.2},
                    ], "n": 26, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Iconic rounded greenhouse cockpit nose (loft!)
                    {"loft": {"sections": [
                        {"z": 5.50, "a": 1.14, "b": 0.62, "y": 2.24, "p": 2.8},
                        {"z": 6.90, "a": 0.98, "b": 0.54, "y": 2.04, "p": 2.4},
                        {"z": 7.62, "a": 0.64, "b": 0.36, "y": 1.78, "p": 2.2},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "greenhouse"},
                    # Twin TV2-117 turbine nacelles on roof deck (mirrored loft!)
                    {"loft": {"sections": [
                        {"z": 0.0, "a": 0.38, "b": 0.34, "y": 3.38, "p": 2.8},
                        {"z": 2.60, "a": 0.46, "b": 0.42, "y": 3.42, "p": 3.0},
                        {"z": 4.90, "a": 0.42, "b": 0.36, "y": 3.38, "p": 2.8},
                        {"z": 5.45, "a": 0.28, "b": 0.26, "y": 3.32, "p": 2.2},
                    ], "n": 18, "subdiv": 1}, "at": [0.44, 0, 0], "mirror": True, "mat": "paint", "part": "engine_nacelle"},
                    # Twin iconic cylindrical external side fuel tanks (lathe seg=22!)
                    {"lathe": rounded_tube_lathe(0.42, 4.10, cap_bevel=0.16), "seg": 22, "axis": "z", "at": [1.50, 1.30, 1.85], "mirror": True, "mat": "paint", "part": "side_fuel_tank"},
                    # Swept tail pylon + horizontal stabilizer (NACA wings!)
                    {"wing": {"naca": "0012", "chord": 1.35, "span": 2.45, "taper": 0.52, "sweep_deg": 32.0, "n": 12, "segments": 3},
                     "at": [0, 2.85, -10.10], "rot": [0, 0, 90], "mat": "paint", "part": "tail_fin"},
                    {"wing": {"naca": "0012", "chord": 0.72, "span": 1.48, "taper": 0.78, "n": 10, "segments": 2, "sym": True},
                     "at": [0, 2.86, -8.30], "mat": "paint", "part": "stabilizer"},
                    # Tricycle landing gear struts + treaded wheels
                    {"cyl": {"r": 0.06, "len": 1.25, "axis": "y", "seg": 14}, "at": [0, 0.85, 6.20], "mat": "steel_dark", "part": "nose_strut"},
                    {"lathe": rounded_tube_lathe(0.32, 0.34, cap_bevel=0.05), "seg": 18, "axis": "x", "at": [0, 0.32, 6.20], "mat": "rubber", "part": "nose_wheel"},
                    {"cyl": {"r": 0.075, "len": 1.25, "axis": "y", "seg": 14}, "at": [1.72, 0.90, 0.80], "rot": [0, 0, -22], "mirror": True, "mat": "steel_dark", "part": "main_strut"},
                    {"lathe": rounded_tube_lathe(0.45, 0.30, cap_bevel=0.06), "seg": 20, "axis": "x", "at": [2.05, 0.45, 0.80], "mirror": True, "mat": "rubber", "part": "main_wheel"},
                    {"cyl": {"r": 0.22, "len": 0.96, "axis": "y", "seg": 18}, "at": [0, 4.18, 2.20], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {"name": "rotor_main", "parent": "hull", "at": [0, 4.74, 2.20], "parts": _naca_rotor_blades(5, 10.64, 0.52)},
            {"name": "rotor_tail", "parent": "hull", "at": [0.46, 4.90, -10.65], "parts": _tail_rotor_blades(3, 1.95, 0.26)},
        ],
    })
    _write("su_mi8_med", {
        "name": "su_mi8_med", "extends": "su_mi8",
        "nodes": [{"name": "variant_kit", "parent": "hull", "at": [0, 0, 0], "parts": [
            {"box": [0.04, 0.96, 0.96], "at": [1.30, 2.30, 0.50], "mirror": True, "mat": "white_paint", "part": "med_panel"},
            {"box": [0.05, 0.72, 0.24], "at": [1.31, 2.30, 0.50], "mirror": True, "mat": "red_cross", "part": "med_cross_v"},
            {"box": [0.05, 0.24, 0.72], "at": [1.31, 2.30, 0.50], "mirror": True, "mat": "red_cross", "part": "med_cross_h"},
            {"lathe": rounded_tube_lathe(0.16, 0.46, cap_bevel=0.04), "seg": 16, "axis": "z", "at": [1.46, 2.94, 3.85], "mat": "steel_dark", "part": "winch"},
        ]}],
    })

    # =========================================================================
    # 6. USSR Mi-24D Hind-D Attack/Assault (17.50m hull, 17.30m 5-blade rotor, 6.50m H)
    # =========================================================================
    _write("su_mi24", {
        "name": "su_mi24", "kind": "vehicle",
        "paint": {"primary": "soviet_green", "secondary": "steel_dark", "trim": "rubber"},
        "datasheet": {
            "sources": {"ws": "Weaponsystems.net Mi-24D", "wiki": "Mil Mi-24"},
            "values": {"length_m": {"value": 17.50, "tol": 0.50, "of_node": "hull", "src": "Mi-24D"}, "height_m": {"value": 6.50, "tol": 0.55, "src": "Mi-24D"}},
        },
        "physics": _heli_physics(11200, [6.50, 6.50, 17.50], 310, "Mi-24D Hind-D: 17.50m hull, 17.30m 5-blade rotor"),
        "nodes": [
            {
                "name": "hull", "parent": None, "at": [0, 0, 0],
                "parts": [
                    # Iconic Mi-24D Hind muscular fuselage + tapered tailboom (Catmull-Rom loft!)
                    {"loft": {"sections": [
                        {"z": -9.90, "a": 0.20, "b": 0.26, "y": 2.48, "p": 2.4},
                        {"z": -6.20, "a": 0.34, "b": 0.40, "y": 2.34, "p": 2.6},
                        {"z": -2.40, "a": 0.58, "b": 0.66, "y": 2.18, "p": 3.0},
                        {"z": -0.60, "a": 0.94, "b": 1.02, "y": 1.98, "p": 3.4},
                        {"z": 2.60, "a": 0.96, "b": 1.06, "y": 1.96, "p": 3.4},
                        {"z": 4.90, "a": 0.84, "b": 0.88, "y": 1.80, "p": 3.0},
                        {"z": 6.60, "a": 0.68, "b": 0.64, "y": 1.60, "p": 2.6},
                        {"z": 7.60, "a": 0.24, "b": 0.26, "y": 1.44, "p": 2.2},
                    ], "n": 24, "subdiv": 2}, "mat": "paint", "part": "fuselage"},
                    # Iconic twin stepped bubble cockpits ("Crocodile" Mi-24D canopies via loft!)
                    {"loft": {"sections": [
                        {"z": 5.35, "a": 0.60, "b": 0.44, "y": 2.24, "p": 2.2},
                        {"z": 6.30, "a": 0.64, "b": 0.48, "y": 2.18, "p": 2.0},
                        {"z": 7.20, "a": 0.42, "b": 0.30, "y": 1.96, "p": 2.0},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "gunner_bubble"},
                    {"loft": {"sections": [
                        {"z": 3.45, "a": 0.66, "b": 0.52, "y": 2.74, "p": 2.2},
                        {"z": 4.55, "a": 0.68, "b": 0.54, "y": 2.72, "p": 2.0},
                        {"z": 5.55, "a": 0.52, "b": 0.36, "y": 2.48, "p": 2.0},
                    ], "n": 20, "subdiv": 1}, "mat": "glass", "part": "pilot_bubble"},
                    # Twin TV3-117 turbine nacelles with side oval air intakes
                    {"loft": {"sections": [
                        {"z": -0.40, "a": 0.36, "b": 0.34, "y": 3.16, "p": 2.8},
                        {"z": 1.80, "a": 0.44, "b": 0.40, "y": 3.20, "p": 3.0},
                        {"z": 3.55, "a": 0.40, "b": 0.34, "y": 3.16, "p": 2.8},
                        {"z": 4.00, "a": 0.28, "b": 0.24, "y": 3.10, "p": 2.2},
                    ], "n": 18, "subdiv": 1}, "at": [0.46, 0, 0], "mirror": True, "mat": "paint", "part": "engine_nacelle"},
                    # Iconic DROOPING ANHEDRAL stub wings (-12 deg!) via real NACA 2412 sym wing!
                    {"wing": {"naca": "2412", "chord": 1.48, "span": 3.22, "taper": 0.66, "sweep_deg": 12.0, "dihedral_deg": -12.0, "n": 14, "segments": 4, "sym": True},
                     "at": [0, 2.42, 1.65], "mat": "paint", "part": "stub_wing"},
                    # 4x UB-32 57mm rocket pods (lathe seg=18!) + wingtip 9M17 Falanga ATGM rails
                    {"lathe": rounded_tube_lathe(0.24, 1.85, cap_bevel=0.06), "seg": 18, "axis": "z", "at": [1.62, 1.82, 1.60], "mirror": True, "mat": "paint2", "part": "ub32_in"},
                    {"lathe": rounded_tube_lathe(0.24, 1.85, cap_bevel=0.06), "seg": 18, "axis": "z", "at": [2.44, 1.64, 1.50], "mirror": True, "mat": "paint2", "part": "ub32_out"},
                    {"lathe": [[0.0, -0.58], [0.075, -0.58], [0.075, 0.34], [0.025, 0.62], [0.0, 0.66]], "seg": 14, "axis": "z", "at": [3.26, 1.78, 1.40], "mirror": True, "mat": "olive_drab", "part": "falanga_atgm"},
                    # Chin YakB-12.7 rotary gun turret + Raduga-Sh ATGM guidance pod
                    {"lathe": rounded_tube_lathe(0.24, 0.38, cap_bevel=0.06), "seg": 18, "axis": "y", "at": [0, 1.06, 7.10], "mat": "steel_dark", "part": "yakb_turret"},
                    {"cyl": {"r": 0.045, "len": 1.10, "axis": "z", "seg": 14}, "at": [0, 1.02, 7.65], "mat": "steel_dark", "part": "yakb_barrel"},
                    {"lathe": rounded_tube_lathe(0.18, 0.44, cap_bevel=0.06), "seg": 16, "axis": "z", "at": [-0.46, 1.24, 6.55], "mat": "paint2", "part": "raduga_pod"},
                    # Swept tail fin + mid-boom horizontal stabilizer (NACA wings!)
                    {"wing": {"naca": "0012", "chord": 1.45, "span": 2.75, "taper": 0.50, "sweep_deg": 34.0, "n": 12, "segments": 3},
                     "at": [0, 2.38, -9.55], "rot": [0, 0, 90], "mat": "paint", "part": "tail_fin"},
                    {"wing": {"naca": "0012", "chord": 0.78, "span": 1.62, "taper": 0.72, "sweep_deg": 10.0, "n": 10, "segments": 2, "sym": True},
                     "at": [0, 2.44, -7.80], "mat": "paint", "part": "stabilizer"},
                    # Tricycle landing gear struts + treaded wheels
                    {"cyl": {"r": 0.055, "len": 1.05, "axis": "y", "seg": 14}, "at": [0, 0.78, 5.20], "mat": "steel_dark", "part": "nose_strut"},
                    {"lathe": rounded_tube_lathe(0.28, 0.28, cap_bevel=0.05), "seg": 18, "axis": "x", "at": [0, 0.28, 5.20], "mat": "rubber", "part": "nose_wheel"},
                    {"cyl": {"r": 0.07, "len": 1.15, "axis": "y", "seg": 14}, "at": [1.32, 0.85, 0.65], "rot": [0, 0, -18], "mirror": True, "mat": "steel_dark", "part": "main_strut"},
                    {"lathe": rounded_tube_lathe(0.38, 0.28, cap_bevel=0.06), "seg": 20, "axis": "x", "at": [1.54, 0.38, 0.65], "mirror": True, "mat": "rubber", "part": "main_wheel"},
                    {"cyl": {"r": 0.20, "len": 0.96, "axis": "y", "seg": 18}, "at": [0, 3.92, 1.55], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {"name": "rotor_main", "parent": "hull", "at": [0, 4.48, 1.55], "parts": _naca_rotor_blades(5, 8.65, 0.54)},
            {"name": "rotor_tail", "parent": "hull", "at": [-0.42, 4.82, -10.10], "parts": _tail_rotor_blades(3, 1.95, 0.26)},
        ],
    })
