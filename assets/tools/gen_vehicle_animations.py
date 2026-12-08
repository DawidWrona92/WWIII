"""Alpenfront 1985 — Realistic Physics-Driven Ground Vehicle Animations & FX (Kuźnia Pojazdów).

Generates articulated joints, FX anchor nodes (muzzle flash, black startup exhaust smoke,
wheel/track dust, smoke grenade canisters, damage smoke, wreck fire), and 9+ glTF 2.0
animation clips for ALL 18 ground vehicles and towed artillery:
  1. drive         — wheel spin / track_loop, road heave, black startup exhaust puff, wheel/track dust
  2. turn          — mandatory cornering deceleration + outward body roll + steering / skid-steer
  3. brake         — braking nose dive, suspension rebound, whip-antenna lash, braking dust
  4. fire          — barrel recoil, damped hull rocking after shot, whip-antenna recoil sway, flash & smoke
  5. turret_rotate — turret / carriage azimuth traverse + barrel elevation sweep
  6. smoke_grenade — ballistic launch of 3D smoke canisters + expanding smoke screen events
  7. hit           — kinetic impact shudder, whip-antenna oscillation, sparks & dust
  8. damage        — permanent damaged suspension list/droop, engine misfire tremor, dark smoke plume
  9. destroy       — blast jolt, suspension collapse, turret/top blow-off tilt, fire & black smoke
  (+ fire_atgm on su_bmd1 / su_bmd1k for 9M14 Malyutka guided missile launch)
"""
from __future__ import annotations

import math
from typing import Any


def _damped_wave(
    t0: float,
    duration: float,
    amp: float,
    freq_hz: float,
    decay: float,
    steps: int = 16,
    axis: int = 0,
    base: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[list[Any]]:
    """Generate a physically damped harmonic oscillation keyframe curve [t, [rx, ry, rz]]."""
    keys: list[list[Any]] = []
    if t0 > 0.0:
        keys.append([0.0, list(base)])
        keys.append([round(t0, 4), list(base)])
    dt = max(duration - t0, 0.05)
    for i in range(steps + 1):
        u = i / steps
        t = t0 + u * dt
        val = amp * math.exp(-decay * u * dt) * math.sin(2.0 * math.pi * freq_hz * u * dt)
        vec = list(base)
        vec[axis] = round(base[axis] + val, 3)
        keys.append([round(t, 4), vec])
    keys.append([round(duration, 4), list(base)])
    return keys


def _damped_heave(
    t0: float,
    duration: float,
    amp_m: float,
    freq_hz: float,
    decay: float,
    steps: int = 12,
) -> list[list[Any]]:
    """Damped vertical suspension heave [t, [0, dy, 0]]."""
    keys: list[list[Any]] = []
    if t0 > 0.0:
        keys.append([0.0, [0.0, 0.0, 0.0]])
        keys.append([round(t0, 4), [0.0, 0.0, 0.0]])
    dt = max(duration - t0, 0.05)
    for i in range(steps + 1):
        u = i / steps
        t = t0 + u * dt
        dy = -amp_m * math.exp(-decay * u * dt) * abs(math.sin(2.0 * math.pi * freq_hz * u * dt))
        keys.append([round(t, 4), [0.0, round(dy, 4), 0.0]])
    keys.append([round(duration, 4), [0.0, 0.0, 0.0]])
    return keys


# Physical behavior profiles for all 18 ground vehicles & towed artillery (verified 1985 real-world dynamics)
VEHICLE_PROFILES: dict[str, dict[str, Any]] = {
    "us_m151": {
        "vclass": "light_4x4", "top_kmh": 105, "corner_max_kmh": 32, "corner_decel": 0.38,
        "roll_deg": 5.5, "brake_dive_deg": 3.8, "recoil_pitch_deg": 1.4, "heave_m": 0.035,
        "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": [-0.66, 0.98, -1.44], "ant_len": 1.65, "ant_freq": 2.4,
        "exhaust_pos": [-0.42, 0.36, -1.42], "exhaust_kind": "petrol_startup",
        "dust_nodes": [[0.69, 0.05, 1.08], [-0.69, 0.05, 1.08], [0.69, 0.05, -1.08], [-0.69, 0.05, -1.08]],
        "smoke_origin": [0.0, 1.05, 0.65], "smoke_count": 2,
    },
    "us_m35": {
        "vclass": "heavy_6x6", "top_kmh": 90, "corner_max_kmh": 28, "corner_decel": 0.35,
        "roll_deg": 4.8, "brake_dive_deg": 4.5, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "m", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.0,
        "exhaust_pos": [-1.02, 2.54, 0.28], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.97, 0.08, 2.22], [-0.97, 0.08, 2.22], [0.97, 0.08, -1.70], [-0.97, 0.08, -1.70]],
        "smoke_origin": [0.0, 2.40, 1.20], "smoke_count": 2,
    },
    "us_m35_service": {
        "vclass": "heavy_6x6", "top_kmh": 85, "corner_max_kmh": 25, "corner_decel": 0.32,
        "roll_deg": 5.2, "brake_dive_deg": 4.8, "recoil_pitch_deg": 1.1, "heave_m": 0.045,
        "axles": ["f", "m", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.0,
        "exhaust_pos": [-1.02, 2.54, 0.28], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.97, 0.08, 2.22], [-0.97, 0.08, 2.22], [0.97, 0.08, -1.70], [-0.97, 0.08, -1.70]],
        "smoke_origin": [0.0, 2.40, 1.20], "smoke_count": 2,
    },
    "us_m35_c2": {
        "vclass": "heavy_6x6", "top_kmh": 85, "corner_max_kmh": 25, "corner_decel": 0.32,
        "roll_deg": 5.2, "brake_dive_deg": 4.8, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "m", "r"], "steer_axles": ["f"],
        "ant_pos": [0.94, 2.65, -2.75], "ant_len": 2.25, "ant_freq": 1.9,
        "exhaust_pos": [-1.02, 2.54, 0.28], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.97, 0.08, 2.22], [-0.97, 0.08, 2.22], [0.97, 0.08, -1.70], [-0.97, 0.08, -1.70]],
        "smoke_origin": [0.0, 2.40, 1.20], "smoke_count": 2,
    },
    "us_art": {
        "vclass": "towed_howitzer", "top_kmh": 50, "corner_max_kmh": 18, "corner_decel": 0.40,
        "roll_deg": 2.0, "brake_dive_deg": 1.8, "recoil_pitch_deg": 3.8, "heave_m": 0.025,
        "axles": ["main"], "steer_axles": [],
        "recoil_dist": 0.68, "muzzle_pos": [0.0, 0.06, 2.68], "barrel_node": "barrel", "cradle_node": "gun_cradle",
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.5,
        "exhaust_pos": None, "exhaust_kind": "none",
        "dust_nodes": [[0.87, 0.05, 0.15], [-0.87, 0.05, 0.15]],
        "smoke_origin": [0.0, 0.95, 2.60], "smoke_count": 2,
    },
    "su_uaz": {
        "vclass": "light_4x4", "top_kmh": 100, "corner_max_kmh": 30, "corner_decel": 0.36,
        "roll_deg": 5.8, "brake_dive_deg": 4.0, "recoil_pitch_deg": 1.4, "heave_m": 0.04,
        "root_node": "body", "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.4,
        "exhaust_pos": [-0.52, 0.36, -1.85], "exhaust_kind": "petrol_startup",
        "dust_nodes": [[0.74, 0.06, 1.18], [-0.74, 0.06, 1.18], [0.74, 0.06, -1.18], [-0.74, 0.06, -1.18]],
        "smoke_origin": [0.0, 1.25, 0.85], "smoke_count": 2,
    },
    "su_uaz_recon": {
        "vclass": "light_4x4", "top_kmh": 100, "corner_max_kmh": 30, "corner_decel": 0.36,
        "roll_deg": 5.8, "brake_dive_deg": 4.0, "recoil_pitch_deg": 1.4, "heave_m": 0.04,
        "root_node": "body", "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": [-0.66, 1.32, -1.48], "ant_len": 1.65, "ant_freq": 2.4,
        "exhaust_pos": [-0.52, 0.36, -1.85], "exhaust_kind": "petrol_startup",
        "dust_nodes": [[0.74, 0.06, 1.18], [-0.74, 0.06, 1.18], [0.74, 0.06, -1.18], [-0.74, 0.06, -1.18]],
        "smoke_origin": [0.0, 1.25, 0.85], "smoke_count": 2,
    },
    "su_uaz_c2": {
        "vclass": "light_4x4", "top_kmh": 95, "corner_max_kmh": 28, "corner_decel": 0.34,
        "roll_deg": 6.0, "brake_dive_deg": 4.2, "recoil_pitch_deg": 1.4, "heave_m": 0.04,
        "root_node": "body", "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": [0.66, 1.35, -1.45], "ant_len": 2.05, "ant_freq": 2.0,
        "exhaust_pos": [-0.52, 0.36, -1.85], "exhaust_kind": "petrol_startup",
        "dust_nodes": [[0.74, 0.06, 1.18], [-0.74, 0.06, 1.18], [0.74, 0.06, -1.18], [-0.74, 0.06, -1.18]],
        "smoke_origin": [0.0, 1.25, 0.85], "smoke_count": 2,
    },
    "su_uaz_med": {
        "vclass": "cabover_van", "top_kmh": 95, "corner_max_kmh": 26, "corner_decel": 0.32,
        "roll_deg": 6.5, "brake_dive_deg": 4.4, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.2,
        "exhaust_pos": [-0.58, 0.42, -2.14], "exhaust_kind": "petrol_startup",
        "dust_nodes": [[0.75, 0.06, 1.15], [-0.75, 0.06, 1.15], [0.75, 0.06, -1.15], [-0.75, 0.06, -1.15]],
        "smoke_origin": [0.0, 1.30, 1.20], "smoke_count": 2,
    },
    "su_gaz": {
        "vclass": "heavy_4x4", "top_kmh": 90, "corner_max_kmh": 28, "corner_decel": 0.35,
        "roll_deg": 5.0, "brake_dive_deg": 4.5, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.0,
        "exhaust_pos": [-0.62, 0.56, -2.72], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.91, 0.08, 1.72], [-0.91, 0.08, 1.72], [0.91, 0.08, -1.58], [-0.91, 0.08, -1.58]],
        "smoke_origin": [0.0, 2.20, 1.40], "smoke_count": 2,
    },
    "su_gaz_service": {
        "vclass": "heavy_4x4", "top_kmh": 85, "corner_max_kmh": 26, "corner_decel": 0.33,
        "roll_deg": 5.4, "brake_dive_deg": 4.8, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.0,
        "exhaust_pos": [-0.62, 0.56, -2.72], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.91, 0.08, 1.72], [-0.91, 0.08, 1.72], [0.91, 0.08, -1.58], [-0.91, 0.08, -1.58]],
        "smoke_origin": [0.0, 2.20, 1.40], "smoke_count": 2,
    },
    "su_gaz_c2": {
        "vclass": "heavy_4x4", "top_kmh": 85, "corner_max_kmh": 26, "corner_decel": 0.33,
        "roll_deg": 5.4, "brake_dive_deg": 4.8, "recoil_pitch_deg": 1.2, "heave_m": 0.045,
        "axles": ["f", "r"], "steer_axles": ["f"],
        "ant_pos": [0.92, 2.55, -2.30], "ant_len": 2.35, "ant_freq": 1.9,
        "exhaust_pos": [-0.62, 0.56, -2.72], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[0.91, 0.08, 1.72], [-0.91, 0.08, 1.72], [0.91, 0.08, -1.58], [-0.91, 0.08, -1.58]],
        "smoke_origin": [0.0, 2.20, 1.40], "smoke_count": 2,
    },
    "su_bmd1": {
        "vclass": "tracked_ifv", "top_kmh": 61, "corner_max_kmh": 22, "corner_decel": 0.42,
        "roll_deg": 3.4, "brake_dive_deg": 3.4, "recoil_pitch_deg": 4.8, "heave_m": 0.032,
        "axles": [], "steer_axles": [],
        "recoil_dist": 0.24, "muzzle_pos": [0.0, 0.0, 2.20], "barrel_node": "barrel",
        "turret_node": "turret", "cradle_node": "gun_cradle", "atgm_node": "atgm_missile",
        "ant_pos": [-0.92, 1.38, -1.55], "ant_len": 1.90, "ant_freq": 2.8,
        "exhaust_pos": [0.64, 1.18, -2.42], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[1.10, 0.06, -1.80], [-1.10, 0.06, -1.80]],
        "smoke_origin": [0.0, 1.70, 0.35], "smoke_count": 4, "tracked": True,
    },
    "su_bmd1k": {
        "vclass": "tracked_ifv", "top_kmh": 61, "corner_max_kmh": 22, "corner_decel": 0.42,
        "roll_deg": 3.4, "brake_dive_deg": 3.4, "recoil_pitch_deg": 4.8, "heave_m": 0.032,
        "axles": [], "steer_axles": [],
        "recoil_dist": 0.24, "muzzle_pos": [0.0, 0.0, 2.20], "barrel_node": "barrel",
        "turret_node": "turret", "cradle_node": "gun_cradle", "atgm_node": "atgm_missile",
        "ant_pos": [-0.96, 1.38, -1.75], "ant_len": 2.35, "ant_freq": 2.4,
        "exhaust_pos": [0.64, 1.18, -2.42], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[1.10, 0.06, -1.80], [-1.10, 0.06, -1.80]],
        "smoke_origin": [0.0, 1.70, 0.35], "smoke_count": 4, "tracked": True,
    },
    "su_btrd": {
        "vclass": "tracked_apc", "top_kmh": 60, "corner_max_kmh": 22, "corner_decel": 0.42,
        "roll_deg": 3.0, "brake_dive_deg": 3.2, "recoil_pitch_deg": 1.4, "heave_m": 0.030,
        "axles": [], "steer_axles": [],
        "muzzle_pos": [0.78, 1.12, 2.74],
        "ant_pos": [-0.95, 1.48, -1.65], "ant_len": 1.65, "ant_freq": 2.6,
        "exhaust_pos": [0.66, 1.24, -2.68], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[1.15, 0.06, -2.05], [-1.15, 0.06, -2.05]],
        "smoke_origin": [0.0, 1.60, 0.65], "smoke_count": 4, "tracked": True,
    },
    "su_btrd_supply": {
        "vclass": "tracked_apc", "top_kmh": 58, "corner_max_kmh": 20, "corner_decel": 0.40,
        "roll_deg": 3.2, "brake_dive_deg": 3.4, "recoil_pitch_deg": 1.2, "heave_m": 0.032,
        "axles": [], "steer_axles": [],
        "muzzle_pos": [0.78, 1.12, 2.74],
        "ant_pos": [-0.95, 1.48, -1.65], "ant_len": 1.65, "ant_freq": 2.6,
        "exhaust_pos": [0.66, 1.24, -2.68], "exhaust_kind": "black_diesel_startup",
        "dust_nodes": [[1.15, 0.06, -2.05], [-1.15, 0.06, -2.05]],
        "smoke_origin": [0.0, 1.60, 0.65], "smoke_count": 4, "tracked": True,
    },
    "vdv_zu": {
        "vclass": "towed_aa", "top_kmh": 55, "corner_max_kmh": 20, "corner_decel": 0.40,
        "roll_deg": 2.2, "brake_dive_deg": 1.6, "recoil_pitch_deg": 2.0, "heave_m": 0.018,
        "axles": ["main"], "steer_axles": [],
        "recoil_dist": 0.14, "muzzle_pos": [0.0, 0.02, 2.28], "turret_node": "turret", "cradle_node": "gun_cradle",
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 3.0,
        "exhaust_pos": None, "exhaust_kind": "none",
        "dust_nodes": [[0.81, 0.05, 0.0], [-0.81, 0.05, 0.0]],
        "smoke_origin": [0.0, 0.90, 1.80], "smoke_count": 2,
    },
    "vdv_d30": {
        "vclass": "towed_howitzer", "top_kmh": 50, "corner_max_kmh": 18, "corner_decel": 0.40,
        "roll_deg": 2.0, "brake_dive_deg": 1.8, "recoil_pitch_deg": 4.2, "heave_m": 0.028,
        "axles": ["main"], "steer_axles": [],
        "recoil_dist": 0.78, "muzzle_pos": [0.0, 0.02, 3.80], "barrel_node": "barrel", "cradle_node": "gun_cradle",
        "ant_pos": None, "ant_len": 0.0, "ant_freq": 2.5,
        "exhaust_pos": None, "exhaust_kind": "none",
        "dust_nodes": [[0.86, 0.05, 0.15], [-0.86, 0.05, 0.15]],
        "smoke_origin": [0.0, 1.00, 3.60], "smoke_count": 2,
    },
}


def attach_ground_animations(name: str, out: dict) -> None:
    """Attach articulated joints, FX/antenna/smoke-grenade nodes, fx specs, and all 9+ animation clips to a ground vehicle recipe."""
    prof = VEHICLE_PROFILES.get(name)
    if prof is None:
        return

    root = prof.get("root_node", "hull")
    parent_id = out.get("extends")
    is_local_variant = parent_id in VEHICLE_PROFILES
    nodes: list[dict] = list(out.get("nodes", []))

    # 1. Ensure existing turret / gun_cradle / barrel nodes carry valid Kuźnia joints
    #    Valid joint kinds: ('spin', 'steer', 'yaw', 'pitch', 'slide')
    for n in nodes:
        nm = n.get("name")
        if nm == "turret":
            n.setdefault("joint", {"kind": "yaw", "axis": "y", "range": [-180.0, 180.0]})
        elif nm == "gun_cradle":
            max_el = 75.0 if prof["vclass"] == "towed_aa" else 45.0 if prof["vclass"] == "towed_howitzer" else 30.0
            n.setdefault("joint", {"kind": "pitch", "axis": "x", "range": [-10.0, max_el]})
        elif nm == "barrel":
            rd = float(prof.get("recoil_dist", 0.25))
            n.setdefault("joint", {"kind": "slide", "axis": "z", "range": [-rd, 0.0]})

    existing_names = {n.get("name") for n in nodes}

    def _add_node(node_dict: dict) -> None:
        if node_dict["name"] not in existing_names:
            nodes.append(node_dict)
            existing_names.add(node_dict["name"])

    # 2. Articulated whip antenna node (pivots at base for realistic firing/braking/turn oscillation)
    has_ant = prof["ant_pos"] is not None
    parent_has_ant = is_local_variant and VEHICLE_PROFILES[parent_id]["ant_pos"] is not None
    if has_ant:
        # Remove any static antenna parts from root node so we never get a double antenna when whip_antenna bends!
        for n in nodes:
            if n.get("name") == root and isinstance(n.get("parts"), list):
                n["parts"] = [
                    p for p in n["parts"]
                    if not any(tok in str(p.get("part", "")).lower() for tok in ("antenna", "whip"))
                ]
    if has_ant and (not parent_has_ant or name == "su_bmd1k"):
        ax, ay, az = prof["ant_pos"]
        alen = float(prof["ant_len"])
        _add_node({
            "name": "whip_antenna",
            "parent": root,
            "pos": [ax, ay, az],
            "joint": {"kind": "pitch", "axis": "x", "range": [-35.0, 35.0]},
            "parts": [
                {"cyl": {"r": 0.012, "len": alen, "axis": "y", "seg": 10}, "at": [0.0, alen * 0.5, 0.0],
                 "mat": "alpen_gunmetal_worn", "part": "whip_antenna"},
            ],
        })

    # 3. FX geometry & anchor nodes (muzzle_flash, black exhaust_puff, smoke grenade canisters)
    #    Local variants inherit these nodes from their local parent recipe; base recipes (including su_uaz extending uaz) create them.
    has_muzzle = "muzzle_pos" in prof
    if has_muzzle and not is_local_variant:
        mparent = prof.get("barrel_node") or prof.get("cradle_node") or root
        mx, my, mz = prof["muzzle_pos"]
        _add_node({
            "name": "muzzle_flash",
            "parent": mparent,
            "pos": [mx, my, mz],
            "hidden": True,
            "semantic": "fx",
            "parts": [
                {"lathe": [[0.0, 0.0], [0.16, 0.14], [0.28, 0.36], [0.10, 0.72], [0.0, 0.85]],
                 "seg": 12, "axis": "z", "mat": "flame", "part": "muzzle_flash"},
            ],
        })

    has_exhaust = prof["exhaust_pos"] is not None
    if has_exhaust and not is_local_variant:
        ex, ey, ez = prof["exhaust_pos"]
        is_diesel_puff = prof["exhaust_kind"] == "black_diesel_startup"
        puff_mat: Any = [24, 24, 28] if is_diesel_puff else [90, 94, 100]
        _add_node({
            "name": "exhaust_puff",
            "parent": root,
            "pos": [ex, ey, ez],
            "hidden": True,
            "semantic": "fx",
            "parts": [
                {"lathe": [[0.0, 0.0], [0.15, 0.10], [0.24, 0.30], [0.18, 0.52], [0.0, 0.62]],
                 "seg": 12, "axis": "y", "mat": puff_mat, "part": "exhaust_puff"},
            ],
        })

    # Smoke grenade ballistic canisters (left & right pair)
    if not is_local_variant:
        sx, sy, sz = prof["smoke_origin"]
        for side_s, sgn in (("l", 1.0), ("r", -1.0)):
            _add_node({
                "name": f"smoke_can_{side_s}",
                "parent": prof.get("turret_node") or root,
                "pos": [sx + sgn * 0.45, sy, sz],
                "hidden": True,
                "semantic": "munition",
                "parts": [
                    {"cyl": {"r": 0.042, "len": 0.20, "axis": "z", "seg": 10}, "mat": "alpen_gunmetal_worn", "part": "smoke_can"},
                ],
            })

    # IMPORTANT: Never assign an empty "nodes": [] on an extends recipe, or mpx.vehicle_spec.merge will wipe parent nodes!
    if nodes:
        out["nodes"] = nodes

    # 4. FX metadata dictionary exported to <id>.vehicle.json for Godot 4.x particle emitters
    fx: dict[str, Any] = {
        "cornering_dynamics": {
            "vclass": prof["vclass"],
            "top_speed_kmh": prof["top_kmh"],
            "corner_max_speed_kmh": prof["corner_max_kmh"],
            "corner_decel_ratio": prof["corner_decel"],
            "max_body_roll_deg": prof["roll_deg"],
            "max_brake_dive_deg": prof["brake_dive_deg"],
            "recoil_rock_deg": prof["recoil_pitch_deg"],
        },
        "wheel_dust": {
            "kind": "dust", "node": root, "emitters": prof["dust_nodes"],
            "color": [156, 144, 118], "size_m": 0.85, "speed_threshold_kmh": 6.0,
        },
        "smoke_screen_l": {
            "kind": "smoke", "node": root, "at": [4.5, 1.4, 7.5],
            "color": [210, 212, 206], "size_m": 4.8, "grow_s": 2.4, "life_s": 18.0,
        },
        "smoke_screen_r": {
            "kind": "smoke", "node": root, "at": [-4.5, 1.4, 7.5],
            "color": [210, 212, 206], "size_m": 4.8, "grow_s": 2.4, "life_s": 18.0,
        },
        "damage_smoke": {
            "kind": "smoke", "node": root, "at": [0.0, 1.35, 0.85],
            "color": [42, 44, 42], "size_m": 1.6, "rate_hz": 12.0,
        },
        "wreck_fire": {
            "kind": "fire_smoke", "node": root, "at": [0.0, 1.25, 0.25],
            "flame_size_m": 1.4, "smoke_size_m": 3.4, "smoke_color": [24, 24, 24],
        },
    }
    if has_exhaust:
        is_diesel = prof["exhaust_kind"] == "black_diesel_startup"
        fx["engine_exhaust"] = {
            "kind": "smoke", "node": "exhaust_puff",
            "at": [0.0, 0.0, 0.0],
            "startup_color": [26, 26, 28] if is_diesel else [88, 90, 94],
            "cruise_color": [58, 60, 62] if is_diesel else [140, 142, 146],
            "startup_size_m": 0.95 if is_diesel else 0.55,
            "startup_life_s": 1.4 if is_diesel else 0.8,
        }
    if has_muzzle:
        fx["muzzle_blast"] = {
            "kind": "flash_smoke", "node": "muzzle_flash",
            "at": [0.0, 0.0, 0.0],
            "flash_size_m": 0.95 if prof["vclass"] == "towed_howitzer" else 0.55,
            "flash_life_s": 0.08,
            "smoke_size_m": 2.6 if prof["vclass"] == "towed_howitzer" else 1.5,
            "smoke_life_s": 2.8,
            "blast_dust_radius_m": 3.2 if prof["vclass"] == "towed_howitzer" else 1.8,
        }
    out["fx"] = fx

    # 5. Build ALL 9+ standardized physically-grounded animation clips
    heave = float(prof["heave_m"])
    roll = float(prof["roll_deg"])
    dive = float(prof["brake_dive_deg"])
    rock = float(prof["recoil_pitch_deg"])
    afreq = float(prof["ant_freq"])
    axles: list[str] = list(prof.get("axles", []))
    steer_axles: list[str] = list(prof.get("steer_axles", []))

    use_ant = has_ant
    use_muzzle = has_muzzle
    use_exhaust = has_exhaust
    use_smoke_cans = True
    has_turret = "turret_node" in prof
    has_cradle = "cradle_node" in prof
    has_barrel = "barrel_node" in prof
    has_atgm = "atgm_node" in prof

    clips: dict[str, Any] = {}

    # --- CLIP 1: drive (wheel spin / track_loop, startup black exhaust puff, road heave, wheel/track dust) ---
    drive_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.25, [0.0, -heave * 0.45, 0.0]],
            [0.60, [0.0, heave * 0.35, 0.0]], [0.95, [0.0, -heave * 0.30, 0.0]],
            [1.30, [0.0, heave * 0.25, 0.0]], [1.60, [0.0, 0.0, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.22, [-dive * 0.45, 0.0, 0.0]],  # rear squat on startup acceleration
            [0.65, [0.4, 0.0, 0.3]], [1.15, [-0.3, 0.0, -0.3]], [1.60, [0.0, 0.0, 0.0]],
        ]},
    ]
    for ax in axles:
        for side_s in ("l", "r"):
            drive_tracks.append({"kind": "keys", "node": f"wheel_{ax}_{side_s}", "channel": "joint", "keys": [
                [0.0, 0.0], [0.40, 90.0], [0.80, 180.0], [1.20, 270.0], [1.60, 360.0],
            ]})
    if prof.get("tracked"):
        drive_tracks.append({"kind": "track_loop", "side": "l", "steps": 6})
        drive_tracks.append({"kind": "track_loop", "side": "r", "steps": 6})
    if use_exhaust:
        drive_tracks.append({"kind": "keys", "node": "exhaust_puff", "channel": "s", "keys": [
            [0.0, 0.001], [0.05, 1.35], [0.35, 1.65], [0.65, 0.75], [0.90, 0.001], [1.60, 0.001],
        ]})
    if use_ant:
        drive_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.22, [-14.0, 0.0, 0.0]], [0.55, [-5.0, 0.0, 1.5]],
            [1.05, [-9.0, 0.0, -1.5]], [1.60, [0.0, 0.0, 0.0]],
        ]})
    clips["drive"] = {
        "duration": 1.6, "loop": True, "distance_m": round(prof["top_kmh"] / 3.6 * 0.45, 2),
        "tracks": drive_tracks,
        "events": [
            {"time": 0.02, "name": "engine_startup_black_smoke" if prof["exhaust_kind"] == "black_diesel_startup" else "engine_startup_smoke", "node": root},
            {"time": 0.15, "name": "wheel_dust_start", "node": root},
            {"time": 0.85, "name": "wheel_dust_pulse", "node": root},
        ],
    }

    # --- CLIP 2: turn (mandatory pre-turn speed reduction + front wheel steering + outward body roll + lateral antenna lean) ---
    turn_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]],
            [0.32, [dive * 0.55, 0.0, 0.0]],            # pre-turn braking pitch dive (mandatory slowdown!)
            [0.75, [dive * 0.20, 0.0, roll]],           # sustained cornering outward body roll
            [1.45, [0.0, 0.0, roll * 0.92]],
            [1.82, [-0.5, 0.0, -roll * 0.18]],          # suspension counter-rebound exiting turn
            [2.0, [0.0, 0.0, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.32, [0.0, -heave * 0.55, 0.0]],
            [1.10, [0.0, -heave * 0.35, 0.0]], [2.0, [0.0, 0.0, 0.0]],
        ]},
    ]
    for sax in steer_axles:
        for side_s in ("l", "r"):
            # Realistic Ackermann-like front wheel steering angle during cornering
            ang = 26.0 if side_s == "l" else 23.0
            turn_tracks.append({"kind": "keys", "node": f"hub_{sax}_{side_s}", "channel": "joint", "keys": [
                [0.0, 0.0], [0.35, ang * 0.65], [0.65, ang], [1.45, ang], [1.80, ang * 0.25], [2.0, 0.0],
            ]})
    for ax in axles:
        # Reduced wheel rotation speed during turn (outer wheel slightly faster than inner wheel)
        turn_tracks.append({"kind": "keys", "node": f"wheel_{ax}_r", "channel": "joint", "keys": [
            [0.0, 0.0], [0.40, 75.0], [1.20, 155.0], [2.0, 225.0],
        ]})
        turn_tracks.append({"kind": "keys", "node": f"wheel_{ax}_l", "channel": "joint", "keys": [
            [0.0, 0.0], [0.40, 60.0], [1.20, 120.0], [2.0, 175.0],
        ]})
    if prof.get("tracked"):
        turn_tracks.append({"kind": "track_loop", "side": "l", "steps": 6})
        turn_tracks.append({"kind": "track_loop", "side": "r", "steps": 6})
    if use_ant:
        turn_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.32, [10.0, 0.0, 0.0]],
            [0.85, [2.0, 0.0, roll * 2.4]], [1.55, [0.0, 0.0, roll * 1.8]],
            [1.85, [0.0, 0.0, -roll * 0.6]], [2.0, [0.0, 0.0, 0.0]],
        ]})
    clips["turn"] = {
        "duration": 2.0, "loop": True,
        "tracks": turn_tracks,
        "events": [
            {"time": 0.05, "name": "corner_slowdown", "node": root, "target_kmh": prof["corner_max_kmh"]},
            {"time": 0.50, "name": "wheel_dust_turn_skid", "node": root},
        ],
    }

    # --- CLIP 3: brake (hard stop pitch dive + wheel deceleration to lock-up + suspension rebound + forward whip-antenna lash) ---
    brake_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]],
            [0.24, [dive, 0.0, 0.0]],                   # deep nose dive under braking
            [0.52, [dive * 0.85, 0.0, 0.0]],
            [0.78, [-dive * 0.32, 0.0, 0.0]],           # spring rebound
            [1.06, [dive * 0.14, 0.0, 0.0]],
            [1.40, [0.0, 0.0, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.28, [0.0, -heave * 0.85, 0.0]],
            [0.78, [0.0, heave * 0.25, 0.0]], [1.40, [0.0, 0.0, 0.0]],
        ]},
    ]
    for ax in axles:
        for side_s in ("l", "r"):
            brake_tracks.append({"kind": "keys", "node": f"wheel_{ax}_{side_s}", "channel": "joint", "keys": [
                [0.0, 0.0], [0.24, 115.0], [0.52, 155.0], [0.78, 160.0], [1.40, 160.0],
            ]})
    if use_ant:
        brake_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot",
                             "keys": _damped_wave(0.10, 1.40, 20.0, afreq, 2.2, steps=16, axis=0)})
    clips["brake"] = {
        "duration": 1.4, "loop": False,
        "tracks": brake_tracks,
        "events": [
            {"time": 0.08, "name": "brake_dust_burst", "node": root},
            {"time": 0.52, "name": "suspension_rebound", "node": root},
        ],
    }

    # --- CLIP 4: fire (barrel recoil + damped hull rocking after shot + whip-antenna recoil sway + flash/smoke) ---
    fire_dur = 2.0
    fire_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot",
         "keys": _damped_wave(0.03, fire_dur, -rock, 1.45, 2.1, steps=18, axis=0)},
        {"kind": "keys", "node": root, "channel": "t",
         "keys": _damped_heave(0.03, fire_dur, heave * 0.75, 1.45, 2.2, steps=14)},
    ]
    if has_barrel:
        is_howitzer = prof["vclass"] == "towed_howitzer"
        fire_tracks.append({
            "kind": "recoil", "node": prof["barrel_node"],
            "distance": float(prof["recoil_dist"]), "shots": 1, "period": fire_dur,
            "back_s": 0.045, "return_s": 0.65 if is_howitzer else 0.42,
        })
    elif prof["vclass"] == "towed_aa" and has_cradle:
        # Rapid 4-round ZU-23-2 burst kick
        fire_tracks.append({
            "kind": "keys", "node": "gun_cradle", "channel": "t", "keys": [
                [0.0, [0, 0, 0]], [0.04, [0, 0, -0.10]], [0.14, [0, 0, 0]],
                [0.24, [0, 0, -0.10]], [0.34, [0, 0, 0]],
                [0.44, [0, 0, -0.10]], [0.54, [0, 0, 0]],
                [0.64, [0, 0, -0.10]], [0.80, [0, 0, 0]], [fire_dur, [0, 0, 0]],
            ],
        })
    if use_muzzle:
        fire_tracks.append({"kind": "keys", "node": "muzzle_flash", "channel": "s", "keys": [
            [0.0, 0.001], [0.005, 1.25], [0.075, 1.0], [0.095, 0.001], [fire_dur, 0.001],
        ]})
    if use_ant:
        # Authentic violent whip-antenna oscillation right after main gun discharge!
        fire_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot",
                            "keys": _damped_wave(0.04, fire_dur, -24.0 if rock > 2.5 else -12.0, afreq, 1.6, steps=20, axis=0)})
    clips["fire"] = {
        "duration": fire_dur, "loop": False,
        "tracks": fire_tracks,
        "events": [
            {"time": 0.01, "name": "muzzle_flash", "node": "muzzle_flash" if use_muzzle else root},
            {"time": 0.03, "name": "muzzle_smoke_plume", "node": "muzzle_flash" if use_muzzle else root},
            {"time": 0.05, "name": "blast_ground_dust", "node": root},
        ],
    }

    # --- CLIP 5: turret_rotate (azimuth traverse + gun elevation sweep) ---
    tur_tracks: list[dict] = []
    if has_turret:
        tur_tracks.append({"kind": "keys", "node": prof["turret_node"], "channel": "joint", "keys": [
            [0.0, 0.0], [1.5, 45.0], [4.5, -45.0], [6.0, 0.0],
        ]})
    else:
        tur_tracks.append({"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [3.0, [0.0, 6.0, 0.0]], [6.0, [0.0, 0.0, 0.0]],
        ]})
    if has_cradle:
        hi_el = 52.0 if prof["vclass"] == "towed_aa" else 28.0 if prof["vclass"] == "towed_howitzer" else 16.0
        tur_tracks.append({"kind": "keys", "node": prof["cradle_node"], "channel": "joint", "keys": [
            [0.0, 2.0], [1.5, hi_el * 0.6], [3.0, 2.0], [4.5, hi_el], [6.0, 2.0],
        ]})
    clips["turret_rotate"] = {
        "duration": 6.0, "loop": True,
        "tracks": tur_tracks,
        "events": [{"time": 0.0, "name": "turret_traverse_motor", "node": prof.get("turret_node") or root}],
    }

    # --- CLIP 6: smoke_grenade (ballistic launch of smoke canisters + smoke screen bloom) ---
    sm_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot",
         "keys": _damped_wave(0.05, 1.8, -0.9, 2.2, 3.0, steps=10, axis=0)},
    ]
    if use_smoke_cans:
        sm_tracks.append({"kind": "ballistic", "node": "smoke_can_l", "dir": [0.42, 0.62, 0.72], "speed": 14.0, "life_s": 1.0, "delay": 0.05, "steps": 12})
        sm_tracks.append({"kind": "ballistic", "node": "smoke_can_r", "dir": [-0.42, 0.62, 0.72], "speed": 14.0, "life_s": 1.0, "delay": 0.16, "steps": 12})
    if use_ant:
        sm_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot",
                          "keys": _damped_wave(0.06, 1.8, -10.0, afreq, 2.2, steps=12, axis=0)})
    clips["smoke_grenade"] = {
        "duration": 1.8, "loop": False,
        "tracks": sm_tracks,
        "events": [
            {"time": 0.05, "name": "smoke_launcher_pop_l", "node": root},
            {"time": 0.16, "name": "smoke_launcher_pop_r", "node": root},
            {"time": 1.05, "name": "smoke_screen_bloom_l", "node": root},
            {"time": 1.16, "name": "smoke_screen_bloom_r", "node": root},
        ],
    }

    # --- CLIP 7: hit (sharp kinetic impact jolt + damped chassis shudder + antenna whip) ---
    hit_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot",
         "keys": _damped_wave(0.01, 1.0, roll * 0.85, 3.8, 3.6, steps=14, axis=2)},
        {"kind": "keys", "node": root, "channel": "t",
         "keys": _damped_heave(0.01, 1.0, heave * 0.65, 3.5, 4.0, steps=10)},
    ]
    if use_ant:
        hit_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot",
                           "keys": _damped_wave(0.02, 1.0, 26.0, afreq * 1.15, 2.0, steps=14, axis=2)})
    clips["hit"] = {
        "duration": 1.0, "loop": False,
        "tracks": hit_tracks,
        "events": [
            {"time": 0.01, "name": "hit_sparks", "node": root},
            {"time": 0.03, "name": "hit_dust_cloud", "node": root},
        ],
    }

    # --- CLIP 8: damage (permanent damaged list/droop + misfire tremor + dark engine smoke) ---
    dmg_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, -0.05, 0.0]], [0.8, [0.0, -0.058, 0.0]], [1.6, [0.0, -0.05, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [1.8, 0.0, 3.6]], [0.45, [2.2, 0.0, 3.9]], [0.90, [1.6, 0.0, 3.5]], [1.6, [1.8, 0.0, 3.6]],
        ]},
    ]
    if use_exhaust:
        dmg_tracks.append({"kind": "keys", "node": "exhaust_puff", "channel": "s", "keys": [
            [0.0, 0.9], [0.5, 1.4], [1.1, 0.8], [1.6, 0.9],
        ]})
    clips["damage"] = {
        "duration": 1.6, "loop": True,
        "tracks": dmg_tracks,
        "events": [
            {"time": 0.0, "name": "engine_damage_dark_smoke", "node": root},
            {"time": 0.45, "name": "damage_electrical_sparks", "node": root},
        ],
    }

    # --- CLIP 9: destroy (catastrophic blast heave, suspension collapse, turret/top tilt, fire & black smoke) ---
    des_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.14, [0.0, 0.18, -0.08]],
            [0.42, [0.0, -0.14, -0.05]], [0.68, [0.0, -0.10, -0.05]], [1.80, [0.0, -0.13, -0.05]],
        ]},
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.16, [-6.5, 2.0, 5.5]],
            [0.48, [3.2, 3.0, 8.5]], [0.85, [2.2, 3.0, 7.2]], [1.80, [2.5, 3.0, 7.6]],
        ]},
    ]
    if has_turret:
        des_tracks.append({"kind": "keys", "node": prof["turret_node"], "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.22, [0.18, 0.52, -0.12]], [0.58, [0.34, 0.04, -0.18]], [1.80, [0.34, 0.04, -0.18]],
        ]})
        des_tracks.append({"kind": "keys", "node": prof["turret_node"], "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.25, [14.0, 28.0, -18.0]], [0.60, [18.0, 34.0, -24.0]], [1.80, [18.0, 34.0, -24.0]],
        ]})
    if use_ant:
        des_tracks.append({"kind": "keys", "node": "whip_antenna", "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.20, [-38.0, 0.0, 24.0]], [0.55, [-62.0, 0.0, 35.0]], [1.80, [-62.0, 0.0, 35.0]],
        ]})
    clips["destroy"] = {
        "duration": 1.8, "loop": False,
        "tracks": des_tracks,
        "events": [
            {"time": 0.02, "name": "destruction_explosion", "node": root},
            {"time": 0.12, "name": "wreck_fire_ignite", "node": root},
            {"time": 0.25, "name": "wreck_black_smoke_column", "node": root},
        ],
    }

    # Bonus: 9M14 Malyutka ATGM guided launch on BMD-1 / BMD-1K
    if has_atgm:
        clips["fire_atgm"] = {
            "duration": 3.2, "loop": False,
            "tracks": [
                {"kind": "flight", "node": prof["atgm_node"], "dir": [0, 0.08, 1], "delay": 0.15,
                 "accel": 140.0, "speed_max": 120.0, "life_s": 2.4, "arc": [0, -1.5, 0], "steps": 16},
                {"kind": "keys", "node": root, "channel": "rot",
                 "keys": _damped_wave(0.15, 1.8, -1.6, 1.8, 2.5, steps=12, axis=0)},
            ],
            "events": [
                {"time": 0.15, "name": "atgm_booster_ignite", "node": prof["atgm_node"]},
                {"time": 0.18, "name": "atgm_backblast_smoke", "node": prof.get("turret_node") or root},
            ],
        }

    out["clips"] = clips

