"""Iteration I geometry upgrade for all 10 generated Alpenfront 1985 weapon recipes (1:1 metric scale)."""
from __future__ import annotations

import json
from pathlib import Path

WEAPONS_DIR = Path(__file__).resolve().parents[1] / "recipes" / "weapons"


def _rifle_clips() -> dict:
    return {
        "low_ready": {"base": "idle", "loop": True, "keys": [{"mount": "low_ready", "time": 0.0}], "duration": 2 / 3, "motion_end": 2 / 3, "default_frames": 8, "events": []},
        "aim": {"base": "idle", "loop": True, "keys": [{"mount": "shoulder", "head": "eye", "time": 0.0}], "duration": 2 / 3, "motion_end": 2 / 3, "default_frames": 8, "events": []},
        "shoot": {
            "base": "idle", "loop": False,
            "events": [{"time": 1 / 12, "name": "shoot"}, {"time": 1 / 12, "name": "recoil"}],
            "keys": [{"mount": "shoulder", "head": "eye", "time": 0.0}, {"mount": "shoulder", "head": "eye", "pitch_deg": 3, "lean_deg": -2, "twist_deg": 36, "time": 1 / 12}, {"mount": "shoulder", "head": "eye", "time": 0.35}],
            "duration": 0.45, "motion_end": 0.35, "default_frames": 5,
        },
    }


def _shoulder_weapon(wid: str, desc: str, tube_len: float, tube_r: float, tube_mat: str, extra_parts: list[dict]) -> dict:
    """Shoulder-fired launcher with smooth 20-segment contoured tube, flared rims, and ergonomic pistol grip."""
    half = tube_len / 2.0
    z0, z1 = -half + 0.12, half + 0.12
    return {
        "id": wid,
        "description": desc,
        "item_scale": 1.0,
        "armed": True,
        "hand_kind": {"primary": {"kind": "pistol", "index": "trigger"}, "support": {"kind": "support_under", "socket": "handguard"}},
        "parts": [
            {
                "id": "body",
                "part": {
                    "description": desc,
                    "sockets": {
                        "grip": {"at": [0, -0.09, 0.14], "rotation_deg": [70, 180, 0]},
                        "fore": {"at": [0, -0.05, 0.42], "rotation_deg": [0, 0, 180]},
                        "handguard": {"at": [0, -0.05, 0.42], "rotation_deg": [0, 0, 180]},
                        "butt": {"at": [0, -0.04, -0.22]},
                        "cheek": {"at": [0, 0.03, 0.04]},
                        "eye": {"at": [-0.04, 0.05, 0.06]},
                        "muzzle": {"at": [0, 0, z1]},
                    },
                    "model": [
                        {"id": "tube", "shape": "lathe", "profile": [
                            [0, z0], [tube_r * 1.08, z0], [tube_r * 1.08, z0 + 0.035], [tube_r, z0 + 0.055],
                            [tube_r, z1 - 0.055], [tube_r * 1.08, z1 - 0.035], [tube_r * 1.08, z1], [0, z1],
                        ], "material": tube_mat, "segments": 20},
                        {"id": "grip", "shape": "profile", "polygon": [[0.10, -0.025], [0.165, -0.025], [0.148, -0.135], [0.105, -0.135]], "thickness": 0.032, "material": "steel_dark:2b2e2d", "bevel": 0.006},
                        {"id": "trigger_guard", "shape": "profile", "polygon": [[0.16, -0.03], [0.22, -0.03], [0.21, -0.07], [0.155, -0.07]], "thickness": 0.014, "material": "steel_dark:252828", "bevel": 0.003},
                        *extra_parts,
                    ],
                },
            }
        ],
        "sockets": {"grip": "body.grip", "fore": "body.fore", "handguard": "body.handguard", "muzzle": "body.muzzle", "butt": "body.butt", "cheek": "body.cheek", "eye": "body.eye"},
        "mount": {"butt": "butt", "cheek": "cheek", "eye": "eye", "muzzle": "muzzle"},
        "primary": {"socket": "grip"},
        "support": {"socket": "fore"},
        "pose": {"mount": "low_ready", "r": {"pole": [-0.25, -1, -0.1], "support_pole": [0.2, -1, 0.05]}},
        "profiles": {"run": {"keys": [{"mount": "low_ready", "pitch_deg": -10, "twist_deg": 28, "stagger_m": 0, "width_m": 0, "time": 0.0}]}},
        "clips": _rifle_clips(),
        "carry": {"slot": "back", "socket": "grip", "layer": "over_cloak", "alternatives": ["back_outer"]},
        "rest": {"ground": "butt", "top": "muzzle", "front": [0, -1, 0]},
    }


def main() -> int:
    WEAPONS_DIR.mkdir(parents=True, exist_ok=True)
    m16 = json.loads((WEAPONS_DIR / "m16a1.json").read_text(encoding="utf-8"))

    # 1. M16A1 + M203 40 mm underbarrel grenade launcher (ribbed handguard + flared 40mm barrel)
    m203 = json.loads(json.dumps(m16))
    m203["id"] = "m16a1_m203"
    m203["description"] = "M16A1 z podlufowym granatnikiem 40 mm M203 (101st Airborne, 1985)."
    m203["parts"][3]["part"]["model"].extend([
        {"id": "m203_tube", "shape": "lathe", "profile": [[0, 0.03], [0.025, 0.03], [0.024, 0.32], [0.027, 0.345], [0.021, 0.35], [0, 0.35]], "material": "steel_dark:2b2e2f", "segments": 18, "center": [0, -0.042, 0]},
        {"id": "m203_breech", "shape": "profile", "polygon": [[0.01, -0.062], [0.10, -0.062], [0.10, -0.014], [0.01, -0.014]], "thickness": 0.046, "material": "steel_dark:36393b", "bevel": 0.005},
        {"id": "m203_leaf_sight", "shape": "profile", "polygon": [[0.14, 0.018], [0.17, 0.018], [0.165, 0.055], [0.145, 0.055]], "thickness": 0.026, "material": "steel_dark:26292a", "bevel": 0.002},
    ])
    (WEAPONS_DIR / "m16a1_m203.json").write_text(json.dumps(m203, indent=1) + "\n", encoding="utf-8")

    # 2. M60 7.62 mm GPMG (1105 mm, contoured shroud, carry handle, feed cover, flash hider, folded bipod)
    m60 = {
        "id": "m60",
        "description": "M60 7.62x51 mm GPMG (1105 mm, skladany dwojnóg, skrzynka amunicyjna, US Army 1985).",
        "item_scale": 1.0,
        "armed": True,
        "hand_kind": {"primary": {"kind": "pistol", "index": "trigger"}, "support": {"kind": "support_under", "socket": "handguard"}},
        "parts": [{
            "id": "body",
            "part": {
                "description": "M60 receiver, feed cover, contoured stock, fluted barrel, carry handle, bipod, 100-rd belt box",
                "sockets": {
                    "grip": {"at": [0, -0.095, 0.04], "rotation_deg": [68, 180, 0]},
                    "fore": {"at": [0, -0.028, 0.34], "rotation_deg": [0, 0, 180]},
                    "handguard": {"at": [0, -0.025, 0.38], "rotation_deg": [0, 0, 180]},
                    "butt": {"at": [0, -0.035, -0.26]},
                    "cheek": {"at": [0, 0.035, -0.10]},
                    "eye": {"at": [0, 0.068, 0.08]},
                    "muzzle": {"at": [0, 0.014, 0.85]},
                },
                "model": [
                    {"id": "rcv", "shape": "profile", "polygon": [[0, -0.032], [0.40, -0.032], [0.40, 0.046], [0.06, 0.046], [0, 0.038]], "thickness": 0.056, "material": "steel_dark:2c302f", "bevel": 0.006},
                    {"id": "feed_cover", "shape": "profile", "polygon": [[0.10, 0.042], [0.34, 0.042], [0.33, 0.058], [0.11, 0.058]], "thickness": 0.060, "material": "steel_dark:252928", "bevel": 0.005},
                    {"id": "stock", "shape": "profile", "polygon": [[-0.26, -0.090], [0, -0.028], [0, 0.038], [-0.26, 0.040]], "thickness": 0.048, "material": "rubber:222524", "bevel": 0.008},
                    {"id": "grip", "shape": "profile", "polygon": [[0.02, -0.03], [0.078, -0.03], [0.056, -0.138], [0.015, -0.138]], "thickness": 0.034, "material": "rubber:222524", "bevel": 0.006},
                    {"id": "hg", "shape": "profile", "polygon": [[0.32, -0.028], [0.56, -0.028], [0.56, 0.032], [0.32, 0.032]], "thickness": 0.058, "material": "rubber:262a28", "bevel": 0.008},
                    {"id": "barrel", "shape": "lathe", "profile": [[0, 0.38], [0.015, 0.38], [0.013, 0.77], [0.017, 0.80], [0.017, 0.85], [0.011, 0.855], [0, 0.855]], "material": "steel_dark:252828", "segments": 18, "center": [0, 0.014, 0]},
                    {"id": "gas_cyl", "shape": "lathe", "profile": [[0, 0.42], [0.013, 0.42], [0.013, 0.73], [0, 0.73]], "material": "steel_dark:303433", "segments": 16, "center": [0, -0.018, 0]},
                    {"id": "front_sight", "shape": "profile", "polygon": [[0.73, 0.014], [0.76, 0.014], [0.75, 0.068], [0.735, 0.068]], "thickness": 0.016, "material": "steel_dark:26292a", "bevel": 0.002},
                    {"id": "ammo_box", "shape": "profile", "polygon": [[0.18, -0.12], [0.30, -0.12], [0.30, 0.02], [0.18, 0.02]], "thickness": 0.088, "material": "car_paint:46523b", "bevel": 0.006, "center": [-0.076, 0, 0]},
                    {"id": "bipod_l", "shape": "rod", "from": [-0.022, -0.02, 0.73], "to": [-0.034, -0.042, 0.44], "radius": 0.007, "material": "steel_dark:2a2d2d", "segments": 10},
                    {"id": "bipod_r", "shape": "rod", "from": [0.022, -0.02, 0.73], "to": [0.034, -0.042, 0.44], "radius": 0.007, "material": "steel_dark:2a2d2d", "segments": 10},
                ],
            },
        }],
        "sockets": {"grip": "body.grip", "fore": "body.fore", "handguard": "body.handguard", "muzzle": "body.muzzle", "butt": "body.butt", "cheek": "body.cheek", "eye": "body.eye"},
        "mount": {"butt": "butt", "cheek": "cheek", "eye": "eye", "muzzle": "muzzle"},
        "primary": {"socket": "grip"},
        "support": {"socket": "fore"},
        "pose": {"mount": "low_ready", "r": {"pole": [-0.25, -1, -0.1], "support_pole": [0.2, -1, 0.05]}},
        "profiles": {"run": {"keys": [{"mount": "low_ready", "pitch_deg": -10, "twist_deg": 28, "stagger_m": 0, "width_m": 0, "time": 0.0}]}},
        "clips": _rifle_clips(),
        "carry": {"slot": "back", "socket": "grip", "layer": "over_cloak", "alternatives": ["back_outer"]},
        "rest": {"ground": "butt", "top": "muzzle", "front": [0, -1, 0]},
    }
    (WEAPONS_DIR / "m60.json").write_text(json.dumps(m60, indent=1) + "\n", encoding="utf-8")

    # 3. M21 7.62 mm Marksman Rifle (1118 mm, contoured walnut stock, flash suppressor, ART II 3-9x scope + mounts)
    m21 = {
        "id": "m21",
        "description": "M21 7.62x51 mm Marksman Rifle (1118 mm, kolba drewniana, luneta ART II, 101st Airborne 1985).",
        "item_scale": 1.0,
        "armed": True,
        "hand_kind": {"primary": {"kind": "pistol", "index": "trigger"}, "support": {"kind": "support_under", "socket": "handguard"}},
        "parts": [{
            "id": "body",
            "part": {
                "description": "M21 contoured stock, M14 receiver, 20-rd box magazine, 559 mm barrel, ART II scope",
                "sockets": {
                    "grip": {"at": [0, -0.055, -0.02], "rotation_deg": [62, 180, 0]},
                    "fore": {"at": [0, -0.018, 0.30], "rotation_deg": [0, 0, 180]},
                    "handguard": {"at": [0, -0.015, 0.36], "rotation_deg": [0, 0, 180]},
                    "butt": {"at": [0, -0.045, -0.28]},
                    "cheek": {"at": [0, 0.022, -0.14]},
                    "eye": {"at": [0, 0.072, -0.02]},
                    "muzzle": {"at": [0, 0.012, 0.85]},
                },
                "model": [
                    {"id": "stock", "shape": "profile", "polygon": [[-0.28, -0.108], [-0.08, -0.046], [-0.02, -0.036], [0.46, -0.026], [0.46, 0.018], [-0.02, 0.018], [-0.28, 0.012]], "thickness": 0.040, "material": "wood_ash_planed:664329", "bevel": 0.008},
                    {"id": "rcv", "shape": "profile", "polygon": [[0.02, 0.005], [0.26, 0.005], [0.26, 0.040], [0.02, 0.040]], "thickness": 0.038, "material": "steel_dark:2c2f30", "bevel": 0.005},
                    {"id": "mag", "shape": "profile", "polygon": [[0.14, -0.132], [0.22, -0.132], [0.22, -0.015], [0.14, -0.015]], "thickness": 0.028, "material": "steel_dark:2b2e2f", "bevel": 0.004},
                    {"id": "barrel", "shape": "lathe", "profile": [[0, 0.24], [0.011, 0.24], [0.0095, 0.76], [0.013, 0.79], [0.013, 0.85], [0.008, 0.855], [0, 0.855]], "material": "steel_dark:272a2b", "segments": 18, "center": [0, 0.014, 0]},
                    {"id": "scope", "shape": "lathe", "profile": [[0, -0.03], [0.022, -0.03], [0.022, 0.02], [0.016, 0.04], [0.016, 0.22], [0.026, 0.26], [0.026, 0.32], [0, 0.32]], "material": "steel_dark:222526", "segments": 18, "center": [0, 0.068, 0]},
                    {"id": "scope_mount", "shape": "profile", "polygon": [[0.07, 0.035], [0.21, 0.035], [0.20, 0.060], [0.08, 0.060]], "thickness": 0.020, "material": "steel_dark:26292a", "bevel": 0.003},
                ],
            },
        }],
        "sockets": {"grip": "body.grip", "fore": "body.fore", "handguard": "body.handguard", "muzzle": "body.muzzle", "butt": "body.butt", "cheek": "body.cheek", "eye": "body.eye"},
        "mount": {"butt": "butt", "cheek": "cheek", "eye": "eye", "muzzle": "muzzle"},
        "primary": {"socket": "grip"},
        "support": {"socket": "fore"},
        "pose": {"mount": "low_ready", "r": {"pole": [-0.25, -1, -0.1], "support_pole": [0.2, -1, 0.05]}},
        "profiles": {"run": {"keys": [{"mount": "low_ready", "pitch_deg": -10, "twist_deg": 28, "stagger_m": 0, "width_m": 0, "time": 0.0}]}},
        "clips": _rifle_clips(),
        "carry": {"slot": "back", "socket": "grip", "layer": "over_cloak", "alternatives": ["back_outer"]},
        "rest": {"ground": "butt", "top": "muzzle", "front": [0, -1, 0]},
    }
    (WEAPONS_DIR / "m21.json").write_text(json.dumps(m21, indent=1) + "\n", encoding="utf-8")

    # 4-10: Shoulder-fired & portable crew-served weapons (20-segment flared tubes + contoured optics & bipods)
    specs = [
        ("m47_dragon", "M47 Dragon ATGM (1154 mm, wyrzutnia + celownik dzienny + dwojnóg, US Army 1985).", 1.15, 0.072, "car_paint:4a583e", [
            {"id": "tracker", "shape": "profile", "polygon": [[0.10, 0.01], [0.34, 0.01], [0.32, 0.10], [0.12, 0.10]], "thickness": 0.095, "material": "car_paint:3c4734", "bevel": 0.008, "center": [-0.075, 0, 0]},
            {"id": "eyepiece", "shape": "lathe", "profile": [[0, 0.04], [0.026, 0.04], [0.022, 0.12], [0, 0.12]], "material": "rubber:222524", "segments": 16, "center": [-0.075, 0.055, 0]},
            {"id": "endcap_f", "shape": "lathe", "profile": [[0, 0.63], [0.088, 0.64], [0.088, 0.70], [0.076, 0.71], [0, 0.71]], "material": "rubber:2a2d2b", "segments": 20},
            {"id": "endcap_r", "shape": "lathe", "profile": [[0, -0.47], [0.076, -0.47], [0.088, -0.45], [0.088, -0.39], [0, -0.39]], "material": "rubber:2a2d2b", "segments": 20},
        ]),
        ("bgm71_tow", "BGM-71 TOW launcher tube + optical sight unit (US Army 1985).", 1.38, 0.082, "car_paint:48563d", [
            {"id": "sight_unit", "shape": "profile", "polygon": [[0.04, 0.00], [0.34, 0.00], [0.32, 0.11], [0.06, 0.11]], "thickness": 0.11, "material": "steel_dark:383f35", "bevel": 0.008, "center": [-0.095, 0, 0]},
            {"id": "sight_lens", "shape": "lathe", "profile": [[0, 0.30], [0.042, 0.30], [0.042, 0.38], [0, 0.38]], "material": "steel_dark:252928", "segments": 18, "center": [-0.095, 0.055, 0]},
            {"id": "flange_r", "shape": "lathe", "profile": [[0, -0.59], [0.102, -0.58], [0.102, -0.51], [0.084, -0.50], [0, -0.50]], "material": "steel_dark:2c302e", "segments": 20},
        ]),
        ("fim92_stinger", "FIM-92A Stinger Basic MANPADS (1520 mm, antena IFF, akumulator BCU, US Army 1985).", 1.52, 0.044, "car_paint:4a583e", [
            {"id": "iff_ant", "shape": "profile", "polygon": [[0.69, 0.03], [0.75, 0.03], [0.74, 0.13], [0.70, 0.13]], "thickness": 0.16, "material": "car_paint:4a583e", "bevel": 0.006},
            {"id": "bcu", "shape": "lathe", "profile": [[0, 0.28], [0.032, 0.29], [0.032, 0.41], [0, 0.42]], "material": "steel_dark:363a38", "segments": 16, "center": [0, -0.072, 0]},
            {"id": "sight", "shape": "profile", "polygon": [[0.18, 0.01], [0.34, 0.01], [0.33, 0.068], [0.19, 0.068]], "thickness": 0.048, "material": "steel_dark:2c302f", "bevel": 0.005, "center": [-0.052, 0, 0]},
        ]),
        ("m224_mortar", "M224 60 mm Lightweight Mortar (1016 mm lufa + plyta oporowa, US Army 1985).", 1.02, 0.038, "steel_dark:3a4238", [
            {"id": "baseplate", "shape": "lathe", "profile": [[0, -0.42], [0.115, -0.41], [0.12, -0.37], [0.09, -0.36], [0, -0.36]], "material": "car_paint:46523c", "segments": 20},
            {"id": "handle", "shape": "profile", "polygon": [[0.04, 0.025], [0.22, 0.025], [0.20, 0.078], [0.06, 0.078]], "thickness": 0.036, "material": "steel_dark:2c302f", "bevel": 0.005},
            {"id": "bipod_col", "shape": "lathe", "profile": [[0, 0.28], [0.050, 0.28], [0.050, 0.34], [0, 0.34]], "material": "steel_dark:2c302f", "segments": 18},
        ]),
        ("fagot_9k111", "9K111 Fagot (AT-4 Spigot) ATGM tube + 9P135 sight (USSR VDV 1985).", 1.10, 0.068, "car_paint:4c573c", [
            {"id": "sight_9sh", "shape": "profile", "polygon": [[0.05, 0.00], [0.28, 0.00], [0.26, 0.095], [0.07, 0.095]], "thickness": 0.090, "material": "car_paint:3d4630", "bevel": 0.007, "center": [-0.085, 0, 0]},
            {"id": "endcap", "shape": "lathe", "profile": [[0, 0.60], [0.082, 0.61], [0.082, 0.67], [0.070, 0.68], [0, 0.68]], "material": "steel_dark:2c302e", "segments": 20},
        ]),
        ("strela3_9k34", "9K34 Strela-3 (SA-14 Gremlin) MANPADS (1470 mm, kulisty akumulator, USSR VDV 1985).", 1.47, 0.042, "car_paint:4d593d", [
            {"id": "sphere_bcu", "shape": "lathe", "profile": [[0, 0.41], [0.036, 0.425], [0.052, 0.455], [0.055, 0.49], [0.052, 0.525], [0.036, 0.555], [0, 0.57]], "material": "steel_dark:363c32", "segments": 20, "center": [0, -0.068, 0]},
            {"id": "grip_mech", "shape": "profile", "polygon": [[0.08, -0.11], [0.24, -0.11], [0.23, -0.025], [0.09, -0.025]], "thickness": 0.048, "material": "steel_dark:2f3331", "bevel": 0.006},
            {"id": "conical_nozzle", "shape": "lathe", "profile": [[0, -0.66], [0.056, -0.66], [0.044, -0.60], [0, -0.60]], "material": "steel_dark:2a2e2c", "segments": 20},
        ]),
        ("podnos_2b14", "2B14 Podnos 82 mm Mortar (1220 mm lufa + plyta oporowa, USSR VDV 1985).", 1.22, 0.048, "steel_dark:3e4538", [
            {"id": "baseplate", "shape": "lathe", "profile": [[0, -0.50], [0.135, -0.49], [0.14, -0.44], [0.10, -0.43], [0, -0.43]], "material": "car_paint:4c573c", "segments": 20},
            {"id": "collar", "shape": "lathe", "profile": [[0, 0.12], [0.064, 0.12], [0.064, 0.21], [0, 0.21]], "material": "steel_dark:2e322e", "segments": 18},
        ]),
    ]
    for wid, desc, length, rad, mat, extras in specs:
        rec = _shoulder_weapon(wid, desc, length, rad, mat, extras)
        (WEAPONS_DIR / f"{wid}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")

    print(f"Generated {3 + len(specs)} Iteration I upgraded weapon recipes in {WEAPONS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
