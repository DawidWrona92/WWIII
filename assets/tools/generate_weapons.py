"""Generate the remaining 10 Alpenfront 1985 weapon recipes in assets/recipes/weapons/ (1:1 metric scale)."""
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
    """Shoulder-fired launcher (Stinger, Strela-3, Dragon, TOW, Fagot, mortar carry)."""
    half = tube_len / 2.0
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
                        "muzzle": {"at": [0, 0, half + 0.12]},
                    },
                    "model": [
                        {"id": "tube", "shape": "lathe", "profile": [[0, -half + 0.12], [tube_r, -half + 0.12], [tube_r, half + 0.12], [0, half + 0.12]], "material": tube_mat, "segments": 14},
                        {"id": "grip", "shape": "profile", "polygon": [[0.10, -0.03], [0.16, -0.03], [0.15, -0.13], [0.11, -0.13]], "thickness": 0.030, "material": "steel_dark:2b2e2d", "bevel": 0.004},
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

    # 1. M16A1 + M203 40 mm underbarrel grenade launcher
    m203 = json.loads(json.dumps(m16))
    m203["id"] = "m16a1_m203"
    m203["description"] = "M16A1 z podlufowym granatnikiem 40 mm M203 (101st Airborne, 1985)."
    m203["parts"][3]["part"]["model"].extend([
        {"id": "m203_tube", "shape": "lathe", "profile": [[0, 0.03], [0.025, 0.03], [0.025, 0.34], [0, 0.34]], "material": "steel_dark:2b2e2f", "segments": 12, "center": [0, -0.042, 0]},
        {"id": "m203_breech", "shape": "box", "center": [0, -0.036, 0.05], "size": [0.044, 0.046, 0.08], "material": "steel_dark:36393b"},
    ])
    (WEAPONS_DIR / "m16a1_m203.json").write_text(json.dumps(m203, indent=1) + "\n", encoding="utf-8")

    # 2. M60 7.62 mm GPMG (1105 mm)
    m60 = {
        "id": "m60",
        "description": "M60 7.62x51 mm GPMG (1105 mm, skladany dwojnóg, skrzynka amunicyjna, US Army 1985).",
        "item_scale": 1.0,
        "armed": True,
        "hand_kind": {"primary": {"kind": "pistol", "index": "trigger"}, "support": {"kind": "support_under", "socket": "handguard"}},
        "parts": [{
            "id": "body",
            "part": {
                "description": "M60 receiver, feed cover, stock, barrel, bipod, 100-rd belt box",
                "sockets": {
                    "grip": {"at": [0, -0.095, 0.04], "rotation_deg": [68, 180, 0]},
                    "fore": {"at": [0, -0.028, 0.34], "rotation_deg": [0, 0, 180]},
                    "handguard": {"at": [0, -0.025, 0.38], "rotation_deg": [0, 0, 180]},
                    "butt": {"at": [0, -0.035, -0.26]},
                    "cheek": {"at": [0, 0.035, -0.10]},
                    "eye": {"at": [0, 0.068, 0.08]},
                    "muzzle": {"at": [0, 0.014, 0.84]},
                },
                "model": [
                    {"id": "rcv", "shape": "profile", "polygon": [[0, -0.032], [0.40, -0.032], [0.40, 0.044], [0, 0.044]], "thickness": 0.054, "material": "steel_dark:2c302f", "bevel": 0.004},
                    {"id": "stock", "shape": "profile", "polygon": [[-0.26, -0.088], [0, -0.028], [0, 0.038], [-0.26, 0.038]], "thickness": 0.046, "material": "rubber:222524", "bevel": 0.006},
                    {"id": "grip", "shape": "profile", "polygon": [[0.02, -0.03], [0.075, -0.03], [0.055, -0.135], [0.015, -0.135]], "thickness": 0.032, "material": "rubber:222524", "bevel": 0.005},
                    {"id": "hg", "shape": "box", "center": [0, 0.002, 0.44], "size": [0.056, 0.056, 0.24], "material": "rubber:262a28"},
                    {"id": "barrel", "shape": "lathe", "profile": [[0, 0.38], [0.014, 0.38], [0.013, 0.78], [0.016, 0.84], [0, 0.84]], "material": "steel_dark:252828", "segments": 12, "center": [0, 0.014, 0]},
                    {"id": "gas_cyl", "shape": "lathe", "profile": [[0, 0.42], [0.012, 0.42], [0.012, 0.72], [0, 0.72]], "material": "steel_dark:303433", "segments": 10, "center": [0, -0.018, 0]},
                    {"id": "ammo_box", "shape": "box", "center": [-0.075, -0.05, 0.24], "size": [0.085, 0.145, 0.11], "material": "car_paint:46523b"},
                    {"id": "bipod_l", "shape": "rod", "from": [-0.02, -0.02, 0.72], "to": [-0.03, -0.04, 0.44], "radius": 0.006, "material": "steel_dark:2a2d2d", "segments": 6},
                    {"id": "bipod_r", "shape": "rod", "from": [0.02, -0.02, 0.72], "to": [0.03, -0.04, 0.44], "radius": 0.006, "material": "steel_dark:2a2d2d", "segments": 6},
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

    # 3. M21 7.62 mm Sniper Rifle (1118 mm, walnut/fiberglass stock, ART II 3-9x scope)
    m21 = {
        "id": "m21",
        "description": "M21 7.62x51 mm Marksman Rifle (1118 mm, kolba drewniana, luneta ART II, 101st Airborne 1985).",
        "item_scale": 1.0,
        "armed": True,
        "hand_kind": {"primary": {"kind": "pistol", "index": "trigger"}, "support": {"kind": "support_under", "socket": "handguard"}},
        "parts": [{
            "id": "body",
            "part": {
                "description": "M21 stock, M14 receiver, 20-rd box magazine, 559 mm barrel, ART II scope",
                "sockets": {
                    "grip": {"at": [0, -0.055, -0.02], "rotation_deg": [62, 180, 0]},
                    "fore": {"at": [0, -0.018, 0.30], "rotation_deg": [0, 0, 180]},
                    "handguard": {"at": [0, -0.015, 0.36], "rotation_deg": [0, 0, 180]},
                    "butt": {"at": [0, -0.045, -0.28]},
                    "cheek": {"at": [0, 0.022, -0.14]},
                    "eye": {"at": [0, 0.072, -0.02]},
                    "muzzle": {"at": [0, 0.012, 0.84]},
                },
                "model": [
                    {"id": "stock", "shape": "profile", "polygon": [[-0.28, -0.105], [-0.04, -0.042], [0.46, -0.026], [0.46, 0.018], [-0.02, 0.018], [-0.28, 0.012]], "thickness": 0.038, "material": "wood_ash_planed:664329", "bevel": 0.006},
                    {"id": "rcv", "shape": "box", "center": [0, 0.022, 0.14], "size": [0.036, 0.034, 0.24], "material": "steel_dark:2c2f30"},
                    {"id": "mag", "shape": "box", "center": [0, -0.075, 0.18], "size": [0.026, 0.115, 0.078], "material": "steel_dark:2b2e2f"},
                    {"id": "barrel", "shape": "lathe", "profile": [[0, 0.24], [0.010, 0.24], [0.009, 0.76], [0.012, 0.84], [0, 0.84]], "material": "steel_dark:272a2b", "segments": 12, "center": [0, 0.014, 0]},
                    {"id": "scope", "shape": "lathe", "profile": [[0, -0.02], [0.020, -0.02], [0.016, 0.04], [0.016, 0.22], [0.024, 0.30], [0, 0.30]], "material": "steel_dark:222526", "segments": 12, "center": [0, 0.068, 0]},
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

    # 4-10: Shoulder-fired / crew-served portable weapons
    specs = [
        ("m47_dragon", "M47 Dragon ATGM (1154 mm, wyrzutnia + celownik dzienny + dwojnóg, US Army 1985).", 1.15, 0.072, "car_paint:4a583e", [
            {"id": "tracker", "shape": "box", "center": [-0.075, 0.055, 0.22], "size": [0.095, 0.085, 0.22], "material": "car_paint:3c4734"},
            {"id": "endcap_f", "shape": "lathe", "profile": [[0, 0.64], [0.082, 0.64], [0.082, 0.70], [0, 0.70]], "material": "rubber:2a2d2b", "segments": 14},
            {"id": "endcap_r", "shape": "lathe", "profile": [[0, -0.46], [0.082, -0.46], [0.082, -0.40], [0, -0.40]], "material": "rubber:2a2d2b", "segments": 14},
        ]),
        ("bgm71_tow", "BGM-71 TOW launcher tube + optical sight unit (US Army 1985).", 1.38, 0.082, "car_paint:48563d", [
            {"id": "sight_unit", "shape": "box", "center": [-0.09, 0.05, 0.18], "size": [0.11, 0.10, 0.28], "material": "steel_dark:383f35"},
            {"id": "flange_r", "shape": "lathe", "profile": [[0, -0.58], [0.095, -0.58], [0.095, -0.52], [0, -0.52]], "material": "steel_dark:2c302e", "segments": 14},
        ]),
        ("fim92_stinger", "FIM-92A Stinger Basic MANPADS (1520 mm, antena IFF, akumulator BCU, US Army 1985).", 1.52, 0.044, "car_paint:4a583e", [
            {"id": "iff_ant", "shape": "box", "center": [0, 0.075, 0.72], "size": [0.16, 0.095, 0.04], "material": "car_paint:4a583e"},
            {"id": "bcu", "shape": "box", "center": [0, -0.075, 0.34], "size": [0.055, 0.085, 0.12], "material": "steel_dark:363a38"},
            {"id": "sight", "shape": "box", "center": [-0.055, 0.035, 0.26], "size": [0.05, 0.055, 0.14], "material": "steel_dark:2c302f"},
        ]),
        ("m224_mortar", "M224 60 mm Lightweight Mortar (1016 mm lufa + plyta oporowa, US Army 1985).", 1.02, 0.038, "steel_dark:3a4238", [
            {"id": "baseplate", "shape": "box", "center": [0, -0.02, -0.38], "size": [0.22, 0.04, 0.22], "material": "car_paint:46523c"},
            {"id": "handle", "shape": "box", "center": [0, 0.045, 0.12], "size": [0.04, 0.06, 0.16], "material": "steel_dark:2c302f"},
        ]),
        ("fagot_9k111", "9K111 Fagot (AT-4 Spigot) ATGM tube + 9P135 sight (USSR VDV 1985).", 1.10, 0.068, "car_paint:4c573c", [
            {"id": "sight_9sh", "shape": "box", "center": [-0.085, 0.045, 0.16], "size": [0.09, 0.09, 0.22], "material": "car_paint:3d4630"},
            {"id": "endcap", "shape": "lathe", "profile": [[0, 0.61], [0.076, 0.61], [0.076, 0.67], [0, 0.67]], "material": "steel_dark:2c302e", "segments": 14},
        ]),
        ("strela3_9k34", "9K34 Strela-3 (SA-14 Gremlin) MANPADS (1470 mm, kulisty akumulator, USSR VDV 1985).", 1.47, 0.042, "car_paint:4d593d", [
            {"id": "sphere_bcu", "shape": "lathe", "profile": [[0, 0.42], [0.048, 0.45], [0.052, 0.49], [0.048, 0.53], [0, 0.56]], "material": "steel_dark:363c32", "segments": 12, "center": [0, -0.068, 0]},
            {"id": "grip_mech", "shape": "box", "center": [0, -0.07, 0.16], "size": [0.048, 0.085, 0.15], "material": "steel_dark:2f3331"},
        ]),
        ("podnos_2b14", "2B14 Podnos 82 mm Mortar (1220 mm lufa + plyta oporowa, USSR VDV 1985).", 1.22, 0.048, "steel_dark:3e4538", [
            {"id": "baseplate", "shape": "box", "center": [0, -0.02, -0.46], "size": [0.26, 0.045, 0.26], "material": "car_paint:4c573c"},
            {"id": "collar", "shape": "lathe", "profile": [[0, 0.12], [0.062, 0.12], [0.062, 0.20], [0, 0.20]], "material": "steel_dark:2e322e", "segments": 12},
        ]),
    ]
    for wid, desc, length, rad, mat, extras in specs:
        rec = _shoulder_weapon(wid, desc, length, rad, mat, extras)
        (WEAPONS_DIR / f"{wid}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")

    print(f"Generated {3 + len(specs)} weapon recipes in {WEAPONS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
