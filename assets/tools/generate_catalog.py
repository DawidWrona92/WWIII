"""Generate assets/asset-catalog.json from simulation/design/unit-catalog-aw06.json (50 canonical cards)."""
from __future__ import annotations

import json
from pathlib import Path

WWIII_ROOT = Path(__file__).resolve().parents[2]
UNIT_CATALOG = WWIII_ROOT / "simulation" / "design" / "unit-catalog-aw06.json"
OUT_PATH = WWIII_ROOT / "assets" / "asset-catalog.json"

# Explicit mapping from canonical card ID -> recipe, category, weapon(s), base hull/archetype
MAPPING = {
    # USA infantry (6)
    "us_rifle": {"category": "character", "recipe": "us_rifle", "base": "us_rifle", "weapons": ["m16a1", "m16a1_m203"]},
    "us_scout": {"category": "character", "recipe": "us_scout", "base": "us_rifle", "weapons": ["m16a1"]},
    "us_assault": {"category": "character", "recipe": "us_assault", "base": "us_rifle", "weapons": ["m16a1_m203", "m60"]},
    "us_engineer": {"category": "character", "recipe": "us_engineer", "base": "us_rifle", "weapons": ["m16a1"]},
    "us_medic": {"category": "character", "recipe": "us_medic", "base": "us_rifle", "weapons": ["m16a1"]},
    "us_cmd": {"category": "character", "recipe": "us_cmd", "base": "us_rifle", "weapons": ["m16a1"]},
    # USA team (6)
    "us_mg": {"category": "character", "recipe": "us_mg", "base": "us_rifle", "weapons": ["m60"]},
    "us_sniper": {"category": "character", "recipe": "us_sniper", "base": "us_rifle", "weapons": ["m21"]},
    "us_dragon": {"category": "character", "recipe": "us_dragon", "base": "us_rifle", "weapons": ["m47_dragon"]},
    "us_tow": {"category": "character", "recipe": "us_tow", "base": "us_rifle", "weapons": ["bgm71_tow"]},
    "us_aa": {"category": "character", "recipe": "us_aa", "base": "us_rifle", "weapons": ["fim92_stinger"]},
    "us_mortar": {"category": "character", "recipe": "us_mortar", "base": "us_rifle", "weapons": ["m224_mortar"]},
    # USA towed (1)
    "us_art": {"category": "vehicle", "recipe": "us_art", "base": "us_art", "weapons": []},
    # USA vehicles (4)
    "us_m151": {"category": "vehicle", "recipe": "us_m151", "base": "us_m151", "weapons": []},
    "us_m35": {"category": "vehicle", "recipe": "us_m35", "base": "us_m35", "weapons": []},
    "us_m35_service": {"category": "vehicle", "recipe": "us_m35_service", "base": "us_m35", "weapons": []},
    "us_m35_c2": {"category": "vehicle", "recipe": "us_m35_c2", "base": "us_m35", "weapons": []},
    # USA air (6)
    "us_uh60": {"category": "air", "recipe": "us_uh60", "base": "us_uh60", "weapons": []},
    "us_uh60_c2": {"category": "air", "recipe": "us_uh60_c2", "base": "us_uh60", "weapons": []},
    "us_uh60_med": {"category": "air", "recipe": "us_uh60_med", "base": "us_uh60", "weapons": []},
    "us_ch47c": {"category": "air", "recipe": "us_ch47c", "base": "us_ch47c", "weapons": []},
    "us_ah1s": {"category": "air", "recipe": "us_ah1s", "base": "us_ah1s", "weapons": []},
    "us_oh58a": {"category": "air", "recipe": "us_oh58a", "base": "us_oh58a", "weapons": []},
    # USSR infantry (6)
    "vdv_rifle": {"category": "character", "recipe": "vdv_rifle", "base": "vdv_rifle", "weapons": ["aks74", "rpk74"]},
    "vdv_scout": {"category": "character", "recipe": "vdv_scout", "base": "vdv_rifle", "weapons": ["aks74"]},
    "vdv_assault": {"category": "character", "recipe": "vdv_assault", "base": "vdv_rifle", "weapons": ["aks74", "rpk74"]},
    "vdv_engineer": {"category": "character", "recipe": "vdv_engineer", "base": "vdv_rifle", "weapons": ["aks74"]},
    "vdv_medic": {"category": "character", "recipe": "vdv_medic", "base": "vdv_rifle", "weapons": ["aks74"]},
    "vdv_cmd": {"category": "character", "recipe": "vdv_cmd", "base": "vdv_rifle", "weapons": ["aks74"]},
    # USSR team (5)
    "vdv_mg": {"category": "character", "recipe": "vdv_mg", "base": "vdv_rifle", "weapons": ["pkm"]},
    "vdv_sniper": {"category": "character", "recipe": "vdv_sniper", "base": "vdv_rifle", "weapons": ["svd"]},
    "vdv_fagot": {"category": "character", "recipe": "vdv_fagot", "base": "vdv_rifle", "weapons": ["fagot_9k111"]},
    "vdv_aa": {"category": "character", "recipe": "vdv_aa", "base": "vdv_rifle", "weapons": ["strela3_9k34"]},
    "vdv_mortar": {"category": "character", "recipe": "vdv_mortar", "base": "vdv_rifle", "weapons": ["podnos_2b14"]},
    # USSR towed (2)
    "vdv_zu": {"category": "vehicle", "recipe": "vdv_zu", "base": "vdv_zu", "weapons": []},
    "vdv_d30": {"category": "vehicle", "recipe": "vdv_d30", "base": "vdv_d30", "weapons": []},
    # USSR vehicles (11)
    "su_uaz": {"category": "vehicle", "recipe": "su_uaz", "base": "uaz", "weapons": []},
    "su_uaz_recon": {"category": "vehicle", "recipe": "su_uaz_recon", "base": "su_uaz", "weapons": []},
    "su_uaz_c2": {"category": "vehicle", "recipe": "su_uaz_c2", "base": "su_uaz", "weapons": []},
    "su_uaz_med": {"category": "vehicle", "recipe": "su_uaz_med", "base": "su_uaz_med", "weapons": []},
    "su_gaz": {"category": "vehicle", "recipe": "su_gaz", "base": "su_gaz", "weapons": []},
    "su_gaz_service": {"category": "vehicle", "recipe": "su_gaz_service", "base": "su_gaz", "weapons": []},
    "su_gaz_c2": {"category": "vehicle", "recipe": "su_gaz_c2", "base": "su_gaz", "weapons": []},
    "su_bmd1": {"category": "vehicle", "recipe": "su_bmd1", "base": "su_bmd1", "weapons": []},
    "su_bmd1k": {"category": "vehicle", "recipe": "su_bmd1k", "base": "su_bmd1", "weapons": []},
    "su_btrd": {"category": "vehicle", "recipe": "su_btrd", "base": "su_btrd", "weapons": []},
    "su_btrd_supply": {"category": "vehicle", "recipe": "su_btrd_supply", "base": "su_btrd", "weapons": []},
    # USSR air (3)
    "su_mi8": {"category": "air", "recipe": "su_mi8", "base": "su_mi8", "weapons": []},
    "su_mi8_med": {"category": "air", "recipe": "su_mi8_med", "base": "su_mi8", "weapons": []},
    "su_mi24": {"category": "air", "recipe": "su_mi24", "base": "su_mi24", "weapons": []},
}


def main() -> int:
    data = json.loads(UNIT_CATALOG.read_text(encoding="utf-8"))
    cards = data["cards"]
    assert len(cards) == 50, f"Expected 50 cards, got {len(cards)}"
    entries = []
    for c in cards:
        cid = c["id"]
        assert cid in MAPPING, f"Missing mapping for {cid}"
        m = MAPPING[cid]
        out_sub = {"character": "characters", "vehicle": "vehicles", "air": "air"}[m["category"]]
        entries.append({
            "id": cid,
            "label": c["label"],
            "faction": c["faction"],
            "origin": c["origin"],
            "kind": c["kind"],
            "headcount": c["headcount"],
            "assetCategory": m["category"],
            "recipe": m["recipe"],
            "baseAsset": m["base"],
            "weapons": m["weapons"],
            "glb": f"assets/out/{out_sub}/{cid}.glb",
            "qc": f"assets/out/{out_sub}/{cid}_qc_views.png",
        })
    catalog = {
        "schema": "alpenfront1985.assets.v1",
        "sourceCatalog": "simulation/design/unit-catalog-aw06.json",
        "cardCount": len(entries),
        "entries": entries,
    }
    OUT_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} entries -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
