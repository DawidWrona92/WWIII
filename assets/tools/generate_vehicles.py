"""Generate all remaining 23 Alpenfront 1985 vehicle, helicopter, and towed artillery recipes (1:1 metric scale)."""
from __future__ import annotations

import json
from pathlib import Path

VEHICLES_DIR = Path(__file__).resolve().parents[1] / "recipes" / "vehicles"

US_GREEN = [64, 77, 56]
US_DARK = [48, 58, 42]
US_HELI = [54, 64, 48]
US_HELI_DARK = [38, 44, 34]
SU_4BO = [72, 82, 54]
SU_DARK = [54, 62, 42]
SU_HELI = [76, 84, 62]
SU_HELI_DARK = [56, 62, 48]


def _write(name: str, data: dict) -> None:
    (VEHICLES_DIR / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def _basic_wheeled_physics(mass_kg: float, size: list[float], top_kmh: float, note: str, col_center_y: float = 1.2) -> dict:
    return {
        "mass_kg": mass_kg,
        "size": size,
        "drag_cda": 3.4,
        "rolling_resistance": 0.025,
        "engine": {
            "torque_curve": [[700, 260], [1400, 420], [2200, 450], [3000, 360], [3600, 0]],
            "idle_rpm": 700, "inertia": 0.8,
            "gears": [5.2, 3.1, 1.9, 1.3, 1.0], "reverse": 4.8, "final_drive": 5.5, "efficiency": 0.84,
        },
        "tire": {"mu": 0.82, "cornering_per_load": 7.5, "long_per_load": 15.0, "relaxation_m": 0.3, "inertia": 2.0},
        "suspension": {"frequency_hz": 1.3, "damping_ratio": 0.42, "travel_m": 0.24, "rest_length_m": 0.12, "godot_k_scale": 1.55},
        "steering": {"max_angle_deg": 32, "rate_deg_s": 110},
        "brakes": {"torque_nm": 18000, "bias_front": 0.55},
        "nominal": {"top_speed_kmh": top_kmh, "mass_note": note},
        "sources_note": note,
        "collision_box": {"size": [size[0] * 0.95, size[1] * 0.75, size[2] * 0.95], "center": [0, col_center_y, 0]},
    }


def _heli_physics(mass_kg: float, size: list[float], cruise_kmh: float, note: str) -> dict:
    return {
        "mass_kg": mass_kg,
        "size": size,
        "drag_cda": 4.0,
        "rolling_resistance": 0.03,
        "engine": {"torque_curve": [[800, 100], [2000, 100], [3000, 0]], "idle_rpm": 800, "inertia": 1.0, "gears": [1.0], "reverse": 1.0, "final_drive": 1.0, "efficiency": 0.8},
        "tire": {"mu": 0.8, "cornering_per_load": 6.0, "long_per_load": 10.0, "relaxation_m": 0.3, "inertia": 1.5},
        "suspension": {"frequency_hz": 1.6, "damping_ratio": 0.45, "travel_m": 0.2, "rest_length_m": 0.1, "godot_k_scale": 1.5},
        "steering": {"max_angle_deg": 18, "rate_deg_s": 80},
        "brakes": {"torque_nm": 12000, "bias_front": 0.85},
        "nominal": {"cruise_kmh": cruise_kmh, "mass_note": note},
        "sources_note": note,
        "collision_box": {"size": [min(size[0], 3.8), size[1] * 0.65, size[2] * 0.92], "center": [0, size[1] * 0.45, 0]},
    }


def _rotor_blades(n_blades: int, radius: float, chord: float, y: float = 0.04, mat: str = "paint2") -> list[dict]:
    parts = [{"cyl": {"r": 0.32, "len": 0.22, "axis": "y"}, "at": [0, 0, 0], "mat": "steel_dark", "part": "hub"}]
    for i in range(n_blades):
        ang = round(i * 360.0 / n_blades, 2)
        parts.append({
            "wing": {"naca": "0012", "chord": chord, "span": round(radius, 3), "taper": 0.94, "sweep_deg": 1.0, "sym": False},
            "at": [0, y, 0], "rot": [0, ang, 0], "mat": mat, "part": f"blade_{i+1}",
        })
    return parts


def main() -> int:
    VEHICLES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. M35A2 2.5-ton 6x6 Cargo Truck + Service + C2
    _write("us_m35", {
        "id": "us_m35",
        "title": "M35A2 2.5-ton 6x6 Cargo Truck (US Army 101st Airborne 1985)",
        "kind": "wheeled",
        "paint": US_GREEN, "paint2": US_DARK,
        "materials": {"tyre": "tyre", "rim": "paint2", "hub": "steel_dark"},
        "nodes": [{
            "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.90, 0.24, 6.72], "at": [0, 0.82, 0.0], "mat": "steel_dark", "part": "chassis_frame"},
                {"box": [2.26, 0.22, 0.20], "at": [0, 0.78, 3.42], "mat": "steel_dark", "part": "bumper_f"},
                {"box": [1.38, 0.78, 1.55], "at": [0, 1.46, 2.48], "mat": "paint", "part": "hood"},
                {"box": [0.46, 0.26, 1.48], "at": [0.94, 1.24, 2.48], "mat": "paint", "part": "fender_f", "mirror": True},
                {"box": [1.88, 1.32, 1.38], "at": [0, 1.98, 1.08], "mat": "paint", "part": "cab"},
                {"box": [1.66, 0.52, 0.06], "at": [0, 2.22, 1.78], "rot": [-8, 0, 0], "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.48, 0.76], "at": [0.95, 2.22, 1.08], "mat": "glass", "part": "door_win", "mirror": True},
                {"box": [2.32, 0.62, 3.68], "at": [0, 1.42, -1.56], "mat": "paint", "part": "cargo_bed"},
                {"box": [2.26, 1.12, 3.62], "at": [0, 2.26, -1.56], "mat": "paint2", "part": "cargo_tarp"},
                {"cyl": {"r": 0.10, "len": 0.08, "axis": "z"}, "at": [0.88, 1.24, 3.24], "mat": "lamp_glass", "part": "headlight", "mirror": True},
                {"cyl": {"r": 0.055, "len": 1.45, "axis": "y"}, "at": [-0.98, 1.95, 0.45], "mat": "steel_dark", "part": "exhaust_stack"},
                {"box": [0.46, 0.42, 0.72], "at": [0.92, 0.92, 0.35], "mat": "paint2", "part": "fuel_tank"},
            ],
        }],
        "axles": [
            {"name": "f", "z": 2.15, "track": 1.88, "radius": 0.54, "width": 0.28, "steer": 1.0, "drive": 1.0, "tread": 0.05},
            {"name": "m", "z": -1.10, "track": 1.88, "radius": 0.54, "width": 0.34, "steer": 0.0, "drive": 1.0, "tread": 0.05},
            {"name": "r", "z": -2.35, "track": 1.88, "radius": 0.54, "width": 0.34, "steer": 0.0, "drive": 1.0, "tread": 0.05},
        ],
        "clips": {}, "fx": {},
        "physics": _basic_wheeled_physics(6750, [2.36, 2.82, 6.98], 90, "TM 9-2320-209-10: M35A2 6.98x2.36x2.82 m, 6750 kg empty"),
        "datasheet": {"sources": {"wiki": "https://en.wikipedia.org/wiki/M35_series_2%C2%BD-ton_6%C3%976_cargo_truck"}, "values": {"length_m": {"value": 6.98, "tol": 0.25}, "width_m": {"value": 2.36, "tol": 0.15}, "height_m": {"value": 2.82, "tol": 0.25}, "wheels": {"value": 6}}},
        "sockets": [
            {"name": "driver", "kind": "seat", "parent": "hull", "pos": [-0.45, 1.85, 1.10], "facing": "forward", "role": "driver"},
            {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.65, -1.56]},
            {"name": "hitch", "kind": "hitch", "parent": "hull", "pos": [0, 0.80, -3.45]},
        ],
    })
    _write("us_m35_service", {
        "id": "us_m35_service", "extends": "us_m35",
        "title": "M35A2 Maintenance / Service Truck (US Army 101st Airborne 1985)",
        "nodes": [{
            "name": "service_kit", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [2.30, 1.24, 3.60], "at": [0, 2.30, -1.56], "mat": "paint", "part": "workshop_shelter"},
                {"box": [0.45, 0.55, 0.90], "at": [1.18, 1.65, -1.40], "mat": "steel_dark", "part": "tool_locker", "mirror": True},
                {"cyl": {"r": 0.06, "len": 1.60, "axis": "y"}, "at": [0.85, 2.40, -3.28], "rot": [28, 0, 0], "mat": "steel_dark", "part": "jib_crane"},
            ],
        }],
    })
    _write("us_m35_c2", {
        "id": "us_m35_c2", "extends": "us_m35",
        "title": "M35A2 Command / C2 Shelter Truck (US Army 101st Airborne 1985)",
        "nodes": [{
            "name": "c2_kit", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [2.28, 1.32, 3.55], "at": [0, 2.34, -1.56], "mat": "paint", "part": "s280_shelter"},
                {"box": [0.65, 0.55, 0.65], "at": [0, 2.02, 0.25], "mat": "steel_dark", "part": "generator_unit"},
                {"cyl": {"r": 0.012, "len": 2.40, "axis": "y"}, "at": [0.92, 3.85, -3.15], "mat": "steel_dark", "part": "whip_ant_1", "mirror": True},
                {"cyl": {"r": 0.035, "len": 1.80, "axis": "y"}, "at": [0, 3.65, -2.10], "mat": "steel_dark", "part": "comms_mast"},
            ],
        }],
    })

    # 2. UH-60A C2 & MEDEVAC variants
    _write("us_uh60_c2", {
        "id": "us_uh60_c2", "extends": "us_uh60",
        "title": "UH-60A Black Hawk — C2 Command Mission (101st Airborne 1985)",
        "nodes": [{
            "name": "c2_comms", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.22, 0.16, 1.40], "at": [0.92, 1.12, -4.60], "mat": "steel_dark", "part": "hf_towelbar", "mirror": True},
                {"cyl": {"r": 0.014, "len": 1.20, "axis": "y"}, "at": [0.42, 3.25, -3.50], "mat": "steel_dark", "part": "vhf_ant", "mirror": True},
                {"box": [0.55, 0.22, 0.85], "at": [0, 2.86, -1.65], "mat": "paint2", "part": "satcom_box"},
            ],
        }],
    })
    _write("us_uh60_med", {
        "id": "us_uh60_med", "extends": "us_uh60",
        "title": "UH-60A Black Hawk — MEDEVAC Mission (101st Airborne 1985)",
        "nodes": [{
            "name": "medevac_markings", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.04, 0.90, 0.90], "at": [1.24, 1.66, 0.35], "mat": [232, 232, 226], "part": "med_bg", "mirror": True},
                {"box": [0.05, 0.68, 0.22], "at": [1.25, 1.66, 0.35], "mat": [178, 34, 30], "part": "med_cross_v", "mirror": True},
                {"box": [0.05, 0.22, 0.68], "at": [1.25, 1.66, 0.35], "mat": [178, 34, 30], "part": "med_cross_h", "mirror": True},
                {"box": [0.76, 0.04, 0.76], "at": [0, 1.60, 4.18], "rot": [28, 0, 0], "mat": [232, 232, 226], "part": "nose_bg"},
                {"box": [0.56, 0.05, 0.18], "at": [0, 1.61, 4.19], "rot": [28, 0, 0], "mat": [178, 34, 30], "part": "nose_cross_h"},
                {"box": [0.18, 0.05, 0.56], "at": [0, 1.61, 4.19], "rot": [28, 0, 0], "mat": [178, 34, 30], "part": "nose_cross_v"},
            ],
        }],
    })

    # 3. CH-47C Chinook (15.54 m fuselage, 3.78 m width, 5.68 m height, twin 18.29 m 3-blade rotors)
    _write("us_ch47c", {
        "id": "us_ch47c",
        "title": "Boeing Vertol CH-47C Chinook (US Army 101st Airborne 1985)",
        "kind": "wheeled",
        "paint": US_HELI, "paint2": US_HELI_DARK,
        "materials": {"tyre": "tyre", "rim": "steel_dark", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"prism": {"profile": [[-7.65, 1.35], [-7.65, 3.30], [-6.10, 4.95], [-4.80, 4.95], [-4.30, 3.55], [4.55, 3.55], [5.45, 4.45], [6.45, 4.45], [6.80, 3.05], [7.78, 2.05], [7.65, 1.25], [6.40, 0.95], [-6.20, 0.95]], "width": 2.54}, "mat": "paint", "part": "fuselage"},
                    {"box": [0.62, 1.05, 10.60], "at": [1.56, 1.48, -0.35], "mat": "paint", "part": "fuel_sponson", "mirror": True},
                    {"cyl": {"r": 0.42, "len": 2.55, "axis": "z"}, "at": [1.55, 3.35, -5.20], "mat": "paint2", "part": "engine_t55", "mirror": True},
                    {"box": [2.00, 0.78, 0.08], "at": [0, 2.38, 7.22], "rot": [36, 0, 0], "mat": "glass", "part": "windshield"},
                    {"box": [0.06, 0.44, 0.44], "at": [1.29, 2.48, 2.20], "mat": "glass", "part": "cabin_win_1", "mirror": True},
                    {"box": [0.06, 0.44, 0.44], "at": [1.29, 2.48, 0.20], "mat": "glass", "part": "cabin_win_2", "mirror": True},
                    {"box": [0.06, 0.44, 0.44], "at": [1.29, 2.48, -1.80], "mat": "glass", "part": "cabin_win_3", "mirror": True},
                    {"box": [2.10, 0.14, 1.65], "at": [0, 1.05, -7.25], "rot": [12, 0, 0], "mat": "paint2", "part": "rear_ramp"},
                ],
            },
            {
                "name": "rotor_front", "parent": "hull", "pos": [0, 4.78, 5.95],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(3, 9.14, 0.64),
            },
            {
                "name": "rotor_rear", "parent": "hull", "pos": [0, 5.42, -5.55],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(3, 9.14, 0.64),
            },
        ],
        "axles": [
            {"name": "f", "z": 3.85, "track": 3.20, "radius": 0.38, "width": 0.34, "steer": 0.0, "drive": 0.0, "tread": 0.02},
            {"name": "r", "z": -4.60, "track": 3.36, "radius": 0.34, "width": 0.24, "steer": 1.0, "drive": 0.0, "tread": 0.02},
        ],
        "clips": {
            "rotor_spin": {
                "duration": 0.28, "loop": True,
                "tracks": [
                    {"kind": "keys", "node": "rotor_front", "channel": "joint", "keys": [[0.0, 0.0], [0.14, 180.0], [0.28, 360.0]]},
                    {"kind": "keys", "node": "rotor_rear", "channel": "joint", "keys": [[0.0, 60.0], [0.14, -120.0], [0.28, -300.0]]},
                ],
            },
        },
        "fx": {},
        "physics": _heli_physics(15000, [3.78, 5.68, 15.54], 260, "Boeing CH-47C: fuselage 15.54m, tandem 18.29m 3-blade rotors, height 5.68m"),
        "datasheet": {"sources": {"museum": "https://www.combatairmuseum.org/aircraft/boeingchinook.html"}, "values": {"length_m": {"value": 15.54, "tol": 0.50, "of_node": "hull"}, "height_m": {"value": 5.68, "tol": 0.35}}},
        "sockets": [
            {"name": "pilot", "kind": "seat", "parent": "hull", "pos": [0.55, 2.0, 6.2], "facing": "forward", "role": "pilot"},
            {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.5, 0.0]},
            {"name": "sling", "kind": "hitch", "parent": "hull", "pos": [0, 0.90, 0.0]},
        ],
    })

    # 4. AH-1S Cobra (13.60 m fuselage, 3.28 m stub wing span, 4.12 m height, 13.40 m 2-blade rotor, TOW pods + 20 mm chin turret)
    _write("us_ah1s", {
        "id": "us_ah1s",
        "title": "Bell AH-1S Cobra (US Army 101st Airborne 1985): M197 20 mm + 8x BGM-71 TOW",
        "kind": "wheeled",
        "paint": US_HELI, "paint2": US_HELI_DARK,
        "materials": {"tyre": "tyre", "rim": "steel_dark", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"prism": {"profile": [[-2.10, 0.96], [-2.10, 2.48], [1.45, 2.52], [2.45, 2.15], [4.65, 1.56], [5.40, 1.32], [5.20, 0.96]], "width": 0.98}, "mat": "paint", "part": "fuselage"},
                    {"prism": {"profile": [[-8.15, 1.88], [-8.15, 2.38], [-2.05, 2.40], [-2.05, 1.25]], "width": 0.44}, "mat": "paint", "part": "tail_boom"},
                    {"prism": {"profile": [[-8.55, 2.12], [-8.25, 4.08], [-7.55, 4.08], [-7.30, 2.12]], "width": 0.24}, "mat": "paint", "part": "tail_fin"},
                    {"box": [2.20, 0.10, 0.54], "at": [0, 2.02, -5.85], "mat": "paint", "part": "elevator"},
                    {"prism": {"profile": [[1.20, 2.38], [2.15, 2.42], [4.10, 1.82], [4.10, 1.56], [1.20, 1.72]], "width": 0.88}, "mat": "glass", "part": "tandem_canopy"},
                    {"wing": {"naca": "0012", "chord": 0.92, "span": 1.64, "taper": 0.75, "sweep_deg": 10.0, "sym": True}, "at": [0, 1.52, 0.55], "mat": "paint", "part": "stub_wings"},
                    {"box": [0.42, 0.42, 1.48], "at": [1.45, 1.18, 0.65], "mat": "paint2", "part": "tow_quad_pod", "mirror": True},
                    {"cyl": {"r": 0.16, "len": 1.25, "axis": "z"}, "at": [0.92, 1.22, 0.65], "mat": "steel_dark", "part": "rocket_pod", "mirror": True},
                    {"cyl": {"r": 0.05, "len": 4.40, "axis": "z"}, "at": [1.05, 0.08, 0.90], "mat": "steel_dark", "part": "skid_tube", "mirror": True},
                    {"cyl": {"r": 0.045, "len": 1.05, "axis": "y"}, "at": [0.82, 0.55, 1.95], "rot": [0, 0, -24], "mat": "steel_dark", "part": "skid_strut_f", "mirror": True},
                    {"cyl": {"r": 0.045, "len": 1.05, "axis": "y"}, "at": [0.82, 0.55, -0.45], "rot": [0, 0, -24], "mat": "steel_dark", "part": "skid_strut_r", "mirror": True},
                    {"cyl": {"r": 0.18, "len": 0.78, "axis": "y"}, "at": [0, 2.86, 0.55], "mat": "steel_dark", "part": "rotor_mast"},
                ],
            },
            {
                "name": "chin_turret", "parent": "hull", "pos": [0, 0.88, 4.65],
                "joint": {"kind": "yaw", "axis": "y"}, "semantic": "vehicle",
                "parts": [
                    {"box": [0.42, 0.34, 0.52], "at": [0, 0, 0], "mat": "steel_dark", "part": "m197_housing"},
                    {"cyl": {"r": 0.042, "len": 1.35, "axis": "z"}, "at": [0, -0.04, 0.82], "mat": "steel_dark", "part": "m197_barrels"},
                ],
            },
            {
                "name": "rotor_main", "parent": "hull", "pos": [0, 3.26, 0.55],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(2, 6.70, 0.68),
            },
            {
                "name": "rotor_tail", "parent": "hull", "pos": [0.22, 3.62, -8.10],
                "joint": {"kind": "spin", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.12, "len": 0.16, "axis": "x"}, "at": [0, 0, 0], "mat": "steel_dark", "part": "tail_hub"},
                    {"box": [0.04, 2.59, 0.22], "at": [0.08, 0, 0], "mat": "paint2", "part": "tail_blade"},
                ],
            },
        ],
        "axles": [
            {"name": "skid_f", "z": 1.95, "track": 2.10, "radius": 0.08, "width": 0.08, "steer": 0.0, "drive": 0.0, "tread": 0.0},
            {"name": "skid_r", "z": -0.45, "track": 2.10, "radius": 0.08, "width": 0.08, "steer": 0.0, "drive": 0.0, "tread": 0.0},
        ],
        "clips": {
            "rotor_spin": {
                "duration": 0.22, "loop": True,
                "tracks": [
                    {"kind": "keys", "node": "rotor_main", "channel": "joint", "keys": [[0.0, 0.0], [0.11, 180.0], [0.22, 360.0]]},
                    {"kind": "keys", "node": "rotor_tail", "channel": "joint", "keys": [[0.0, 0.0], [0.055, 180.0], [0.11, 360.0], [0.165, 540.0], [0.22, 720.0]]},
                ],
            },
        },
        "fx": {},
        "physics": _heli_physics(4300, [3.28, 4.12, 13.60], 227, "Bell AH-1S Cobra: 13.60m fuselage, 13.40m 2-blade rotor, 3.28m wings, 4.12m height"),
        "datasheet": {"sources": {"hars": "https://hars.org.au/display/bell-ah-1-huey-cobra/"}, "values": {"length_m": {"value": 13.60, "tol": 0.45, "of_node": "hull"}, "height_m": {"value": 4.12, "tol": 0.30}}},
        "sockets": [
            {"name": "gunner", "kind": "seat", "parent": "hull", "pos": [0, 1.60, 3.20], "facing": "forward", "role": "gunner"},
            {"name": "pilot", "kind": "seat", "parent": "hull", "pos": [0, 1.88, 1.95], "facing": "forward", "role": "pilot"},
        ],
    })

    # 5. OH-58A Kiowa (9.81 m fuselage, 10.77 m 2-blade rotor, 2.92 m height, no OH-58D MMS!)
    _write("us_oh58a", {
        "id": "us_oh58a",
        "title": "Bell OH-58A Kiowa Observation Helicopter (US Army 101st Airborne 1985)",
        "kind": "wheeled",
        "paint": US_HELI, "paint2": US_HELI_DARK,
        "materials": {"tyre": "tyre", "rim": "steel_dark", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"prism": {"profile": [[-1.50, 0.78], [-1.50, 2.02], [0.85, 2.02], [2.45, 1.38], [2.80, 0.92], [2.10, 0.72]], "width": 1.38}, "mat": "paint", "part": "cabin"},
                    {"prism": {"profile": [[-6.85, 1.56], [-6.85, 1.86], [-1.45, 1.88], [-1.45, 1.08]], "width": 0.34}, "mat": "paint", "part": "tail_boom"},
                    {"prism": {"profile": [[-7.02, 1.18], [-6.85, 2.75], [-6.35, 2.75], [-6.15, 1.18]], "width": 0.16}, "mat": "paint", "part": "tail_fin"},
                    {"box": [1.65, 0.08, 0.38], "at": [0, 1.66, -4.70], "mat": "paint", "part": "stabilizer"},
                    {"box": [1.26, 0.62, 0.08], "at": [0, 1.65, 2.02], "rot": [44, 0, 0], "mat": "glass", "part": "windshield"},
                    {"box": [0.06, 0.68, 1.45], "at": [0.70, 1.44, 0.85], "mat": "glass", "part": "side_doors", "mirror": True},
                    {"cyl": {"r": 0.04, "len": 3.40, "axis": "z"}, "at": [0.95, 0.06, 0.55], "mat": "steel_dark", "part": "skid", "mirror": True},
                    {"cyl": {"r": 0.035, "len": 0.85, "axis": "y"}, "at": [0.76, 0.44, 1.45], "rot": [0, 0, -24], "mat": "steel_dark", "part": "skid_f", "mirror": True},
                    {"cyl": {"r": 0.035, "len": 0.85, "axis": "y"}, "at": [0.76, 0.44, -0.35], "rot": [0, 0, -24], "mat": "steel_dark", "part": "skid_r", "mirror": True},
                    {"cyl": {"r": 0.14, "len": 0.68, "axis": "y"}, "at": [0, 2.38, 0.25], "mat": "steel_dark", "part": "mast"},
                ],
            },
            {
                "name": "rotor_main", "parent": "hull", "pos": [0, 2.78, 0.25],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(2, 5.38, 0.36),
            },
            {
                "name": "rotor_tail", "parent": "hull", "pos": [-0.18, 1.88, -6.78],
                "joint": {"kind": "spin", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.09, "len": 0.12, "axis": "x"}, "at": [0, 0, 0], "mat": "steel_dark", "part": "tail_hub"},
                    {"box": [0.03, 1.58, 0.14], "at": [-0.06, 0, 0], "mat": "paint2", "part": "tail_blade"},
                ],
            },
        ],
        "axles": [
            {"name": "skid_f", "z": 1.45, "track": 1.90, "radius": 0.06, "width": 0.06, "steer": 0.0, "drive": 0.0, "tread": 0.0},
            {"name": "skid_r", "z": -0.35, "track": 1.90, "radius": 0.06, "width": 0.06, "steer": 0.0, "drive": 0.0, "tread": 0.0},
        ],
        "clips": {
            "rotor_spin": {
                "duration": 0.20, "loop": True,
                "tracks": [
                    {"kind": "keys", "node": "rotor_main", "channel": "joint", "keys": [[0.0, 0.0], [0.10, 180.0], [0.20, 360.0]]},
                    {"kind": "keys", "node": "rotor_tail", "channel": "joint", "keys": [[0.0, 0.0], [0.05, 180.0], [0.10, 360.0], [0.15, 540.0], [0.20, 720.0]]},
                ],
            },
        },
        "fx": {},
        "physics": _heli_physics(1360, [1.97, 2.92, 9.81], 190, "Bell OH-58A Kiowa: 9.81m fuselage, 10.77m 2-blade rotor, 2.92m height"),
        "datasheet": {"sources": {"specs": "https://vietnam.warbirdsresourcegroup.org/oh58kiowa-specification.html"}, "values": {"length_m": {"value": 9.81, "tol": 0.35, "of_node": "hull"}, "height_m": {"value": 2.92, "tol": 0.25}}},
        "sockets": [{"name": "pilot", "kind": "seat", "parent": "hull", "pos": [0.35, 1.25, 1.15], "facing": "forward", "role": "pilot"}],
    })

    # 6. USSR UAZ-469 (extends Kuźnia `uaz`!) + recon + C2
    _write("su_uaz", {
        "id": "su_uaz", "extends": "uaz",
        "title": "UAZ-469 (USSR VDV 1985, 4BO Protective Green)",
        "paint": SU_4BO, "paint2": SU_DARK,
    })
    _write("su_uaz_recon", {
        "id": "su_uaz_recon", "extends": "su_uaz",
        "title": "UAZ-469 — Reconnaissance Transport (USSR VDV 1985)",
        "nodes": [{
            "name": "recon_kit", "parent": "body", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [1.36, 0.14, 1.45], "at": [0, 2.04, -0.55], "mat": "steel_dark", "part": "roof_rack"},
                {"box": [0.36, 0.22, 0.42], "at": [0.32, 2.18, -0.65], "mat": "paint2", "part": "recon_case"},
                {"cyl": {"r": 0.008, "len": 1.85, "axis": "y"}, "at": [-0.82, 2.22, -1.55], "mat": "steel_dark", "part": "recon_whip"},
            ],
        }],
    })
    _write("su_uaz_c2", {
        "id": "su_uaz_c2", "extends": "su_uaz",
        "title": "UAZ-469 — Command / C2 Transport (USSR VDV 1985)",
        "nodes": [{
            "name": "c2_kit", "parent": "body", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.65, 0.34, 0.55], "at": [0, 2.12, -0.95], "mat": "paint2", "part": "r125_antenna_box"},
                {"cyl": {"r": 0.012, "len": 2.35, "axis": "y"}, "at": [-0.82, 2.45, -1.65], "mat": "steel_dark", "part": "c2_whip_l", "mirror": True},
                {"cyl": {"r": 0.025, "len": 1.40, "axis": "y"}, "at": [0, 2.75, -1.15], "mat": "steel_dark", "part": "c2_mast"},
            ],
        }],
    })

    # 7. UAZ-452A Bukhanka Ambulance (4.36 x 1.94 x 2.09 m, wheelbase 2.30 m)
    _write("su_uaz_med", {
        "id": "su_uaz_med",
        "title": "UAZ-452A Field Ambulance (USSR VDV 1985)",
        "kind": "wheeled",
        "paint": SU_4BO, "paint2": SU_DARK,
        "materials": {"tyre": "tyre", "rim": "paint2", "hub": "steel_dark"},
        "nodes": [{
            "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [1.88, 1.48, 4.26], "at": [0, 1.32, 0.0], "mat": "paint", "part": "van_body"},
                {"box": [1.86, 0.14, 0.14], "at": [0, 0.54, 2.16], "mat": "steel_dark", "part": "bumper_f"},
                {"box": [1.86, 0.14, 0.14], "at": [0, 0.54, -2.16], "mat": "steel_dark", "part": "bumper_r"},
                {"box": [1.56, 0.50, 0.06], "at": [0, 1.66, 2.14], "rot": [-6, 0, 0], "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.48, 0.72], "at": [0.95, 1.66, 1.35], "mat": "glass", "part": "front_win", "mirror": True},
                {"box": [0.06, 0.42, 0.62], "at": [0.95, 1.66, -0.35], "mat": "glass", "part": "side_win", "mirror": True},
                {"cyl": {"r": 0.10, "len": 0.06, "axis": "z"}, "at": [0.66, 1.06, 2.15], "mat": "lamp_glass", "part": "headlight", "mirror": True},
                {"box": [0.04, 0.64, 0.64], "at": [0.96, 1.24, -0.95], "mat": [232, 232, 226], "part": "med_bg", "mirror": True},
                {"box": [0.05, 0.48, 0.16], "at": [0.97, 1.24, -0.95], "mat": [178, 34, 30], "part": "med_v", "mirror": True},
                {"box": [0.05, 0.16, 0.48], "at": [0.97, 1.24, -0.95], "mat": [178, 34, 30], "part": "med_h", "mirror": True},
                {"box": [0.56, 0.56, 0.04], "at": [0, 1.22, -2.15], "mat": [232, 232, 226], "part": "rear_med_bg"},
                {"box": [0.42, 0.14, 0.05], "at": [0, 1.22, -2.16], "mat": [178, 34, 30], "part": "rear_med_h"},
                {"box": [0.14, 0.42, 0.05], "at": [0, 1.22, -2.16], "mat": [178, 34, 30], "part": "rear_med_v"},
            ],
        }],
        "axles": [
            {"name": "f", "z": 1.15, "track": 1.46, "radius": 0.39, "width": 0.22, "steer": 1.0, "drive": 1.0, "tread": 0.04},
            {"name": "r", "z": -1.15, "track": 1.46, "radius": 0.39, "width": 0.22, "steer": 0.0, "drive": 1.0, "tread": 0.04},
        ],
        "clips": {}, "fx": {},
        "physics": _basic_wheeled_physics(2100, [1.94, 2.09, 4.36], 95, "ODIN UAZ-452A: 4.36x1.94x2.09 m, wheelbase 2.30 m"),
        "datasheet": {"sources": {"wiki": "https://en.wikipedia.org/wiki/UAZ-452"}, "values": {"length_m": {"value": 4.36, "tol": 0.15}, "width_m": {"value": 1.94, "tol": 0.12}, "height_m": {"value": 2.09, "tol": 0.15}, "wheels": {"value": 4}}},
        "sockets": [{"name": "driver", "kind": "seat", "parent": "hull", "pos": [-0.46, 1.35, 1.45], "facing": "forward", "role": "driver"}, {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.15, -0.65]}],
    })

    # 8. GAZ-66 4x4 Airborne Truck (5.805 x 2.322 x 2.52 m, wheelbase 3.30 m) + service + C2
    _write("su_gaz", {
        "id": "su_gaz",
        "title": "GAZ-66 4x4 Tactical Truck (USSR VDV 1985)",
        "kind": "wheeled",
        "paint": SU_4BO, "paint2": SU_DARK,
        "materials": {"tyre": "tyre", "rim": "paint2", "hub": "steel_dark"},
        "nodes": [{
            "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.88, 0.22, 5.62], "at": [0, 0.78, 0.0], "mat": "steel_dark", "part": "frame"},
                {"box": [2.22, 0.20, 0.18], "at": [0, 0.74, 2.86], "mat": "steel_dark", "part": "bumper_f"},
                {"box": [2.16, 1.48, 1.92], "at": [0, 1.72, 1.84], "mat": "paint", "part": "cab_coe"},
                {"box": [1.86, 0.54, 0.06], "at": [0, 2.04, 2.81], "rot": [-8, 0, 0], "mat": "glass", "part": "windshield"},
                {"box": [0.06, 0.50, 0.78], "at": [1.09, 2.04, 1.88], "mat": "glass", "part": "door_win", "mirror": True},
                {"cyl": {"r": 0.10, "len": 0.06, "axis": "z"}, "at": [0.78, 1.24, 2.81], "mat": "lamp_glass", "part": "headlight", "mirror": True},
                {"box": [2.28, 0.62, 3.44], "at": [0, 1.38, -1.04], "mat": "paint", "part": "cargo_bed"},
                {"box": [2.22, 0.90, 3.38], "at": [0, 2.08, -1.04], "mat": "paint2", "part": "cargo_tarp"},
                {"cyl": {"r": 0.48, "len": 0.28, "axis": "z"}, "at": [0.55, 1.35, 0.76], "mat": "tyre", "part": "spare_wheel"},
            ],
        }],
        "axles": [
            {"name": "f", "z": 1.65, "track": 1.80, "radius": 0.51, "width": 0.30, "steer": 1.0, "drive": 1.0, "tread": 0.05},
            {"name": "r", "z": -1.65, "track": 1.80, "radius": 0.51, "width": 0.30, "steer": 0.0, "drive": 1.0, "tread": 0.05},
        ],
        "clips": {}, "fx": {},
        "physics": _basic_wheeled_physics(3800, [2.32, 2.52, 5.81], 90, "ODIN GAZ-66: 5.805x2.322x2.52 m, wheelbase 3.30 m"),
        "datasheet": {"sources": {"wiki": "https://en.wikipedia.org/wiki/GAZ-66"}, "values": {"length_m": {"value": 5.805, "tol": 0.20}, "width_m": {"value": 2.322, "tol": 0.15}, "height_m": {"value": 2.52, "tol": 0.20}, "wheels": {"value": 4}}},
        "sockets": [{"name": "driver", "kind": "seat", "parent": "hull", "pos": [-0.55, 1.75, 2.0], "facing": "forward", "role": "driver"}, {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.60, -1.04]}, {"name": "hitch", "kind": "hitch", "parent": "hull", "pos": [0, 0.75, -2.86]}],
    })
    _write("su_gaz_service", {
        "id": "su_gaz_service", "extends": "su_gaz",
        "title": "GAZ-66 — Technical Support / Workshop (USSR VDV 1985)",
        "nodes": [{
            "name": "service_kung", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [2.26, 1.24, 3.42], "at": [0, 2.24, -1.04], "mat": "paint", "part": "kung_workshop"},
                {"box": [0.35, 0.45, 1.10], "at": [1.16, 1.56, -1.00], "mat": "steel_dark", "part": "side_toolboxes", "mirror": True},
            ],
        }],
    })
    _write("su_gaz_c2", {
        "id": "su_gaz_c2", "extends": "su_gaz",
        "title": "GAZ-66 — R-142N Command / C2 Van (USSR VDV 1985)",
        "nodes": [{
            "name": "c2_kung", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [2.26, 1.28, 3.42], "at": [0, 2.26, -1.04], "mat": "paint", "part": "kung_c2"},
                {"cyl": {"r": 0.032, "len": 2.20, "axis": "y"}, "at": [0, 3.55, -2.45], "mat": "steel_dark", "part": "telescopic_mast"},
                {"cyl": {"r": 0.012, "len": 2.30, "axis": "y"}, "at": [0.95, 3.65, -2.55], "mat": "steel_dark", "part": "c2_whip", "mirror": True},
            ],
        }],
    })

    # 9. BMD-1K Command Variant (extends su_bmd1)
    _write("su_bmd1k", {
        "id": "su_bmd1k", "extends": "su_bmd1",
        "title": "BMD-1K Airborne Command IFV (USSR VDV 1985): dual radio masts + R-123/R-111",
        "nodes": [{
            "name": "c2_radios", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"cyl": {"r": 0.012, "len": 2.35, "axis": "y"}, "at": [0.88, 2.62, -0.55], "mat": "steel_dark", "part": "c2_antenna_r"},
                {"cyl": {"r": 0.025, "len": 1.60, "axis": "y"}, "at": [-0.88, 2.25, -1.75], "mat": "steel_dark", "part": "clothesline_mast"},
                {"box": [0.42, 0.24, 0.36], "at": [0.66, 1.60, -1.95], "mat": "paint2", "part": "ab1_generator"},
            ],
        }],
    })

    # 10. BTR-D Airborne APC (5.88 x 2.63 x 1.67 m, 6 road wheels per side, turretless) + Supply variant
    _write("su_btrd", {
        "id": "su_btrd",
        "title": "BTR-D Airborne Tracked APC (USSR VDV 1985): 6 road wheels, 10 troops",
        "kind": "tracked",
        "paint": SU_4BO, "paint2": SU_DARK,
        "materials": {"rubber": "tyre", "steel": "steel_dark"},
        "nodes": [{
            "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"prism": {"profile": [[-2.92, 0.45], [-2.92, 1.48], [-2.55, 1.64], [1.45, 1.64], [2.45, 1.32], [2.94, 0.98], [2.62, 0.42], [-2.62, 0.42]], "width": 2.04}, "mat": "paint", "part": "hull_main"},
                {"box": [0.28, 0.16, 5.42], "at": [1.16, 1.14, 0.0], "mat": "paint", "part": "sponson", "mirror": True},
                {"box": [0.54, 0.08, 0.48], "at": [0.0, 1.65, 1.45], "mat": "paint2", "part": "driver_hatch"},
                {"box": [0.48, 0.08, 0.44], "at": [0.68, 1.64, 1.32], "mat": "paint2", "part": "bow_hatch", "mirror": True},
                {"box": [0.92, 0.08, 0.78], "at": [0.0, 1.66, -0.35], "mat": "paint2", "part": "troop_hatch"},
                {"box": [1.38, 0.05, 0.78], "at": [0, 1.66, -2.05], "mat": "steel_dark", "part": "engine_grille"},
                {"cyl": {"r": 0.022, "len": 0.48, "axis": "z"}, "at": [0.76, 1.24, 2.48], "mat": "steel_dark", "part": "bow_pkt", "mirror": True},
                {"cyl": {"r": 0.075, "len": 0.08, "axis": "z"}, "at": [1.02, 1.26, 2.50], "mat": "lamp_glass", "part": "headlight", "mirror": True},
                {"cyl": {"r": 0.008, "len": 1.85, "axis": "y"}, "at": [-0.92, 2.55, -0.75], "mat": "steel_dark", "part": "antenna"},
            ],
        }],
        "tracks": [
            {"side": "l", "x": 1.18, "road_wheels": 6, "road_z": [-2.05, 1.72], "radius": 0.28, "wheel_width": 0.24, "sprocket_z": -2.58, "sprocket_y": 0.68, "sprocket_r": 0.27, "idler_z": 2.38, "idler_y": 0.68, "idler_r": 0.26, "support_rollers": 5, "roller_r": 0.08, "roller_dy": 0.02, "pitch": 0.14},
            {"side": "r", "x": 1.18, "road_wheels": 6, "road_z": [-2.05, 1.72], "radius": 0.28, "wheel_width": 0.24, "sprocket_z": -2.58, "sprocket_y": 0.68, "sprocket_r": 0.27, "idler_z": 2.38, "idler_y": 0.68, "idler_r": 0.26, "support_rollers": 5, "roller_r": 0.08, "roller_dy": 0.02, "pitch": 0.14},
        ],
        "clips": {
            "track_loop_l": {"duration": 0.25, "loop": True, "distance_m": 0.14, "tracks": [{"kind": "track_loop", "side": "l", "steps": 4}]},
            "track_loop_r": {"duration": 0.25, "loop": True, "distance_m": 0.14, "tracks": [{"kind": "track_loop", "side": "r", "steps": 4}]},
        },
        "fx": {},
        "physics": {
            "mass_kg": 8000, "size": [2.63, 1.67, 5.88], "drag_cda": 3.8, "rolling_resistance": 0.05,
            "engine": {"torque_curve": [[700, 420], [1200, 580], [1800, 680], [2400, 650], [2800, 0]], "idle_rpm": 700, "inertia": 1.2, "gears": [5.0, 3.0, 2.0, 1.4, 1.05], "reverse": 4.5, "final_drive": 5.0, "efficiency": 0.8},
            "tire": {"mu": 0.78, "cornering_per_load": 4.2, "long_per_load": 14.0, "relaxation_m": 0.35, "inertia": 3.2, "lateral_mu_ratio": 0.76},
            "suspension": {"frequency_hz": 1.2, "damping_ratio": 0.5, "travel_m": 0.26, "rest_length_m": 0.13, "godot_k_scale": 1.5},
            "steering": {"skid_gain": 1.0, "max_diff": 0.85},
            "brakes": {"torque_nm": 25000, "bias_front": 0.5},
            "nominal": {"top_speed_kmh": 61, "mass_note": "8.0 t combat weight, 6 road wheels"},
            "sources_note": "ODIN BTR-D / Army Recognition: 5.88x2.63x1.67 m, 6 road wheels per side.",
            "collision_box": {"size": [2.56, 1.25, 5.75], "center": [0, 0.95, 0]},
        },
        "datasheet": {"sources": {"armyrec": "https://www.armyrecognition.com/military-products/army/armoured-personnel-carriers/tracked-vehicles/btr-d-russia-uk"}, "values": {"length_m": {"value": 5.88, "tol": 0.18, "of_node": "hull"}, "width_m": {"value": 2.63, "tol": 0.12}, "height_m": {"value": 1.67, "tol": 0.18}, "wheels": {"value": 12}}},
        "sockets": [{"name": "driver", "kind": "seat", "parent": "hull", "pos": [0, 1.2, 1.45], "facing": "forward", "role": "driver"}, {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.2, -0.35]}, {"name": "hitch", "kind": "hitch", "parent": "hull", "pos": [0, 0.55, -2.95]}],
    })
    _write("su_btrd_supply", {
        "id": "su_btrd_supply", "extends": "su_btrd",
        "title": "BTR-D — Supply & Logistics Carrier (USSR VDV 1985)",
        "nodes": [{
            "name": "supply_load", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.85, 0.42, 0.95], "at": [-0.35, 1.88, -0.25], "mat": "wood_ash_planed", "part": "ammo_crate_1"},
                {"box": [0.75, 0.38, 0.85], "at": [0.42, 1.86, -0.45], "mat": "wood_ash_planed", "part": "ammo_crate_2"},
                {"cyl": {"r": 0.24, "len": 0.86, "axis": "z"}, "at": [0.55, 1.88, -1.45], "mat": "paint2", "part": "fuel_drum", "mirror": True},
            ],
        }],
    })

    # 11. Mi-8T Hip (18.40 m fuselage, 21.29 m 5-blade main rotor, 5.50 m height) + MEDEVAC
    _write("su_mi8", {
        "id": "su_mi8",
        "title": "Mil Mi-8T Hip Transport Helicopter (USSR VVS/VDV 1985)",
        "kind": "wheeled",
        "paint": SU_HELI, "paint2": SU_HELI_DARK,
        "materials": {"tyre": "tyre", "rim": "steel_dark", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"prism": {"profile": [[-2.60, 1.15], [-2.60, 3.32], [3.55, 3.32], [5.10, 2.85], [6.45, 2.02], [6.55, 1.35], [5.15, 0.98], [-1.75, 0.98]], "width": 2.48}, "mat": "paint", "part": "fuselage"},
                    {"prism": {"profile": [[-11.65, 2.48], [-11.65, 3.08], [-2.55, 3.12], [-2.55, 2.15]], "width": 0.72}, "mat": "paint", "part": "tail_boom"},
                    {"prism": {"profile": [[-12.15, 2.68], [-11.80, 5.38], [-11.05, 5.38], [-10.75, 2.68]], "width": 0.34}, "mat": "paint", "part": "tail_fin"},
                    {"box": [2.85, 0.12, 0.62], "at": [0, 2.75, -9.85], "mat": "paint", "part": "stabilizer"},
                    {"cyl": {"r": 0.36, "len": 3.40, "axis": "z"}, "at": [1.54, 1.42, 0.65], "mat": "paint2", "part": "ext_fuel_tank", "mirror": True},
                    {"box": [1.55, 0.88, 3.55], "at": [0, 3.72, 1.35], "mat": "paint", "part": "engine_doghouse"},
                    {"box": [2.10, 0.74, 0.08], "at": [0, 2.38, 5.75], "rot": [34, 0, 0], "mat": "glass", "part": "cockpit_glass"},
                    {"cyl": {"r": 0.24, "len": 0.65, "axis": "y"}, "at": [0, 4.38, 1.65], "mat": "steel_dark", "part": "rotor_mast"},
                ],
            },
            {
                "name": "rotor_main", "parent": "hull", "pos": [0, 4.74, 1.65],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(5, 10.64, 0.52),
            },
            {
                "name": "rotor_tail", "parent": "hull", "pos": [0.36, 4.92, -11.55],
                "joint": {"kind": "spin", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.16, "len": 0.20, "axis": "x"}, "at": [0, 0, 0], "mat": "steel_dark", "part": "tail_hub"},
                    {"box": [0.05, 3.90, 0.22], "at": [0.10, 0, 0], "mat": "paint2", "part": "tail_blade_1"},
                    {"box": [0.05, 3.90, 0.22], "at": [0.10, 0, 0], "rot": [60, 0, 0], "mat": "paint2", "part": "tail_blade_2"},
                    {"box": [0.05, 3.90, 0.22], "at": [0.10, 0, 0], "rot": [120, 0, 0], "mat": "paint2", "part": "tail_blade_3"},
                ],
            },
        ],
        "axles": [
            {"name": "nose", "z": 4.95, "track": 0.36, "radius": 0.28, "width": 0.18, "steer": 1.0, "drive": 0.0, "tread": 0.02},
            {"name": "main", "z": 0.45, "track": 4.40, "radius": 0.42, "width": 0.28, "steer": 0.0, "drive": 0.0, "tread": 0.02},
        ],
        "clips": {
            "rotor_spin": {
                "duration": 0.28, "loop": True,
                "tracks": [
                    {"kind": "keys", "node": "rotor_main", "channel": "joint", "keys": [[0.0, 0.0], [0.14, 180.0], [0.28, 360.0]]},
                    {"kind": "keys", "node": "rotor_tail", "channel": "joint", "keys": [[0.0, 0.0], [0.07, 180.0], [0.14, 360.0], [0.21, 540.0], [0.28, 720.0]]},
                ],
            },
        },
        "fx": {},
        "physics": _heli_physics(11100, [2.50, 5.50, 18.40], 225, "Mil Mi-8T: 18.40m fuselage, 21.29m 5-blade main rotor, 5.50m height"),
        "datasheet": {"sources": {"culture": "https://ar.culture.ru/en/subject/voenno-transportnyy-vertolyot-mi-8t"}, "values": {"length_m": {"value": 18.40, "tol": 0.55, "of_node": "hull"}, "height_m": {"value": 5.50, "tol": 0.35}}},
        "sockets": [{"name": "pilot", "kind": "seat", "parent": "hull", "pos": [-0.55, 2.0, 5.1], "facing": "forward", "role": "pilot"}, {"name": "cargo", "kind": "cargo", "parent": "hull", "pos": [0, 1.6, 0.8]}],
    })
    _write("su_mi8_med", {
        "id": "su_mi8_med", "extends": "su_mi8",
        "title": "Mil Mi-8T — Medical Evacuation Mission (USSR VVS/VDV 1985)",
        "nodes": [{
            "name": "med_markings", "parent": "hull", "pos": [0, 0, 0], "semantic": "vehicle",
            "parts": [
                {"box": [0.04, 0.96, 0.96], "at": [1.26, 2.30, 0.85], "mat": [232, 232, 226], "part": "med_bg", "mirror": True},
                {"box": [0.05, 0.72, 0.24], "at": [1.27, 2.30, 0.85], "mat": [178, 34, 30], "part": "med_v", "mirror": True},
                {"box": [0.05, 0.24, 0.72], "at": [1.27, 2.30, 0.85], "mat": [178, 34, 30], "part": "med_h", "mirror": True},
            ],
        }],
    })

    # 12. Mi-24D Hind-D (17.50 m fuselage, 6.50 m stub wings, 17.30 m 5-blade main rotor, double-bubble cockpit, YakB-12.7 + Falanga + UB-32)
    _write("su_mi24", {
        "id": "su_mi24",
        "title": "Mil Mi-24D Hind-D Gunship (USSR VVS/VDV 1985): YakB-12.7 + 9M17 Falanga + UB-32",
        "kind": "wheeled",
        "paint": SU_HELI, "paint2": SU_HELI_DARK,
        "materials": {"tyre": "tyre", "rim": "steel_dark", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"prism": {"profile": [[-2.35, 1.10], [-2.35, 3.10], [2.45, 3.15], [3.65, 2.75], [5.85, 2.05], [6.60, 1.48], [6.20, 1.02], [-1.75, 1.02]], "width": 1.72}, "mat": "paint", "part": "fuselage"},
                    {"prism": {"profile": [[-10.65, 2.28], [-10.65, 2.86], [-2.30, 2.95], [-2.30, 1.65]], "width": 0.62}, "mat": "paint", "part": "tail_boom"},
                    {"prism": {"profile": [[-11.15, 2.52], [-10.75, 5.25], [-9.95, 5.25], [-9.65, 2.52]], "width": 0.28}, "mat": "paint", "part": "tail_fin"},
                    {"box": [3.10, 0.12, 0.64], "at": [0, 2.52, -8.90], "mat": "paint", "part": "stabilizer"},
                    {"box": [1.22, 0.78, 1.45], "at": [0, 2.75, 4.45], "rot": [18, 0, 0], "mat": "glass", "part": "bubble_front"},
                    {"box": [1.30, 0.82, 1.45], "at": [0, 3.22, 3.05], "rot": [14, 0, 0], "mat": "glass", "part": "bubble_rear"},
                    {"wing": {"naca": "0012", "chord": 1.35, "span": 3.25, "taper": 0.68, "sweep_deg": 14.0, "dihedral_deg": -12.0, "sym": True}, "at": [0, 2.38, 0.85], "mat": "paint", "part": "stub_wings"},
                    {"cyl": {"r": 0.22, "len": 1.65, "axis": "z"}, "at": [1.85, 1.65, 0.95], "mat": "steel_dark", "part": "ub32_pod_in", "mirror": True},
                    {"cyl": {"r": 0.22, "len": 1.65, "axis": "z"}, "at": [2.55, 1.52, 0.85], "mat": "steel_dark", "part": "ub32_pod_out", "mirror": True},
                    {"cyl": {"r": 0.08, "len": 1.25, "axis": "z"}, "at": [3.18, 1.42, 0.85], "mat": "paint2", "part": "falanga_rail", "mirror": True},
                    {"box": [1.45, 0.75, 2.80], "at": [0, 3.55, 1.15], "mat": "paint", "part": "engine_cowling"},
                    {"cyl": {"r": 0.22, "len": 0.65, "axis": "y"}, "at": [0, 4.18, 1.25], "mat": "steel_dark", "part": "rotor_mast"},
                ],
            },
            {
                "name": "chin_turret", "parent": "hull", "pos": [0, 1.08, 6.28],
                "joint": {"kind": "yaw", "axis": "y"}, "semantic": "vehicle",
                "parts": [
                    {"box": [0.40, 0.36, 0.48], "at": [0, 0, 0], "mat": "steel_dark", "part": "yakb_mount"},
                    {"cyl": {"r": 0.045, "len": 1.05, "axis": "z"}, "at": [0, -0.02, 0.65], "mat": "steel_dark", "part": "yakb_barrels"},
                ],
            },
            {
                "name": "rotor_main", "parent": "hull", "pos": [0, 4.56, 1.25],
                "joint": {"kind": "spin", "axis": "y"}, "semantic": "vehicle",
                "parts": _rotor_blades(5, 8.65, 0.54),
            },
            {
                "name": "rotor_tail", "parent": "hull", "pos": [-0.30, 4.78, -10.55],
                "joint": {"kind": "spin", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.15, "len": 0.18, "axis": "x"}, "at": [0, 0, 0], "mat": "steel_dark", "part": "tail_hub"},
                    {"box": [0.05, 3.85, 0.22], "at": [-0.09, 0, 0], "mat": "paint2", "part": "tail_b1"},
                    {"box": [0.05, 3.85, 0.22], "at": [-0.09, 0, 0], "rot": [60, 0, 0], "mat": "paint2", "part": "tail_b2"},
                    {"box": [0.05, 3.85, 0.22], "at": [-0.09, 0, 0], "rot": [120, 0, 0], "mat": "paint2", "part": "tail_b3"},
                ],
            },
        ],
        "axles": [
            {"name": "nose", "z": 4.75, "track": 0.36, "radius": 0.26, "width": 0.18, "steer": 1.0, "drive": 0.0, "tread": 0.02},
            {"name": "main", "z": 0.65, "track": 3.05, "radius": 0.38, "width": 0.24, "steer": 0.0, "drive": 0.0, "tread": 0.02},
        ],
        "clips": {
            "rotor_spin": {
                "duration": 0.26, "loop": True,
                "tracks": [
                    {"kind": "keys", "node": "rotor_main", "channel": "joint", "keys": [[0.0, 0.0], [0.13, 180.0], [0.26, 360.0]]},
                    {"kind": "keys", "node": "rotor_tail", "channel": "joint", "keys": [[0.0, 0.0], [0.065, 180.0], [0.13, 360.0], [0.195, 540.0], [0.26, 720.0]]},
                ],
            },
        },
        "fx": {},
        "physics": _heli_physics(11000, [6.50, 6.50, 17.50], 290, "Mil Mi-24D Hind-D: 17.50m fuselage, 6.50m stub wings, 17.30m 5-blade rotor"),
        "datasheet": {"sources": {"ws": "https://weaponsystems.net/system/1297-Mil+Mi-24A"}, "values": {"length_m": {"value": 17.50, "tol": 0.55, "of_node": "hull"}}},
        "sockets": [{"name": "gunner", "kind": "seat", "parent": "hull", "pos": [0, 2.2, 4.4], "facing": "forward", "role": "gunner"}, {"name": "pilot", "kind": "seat", "parent": "hull", "pos": [0, 2.6, 3.0], "facing": "forward", "role": "pilot"}],
    })

    # 13. ZU-23-2 Twin 23 mm AA Autocannon (4.57 x 2.88 x 1.22 m, twin 2.01 m barrels)
    _write("vdv_zu", {
        "id": "vdv_zu",
        "title": "ZU-23-2 Twin 23 mm Towed Anti-Aircraft Autocannon (USSR VDV 1985)",
        "kind": "wheeled",
        "paint": SU_4BO, "paint2": SU_DARK,
        "materials": {"tyre": "tyre", "rim": "paint2", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"box": [1.85, 0.14, 1.55], "at": [0, 0.38, 0.0], "mat": "paint", "part": "carriage_frame"},
                    {"box": [0.14, 0.12, 1.85], "at": [0, 0.36, -1.55], "mat": "paint2", "part": "tow_bar"},
                    {"cyl": {"r": 0.14, "len": 0.12, "axis": "y"}, "at": [0.95, 0.12, 0.85], "mat": "steel_dark", "part": "jack_f", "mirror": True},
                    {"cyl": {"r": 0.14, "len": 0.12, "axis": "y"}, "at": [0, 0.12, -1.35], "mat": "steel_dark", "part": "jack_r"},
                ],
            },
            {
                "name": "turret", "parent": "hull", "pos": [0, 0.48, 0.05],
                "joint": {"kind": "yaw", "axis": "y"}, "semantic": "vehicle",
                "parts": [
                    {"box": [1.05, 0.48, 0.92], "at": [0, 0.24, 0], "mat": "paint", "part": "mount_base"},
                    {"box": [0.32, 0.34, 0.44], "at": [0.72, 0.38, 0.05], "mat": "paint2", "part": "ammo_box", "mirror": True},
                    {"box": [0.36, 0.08, 0.34], "at": [0.58, 0.22, -0.58], "mat": "leather", "part": "gunner_seat", "mirror": True},
                ],
            },
            {
                "name": "gun_cradle", "parent": "turret", "pos": [0, 0.56, 0.18],
                "joint": {"kind": "pitch", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"box": [0.58, 0.22, 0.85], "at": [0, 0, 0.05], "mat": "steel_dark", "part": "receiver_twin"},
                ],
            },
            {
                "name": "barrel", "parent": "gun_cradle", "pos": [0, 0.02, 0.38],
                "joint": {"kind": "slide", "axis": "z"}, "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.032, "len": 2.01, "axis": "z"}, "at": [0.16, 0, 1.00], "mat": "steel_dark", "part": "barrel_2a14", "mirror": True},
                    {"cyl": {"r": 0.048, "len": 0.22, "axis": "z"}, "at": [0.16, 0, 2.04], "mat": "steel_dark", "part": "flash_hider", "mirror": True},
                ],
            },
        ],
        "axles": [{"name": "main", "z": 0.0, "track": 1.68, "radius": 0.36, "width": 0.20, "steer": 0.0, "drive": 0.0, "tread": 0.03}],
        "clips": {
            "fire_cannon": {
                "duration": 0.36, "loop": False,
                "events": [{"time": 0.02, "name": "cannon_shot"}, {"time": 0.14, "name": "cannon_shot"}],
                "tracks": [{"kind": "recoil", "node": "barrel", "distance": 0.08, "shots": 2, "period": 0.12, "back_s": 0.02, "return_s": 0.08}],
            },
        },
        "fx": {},
        "physics": _basic_wheeled_physics(950, [2.88, 1.22, 4.57], 70, "ZU-23-2: 4.57x2.88x1.22 m, 950 kg, twin 2.01m 2A14 barrels", col_center_y=0.65),
        "datasheet": {"sources": {"wiki": "https://en.wikipedia.org/wiki/ZU-23-2"}, "values": {"height_m": {"value": 1.22, "tol": 0.25}, "wheels": {"value": 2}}},
        "sockets": [{"name": "hitch", "kind": "hitch", "parent": "hull", "pos": [0, 0.36, -2.48]}, {"name": "muzzle", "kind": "launcher", "parent": "barrel", "pos": [0, 0, 2.15]}],
    })

    # 14. D-30 122 mm Towed Howitzer (5.40 x 1.90 x 1.60 m, 4.66 m L/38 barrel, 3-trail tripod carriage)
    _write("vdv_d30", {
        "id": "vdv_d30",
        "title": "2A18 (D-30) 122 mm Towed Howitzer (USSR VDV 1985)",
        "kind": "wheeled",
        "paint": SU_4BO, "paint2": SU_DARK,
        "materials": {"tyre": "tyre", "rim": "paint2", "hub": "steel_dark"},
        "nodes": [
            {
                "name": "hull", "parent": None, "pos": [0, 0, 0], "semantic": "vehicle",
                "parts": [
                    {"cyl": {"r": 0.54, "len": 0.18, "axis": "y"}, "at": [0, 0.12, 0.0], "mat": "paint2", "part": "firing_jack"},
                    {"box": [1.72, 0.14, 0.16], "at": [0, 0.44, 0.0], "mat": "paint", "part": "axle"},
                    {"box": [0.18, 0.16, 2.65], "at": [0, 0.34, -1.45], "rot": [-5, 0, 0], "mat": "paint", "part": "trail_center"},
                    {"box": [0.16, 0.15, 2.55], "at": [0.78, 0.34, -1.25], "rot": [-5, 32, 0], "mat": "paint", "part": "trail_side", "mirror": True},
                    {"box": [1.38, 0.88, 0.06], "at": [0, 1.05, 0.25], "rot": [-18, 0, 0], "mat": "paint", "part": "gun_shield"},
                ],
            },
            {
                "name": "gun_cradle", "parent": "hull", "pos": [0, 0.94, 0.05],
                "joint": {"kind": "pitch", "axis": "x"}, "semantic": "vehicle",
                "parts": [
                    {"box": [0.36, 0.32, 1.15], "at": [0, 0, 0.22], "mat": "paint2", "part": "cradle"},
                    {"cyl": {"r": 0.10, "len": 1.65, "axis": "z"}, "at": [0, 0.24, 0.65], "mat": "paint", "part": "recoil_cyl_top"},
                ],
            },
            {
                "name": "barrel", "parent": "gun_cradle", "pos": [0, 0.04, -0.40],
                "joint": {"kind": "slide", "axis": "z"}, "semantic": "vehicle",
                "parts": [
                    {"box": [0.28, 0.28, 0.48], "at": [0, 0, 0], "mat": "steel_dark", "part": "breech"},
                    {"cyl": {"r": 0.095, "len": 1.60, "axis": "z"}, "at": [0, 0, 1.02], "mat": "paint", "part": "tube_rear"},
                    {"cyl": {"r": 0.074, "len": 2.68, "axis": "z"}, "at": [0, 0, 3.10], "mat": "paint", "part": "tube_front"},
                    {"box": [0.22, 0.20, 0.44], "at": [0, 0, 4.54], "mat": "steel_dark", "part": "muzzle_brake"},
                ],
            },
        ],
        "axles": [{"name": "main", "z": 0.0, "track": 1.72, "radius": 0.44, "width": 0.22, "steer": 0.0, "drive": 0.0, "tread": 0.03}],
        "clips": {
            "fire_cannon": {
                "duration": 0.80, "loop": False,
                "events": [{"time": 0.04, "name": "cannon_shot"}],
                "tracks": [{"kind": "recoil", "node": "barrel", "distance": 0.55, "back_s": 0.04, "return_s": 0.55}],
            },
        },
        "fx": {},
        "physics": _basic_wheeled_physics(3210, [1.90, 1.60, 5.40], 60, "2A18 D-30 122mm: 5.40x1.90x1.60 m, 4.66m L/38 barrel, 3210 kg", col_center_y=0.80),
        "datasheet": {"sources": {"wiki": "https://en.wikipedia.org/wiki/122_mm_howitzer_2A18_(D-30)"}, "values": {"width_m": {"value": 1.90, "tol": 0.15}, "height_m": {"value": 1.60, "tol": 0.25}, "wheels": {"value": 2}}},
        "sockets": [{"name": "hitch", "kind": "hitch", "parent": "barrel", "pos": [0, 0, 4.78]}, {"name": "muzzle", "kind": "launcher", "parent": "barrel", "pos": [0, 0, 4.76]}],
    })

    print(f"Generated 23 remaining vehicle/air/towed recipes in {VEHICLES_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
