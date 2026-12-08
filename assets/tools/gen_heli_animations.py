"""Alpenfront 1985 — Realistic Physics-Driven Helicopter Animations & FX (Kuźnia Pojazdów).

Generates articulated rotor spin joints, independent chin/door rotary cannon turrets
(yaw + pitch + spinning Gatling barrels), physically-simulated rockets (straight forward
booster burn -> ballistic gravity coast after burnout) and guided ATGMs (straight booster
burn -> active off-axis steering toward target), plus 16-17 glTF 2.0 animation clips for
ALL 9 helicopters (USA & USSR):
  1.  takeoff         — rotor spool-up, ground-effect wobble, collective lift, downwash dust
  2.  landing         — flare pitch-up, descent, touchdown compress, downwash dust, spool-down
  3.  fly_forward     — nose-down cyclic tilt, high-RPM rotor spin, airframe vibration
  4.  fly_sideways    — lateral cyclic roll bank, trim yaw, rotor spin
  5.  fly_backward    — nose-up cyclic pitch, tail-low backing, rotor spin
  6.  climb           — collective heave up, torque yaw kick + tail-rotor compensation
  7.  descend         — collective drop, slight flare, subtle vortex-ring-state buffeting
  8.  turn            — coordinated banked turn (roll + yaw + slight pitch)
  9.  turret_track    — independent chin/door gun azimuth & elevation target tracking
  10. fire_cannon     — independent turret slew off-axis toward target + Gatling barrel spin + burst flash/recoil
  11. fire_rocket     — 2-phase rocket physics: straight forward while booster burns -> ballistic parabola after burnout
  12. hit             — asymmetric impact knock (roll + yaw), rotor shudder, sparks/debris
  13. damage          — damaged sputter tremor + dark turbine smoke pulse
  14. damaged_flight  — crooked crabbing flight (yaw crab + wing-low roll + erratic bob + smoke trail)
  15. falling         — tail-rotor-loss death spiral (accelerating yaw spin + nose-down dive + fire trail)
  16. destroy         — mid-air explosion jolt, rotor snap tilt, fireball & debris
  17. crash           — nose-first ground impact, bounce & roll onto side, snapped rotor, dust + wreck fire
  (+ fire_atgm on us_ah1s [BGM-71 TOW] & su_mi24 [9M17/9M114] — booster burn -> active guided steering curve)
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


def _ballistic_boost_coast_tracks(
    node: str,
    flame_node: str,
    delay: float,
    burn_s: float,
    coast_s: float,
    duration: float,
    v0: float = 12.0,
    accel: float = 72.0,
    gravity: float = 9.81,
    steps_burn: int = 8,
    steps_coast: int = 12,
) -> list[dict]:
    """True 2-phase unguided rocket trajectory:
    Phase 1 (booster burning): strictly straight forward (+Z) with high acceleration + bright flame.
    Phase 2 (after burnout): flame cuts off, pure ballistic parabolic gravity drop with nose pitch tracking velocity!
    """
    t_keys: list[list[Any]] = [[0.0, [0.0, 0.0, 0.0]], [round(delay, 4), [0.0, 0.0, 0.0]]]
    r_keys: list[list[Any]] = [[0.0, [0.0, 0.0, 0.0]], [round(delay, 4), [0.0, 0.0, 0.0]]]
    s_keys: list[list[Any]] = [[0.0, 0.001], [round(delay, 4), 0.001], [round(delay + 0.01, 4), 1.0]]
    f_keys: list[list[Any]] = [[0.0, 0.001], [round(delay, 4), 0.001], [round(delay + 0.01, 4), 1.35]]

    # Phase 1: Straight forward booster burn (zero drop while thrust dominates along rail)
    for i in range(1, steps_burn + 1):
        dt = burn_s * i / steps_burn
        t = delay + dt
        z = v0 * dt + 0.5 * accel * dt * dt
        t_keys.append([round(t, 4), [0.0, 0.0, round(z, 3)]])
        r_keys.append([round(t, 4), [0.0, 0.0, 0.0]])

    z_burn = v0 * burn_s + 0.5 * accel * burn_s * burn_s
    v_burn = v0 + accel * burn_s
    t_burn_end = delay + burn_s

    # Booster burnout -> flame extinguishes!
    f_keys.append([round(t_burn_end, 4), 1.15])
    f_keys.append([round(t_burn_end + 0.04, 4), 0.001])
    f_keys.append([round(duration, 4), 0.001])

    # Phase 2: Ballistic coast under gravity (with mild aerodynamic drag)
    drag = 0.18
    for i in range(1, steps_coast + 1):
        dt = coast_s * i / steps_coast
        t = t_burn_end + dt
        vz = v_burn * math.exp(-drag * dt)
        z = z_burn + (v_burn / drag) * (1.0 - math.exp(-drag * dt))
        y = -0.5 * gravity * dt * dt
        vy = -gravity * dt
        pitch_deg = math.degrees(math.atan2(-vy, max(vz, 1.0)))
        t_keys.append([round(t, 4), [0.0, round(y, 3), round(z, 3)]])
        r_keys.append([round(t, 4), [round(pitch_deg, 2), 0.0, 0.0]])

    t_end = t_burn_end + coast_s
    s_keys.append([round(t_end, 4), 1.0])
    s_keys.append([round(min(t_end + 0.02, duration), 4), 0.001])
    s_keys.append([round(duration, 4), 0.001])
    if t_end < duration:
        t_keys.append([round(duration, 4), t_keys[-1][1]])
        r_keys.append([round(duration, 4), r_keys[-1][1]])

    return [
        {"kind": "keys", "node": node, "channel": "t", "keys": t_keys},
        {"kind": "keys", "node": node, "channel": "rot", "keys": r_keys},
        {"kind": "keys", "node": node, "channel": "s", "keys": s_keys},
        {"kind": "keys", "node": flame_node, "channel": "s", "keys": f_keys},
    ]


def _guided_atgm_tracks(
    node: str,
    flame_node: str,
    delay: float,
    burn_s: float,
    guide_s: float,
    duration: float,
    target_dx: float,
    target_dy: float,
    v0: float = 10.0,
    accel: float = 54.0,
    steps_burn: int = 8,
    steps_guide: int = 16,
) -> list[dict]:
    """True 2-phase guided ATGM trajectory (BGM-71 TOW / 9M17 Falanga / 9M114 Shturm):
    Phase 1 (booster burn): flies strictly straight forward (+Z) until clear of airframe & at control speed.
    Phase 2 (sustainer + active guidance): smoothly curves in X & Y onto off-axis target with nose aligned to velocity!
    """
    t_keys: list[list[Any]] = [[0.0, [0.0, 0.0, 0.0]], [round(delay, 4), [0.0, 0.0, 0.0]]]
    r_keys: list[list[Any]] = [[0.0, [0.0, 0.0, 0.0]], [round(delay, 4), [0.0, 0.0, 0.0]]]
    s_keys: list[list[Any]] = [[0.0, 0.001], [round(delay, 4), 0.001], [round(delay + 0.01, 4), 1.0]]
    f_keys: list[list[Any]] = [[0.0, 0.001], [round(delay, 4), 0.001], [round(delay + 0.01, 4), 1.40]]

    # Phase 1: Straight forward booster burn
    for i in range(1, steps_burn + 1):
        dt = burn_s * i / steps_burn
        t = delay + dt
        z = v0 * dt + 0.5 * accel * dt * dt
        t_keys.append([round(t, 4), [0.0, 0.0, round(z, 3)]])
        r_keys.append([round(t, 4), [0.0, 0.0, 0.0]])

    z_b = v0 * burn_s + 0.5 * accel * burn_s * burn_s
    v_cruise = v0 + accel * burn_s
    t_b = delay + burn_s

    # Transition from bright booster to steady sustainer flame
    f_keys.append([round(t_b, 4), 1.30])
    f_keys.append([round(t_b + 0.06, 4), 0.80])

    # Phase 2: Active proportional guidance steering toward off-axis target (smoothstep S-curve)
    prev_p = (0.0, 0.0, z_b)
    for i in range(1, steps_guide + 1):
        u = i / steps_guide
        dt = guide_s * u
        t = t_b + dt
        # Smooth cubic guidance capture onto target_dx, target_dy
        s_lat = u * u * (3.0 - 2.0 * u)
        x = target_dx * s_lat
        y = target_dy * (u * u * (2.5 - 1.5 * u))
        z = z_b + v_cruise * dt
        dx = x - prev_p[0]
        dy = y - prev_p[1]
        dz = max(z - prev_p[2], 0.05)
        yaw_deg = math.degrees(math.atan2(dx, dz))
        pitch_deg = math.degrees(math.atan2(-dy, math.hypot(dx, dz)))
        t_keys.append([round(t, 4), [round(x, 3), round(y, 3), round(z, 3)]])
        r_keys.append([round(t, 4), [round(pitch_deg, 2), round(yaw_deg, 2), 0.0]])
        prev_p = (x, y, z)

    t_end = t_b + guide_s
    f_keys.append([round(t_end, 4), 0.75])
    f_keys.append([round(min(t_end + 0.02, duration), 4), 0.001])
    f_keys.append([round(duration, 4), 0.001])
    s_keys.append([round(t_end, 4), 1.0])
    s_keys.append([round(min(t_end + 0.02, duration), 4), 0.001])
    s_keys.append([round(duration, 4), 0.001])
    if t_end < duration:
        t_keys.append([round(duration, 4), t_keys[-1][1]])
        r_keys.append([round(duration, 4), r_keys[-1][1]])

    return [
        {"kind": "keys", "node": node, "channel": "t", "keys": t_keys},
        {"kind": "keys", "node": node, "channel": "rot", "keys": r_keys},
        {"kind": "keys", "node": node, "channel": "s", "keys": s_keys},
        {"kind": "keys", "node": flame_node, "channel": "s", "keys": f_keys},
    ]


# Real-world 1985 aerodynamic & weapon profiles for all 9 helicopters
HELI_PROFILES: dict[str, dict[str, Any]] = {
    "us_uh60": {
        "hclass": "utility_assault", "cruise_kmh": 280, "fwd_pitch_deg": 10.5, "back_pitch_deg": -10.5,
        "side_roll_deg": 15.0, "turn_roll_deg": 24.0, "hover_wobble": 1.2,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.2)],
        "exhaust_pos": [0.80, 2.96, -1.85],
        "turret": {
            "kind": "door_gun", "pos": [1.18, 1.82, 2.10], "yaw_range": [-65.0, 65.0], "pitch_range": [-45.0, 20.0],
            "barrels": 1, "barrel_len": 0.85, "barrel_r": 0.026, "strip_parts": (),
        },
        "rockets": None, "atgm": None,
    },
    "us_uh60_c2": {
        "hclass": "utility_c2", "cruise_kmh": 270, "fwd_pitch_deg": 10.0, "back_pitch_deg": -10.0,
        "side_roll_deg": 14.0, "turn_roll_deg": 22.0, "hover_wobble": 1.1,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.2)],
        "exhaust_pos": [0.80, 2.96, -1.85],
        "turret": {"kind": "door_gun", "inherited": True},
        "rockets": None, "atgm": None,
    },
    "us_uh60_med": {
        "hclass": "utility_medevac", "cruise_kmh": 270, "fwd_pitch_deg": 9.5, "back_pitch_deg": -9.5,
        "side_roll_deg": 13.5, "turn_roll_deg": 20.0, "hover_wobble": 1.0,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.2)],
        "exhaust_pos": [0.80, 2.96, -1.85],
        "turret": {"kind": "door_gun", "inherited": True},
        "rockets": None, "atgm": None,
    },
    "us_ch47c": {
        "hclass": "heavy_tandem", "cruise_kmh": 290, "fwd_pitch_deg": 8.0, "back_pitch_deg": -8.5,
        "side_roll_deg": 11.5, "turn_roll_deg": 18.0, "hover_wobble": 0.9,
        # Counter-rotating tandem rotors! Front CCW (+1), Rear CW (-1)
        "rotors": [("rotor_front", "y", 1.0), ("rotor_rear", "y", -1.0)],
        "exhaust_pos": [1.38, 3.08, -7.05],
        "turret": {
            "kind": "door_gun", "pos": [1.46, 2.05, 3.20], "yaw_range": [-60.0, 60.0], "pitch_range": [-45.0, 20.0],
            "barrels": 1, "barrel_len": 0.85, "barrel_r": 0.026, "strip_parts": (),
        },
        "rockets": None, "atgm": None,
    },
    "us_ah1s": {
        "hclass": "attack_gunship", "cruise_kmh": 275, "fwd_pitch_deg": 14.0, "back_pitch_deg": -12.5,
        "side_roll_deg": 18.5, "turn_roll_deg": 32.0, "hover_wobble": 1.4,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.4)],
        "exhaust_pos": [0.0, 2.28, -1.65],
        # Independent M197 20mm 3-barrel Gatling chin turret!
        "turret": {
            "kind": "chin_gatling", "pos": [0.0, 0.90, 5.10], "yaw_range": [-110.0, 110.0], "pitch_range": [-50.0, 18.0],
            "barrels": 3, "barrel_len": 1.25, "barrel_r": 0.022, "strip_parts": ("chin_turret", "m197_cannon"),
        },
        # Hydra 70mm unguided rockets (straight booster burn -> ballistic parabola)
        "rockets": {"pos_l": [1.02, 1.24, 2.15], "pos_r": [-1.02, 1.24, 2.15], "burn_s": 0.52, "coast_s": 1.45, "caliber_m": 0.070},
        # BGM-71 TOW guided anti-tank missiles (straight booster -> active off-axis steering)
        "atgm": {"pos_l": [1.46, 1.24, 2.25], "pos_r": [-1.46, 1.24, 2.25], "burn_s": 0.42, "guide_s": 1.95, "caliber_m": 0.152},
    },
    "us_oh58a": {
        "hclass": "light_scout", "cruise_kmh": 222, "fwd_pitch_deg": 12.5, "back_pitch_deg": -12.0,
        "side_roll_deg": 19.0, "turn_roll_deg": 34.0, "hover_wobble": 1.6,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.6)],
        "exhaust_pos": [0.0, 2.02, -0.55],
        "turret": {
            "kind": "door_gun", "pos": [-0.82, 1.22, 1.55], "yaw_range": [-55.0, 55.0], "pitch_range": [-40.0, 15.0],
            "barrels": 1, "barrel_len": 0.78, "barrel_r": 0.022, "strip_parts": (),
        },
        "rockets": None, "atgm": None,
    },
    "su_mi8": {
        "hclass": "assault_transport", "cruise_kmh": 250, "fwd_pitch_deg": 9.5, "back_pitch_deg": -9.5,
        "side_roll_deg": 13.5, "turn_roll_deg": 22.0, "hover_wobble": 1.1,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.1)],
        "exhaust_pos": [0.64, 3.36, -0.15],
        "turret": {
            "kind": "nose_gun", "pos": [0.0, 1.42, 7.60], "yaw_range": [-45.0, 45.0], "pitch_range": [-40.0, 15.0],
            "barrels": 1, "barrel_len": 0.90, "barrel_r": 0.024, "strip_parts": (),
        },
        # UB-32 S-5 57mm unguided rockets
        "rockets": {"pos_l": [1.88, 1.55, 2.45], "pos_r": [-1.88, 1.55, 2.45], "burn_s": 0.50, "coast_s": 1.45, "caliber_m": 0.057},
        "atgm": None,
    },
    "su_mi8_med": {
        "hclass": "utility_medevac", "cruise_kmh": 245, "fwd_pitch_deg": 9.0, "back_pitch_deg": -9.0,
        "side_roll_deg": 12.5, "turn_roll_deg": 20.0, "hover_wobble": 1.0,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.1)],
        "exhaust_pos": [0.64, 3.36, -0.15],
        "turret": {"kind": "nose_gun", "inherited": True},
        "rockets": {"inherited": True, "burn_s": 0.50, "coast_s": 1.45, "caliber_m": 0.057},
        "atgm": None,
    },
    "su_mi24": {
        "hclass": "heavy_gunship", "cruise_kmh": 310, "fwd_pitch_deg": 14.5, "back_pitch_deg": -11.5,
        "side_roll_deg": 17.5, "turn_roll_deg": 30.0, "hover_wobble": 1.3,
        "rotors": [("rotor_main", "y", 1.0), ("rotor_tail", "x", 2.3)],
        "exhaust_pos": [0.76, 3.14, -0.45],
        # Independent YakB-12.7 4-barrel Gatling chin turret!
        "turret": {
            "kind": "chin_gatling", "pos": [0.0, 1.06, 7.10], "yaw_range": [-60.0, 60.0], "pitch_range": [-45.0, 15.0],
            "barrels": 4, "barrel_len": 1.20, "barrel_r": 0.019, "strip_parts": ("yakb_turret", "yakb_barrel"),
        },
        # UB-32 / B-8V20 unguided rockets
        "rockets": {"pos_l": [1.62, 1.82, 2.52], "pos_r": [-1.62, 1.82, 2.52], "burn_s": 0.55, "coast_s": 1.50, "caliber_m": 0.080},
        # 9M17 Falanga / 9M114 Shturm guided ATGM
        "atgm": {"pos_l": [3.26, 1.78, 2.05], "pos_r": [-3.26, 1.78, 2.05], "burn_s": 0.45, "guide_s": 2.05, "caliber_m": 0.130},
    },
}


def _rotor_spin_tracks(rotors: list[tuple[str, str, float]], duration: float, revs: float) -> list[dict]:
    """Generate smooth continuous rotor spin tracks (0 -> 360*revs deg) for all rotors."""
    tracks: list[dict] = []
    steps = max(4, int(round(revs * 4)))
    for rname, _axis, mult in rotors:
        deg_total = 360.0 * revs * mult
        keys = [[round(duration * i / steps, 4), round(deg_total * i / steps, 2)] for i in range(steps + 1)]
        tracks.append({"kind": "keys", "node": rname, "channel": "joint", "keys": keys})
    return tracks


def attach_helicopter_animations(name: str, out: dict) -> None:
    """Attach rotor spin joints, independent rotary gun turret, physical rockets/ATGMs, FX & 16-17 clips."""
    prof = HELI_PROFILES.get(name)
    if prof is None:
        return

    root = "hull"
    parent_id = out.get("extends")
    is_local_variant = parent_id in HELI_PROFILES
    nodes: list[dict] = list(out.get("nodes", []))
    existing_names = {n.get("name") for n in nodes}

    def _add_node(node_dict: dict) -> None:
        if node_dict["name"] not in existing_names:
            nodes.append(node_dict)
            existing_names.add(node_dict["name"])

    # 1. Attach spin joints to main / tail / tandem rotors on base recipes
    rotor_axis_map = {rname: raxis for rname, raxis, _ in prof["rotors"]}
    for n in nodes:
        nm = n.get("name")
        if nm in rotor_axis_map:
            n.setdefault("joint", {"kind": "spin", "axis": rotor_axis_map[nm]})

    # 2. Independent articulated chin rotary cannon turret (AH-1S M197 / Mi-24 YakB-12.7) or pintle/nose gun
    tur = prof["turret"]
    has_gatling = tur.get("kind") == "chin_gatling"
    if not is_local_variant and not tur.get("inherited"):
        strip_parts = set(tur.get("strip_parts", ()))
        if strip_parts:
            for n in nodes:
                if n.get("name") == root and isinstance(n.get("parts"), list):
                    n["parts"] = [p for p in n["parts"] if p.get("part") not in strip_parts]

        tx, ty, tz = tur["pos"]
        blen = float(tur["barrel_len"])
        br = float(tur["barrel_r"])
        n_barrels = int(tur["barrels"])

        # Yaw azimuth turret base (independent of helicopter fuselage heading!)
        _add_node({
            "name": "chin_turret",
            "parent": root,
            "pos": [tx, ty, tz],
            "joint": {"kind": "yaw", "axis": "y", "range": list(tur["yaw_range"])},
            "parts": [
                {"cyl": {"r": 0.20 if has_gatling else 0.08, "len": 0.30 if has_gatling else 0.16, "axis": "y", "seg": 16},
                 "at": [0.0, 0.0, 0.0], "mat": "alpen_gunmetal_worn", "part": "turret_housing"},
            ],
        })
        # Pitch elevation gun cradle (independent of fuselage pitch!)
        _add_node({
            "name": "chin_gun",
            "parent": "chin_turret",
            "pos": [0.0, -0.05, 0.12],
            "joint": {"kind": "pitch", "axis": "x", "range": list(tur["pitch_range"])},
            "parts": [
                {"box": [0.16 if has_gatling else 0.09, 0.14 if has_gatling else 0.09, 0.32],
                 "at": [0.0, 0.0, 0.08], "mat": "alpen_gunmetal_worn", "part": "gun_receiver"},
            ],
        })
        # Spinning Gatling barrel cluster (3-barrel M197 / 4-barrel YakB-12.7) or single barrel
        barrel_parts: list[dict] = []
        if n_barrels > 1:
            ring_r = br * 1.9
            for bi in range(n_barrels):
                ang = 2.0 * math.pi * bi / n_barrels
                bx = round(ring_r * math.cos(ang), 4)
                by = round(ring_r * math.sin(ang), 4)
                barrel_parts.append({
                    "cyl": {"r": br, "len": blen, "axis": "z", "seg": 10},
                    "at": [bx, by, blen * 0.5 + 0.15], "mat": "alpen_gunmetal_worn", "part": f"gatling_b{bi}",
                })
            # Barrel clamp ring near muzzle
            barrel_parts.append({
                "cyl": {"r": ring_r + br * 1.25, "len": 0.08, "axis": "z", "seg": 14},
                "at": [0.0, 0.0, blen * 0.85 + 0.15], "mat": "alpen_gunmetal_worn", "part": "barrel_clamp",
            })
        else:
            barrel_parts.append({
                "cyl": {"r": br, "len": blen, "axis": "z", "seg": 10},
                "at": [0.0, 0.0, blen * 0.5 + 0.12], "mat": "alpen_gunmetal_worn", "part": "gun_barrel",
            })
        _add_node({
            "name": "gun_barrels",
            "parent": "chin_gun",
            "pos": [0.0, 0.0, 0.0],
            "joint": {"kind": "spin", "axis": "z"},
            "parts": barrel_parts,
        })
        # Hidden cannon muzzle flash attached to independent chin_gun!
        _add_node({
            "name": "muzzle_flash",
            "parent": "chin_gun",
            "pos": [0.0, 0.0, blen + 0.22],
            "hidden": True,
            "semantic": "fx",
            "parts": [
                {"lathe": [[0.0, 0.0], [0.14, 0.12], [0.24, 0.34], [0.08, 0.68], [0.0, 0.82]],
                 "seg": 12, "axis": "z", "mat": "flame", "part": "muzzle_flash"},
            ],
        })

    # 3. Physically-simulated Unguided Rockets (straight booster -> ballistic gravity drop)
    has_rockets = prof["rockets"] is not None
    if has_rockets and not is_local_variant:
        rk = prof["rockets"]
        for side_s, key in (("l", "pos_l"), ("r", "pos_r")):
            rx, ry, rz = rk[key]
            _add_node({
                "name": f"rocket_{side_s}",
                "parent": root,
                "pos": [rx, ry, rz],
                "hidden": True,
                "semantic": "munition",
                "parts": [
                    {"lathe": [[0.0, -0.55], [0.045, -0.55], [0.045, 0.32], [0.015, 0.55], [0.0, 0.60]],
                     "seg": 12, "axis": "z", "mat": "alpen_gunmetal_worn", "part": "rocket_body"},
                ],
            })
            _add_node({
                "name": f"rocket_flame_{side_s}",
                "parent": f"rocket_{side_s}",
                "pos": [0.0, 0.0, -0.58],
                "hidden": True,
                "semantic": "fx",
                "parts": [
                    {"lathe": [[0.0, 0.0], [0.09, -0.18], [0.14, -0.55], [0.05, -1.05], [0.0, -1.25]],
                     "seg": 10, "axis": "z", "mat": "flame", "part": "rocket_flame"},
                ],
            })

    # 4. Physically-simulated Guided ATGMs (straight booster -> active guided steering curve)
    has_atgm = prof["atgm"] is not None
    if has_atgm and not is_local_variant:
        ag = prof["atgm"]
        for side_s, key in (("l", "pos_l"), ("r", "pos_r")):
            ax, ay, az = ag[key]
            _add_node({
                "name": f"atgm_{side_s}",
                "parent": root,
                "pos": [ax, ay, az],
                "hidden": True,
                "semantic": "munition",
                "parts": [
                    {"lathe": [[0.0, -0.68], [0.075, -0.68], [0.075, 0.38], [0.025, 0.68], [0.0, 0.74]],
                     "seg": 14, "axis": "z", "mat": "alpen_us_carc_green" if name.startswith("us_") else "alpen_su_4bo_green", "part": "atgm_body"},
                ],
            })
            _add_node({
                "name": f"atgm_flame_{side_s}",
                "parent": f"atgm_{side_s}",
                "pos": [0.0, 0.0, -0.72],
                "hidden": True,
                "semantic": "fx",
                "parts": [
                    {"lathe": [[0.0, 0.0], [0.11, -0.22], [0.16, -0.65], [0.06, -1.25], [0.0, -1.45]],
                     "seg": 10, "axis": "z", "mat": "flame", "part": "atgm_flame"},
                ],
            })

    # 5. Hidden dark turbine damage smoke puff (active in damage, damaged_flight, falling, crash)
    if not is_local_variant:
        ex, ey, ez = prof["exhaust_pos"]
        _add_node({
            "name": "damage_smoke_puff",
            "parent": root,
            "pos": [ex, ey, ez],
            "hidden": True,
            "semantic": "fx",
            "parts": [
                {"lathe": [[0.0, 0.0], [0.22, -0.18], [0.38, -0.58], [0.28, -1.10], [0.0, -1.35]],
                 "seg": 12, "axis": "z", "mat": [26, 26, 30], "part": "damage_smoke_puff"},
            ],
        })

    if nodes:
        out["nodes"] = nodes

    # 6. Rich FX & Flight/Weapon Ballistics metadata for Godot 4.x runtime
    fx: dict[str, Any] = {
        "flight_dynamics": {
            "hclass": prof["hclass"],
            "cruise_speed_kmh": prof["cruise_kmh"],
            "forward_pitch_deg": prof["fwd_pitch_deg"],
            "backward_pitch_deg": prof["back_pitch_deg"],
            "sideways_roll_deg": prof["side_roll_deg"],
            "max_turn_bank_deg": prof["turn_roll_deg"],
            "tandem_rotors": len(prof["rotors"]) == 2 and prof["rotors"][1][1] == "y",
        },
        "weapon_ballistics": {
            "cannon": {
                "independent_turret": True,
                "turret_node": "chin_turret",
                "gun_node": "chin_gun",
                "barrels_node": "gun_barrels",
                "yaw_range_deg": tur.get("yaw_range", [-60.0, 60.0]),
                "pitch_range_deg": tur.get("pitch_range", [-45.0, 15.0]),
                "rotary_gatling": has_gatling,
            },
            "unguided_rocket": {
                "enabled": has_rockets,
                "guided": False,
                "booster_burn_s": prof["rockets"]["burn_s"] if has_rockets else 0.0,
                "forward_boost_accel_m_s2": 72.0,
                "post_burnout_mode": "ballistic_gravity",
                "gravity_m_s2": 9.81,
            },
            "guided_atgm": {
                "enabled": has_atgm,
                "guided": True,
                "booster_burn_s": prof["atgm"]["burn_s"] if has_atgm else 0.0,
                "guidance_mode": "proportional_navigation_after_booster",
                "max_turn_rate_deg_s": 28.0,
                "los_loss_fallback": "ballistic_gravity",
            },
        },
        "rotor_downwash_dust": {
            "kind": "dust_ring", "node": root, "at": [0.0, 0.05, 1.2],
            "radius_m": 6.5 if prof["hclass"] in ("heavy_tandem", "assault_transport") else 4.5,
            "color": [156, 144, 118], "altitude_cutoff_m": 18.0,
        },
        "turbine_exhaust": {
            "kind": "heat_haze", "node": root, "at": prof["exhaust_pos"],
            "color": [72, 74, 78], "size_m": 0.85,
        },
        "damage_smoke": {
            "kind": "smoke", "node": "damage_smoke_puff", "at": [0.0, 0.0, 0.0],
            "color": [28, 28, 32], "size_m": 2.4, "rate_hz": 18.0,
        },
        "wreck_fire": {
            "kind": "fire_smoke", "node": root, "at": [0.0, 1.8, 0.5],
            "flame_size_m": 2.2, "smoke_size_m": 4.8, "smoke_color": [22, 22, 24],
        },
    }
    out["fx"] = fx

    # 7. Build ALL 16-17 physically-grounded helicopter animation clips
    rotors = prof["rotors"]
    fwd_p = float(prof["fwd_pitch_deg"])
    back_p = float(prof["back_pitch_deg"])
    side_r = float(prof["side_roll_deg"])
    turn_r = float(prof["turn_roll_deg"])
    wob = float(prof["hover_wobble"])

    clips: dict[str, Any] = {}

    # --- 1. takeoff (rotor spool-up -> ground-effect wobble -> collective lift -> forward transition) ---
    takeoff_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.85, [0.0, 0.0, 0.0]],
            [1.35, [0.0, 0.45, 0.0]], [1.85, [0.0, 1.55, 0.0]],
            [2.45, [0.0, 2.85, 0.0]], [3.00, [0.0, 3.60, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [0.0, 0.0, 0.0]], [0.90, [0.0, 0.0, 0.0]],
            [1.30, [-2.2, 2.5, -1.8]],      # light on skids/wheels + torque kick
            [1.80, [1.5, -1.2, 1.4]],       # ground-effect hover wobble
            [2.45, [fwd_p * 0.45, 0.0, 0.0]],  # nose pitches down into climb-out
            [3.00, [fwd_p * 0.65, 0.0, 0.0]],
        ]},
    ]
    # Accelerating rotor spool-up (slow -> fast RPM!)
    for rname, _ax, mult in rotors:
        takeoff_tracks.append({"kind": "keys", "node": rname, "channel": "joint", "keys": [
            [0.0, 0.0], [0.50, 90.0 * mult], [1.00, 320.0 * mult], [1.50, 760.0 * mult],
            [2.00, 1380.0 * mult], [2.50, 2100.0 * mult], [3.00, 2880.0 * mult],
        ]})
    clips["takeoff"] = {
        "duration": 3.0, "loop": False, "tracks": takeoff_tracks,
        "events": [
            {"time": 0.10, "name": "turbine_spool_up", "node": root},
            {"time": 0.95, "name": "rotor_downwash_dust_ring", "node": root},
            {"time": 1.35, "name": "liftoff_ground_effect", "node": root},
        ],
    }

    # --- 2. landing (flare deceleration -> descent -> touchdown gear compress -> rotor spool-down) ---
    landing_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "t", "keys": [
            [0.0, [0.0, 3.60, 0.0]], [0.85, [0.0, 2.20, 0.0]],
            [1.65, [0.0, 0.75, 0.0]], [2.15, [0.0, 0.08, 0.0]],
            [2.32, [0.0, -0.09, 0.0]],      # touchdown shock-absorber compression!
            [2.58, [0.0, 0.02, 0.0]], [3.00, [0.0, 0.0, 0.0]],
        ]},
        {"kind": "keys", "node": root, "channel": "rot", "keys": [
            [0.0, [fwd_p * 0.4, 0.0, 0.0]],
            [0.75, [back_p * 0.85, 0.0, 0.0]],  # flare nose-up braking!
            [1.55, [back_p * 0.35, 0.0, wob]],
            [2.15, [1.8, 0.0, -0.8]],
            [2.38, [-1.5, 0.0, 0.5]],       # settle onto nose/front skids
            [3.00, [0.0, 0.0, 0.0]],
        ]},
    ]
    for rname, _ax, mult in rotors:
        landing_tracks.append({"kind": "keys", "node": rname, "channel": "joint", "keys": [
            [0.0, 0.0], [0.60, 720.0 * mult], [1.20, 1440.0 * mult], [1.80, 2060.0 * mult],
            [2.40, 2500.0 * mult], [3.00, 2720.0 * mult],
        ]})
    clips["landing"] = {
        "duration": 3.0, "loop": False, "tracks": landing_tracks,
        "events": [
            {"time": 0.70, "name": "landing_flare", "node": root},
            {"time": 1.45, "name": "rotor_downwash_dust_ring", "node": root},
            {"time": 2.25, "name": "touchdown_dust_burst", "node": root},
        ],
    }

    # --- 3. fly_forward (authentic nose-down cyclic tilt + high-RPM rotors + subtle airframe vibration) ---
    clips["fly_forward"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [fwd_p, 0.0, 0.0]], [0.40, [fwd_p + 0.7, 0.0, wob * 0.6]],
                [0.80, [fwd_p - 0.5, 0.0, -wob * 0.5]], [1.20, [fwd_p + 0.4, 0.0, wob * 0.4]],
                [1.60, [fwd_p, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.40, [0.0, 0.06, 0.0]],
                [0.80, [0.0, -0.05, 0.0]], [1.20, [0.0, 0.04, 0.0]], [1.60, [0.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=4.0),
        ],
        "events": [{"time": 0.0, "name": "rotor_blade_slap_loop", "node": root}],
    }

    # --- 4. fly_sideways (lateral cyclic bank + trim yaw + high-RPM rotors) ---
    clips["fly_sideways"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [1.5, 2.5, side_r]], [0.45, [2.0, 3.0, side_r + 1.4]],
                [0.95, [1.2, 2.0, side_r - 1.2]], [1.60, [1.5, 2.5, side_r]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.80, [0.0, -0.08, 0.0]], [1.60, [0.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=4.0),
        ],
        "events": [{"time": 0.0, "name": "lateral_cyclic_bank", "node": root}],
    }

    # --- 5. fly_backward (nose-up cyclic tilt + tail-low backing + high-RPM rotors) ---
    clips["fly_backward"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [back_p, 0.0, 0.0]], [0.45, [back_p - 1.0, 0.0, wob * 0.7]],
                [1.05, [back_p + 0.8, 0.0, -wob * 0.7]], [1.60, [back_p, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.80, [0.0, 0.07, 0.0]], [1.60, [0.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=4.0),
        ],
        "events": [{"time": 0.0, "name": "rear_cyclic_flare", "node": root}],
    }

    # --- 6. climb (collective pull upward heave + torque yaw kick + anti-torque trim) ---
    clips["climb"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.40, [0.0, 0.24, 0.0]],
                [1.00, [0.0, 0.36, 0.0]], [1.60, [0.0, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [fwd_p * 0.35, 0.0, 0.0]],
                [0.35, [fwd_p * 0.15, 3.8, -1.5]],   # torque yaw kick under high collective!
                [1.00, [fwd_p * 0.30, 1.2, 0.6]],    # tail rotor anti-torque stabilization
                [1.60, [fwd_p * 0.35, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=4.5),
        ],
        "events": [{"time": 0.05, "name": "turbine_collective_surge", "node": root}],
    }

    # --- 7. descend (collective drop + nose-up cushion + subtle vortex-ring buffeting) ---
    clips["descend"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.50, [0.0, -0.22, 0.0]],
                [1.05, [0.0, -0.32, 0.0]], [1.60, [0.0, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [-3.0, 0.0, 0.0]], [0.35, [-4.2, -1.8, 1.8]],
                [0.75, [-2.4, 1.2, -2.0]],           # vortex-ring-state buffeting
                [1.15, [-3.8, -0.9, 1.4]], [1.60, [-3.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=3.5),
        ],
        "events": [{"time": 0.30, "name": "descent_vortex_buffet", "node": root}],
    }

    # --- 8. turn (coordinated banked turn: deep roll + pedal yaw + forward cyclic) ---
    clips["turn"] = {
        "duration": 2.0, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [fwd_p * 0.5, 0.0, 0.0]],
                [0.45, [fwd_p * 0.7, 12.0, turn_r]],
                [1.35, [fwd_p * 0.7, 16.0, turn_r * 0.95]],
                [1.80, [fwd_p * 0.4, 3.0, -turn_r * 0.12]],
                [2.00, [fwd_p * 0.5, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.90, [0.0, -0.14, 0.0]], [2.00, [0.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 2.0, revs=5.0),
        ],
        "events": [{"time": 0.40, "name": "banked_turn_blade_slap", "node": root}],
    }

    # --- 9. turret_track (INDEPENDENT chin/door gun azimuth & elevation sweep while fuselage flies level) ---
    # Note: in mpx right-handed coords (+Z forward, +Y up), +X pitch depresses the barrel downward toward ground targets.
    yaw_lim = float(tur.get("yaw_range", [-55.0, 55.0])[1]) * 0.80
    clips["turret_track"] = {
        "duration": 3.2, "loop": True,
        "tracks": [
            {"kind": "keys", "node": "chin_turret", "channel": "joint", "keys": [
                [0.0, 0.0], [0.8, yaw_lim], [1.6, 0.0], [2.4, -yaw_lim], [3.2, 0.0],
            ]},
            {"kind": "keys", "node": "chin_gun", "channel": "joint", "keys": [
                [0.0, 4.0], [0.8, 22.0], [1.6, 8.0], [2.4, 26.0], [3.2, 4.0],
            ]},
            *_rotor_spin_tracks(rotors, 3.2, revs=8.0),
        ],
        "events": [{"time": 0.0, "name": "turret_servo_track", "node": "chin_turret"}],
    }

    # --- 10. fire_cannon (INDEPENDENT turret slews off-axis toward target + Gatling barrel spin + rapid burst recoil) ---
    tgt_yaw = min(45.0, yaw_lim)
    cannon_tracks: list[dict] = [
        # Independent turret locks onto off-axis ground target (+tgt_yaw deg, +16 deg depression) while fuselage holds heading!
        {"kind": "keys", "node": "chin_turret", "channel": "joint", "keys": [
            [0.0, 0.0], [0.22, tgt_yaw], [1.25, tgt_yaw], [1.60, 0.0],
        ]},
        {"kind": "keys", "node": "chin_gun", "channel": "joint", "keys": [
            [0.0, 2.0], [0.22, 16.0], [1.25, 16.0], [1.60, 2.0],
        ]},
        # High-RPM Gatling barrel rotation during burst!
        {"kind": "keys", "node": "gun_barrels", "channel": "joint", "keys": [
            [0.0, 0.0], [0.22, 0.0], [0.55, 720.0], [0.90, 1440.0], [1.25, 2160.0], [1.60, 2340.0],
        ]},
        # Strobing muzzle flash across rapid cannon burst
        {"kind": "keys", "node": "muzzle_flash", "channel": "s", "keys": [
            [0.0, 0.001], [0.22, 0.001],
            [0.24, 1.85], [0.30, 0.001], [0.34, 1.75], [0.40, 0.001],
            [0.44, 1.95], [0.50, 0.001], [0.54, 1.70], [0.60, 0.001],
            [0.72, 1.85], [0.78, 0.001], [0.82, 1.80], [0.88, 0.001],
            [0.92, 1.95], [0.98, 0.001], [1.02, 1.70], [1.08, 0.001],
            [1.60, 0.001],
        ]},
        # High-frequency airframe recoil shudder during cannon fire
        {"kind": "keys", "node": root, "channel": "rot",
         "keys": _damped_wave(0.24, 1.50, -1.6 if has_gatling else -0.9, 6.5, 1.8, steps=18, axis=0, base=(fwd_p * 0.4, 0.0, 0.0))},
        *_rotor_spin_tracks(rotors, 1.6, revs=4.0),
    ]
    clips["fire_cannon"] = {
        "duration": 1.6, "loop": False, "tracks": cannon_tracks,
        "events": [
            {"time": 0.22, "name": "cannon_target_lock_independent", "node": "chin_turret"},
            {"time": 0.24, "name": "cannon_burst_start", "node": "muzzle_flash"},
            {"time": 0.26, "name": "cannon_brass_and_smoke", "node": "chin_gun"},
            {"time": 1.08, "name": "cannon_burst_end", "node": "muzzle_flash"},
        ],
    }

    # --- 11. fire_rocket (2-phase physical rocket salvo: straight booster burn -> ballistic gravity drop!) ---
    rk_dur = 2.4
    rk_tracks: list[dict] = [
        {"kind": "keys", "node": root, "channel": "rot",
         "keys": _damped_wave(0.08, 1.6, -2.2 if has_rockets else -0.8, 2.4, 2.6, steps=14, axis=0, base=(fwd_p * 0.65, 0.0, 0.0))},
        *_rotor_spin_tracks(rotors, rk_dur, revs=6.0),
    ]
    if has_rockets:
        burn_s = float(prof["rockets"]["burn_s"])
        coast_s = float(prof["rockets"]["coast_s"])
        rk_tracks.extend(_ballistic_boost_coast_tracks("rocket_l", "rocket_flame_l", delay=0.06, burn_s=burn_s, coast_s=coast_s, duration=rk_dur))
        rk_tracks.extend(_ballistic_boost_coast_tracks("rocket_r", "rocket_flame_r", delay=0.26, burn_s=burn_s, coast_s=coast_s, duration=rk_dur))
    clips["fire_rocket"] = {
        "duration": rk_dur, "loop": False, "tracks": rk_tracks,
        "events": [
            {"time": 0.06, "name": "rocket_booster_ignite_l", "node": root},
            {"time": 0.10, "name": "rocket_backblast_smoke_l", "node": root},
            {"time": 0.26, "name": "rocket_booster_ignite_r", "node": root},
            {"time": 0.30, "name": "rocket_backblast_smoke_r", "node": root},
            {"time": 0.58, "name": "rocket_burnout_ballistic_coast", "node": root},
        ],
    }

    # --- 11b. fire_atgm (BGM-71 TOW on AH-1S / 9M17-9M114 on Mi-24: booster burn -> active guided steering!) ---
    if has_atgm:
        ag_dur = 2.8
        ag_burn = float(prof["atgm"]["burn_s"])
        ag_guide = float(prof["atgm"]["guide_s"])
        ag_tracks: list[dict] = [
            {"kind": "keys", "node": root, "channel": "rot",
             "keys": _damped_wave(0.10, 1.5, -1.8, 2.0, 2.8, steps=12, axis=0, base=(fwd_p * 0.35, 0.0, 0.0))},
            *_rotor_spin_tracks(rotors, ag_dur, revs=7.0),
        ]
        # Left missile launches straight while booster burns, then actively steers onto off-axis ground target!
        ag_tracks.extend(_guided_atgm_tracks(
            "atgm_l", "atgm_flame_l", delay=0.10, burn_s=ag_burn, guide_s=ag_guide, duration=ag_dur,
            target_dx=-6.8, target_dy=-4.5,
        ))
        clips["fire_atgm"] = {
            "duration": ag_dur, "loop": False, "tracks": ag_tracks,
            "events": [
                {"time": 0.10, "name": "atgm_booster_ignite", "node": root},
                {"time": 0.14, "name": "atgm_launch_smoke", "node": root},
                {"time": round(0.10 + ag_burn, 2), "name": "atgm_guidance_active", "node": root},
            ],
        }

    # --- 12. hit (asymmetric AA/kinetic knock + rotor shudder + sparks) ---
    clips["hit"] = {
        "duration": 1.0, "loop": False,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot",
             "keys": _damped_wave(0.02, 1.0, 14.0, 3.6, 3.2, steps=14, axis=2, base=(fwd_p * 0.5, 0.0, 0.0))},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.08, [0.22, -0.18, -0.10]],
                [0.35, [-0.08, 0.06, 0.0]], [1.00, [0.0, 0.0, 0.0]],
            ]},
            *_rotor_spin_tracks(rotors, 1.0, revs=2.5),
        ],
        "events": [
            {"time": 0.02, "name": "airframe_hit_sparks", "node": root},
            {"time": 0.04, "name": "hit_metal_debris", "node": root},
        ],
    }

    # --- 13. damage (engine sputter vibration + pulsing dark turbine smoke) ---
    clips["damage"] = {
        "duration": 1.6, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [2.0, 3.0, -5.5]], [0.40, [3.2, 4.5, -7.0]],
                [0.85, [1.4, 2.2, -4.8]], [1.25, [2.8, 3.8, -6.4]], [1.60, [2.0, 3.0, -5.5]],
            ]},
            {"kind": "keys", "node": "damage_smoke_puff", "channel": "s", "keys": [
                [0.0, 0.95], [0.45, 1.45], [0.95, 0.85], [1.30, 1.35], [1.60, 0.95],
            ]},
            *_rotor_spin_tracks(rotors, 1.6, revs=3.2),
        ],
        "events": [
            {"time": 0.0, "name": "turbine_damage_dark_smoke", "node": "damage_smoke_puff"},
            {"time": 0.45, "name": "engine_misfire_sparks", "node": "damage_smoke_puff"},
        ],
    }

    # --- 14. damaged_flight (crooked crabbing flight: yaw crab 16 deg + wing-low roll -11 deg + erratic bob + heavy smoke) ---
    clips["damaged_flight"] = {
        "duration": 2.0, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [fwd_p * 0.75, 16.0, -11.0]],
                [0.45, [fwd_p * 0.95, 19.5, -14.5]],
                [0.95, [fwd_p * 0.55, 13.5, -8.5]],
                [1.45, [fwd_p * 0.90, 18.0, -13.0]],
                [2.00, [fwd_p * 0.75, 16.0, -11.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.50, [0.18, -0.32, 0.0]],
                [1.05, [-0.14, 0.16, 0.0]], [1.55, [0.12, -0.24, 0.0]], [2.00, [0.0, 0.0, 0.0]],
            ]},
            {"kind": "keys", "node": "damage_smoke_puff", "channel": "s", "keys": [
                [0.0, 1.35], [0.50, 1.85], [1.00, 1.25], [1.50, 1.75], [2.00, 1.35],
            ]},
            *_rotor_spin_tracks(rotors, 2.0, revs=3.8),
        ],
        "events": [
            {"time": 0.0, "name": "damaged_flight_smoke_trail", "node": "damage_smoke_puff"},
            {"time": 0.65, "name": "airframe_stress_sparks", "node": root},
        ],
    }

    # --- 15. falling (tail-rotor-loss death spiral: accelerating yaw spin 0->720 deg + nose-down spiral dive + fire trail) ---
    clips["falling"] = {
        "duration": 2.4, "loop": True,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [14.0, 0.0, -16.0]],
                [0.40, [20.0, 95.0, -24.0]],
                [0.80, [26.0, 215.0, -30.0]],
                [1.20, [30.0, 360.0, -26.0]],
                [1.60, [33.0, 525.0, -34.0]],
                [2.00, [35.0, 690.0, -28.0]],
                [2.40, [36.0, 720.0, -32.0]],
            ]},
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.60, [0.45, -1.2, 0.25]],
                [1.20, [-0.55, -2.8, -0.35]], [1.80, [0.50, -4.6, 0.30]], [2.40, [0.0, -6.5, 0.0]],
            ]},
            {"kind": "keys", "node": "damage_smoke_puff", "channel": "s", "keys": [
                [0.0, 1.7], [1.2, 2.2], [2.4, 1.9],
            ]},
            *_rotor_spin_tracks(rotors, 2.4, revs=2.5),  # sputtering/slowing rotor
        ],
        "events": [
            {"time": 0.0, "name": "tail_rotor_loss_alarm", "node": root},
            {"time": 0.05, "name": "falling_fire_and_black_smoke_trail", "node": "damage_smoke_puff"},
        ],
    }

    # --- 16. destroy (catastrophic mid-air explosion jolt + rotor snap tilt + fireball) ---
    main_rotor = rotors[0][0]
    clips["destroy"] = {
        "duration": 1.8, "loop": False,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.18, [0.35, 0.55, -0.25]],
                [0.65, [0.60, -0.85, -0.50]], [1.80, [0.95, -3.20, -0.80]],
            ]},
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.20, [-14.0, 22.0, -24.0]],
                [0.75, [28.0, 68.0, -48.0]], [1.80, [44.0, 115.0, -64.0]],
            ]},
            {"kind": "keys", "node": main_rotor, "channel": "rot", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.22, [18.0, 45.0, 22.0]], [1.80, [26.0, 90.0, 32.0]],
            ]},
            {"kind": "keys", "node": "damage_smoke_puff", "channel": "s", "keys": [
                [0.0, 0.001], [0.05, 2.4], [1.80, 2.6],
            ]},
        ],
        "events": [
            {"time": 0.02, "name": "midair_explosion", "node": root},
            {"time": 0.12, "name": "wreck_fire_ignite", "node": root},
            {"time": 0.25, "name": "wreck_black_smoke_column", "node": root},
        ],
    }

    # --- 17. crash (nose-first ground impact -> gear/skid collapse -> bounce & roll onto side -> rotor snap + fire) ---
    clips["crash"] = {
        "duration": 2.2, "loop": False,
        "tracks": [
            {"kind": "keys", "node": root, "channel": "t", "keys": [
                [0.0, [0.0, 3.20, -2.40]],
                [0.42, [0.0, -0.18, 0.0]],          # high-energy nose-first ground impact!
                [0.72, [0.28, 0.35, 0.95]],         # violent debris bounce
                [1.10, [0.55, -0.26, 1.55]],        # slams back down & skids
                [1.55, [0.68, -0.22, 1.80]],
                [2.20, [0.72, -0.24, 1.88]],
            ]},
            {"kind": "keys", "node": root, "channel": "rot", "keys": [
                [0.0, [26.0, 12.0, -18.0]],
                [0.42, [18.0, 18.0, -26.0]],        # impact crunch
                [0.78, [-8.0, 32.0, -44.0]],        # rolls heavily onto port side
                [1.25, [-4.0, 38.0, -38.0]],
                [2.20, [-5.0, 40.0, -40.0]],
            ]},
            # Main rotor snaps & tilts crookedly into the ground on impact
            {"kind": "keys", "node": main_rotor, "channel": "rot", "keys": [
                [0.0, [0.0, 0.0, 0.0]], [0.42, [0.0, 180.0, 0.0]],
                [0.65, [22.0, 215.0, -28.0]], [2.20, [26.0, 222.0, -34.0]],
            ]},
            {"kind": "keys", "node": "damage_smoke_puff", "channel": "s", "keys": [
                [0.0, 1.5], [0.45, 2.6], [2.20, 2.4],
            ]},
        ],
        "events": [
            {"time": 0.42, "name": "crash_ground_impact", "node": root},
            {"time": 0.44, "name": "crash_dust_and_dirt_plume", "node": root},
            {"time": 0.50, "name": "rotor_blade_shatter", "node": main_rotor},
            {"time": 0.60, "name": "wreck_fire_ignite", "node": root},
            {"time": 0.75, "name": "wreck_black_smoke_column", "node": root},
        ],
    }

    out["clips"] = clips
