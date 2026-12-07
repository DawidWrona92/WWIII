"""Generate all 21 remaining Alpenfront 1985 character recipes (total 23 infantry + team cards)
with controlled Iteration I anatomical diversity (height, age, weight, muscle, facial hair) and authentic 1985 kit."""
from __future__ import annotations

import copy
import json
from pathlib import Path

CHAR_DIR = Path(__file__).resolve().parents[1] / "recipes" / "characters"


def _vdv_beret() -> dict:
    return {
        "kind": "beret",
        "color": [74, 152, 214],
        "material": "cloth",
        "ease": 0.008,
        "thick": 0.004,
        "decorations": [
            {"kind": "points", "azimuth_deg": [0], "height": 0.45, "size": 0.020, "flat": 0.08, "color": [182, 34, 30], "material": "steel_painted", "shape": {"star": 5, "inner": 0.42}}
        ],
    }


def _us_patrol_cap() -> dict:
    return {
        "kind": "cap",
        "color": [72, 90, 58],
        "material": "alpen_us_m81_woodland",
        "ease": 0.007,
        "thick": 0.004,
    }


def main() -> int:
    us_base = json.loads((CHAR_DIR / "us_rifle.json").read_text(encoding="utf-8"))
    vdv_base = json.loads((CHAR_DIR / "vdv_rifle.json").read_text(encoding="utf-8"))

    # (id, weapon, seed, height, age, weight, muscle, beard, skin, hw, light_kit, doc)
    us_specs = [
        ("us_scout", "m16a1", 198511, 1.75, 27, 0.42, 0.56, "none", [188, 146, 114], _us_patrol_cap(), True, "101st Airborne Scout Team (patrol cap, light LBE, M16A1)"),
        ("us_assault", "m16a1_m203", 198512, 1.82, 28, 0.55, 0.68, "stubble", [198, 156, 122], None, False, "101st Airborne Reinforced Rifle Detachment (Grenadier M16A1+M203)"),
        ("us_engineer", "m16a1", 198513, 1.80, 30, 0.58, 0.70, "mustache", [184, 144, 110], None, False, "101st Airborne Engineer Detachment (heavy pack, M16A1)"),
        ("us_medic", "m16a1", 198514, 1.74, 26, 0.45, 0.52, "none", [196, 158, 126], None, True, "101st Airborne Aid Team (medic pack, light armor, M16A1)"),
        ("us_cmd", "m16a1", 198515, 1.81, 35, 0.54, 0.60, "mustache", [192, 150, 118], None, False, "101st Airborne Command Group (SL/Officer + PRC-77 radio pack)"),
        ("us_mg", "m60", 198516, 1.85, 28, 0.62, 0.78, "stubble", [186, 144, 112], None, False, "101st Airborne M60 Machine Gun Team (M60 7.62 mm GPMG)"),
        ("us_sniper", "m21", 198517, 1.77, 31, 0.44, 0.58, "stubble", [190, 150, 116], _us_patrol_cap(), True, "101st Airborne M21 Marksman Team (M21 7.62 mm + ART II scope)"),
        ("us_dragon", "m47_dragon", 198518, 1.79, 26, 0.54, 0.66, "none", [178, 138, 106], None, False, "101st Airborne Dragon ATGM Team (M47 Dragon)"),
        ("us_tow", "bgm71_tow", 198519, 1.81, 29, 0.58, 0.72, "mustache", [194, 152, 120], None, False, "101st Airborne TOW ATGM Team (BGM-71 TOW)"),
        ("us_aa", "fim92_stinger", 198520, 1.78, 26, 0.50, 0.62, "none", [188, 148, 114], None, False, "101st Airborne Stinger Basic Team (FIM-92A Stinger)"),
        ("us_mortar", "m224_mortar", 198521, 1.82, 27, 0.56, 0.70, "stubble", [192, 152, 118], None, False, "101st Airborne M224 60 mm Mortar Team"),
    ]

    for idx, (cid, weapon, seed, height, age, weight, muscle, beard, skin, hw, light_kit, doc) in enumerate(us_specs):
        rec = copy.deepcopy(us_base)
        rec["card_id"] = cid
        rec["_doc"] = doc
        rec["seed"] = seed
        rec["weapon"] = weapon
        ch = rec["character"]
        ch["height"] = height
        ch["age"] = age
        ch["weight"] = weight
        ch["muscle"] = muscle
        ch["beard"] = beard
        # Camo face paint (olive-charcoal field grease) for scouts and snipers
        if cid in ("us_scout", "us_sniper"):
            ch["skin"] = [118, 114, 88]
        else:
            ch["skin"] = skin
        if hw is not None:
            hw_copy = copy.deepcopy(hw)
            if hw_copy.get("material") == "alpen_us_m81_woodland":
                hw_copy["color"] = [86, 104, 70]
            ch["headwear"] = hw_copy
        # Controlled per-unit fabric sun-fade & alpine dust variation (preserving authentic M81 green hue)
        delta = (idx % 4 - 1) * 5
        for g in ch["garments"]:
            if g.get("material") == "alpen_us_m81_woodland":
                g["color"] = [84 + delta, 102 + delta, 68 + delta]
        if light_kit:
            ch["garments"] = [g for g in ch["garments"] if g.get("part") != "pasgt_vest"]
        if cid in ("us_cmd", "us_engineer", "us_medic"):
            for g in ch["garments"]:
                if g.get("kind") == "boxes":
                    g["items"][-1]["size"] = [0.24, 0.34]
                    g["items"][-1]["depth"] = 0.13
                    if cid == "us_medic":
                        g["color"] = [82, 90, 66]
        (CHAR_DIR / f"{cid}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")

    # (id, weapon, seed, height, age, weight, muscle, beard, skin, hw, mat, light_kit, doc)
    vdv_specs = [
        ("vdv_scout", "aks74", 198531, 1.76, 26, 0.44, 0.60, "none", [188, 148, 114], _vdv_beret(), "alpen_vdv_kzs_berezka", True, "VDV Razvedka Scout Team (KZS Berezka camo, blue VDV beret, AKS-74)"),
        ("vdv_assault", "rpk74", 198532, 1.82, 28, 0.56, 0.70, "stubble", [194, 152, 118], None, "alpen_vdv_kzs_berezka", False, "VDV Reinforced Desantniki Detachment (KZS Berezka, SSh-68, RPKS-74)"),
        ("vdv_engineer", "aks74", 198533, 1.79, 29, 0.58, 0.68, "mustache", [186, 146, 112], None, "alpen_vdv_afghanka", False, "VDV Sapper Detachment (Afghanka, SSh-68, heavy sapper pack, AKS-74)"),
        ("vdv_medic", "aks74", 198534, 1.74, 26, 0.45, 0.54, "none", [196, 156, 122], None, "alpen_vdv_afghanka", True, "VDV Medical Team (Afghanka, SSh-68, medical satchel, AKS-74)"),
        ("vdv_cmd", "aks74", 198535, 1.80, 36, 0.55, 0.62, "mustache", [192, 150, 116], _vdv_beret(), "alpen_vdv_afghanka", False, "VDV Command Group (Officer in blue VDV beret + R-107 radio pack, AKS-74)"),
        ("vdv_mg", "pkm", 198536, 1.84, 28, 0.62, 0.76, "stubble", [184, 144, 110], None, "alpen_vdv_afghanka", False, "VDV PKM Machine Gun Team (PKM 7.62 mm)"),
        ("vdv_sniper", "svd", 198537, 1.77, 30, 0.44, 0.58, "stubble", [190, 148, 114], _vdv_beret(), "alpen_vdv_kzs_berezka", True, "VDV SVD Sniper Team (KZS Berezka camo, SVD Dragunov)"),
        ("vdv_fagot", "fagot_9k111", 198538, 1.78, 27, 0.52, 0.64, "none", [188, 146, 114], None, "alpen_vdv_afghanka", False, "VDV 9K111 Fagot ATGM Team"),
        ("vdv_aa", "strela3_9k34", 198539, 1.79, 26, 0.50, 0.62, "none", [192, 150, 118], None, "alpen_vdv_afghanka", False, "VDV 9K34 Strela-3 MANPADS Team"),
        ("vdv_mortar", "podnos_2b14", 198540, 1.81, 28, 0.58, 0.70, "stubble", [186, 146, 112], None, "alpen_vdv_afghanka", False, "VDV 2B14 Podnos 82 mm Mortar Team"),
    ]

    for idx, (cid, weapon, seed, height, age, weight, muscle, beard, skin, hw, mat, light_kit, doc) in enumerate(vdv_specs):
        rec = copy.deepcopy(vdv_base)
        rec["card_id"] = cid
        rec["_doc"] = doc
        rec["seed"] = seed
        rec["weapon"] = weapon
        ch = rec["character"]
        ch["height"] = height
        ch["age"] = age
        ch["weight"] = weight
        ch["muscle"] = muscle
        ch["beard"] = beard
        # Camo face paint on VDV Razvedka scouts & snipers
        if cid in ("vdv_scout", "vdv_sniper"):
            ch["skin"] = [122, 116, 86]
        else:
            ch["skin"] = skin
        if hw is not None:
            ch["headwear"] = copy.deepcopy(hw)
        delta = (idx % 4 - 1) * 5
        for g in ch["garments"]:
            if g.get("part") in ("vdv_afghanka_shirt", "vdv_afghanka_trousers"):
                g["material"] = mat
                if mat == "alpen_vdv_kzs_berezka":
                    g["color"] = [96 + delta, 112 + delta, 68 + delta]
                else:
                    g["color"] = [148 + delta, 138 + delta, 96 + delta]
        if light_kit:
            ch["garments"] = [g for g in ch["garments"] if g.get("part") != "6b2_vest"]
        if cid in ("vdv_cmd", "vdv_engineer", "vdv_medic"):
            for g in ch["garments"]:
                if g.get("kind") == "boxes":
                    g["items"][-1]["size"] = [0.25, 0.34]
                    g["items"][-1]["depth"] = 0.13
        (CHAR_DIR / f"{cid}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")

    print(f"Generated {len(us_specs) + len(vdv_specs)} Iteration I upgraded character recipes in {CHAR_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
