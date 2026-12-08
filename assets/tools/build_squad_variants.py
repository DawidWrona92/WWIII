#!/usr/bin/env python3
"""Alpenfront 1985 — Realistic Infantry Squad Compositions, Role Variants & Anti-Clone Diversity.

1. Generates 20 new role & visual-diversity character models (10 USA + 10 VDV) in Kuźnia Postaci:
   - Iconic 1985 VDV "Mockba" blue/white sneakers (adidasy) & US recon trainers
   - Patrol caps, M81 boonie hats, Soviet Afghanka panama hats, VDV blue berets, helmet goggles
   - 3D aviator sunglasses (head-attached), chest binoculars, PRC-77/R-107 radio whip antennas
   - Crossed metallic brass ammo belts (pasy amunicyjne), spare ATGM tubes & mortar shell packs
2. Exports engine-ready `assets/squad-compositions.json` mapping all 23 infantry cards (89 soldiers)
   to exact member roles, weapons, 3D model paths, visual traits, and squad tactical abilities.
3. Renders squad diversity visual QC sheets (USA & VDV).
NOTE: Infantry animations are intentionally NOT modified (awaiting dedicated Kuźnia Postaci animation module).
"""
from __future__ import annotations

import concurrent.futures
import copy
import json
import sys
import time
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets" / "tools"))

from forge_env import ASSETS_ROOT, CHARACTERS_DIR, WWIII_ROOT, bootstrap, make_contact_sheet, render_character_qc  # noqa: E402

VAR_RECIPE_DIR = CHARACTERS_DIR / "variants"
VAR_OUT_DIR = ASSETS_ROOT / "out" / "characters" / "variants"
SQUAD_MANIFEST_PATH = ASSETS_ROOT / "squad-compositions.json"


# ---------------------------------------------------------------------------
# Headwear, Footwear & Gear Presets (100% authentic 1985 Cold War kit)
# ---------------------------------------------------------------------------
def _hw_us_patrol_cap() -> dict:
    return {"kind": "cap", "material": "alpen_us_m81_woodland", "ease": 0.007, "thick": 0.004}


def _hw_us_boonie() -> dict:
    return {
        "kind": "hat", "material": "alpen_us_m81_woodland", "ease": 0.008, "thick": 0.004,
        "decorations": [{"kind": "band", "height": [0.14, 0.24], "color": [54, 62, 44], "material": "cloth"}],
    }


def _hw_vdv_beret() -> dict:
    return {
        "kind": "beret", "color": [74, 152, 214], "material": "cloth", "ease": 0.008, "thick": 0.004,
        "decorations": [
            {"kind": "points", "azimuth_deg": [0], "height": 0.45, "size": 0.020, "flat": 0.08,
             "color": [182, 34, 30], "material": "steel_painted", "shape": {"star": 5, "inner": 0.42}}
        ],
    }


def _hw_vdv_panama() -> dict:
    """Authentic Soviet M81 Afghanka 'Panamka': rounded domed crown (no cowboy dent),
    soft sloping circular brim, red 5-pointed Soviet star on front, and black front chinstrap band."""
    return {
        "kind": "hat",
        "color": [150, 138, 94],
        "material": "cloth",
        "ease": 0.010,
        "thick": 0.004,
        "smooth": 14,
        "edge": [[0.0, 0.022], [0.8, 0.022], [1.5, 0.020], [2.4, 0.018], [3.14, 0.018]],
        "construction": "form",
        "form": {
            "rise": 0.042,
            "profile": [
                [0.0, 1.02, 0.0],
                [0.32, 0.98, 0.38],
                [0.64, 0.80, 0.76],
                [0.88, 0.44, 0.95],
                [1.0, 0.0, 1.0],
            ],
        },
        "sheets": [
            {
                "from": 0.0,
                "to": 3.15,
                "length": [[0.0, 0.056], [1.2, 0.054], [2.2, 0.056], [3.14, 0.058]],
                "angle": 36.0,
                "thick": 0.004,
                "rows": 4,
            }
        ],
        "decorations": [
            # Black leather chinstrap resting along the front brim junction
            {"kind": "band", "height": [0.02, 0.14], "color": [22, 22, 24], "material": "leather"},
            # Red 5-pointed Soviet star badge centered on the front of the rounded crown
            {"kind": "points", "azimuth_deg": [0], "height": 0.48, "size": 0.022, "flat": 0.08,
             "color": [186, 32, 28], "material": "steel_painted", "shape": {"star": 5, "inner": 0.42}},
        ],
    }


def _hw_vdv_kepi() -> dict:
    return {"kind": "cap", "color": [144, 132, 90], "material": "cloth", "ease": 0.007, "thick": 0.004}


def _fw_vdv_mockba_sneakers() -> dict:
    """Iconic 1985 Soviet VDV 'Mockba' blue-and-white sneakers (adidasy) worn in Afghanistan & alpine ops."""
    return {
        "kind": "sneakers", "height": 0.115, "sole": 0.024, "lacing": "laces", "laces": 5,
        "upper": [38, 72, 142], "sole_color": [234, 232, 226], "lace_color": [242, 242, 238],
        "toe_cap": 0.036, "material": "cloth", "sole_material": "rubber",
    }


def _fw_us_trainers() -> dict:
    """1985 US grey/navy lightweight running trainers worn by select recon/spotter teams."""
    return {
        "kind": "sneakers", "height": 0.115, "sole": 0.024, "lacing": "laces", "laces": 5,
        "upper": [108, 114, 122], "sole_color": [230, 228, 222], "lace_color": [238, 238, 234],
        "toe_cap": 0.035, "material": "cloth", "sole_material": "rubber",
    }


def _band_brass_ammo(side: str = "lr") -> dict:
    """Crossed metallic brass 7.62mm ammo belt draped diagonally across chest."""
    if side == "lr":
        frm, to = [-0.135, 1.46], [0.165, 1.00]
    else:
        frm, to = [0.135, 1.46], [-0.165, 1.00]
    return {
        "kind": "band", "slot": f"ammo_belt_{side}", "part": f"ammo_belt_{side}",
        "color": [182, 150, 58], "material": "metal", "width": 0.062,
        "diagonal": {"from": frm, "to": to},
    }


def _band_40mm_grenade() -> dict:
    """Olive-drab 40mm M203 grenade bandolier across chest."""
    return {
        "kind": "band", "slot": "grenade_bandolier", "part": "grenade_bandolier",
        "color": [74, 86, 56], "material": "cloth", "width": 0.072,
        "diagonal": {"from": [-0.13, 1.46], "to": [0.16, 1.02]},
    }


# ---------------------------------------------------------------------------
# 3D FK-attached Role Props (sunglasses on head, binoculars/radio/tubes on chest)
# ---------------------------------------------------------------------------
def _attach_role_props(sk, parts, props: list[str]) -> None:
    """Attach clean 3D rigid props to skeleton joints (`head`, `chest`) via BodyParts.pieces."""
    if not props:
        return
    from mpx.mesh import Mesh, box, cylinder, merge, rotate_x, rotate_y, rotate_z, translate

    head_meshes: list[Mesh] = []
    chest_meshes: list[Mesh] = []

    if "sunglasses" in props:
        # 1985 Aviator sunglasses aligned to MakeHuman eye level (y=0.052 in head frame)
        lens_l = box((0.044, 0.026, 0.010), "rubber", origin="center").transformed(translate(-0.032, 0.052, 0.122))
        lens_r = box((0.044, 0.026, 0.010), "rubber", origin="center").transformed(translate(0.032, 0.052, 0.122))
        frame_l = box((0.048, 0.030, 0.008), "alpen_gunmetal_worn", origin="center").transformed(translate(-0.032, 0.052, 0.119))
        frame_r = box((0.048, 0.030, 0.008), "alpen_gunmetal_worn", origin="center").transformed(translate(0.032, 0.052, 0.119))
        bridge = box((0.028, 0.006, 0.008), "alpen_gunmetal_worn", origin="center").transformed(translate(0.0, 0.058, 0.121))
        arm_l = box((0.006, 0.006, 0.095), "alpen_gunmetal_worn", origin="center").transformed(translate(-0.056, 0.056, 0.072))
        arm_r = box((0.006, 0.006, 0.095), "alpen_gunmetal_worn", origin="center").transformed(translate(0.056, 0.056, 0.072))
        head_meshes.extend([lens_l, lens_r, frame_l, frame_r, bridge, arm_l, arm_r])

    if "helmet_goggles" in props:
        # SWDG / dust goggles strapped across forehead of helmet
        g_l = box((0.056, 0.036, 0.022), "glass", origin="center").transformed(translate(-0.038, 0.135, 0.118))
        g_r = box((0.056, 0.036, 0.022), "glass", origin="center").transformed(translate(0.038, 0.135, 0.118))
        g_rim = box((0.145, 0.042, 0.018), "rubber", origin="center").transformed(translate(0.0, 0.135, 0.112))
        head_meshes.extend([g_l, g_r, g_rim])

    if "binoculars" in props:
        # Field binoculars hanging on chest (+Z forward in chest frame)
        b_l = cylinder(0.024, 0.11, 12, "alpen_gunmetal_worn").transformed(rotate_x(90)).transformed(translate(-0.030, 0.04, 0.145))
        b_r = cylinder(0.024, 0.11, 12, "alpen_gunmetal_worn").transformed(rotate_x(90)).transformed(translate(0.030, 0.04, 0.145))
        b_br = box((0.055, 0.022, 0.045), "rubber", origin="center").transformed(translate(0.0, 0.04, 0.145))
        chest_meshes.extend([b_l, b_r, b_br])

    if "radio_antenna" in props:
        # PRC-77 / R-107 field radio pack on back + whip antenna anchored directly into top of radio
        pack = box((0.24, 0.30, 0.12), "alpen_us_carc_green", origin="center").transformed(translate(0.0, 0.02, -0.175))
        ant = cylinder(0.006, 0.78, 8, "alpen_gunmetal_worn").transformed(translate(-0.085, 0.15, -0.175))
        chest_meshes.extend([pack, ant])

    if "atgm_tube" in props:
        # Spare TOW / Fagot reload missile tube strapped diagonally across loader's back (centered)
        tube = cylinder(0.064, 0.86, 14, "alpen_su_4bo_green").transformed(translate(0.0, -0.43, 0.0)).transformed(rotate_z(24)).transformed(translate(0.0, 0.04, -0.185))
        cap1 = cylinder(0.072, 0.06, 14, "rubber").transformed(translate(0.0, 0.40, 0.0)).transformed(rotate_z(24)).transformed(translate(0.0, 0.04, -0.185))
        cap2 = cylinder(0.072, 0.06, 14, "rubber").transformed(translate(0.0, -0.46, 0.0)).transformed(rotate_z(24)).transformed(translate(0.0, 0.04, -0.185))
        chest_meshes.extend([tube, cap1, cap2])

    if "mortar_pack" in props:
        # Twin mortar bomb carrier tubes centered flush on ammo bearer's back
        t1 = cylinder(0.048, 0.50, 12, "alpen_us_carc_green").transformed(translate(-0.065, -0.22, -0.18))
        t2 = cylinder(0.048, 0.50, 12, "alpen_us_carc_green").transformed(translate(0.065, -0.22, -0.18))
        chest_meshes.extend([t1, t2])

    if "ammo_box_pack" in props:
        # Metal 7.62mm belted ammo can strapped to assistant gunner's back
        can = box((0.26, 0.20, 0.14), "alpen_us_carc_green", origin="center").transformed(translate(0.0, 0.02, -0.18))
        chest_meshes.extend([can])

    if head_meshes and "head" in sk.joints:
        m = merge(*head_meshes)
        parts.pieces["head"] = merge(parts.pieces["head"], m) if "head" in parts.pieces else m
    if chest_meshes and "chest" in sk.joints:
        m = merge(*chest_meshes)
        parts.pieces["chest"] = merge(parts.pieces["chest"], m) if "chest" in parts.pieces else m


# ---------------------------------------------------------------------------
# 20 New Role & Visual-Diversity Character Variant Definitions (10 USA + 10 VDV)
# ---------------------------------------------------------------------------
VARIANT_SPECS: list[dict] = [
    # --- USA (10) ---
    {
        "id": "us_sl", "base": "us_rifle", "weapon": "m16a1", "seed": 198601,
        "height": 1.81, "age": 32, "weight": 0.52, "muscle": 0.62, "beard": "mustache", "skin": [192, 150, 118],
        "headwear": _hw_us_patrol_cap(), "footwear": None, "light_kit": False,
        "extra_garments": [], "props": ["sunglasses", "binoculars", "radio_antenna"],
        "traits": ["M81 patrol cap", "okulary przeciwsłoneczne", "lornetka", "radiostacja PRC-77 z anteną"],
    },
    {
        "id": "us_rifle_v2", "base": "us_rifle", "weapon": "m16a1", "seed": 198602,
        "height": 1.76, "age": 23, "weight": 0.46, "muscle": 0.56, "beard": "stubble", "skin": [182, 142, 108],
        "headwear": None, "footwear": None, "light_kit": False,
        "extra_garments": [], "props": ["helmet_goggles"],
        "traits": ["hełm PASGT z goglami SWDG", "zarost"],
    },
    {
        "id": "us_rifle_v3", "base": "us_rifle", "weapon": "m16a1", "seed": 198603,
        "height": 1.83, "age": 29, "weight": 0.54, "muscle": 0.66, "beard": "none", "skin": [140, 98, 72],
        "headwear": _hw_us_boonie(), "footwear": None, "light_kit": True,
        "extra_garments": [], "props": ["sunglasses"],
        "traits": ["kapelusz boonie M81", "okulary przeciwsłoneczne", "lekki oporządzenie ALICE"],
    },
    {
        "id": "us_grenadier", "base": "us_rifle", "weapon": "m16a1_m203", "seed": 198604,
        "height": 1.80, "age": 27, "weight": 0.56, "muscle": 0.68, "beard": "stubble", "skin": [196, 154, 120],
        "headwear": None, "footwear": None, "light_kit": False,
        "extra_garments": [_band_40mm_grenade()], "props": ["helmet_goggles"],
        "traits": ["granatnik M203 40 mm", "pas amunicyjny 40 mm na piersi", "gogle na hełmie"],
    },
    {
        "id": "us_mg_asst", "base": "us_rifle", "weapon": "m16a1", "seed": 198605,
        "height": 1.82, "age": 25, "weight": 0.58, "muscle": 0.72, "beard": "none", "skin": [188, 146, 114],
        "headwear": None, "footwear": None, "light_kit": False,
        "extra_garments": [_band_brass_ammo("lr"), _band_brass_ammo("rl")], "props": ["ammo_box_pack"],
        "traits": ["skrzyżowane mosiężne pasy amunicyjne 7.62 mm", "skrzynka amunicyjna na plecach"],
    },
    {
        "id": "us_mortar_loader", "base": "us_rifle", "weapon": "m16a1", "seed": 198607,
        "height": 1.81, "age": 26, "weight": 0.56, "muscle": 0.70, "beard": "stubble", "skin": [186, 144, 112],
        "headwear": None, "footwear": None, "light_kit": False,
        "extra_garments": [], "props": ["helmet_goggles", "mortar_pack"],
        "traits": ["zasobnik z granatami moździerzowymi 60 mm na plecach", "gogle na hełmie"],
    },
    {
        "id": "us_spotter", "base": "us_rifle", "weapon": "m16a1", "seed": 198608,
        "height": 1.75, "age": 30, "weight": 0.44, "muscle": 0.58, "beard": "stubble", "skin": [118, 114, 88],
        "headwear": _hw_us_boonie(), "footwear": _fw_us_trainers(), "light_kit": True,
        "extra_garments": [], "props": ["binoculars"],
        "traits": ["kapelusz boonie M81", "adidasy/buty sportowe zwiadu", "lornetka", "malowanie maskujące twarzy"],
    },
    # --- USSR / VDV (6) ---
    {
        "id": "vdv_sl", "base": "vdv_rifle", "weapon": "aks74", "seed": 198621,
        "height": 1.80, "age": 33, "weight": 0.54, "muscle": 0.64, "beard": "mustache", "skin": [192, 150, 116],
        "headwear": _hw_vdv_beret(), "footwear": None, "light_kit": False, "mat": "afghanka",
        "extra_garments": [], "props": ["binoculars", "radio_antenna"],
        "traits": ["błękitny beret WDW z gwiazdą", "lornetka", "radiostacja R-107 z anteną"],
    },
    {
        "id": "vdv_rifle_v2", "base": "vdv_rifle", "weapon": "aks74", "seed": 198622,
        "height": 1.77, "age": 25, "weight": 0.46, "muscle": 0.60, "beard": "none", "skin": [188, 148, 114],
        "headwear": _hw_vdv_panama(), "footwear": _fw_vdv_mockba_sneakers(), "light_kit": True, "mat": "afghanka",
        "extra_garments": [], "props": ["sunglasses"],
        "traits": ["afgańska panamka", "okulary przeciwsłoneczne", "kultowe adidasy 'Moskwa' (niebiesko-białe)", "lekka kamizelka"],
    },
    {
        "id": "vdv_rifle_v3", "base": "vdv_rifle", "weapon": "aks74", "seed": 198623,
        "height": 1.82, "age": 25, "weight": 0.52, "muscle": 0.66, "beard": "stubble", "skin": [194, 154, 120],
        "headwear": None, "footwear": _fw_vdv_mockba_sneakers(), "light_kit": False, "mat": "berezka",
        "extra_garments": [], "props": ["helmet_goggles"],
        "traits": ["kombinezon KZS Bieriezka", "adidasy 'Moskwa'", "hełm SSh-68 z goglami"],
    },
    {
        "id": "vdv_mg_asst", "base": "vdv_rifle", "weapon": "aks74", "seed": 198625,
        "height": 1.81, "age": 25, "weight": 0.56, "muscle": 0.70, "beard": "none", "skin": [190, 148, 114],
        "headwear": None, "footwear": None, "light_kit": False, "mat": "afghanka",
        "extra_garments": [_band_brass_ammo("lr"), _band_brass_ammo("rl")], "props": ["ammo_box_pack"],
        "traits": ["skrzyżowane taśmy 7.62x54R na piersi", "skrzynka amunicyjna PKM na plecach"],
    },
    {
        "id": "vdv_at_loader", "base": "vdv_rifle", "weapon": "aks74", "seed": 198626,
        "height": 1.78, "age": 25, "weight": 0.50, "muscle": 0.62, "beard": "none", "skin": [192, 152, 118],
        "headwear": _hw_vdv_kepi(), "footwear": None, "light_kit": False, "mat": "butan",
        "extra_garments": [], "props": ["atgm_tube"],
        "traits": ["kamuflaż TTsKO Butan", "czapka polowa kepi", "zapasowa tuba PPK Fagot na plecach"],
    },
    {
        "id": "vdv_spotter", "base": "vdv_rifle", "weapon": "aks74", "seed": 198628,
        "height": 1.76, "age": 28, "weight": 0.45, "muscle": 0.60, "beard": "stubble", "skin": [122, 116, 86],
        "headwear": _hw_vdv_beret(), "footwear": _fw_vdv_mockba_sneakers(), "light_kit": True, "mat": "klmk",
        "extra_garments": [], "props": ["binoculars"],
        "traits": ["kombinezon KLMK Bieriezka (srebrny liść)", "błękitny beret WDW", "adidasy 'Moskwa'", "lornetka", "kamuflaż twarzy"],
    },
]


def _model_path(mid: str) -> str:
    if any(v["id"] == mid for v in VARIANT_SPECS):
        return f"assets/out/characters/variants/{mid}.glb"
    return f"assets/out/characters/{mid}.glb"


def _m(role_pl: str, role_en: str, weapon: str, model_id: str, abilities: list[str]) -> dict:
    return {
        "role_pl": role_pl,
        "role_en": role_en,
        "weapon": weapon,
        "model_id": model_id,
        "model_glb": _model_path(model_id),
        "abilities": abilities,
    }


# ---------------------------------------------------------------------------
# Complete 23-Squad Realistic Composition & Abilities Table (89 soldiers total)
# ---------------------------------------------------------------------------
SQUAD_COMPOSITIONS: dict[str, dict] = {
    # === USA 101st Airborne (12 squads) ===
    "us_rifle": {
        "faction": "USA", "label": "US Airborne Rifle Squad (1985)", "headcount": 9,
        "squad_abilities": ["salwa_granatnikow_m203", "zaslona_dymna", "ogien_skupiony", "przejmowanie_sektorow"],
        "members": [
            _m("Dowódca drużyny (SL)", "Squad Leader", "m16a1", "us_sl", ["dowodzenie_druzyna", "lornetka_rozpoznanie"]),
            _m("Grenadier 1 (M203)", "Grenadier A", "m16a1_m203", "us_grenadier", ["granatnik_40mm_he", "granatnik_40mm_dym"]),
            _m("Grenadier 2 (M203)", "Grenadier B", "m16a1_m203", "us_assault", ["granatnik_40mm_he", "granatnik_40mm_dym"]),
            _m("Strzelec 1", "Rifleman 1", "m16a1", "us_rifle", ["ogien_karabinowy"]),
            _m("Strzelec 2 (gogle)", "Rifleman 2", "m16a1", "us_rifle_v2", ["ogien_karabinowy"]),
            _m("Strzelec 3 (boonie + okulary)", "Rifleman 3", "m16a1", "us_rifle_v3", ["ogien_karabinowy"]),
            _m("Strzelec 4", "Rifleman 4", "m16a1", "us_rifle", ["ogien_karabinowy"]),
            _m("Strzelec 5 (gogle)", "Rifleman 5", "m16a1", "us_rifle_v2", ["ogien_karabinowy"]),
            _m("Strzelec 6 (boonie)", "Rifleman 6", "m16a1", "us_rifle_v3", ["ogien_karabinowy"]),
        ],
    },
    "us_scout": {
        "faction": "USA", "label": "US Airborne Scout Team", "headcount": 4,
        "squad_abilities": ["zwiad_optyczny_daleki", "oznaczanie_celow_artylerii", "skryty_marsz", "zaslona_dymna"],
        "members": [
            _m("Dowódca zwiadu", "Recon Leader", "m16a1", "us_sl", ["dowodzenie_druzyna", "lornetka_rozpoznanie"]),
            _m("Zwiadowca-obserwator (adidasy)", "Spotter", "m16a1", "us_spotter", ["oznaczanie_celow", "skryty_marsz"]),
            _m("Zwiadowca 1", "Scout 1", "m16a1", "us_scout", ["skryty_marsz"]),
            _m("Zwiadowca 2 (boonie + okulary)", "Scout 2", "m16a1", "us_rifle_v3", ["skryty_marsz"]),
        ],
    },
    "us_assault": {
        "faction": "USA", "label": "US Reinforced Assault Detachment", "headcount": 8,
        "squad_abilities": ["ogien_zaporowy_m60", "salwa_granatnikow_m203", "szturm_bliski", "zaslona_dymna"],
        "members": [
            _m("Dowódca grupy szturmowej", "Assault Leader", "m16a1", "us_sl", ["dowodzenie_druzyna", "szturm_bliski"]),
            _m("Strzelec KM M60", "M60 Gunner", "m60", "us_mg", ["ogien_zaporowy_m60"]),
            _m("Amunicyjny M60 (pasy 7.62 mm)", "M60 Assistant", "m16a1", "us_mg_asst", ["podawanie_tasm_762"]),
            _m("Grenadier 1 (M203)", "Grenadier 1", "m16a1_m203", "us_grenadier", ["granatnik_40mm_he"]),
            _m("Grenadier 2 (M203)", "Grenadier 2", "m16a1_m203", "us_assault", ["granatnik_40mm_he"]),
            _m("Szturmowiec 1 (gogle)", "Assaultman 1", "m16a1", "us_rifle_v2", ["szturm_bliski"]),
            _m("Szturmowiec 2 (boonie + okulary)", "Assaultman 2", "m16a1", "us_rifle_v3", ["szturm_bliski"]),
            _m("Szturmowiec 3", "Assaultman 3", "m16a1", "us_rifle", ["szturm_bliski"]),
        ],
    },
    "us_mg": {
        "faction": "USA", "label": "US M60 Machine Gun Team", "headcount": 3,
        "squad_abilities": ["ogien_zaporowy_m60", "rozstawienie_dwonogu", "przygwozdzenie_piechoty"],
        "members": [
            _m("Celowniczy M60", "M60 Gunner", "m60", "us_mg", ["ogien_zaporowy_m60", "rozstawienie_dwonogu"]),
            _m("Amunicyjny M60 (pasy 7.62 mm)", "Assistant Gunner", "m16a1", "us_mg_asst", ["podawanie_tasm_762", "wymiana_lufy"]),
            _m("Dowódca / obserwator", "Team Leader", "m16a1", "us_sl", ["korygowanie_ognia"]),
        ],
    },
    "us_sniper": {
        "faction": "USA", "label": "US M21 Sniper Team", "headcount": 2,
        "squad_abilities": ["strzal_precyzyjny", "zwiad_optyczny_daleki", "maskowanie_terenowe"],
        "members": [
            _m("Strzelec wyborowy M21", "Sniper", "m21", "us_sniper", ["strzal_precyzyjny", "maskowanie_terenowe"]),
            _m("Obserwator (boonie + adidasy)", "Spotter", "m16a1", "us_spotter", ["lornetka_rozpoznanie", "oznaczanie_celow"]),
        ],
    },
    "us_dragon": {
        "faction": "USA", "label": "US M47 Dragon ATGM Team", "headcount": 3,
        "squad_abilities": ["ogien_ppanc_dragon", "zasadzka_ppanc"],
        "members": [
            _m("Operator M47 Dragon", "Dragon Gunner", "m47_dragon", "us_dragon", ["ogien_ppanc_dragon"]),
            _m("Amunicyjny PPK", "Missile Bearer", "m16a1", "us_mortar_loader", ["przeladowanie_ppk"]),
            _m("Osłona / obserwator", "Security / Spotter", "m16a1", "us_rifle_v2", ["ochrona_zespolu"]),
        ],
    },
    "us_tow": {
        "faction": "USA", "label": "US BGM-71 TOW ATGM Team", "headcount": 3,
        "squad_abilities": ["ogien_ppanc_tow", "rozstawienie_trojnogu", "dalekie_zwalczanie_pancerza"],
        "members": [
            _m("Celowniczy BGM-71 TOW", "TOW Gunner", "bgm71_tow", "us_tow", ["ogien_ppanc_tow", "rozstawienie_trojnogu"]),
            _m("Ładowaczy TOW", "TOW Loader", "m16a1", "us_mortar_loader", ["przeladowanie_ppk"]),
            _m("Dowódca / obserwator", "Team Leader", "m16a1", "us_sl", ["korygowanie_ognia"]),
        ],
    },
    "us_aa": {
        "faction": "USA", "label": "US FIM-92A Stinger Team", "headcount": 2,
        "squad_abilities": ["obrona_plot_stinger", "wczesne_ostrzeganie_lotnicze"],
        "members": [
            _m("Operator FIM-92 Stinger", "Stinger Gunner", "fim92_stinger", "us_aa", ["obrona_plot_stinger"]),
            _m("Obserwator OPL / amunicyjny", "Air Spotter", "m16a1", "us_spotter", ["wczesne_ostrzeganie_lotnicze", "przeladowanie_plot"]),
        ],
    },
    "us_mortar": {
        "faction": "USA", "label": "US M224 60 mm Mortar Team", "headcount": 4,
        "squad_abilities": ["ogien_posredni_60mm", "salwa_dymna_mozdzierza", "rozstawienie_mozdzierza"],
        "members": [
            _m("Celowniczy moździerza M224", "Mortar Gunner", "m224_mortar", "us_mortar", ["ogien_posredni_60mm", "rozstawienie_mozdzierza"]),
            _m("Ładowaczy 1 (zasobnik)", "Ammo Bearer 1", "m16a1", "us_mortar_loader", ["podawanie_granatow_60mm"]),
            _m("Ładowaczy 2 (gogle)", "Ammo Bearer 2", "m16a1", "us_rifle_v2", ["podawanie_granatow_60mm"]),
            _m("Dowódca działonu", "Squad Leader", "m16a1", "us_sl", ["korygowanie_ognia"]),
        ],
    },
    "us_engineer": {
        "faction": "USA", "label": "US Airborne Engineer Detachment", "headcount": 5,
        "squad_abilities": ["naprawa_polowa", "rozminowanie_i_torowanie", "ladunki_wyburzeniowe", "budowa_umocnien"],
        "members": [
            _m("Dowódca saperów", "Engineer Leader", "m16a1", "us_sl", ["dowodzenie_druzyna"]),
            _m("Saper 1", "Sapper 1", "m16a1", "us_engineer", ["naprawa_polowa", "ladunki_wyburzeniowe"]),
            _m("Saper 2 (gogle)", "Sapper 2", "m16a1", "us_rifle_v2", ["naprawa_polowa", "rozminowanie_i_torowanie"]),
            _m("Saper 3", "Sapper 3", "m16a1", "us_engineer", ["budowa_umocnien"]),
            _m("Saper 4 (boonie)", "Sapper 4", "m16a1", "us_rifle_v3", ["rozminowanie_i_torowanie"]),
        ],
    },
    "us_medic": {
        "faction": "USA", "label": "US Airborne Aid Team", "headcount": 3,
        "squad_abilities": ["opatrywanie_polowe", "ewakuacja_rannych", "zaslona_dymna"],
        "members": [
            _m("Starszy ratownik", "Senior Medic", "m16a1", "us_medic", ["opatrywanie_polowe"]),
            _m("Ratownik 2 (boonie + okulary)", "Medic 2", "m16a1", "us_rifle_v3", ["opatrywanie_polowe", "ewakuacja_rannych"]),
            _m("Osłona sanitarna", "Aid Security", "m16a1", "us_rifle_v2", ["ewakuacja_rannych"]),
        ],
    },
    "us_cmd": {
        "faction": "USA", "label": "US Airborne Command Group", "headcount": 4,
        "squad_abilities": ["aura_dowodzenia_c2", "wezwanie_wsparcia_artylerii", "wezwanie_zrzutu_zaopatrzenia"],
        "members": [
            _m("Dowódca kompanii / plutonu", "Officer", "m16a1", "us_cmd", ["aura_dowodzenia_c2", "wezwanie_wsparcia_artylerii"]),
            _m("Radiotelegrafista (RTO)", "Radio Operator", "m16a1", "us_sl", ["wezwanie_zrzutu_zaopatrzenia"]),
            _m("Ochrona sztabu 1", "HQ Security 1", "m16a1", "us_rifle_v2", ["ochrona_zespolu"]),
            _m("Ochrona sztabu 2", "HQ Security 2", "m16a1", "us_rifle_v3", ["ochrona_zespolu"]),
        ],
    },

    # === USSR / VDV Desantniki (11 squads) ===
    "vdv_rifle": {
        "faction": "USSR", "label": "VDV Desantniki Rifle Squad (1985)", "headcount": 6,
        "squad_abilities": ["ogien_zaporowy_rpk74", "zaslona_dymna", "desant_szturmowy", "przejmowanie_sektorow"],
        "members": [
            _m("Dowódca drużyny (beret + radio)", "Squad Leader", "aks74", "vdv_sl", ["dowodzenie_druzyna", "lornetka_rozpoznanie"]),
            _m("Celowniczy RPKS-74", "RPK-74 Gunner", "rpk74", "vdv_assault", ["ogien_zaporowy_rpk74"]),
            _m("Desantnik 1 (SSh-68)", "Rifleman 1", "aks74", "vdv_rifle", ["ogien_karabinowy"]),
            _m("Desantnik 2 (panamka + adidasy)", "Rifleman 2", "aks74", "vdv_rifle_v2", ["ogien_karabinowy"]),
            _m("Desantnik 3 (KZS + adidasy)", "Rifleman 3", "aks74", "vdv_rifle_v3", ["ogien_karabinowy"]),
            _m("Desantnik 4 (SSh-68)", "Rifleman 4", "aks74", "vdv_rifle", ["ogien_karabinowy"]),
        ],
    },
    "vdv_scout": {
        "faction": "USSR", "label": "VDV Razvedka Scout Team", "headcount": 4,
        "squad_abilities": ["zwiad_optyczny_daleki", "oznaczanie_celow_artylerii", "skryty_marsz", "zaslona_dymna"],
        "members": [
            _m("Dowódca zwiadu WDW", "Razvedka Leader", "aks74", "vdv_sl", ["dowodzenie_druzyna", "lornetka_rozpoznanie"]),
            _m("Zwiadowca-obserwator (adidasy)", "Spotter", "aks74", "vdv_spotter", ["oznaczanie_celow", "skryty_marsz"]),
            _m("Zwiadowca 1 (KZS)", "Scout 1", "aks74", "vdv_scout", ["skryty_marsz"]),
            _m("Zwiadowca 2 (panamka + okulary)", "Scout 2", "aks74", "vdv_rifle_v2", ["skryty_marsz"]),
        ],
    },
    "vdv_assault": {
        "faction": "USSR", "label": "VDV Reinforced Assault Detachment", "headcount": 7,
        "squad_abilities": ["ogien_zaporowy_rpk74", "szturm_bliski", "desant_szturmowy", "zaslona_dymna"],
        "members": [
            _m("Dowódca grupy szturmowej", "Assault Leader", "aks74", "vdv_sl", ["dowodzenie_druzyna", "szturm_bliski"]),
            _m("Celowniczy RPKS-74 1", "RPK-74 Gunner 1", "rpk74", "vdv_assault", ["ogien_zaporowy_rpk74"]),
            _m("Celowniczy RPKS-74 2", "RPK-74 Gunner 2", "rpk74", "vdv_assault", ["ogien_zaporowy_rpk74"]),
            _m("Szturmowiec 1 (panamka + okulary + adidasy)", "Assaultman 1", "aks74", "vdv_rifle_v2", ["szturm_bliski"]),
            _m("Szturmowiec 2 (KZS + adidasy)", "Assaultman 2", "aks74", "vdv_rifle_v3", ["szturm_bliski"]),
            _m("Szturmowiec 3 (taśmy amunicyjne)", "Assaultman 3", "aks74", "vdv_mg_asst", ["szturm_bliski"]),
            _m("Szturmowiec 4", "Assaultman 4", "aks74", "vdv_rifle", ["szturm_bliski"]),
        ],
    },
    "vdv_mg": {
        "faction": "USSR", "label": "VDV PKM Machine Gun Team", "headcount": 3,
        "squad_abilities": ["ogien_zaporowy_pkm", "rozstawienie_dwonogu", "przygwozdzenie_piechoty"],
        "members": [
            _m("Celowniczy PKM", "PKM Gunner", "pkm", "vdv_mg", ["ogien_zaporowy_pkm", "rozstawienie_dwonogu"]),
            _m("Amunicyjny PKM (taśmy)", "Assistant Gunner", "aks74", "vdv_mg_asst", ["podawanie_tasm_762"]),
            _m("Dowódca / obserwator", "Team Leader", "aks74", "vdv_sl", ["korygowanie_ognia"]),
        ],
    },
    "vdv_sniper": {
        "faction": "USSR", "label": "VDV SVD Sniper Team", "headcount": 2,
        "squad_abilities": ["strzal_precyzyjny", "zwiad_optyczny_daleki", "maskowanie_terenowe"],
        "members": [
            _m("Strzelec wyborowy SWD", "Sniper", "svd", "vdv_sniper", ["strzal_precyzyjny", "maskowanie_terenowe"]),
            _m("Obserwator (KZS + adidasy)", "Spotter", "aks74", "vdv_spotter", ["lornetka_rozpoznanie", "oznaczanie_celow"]),
        ],
    },
    "vdv_fagot": {
        "faction": "USSR", "label": "VDV 9K111 Fagot ATGM Team", "headcount": 3,
        "squad_abilities": ["ogien_ppanc_fagot", "rozstawienie_trojnogu", "dalekie_zwalczanie_pancerza"],
        "members": [
            _m("Celowniczy 9K111 Fagot", "Fagot Gunner", "fagot_9k111", "vdv_fagot", ["ogien_ppanc_fagot", "rozstawienie_trojnogu"]),
            _m("Ładowaczy Fagot (kepi + tuba)", "Fagot Loader", "aks74", "vdv_at_loader", ["przeladowanie_ppk"]),
            _m("Dowódca / obserwator", "Team Leader", "aks74", "vdv_sl", ["korygowanie_ognia"]),
        ],
    },
    "vdv_aa": {
        "faction": "USSR", "label": "VDV 9K34 Strela-3 MANPADS Team", "headcount": 2,
        "squad_abilities": ["obrona_plot_strela3", "wczesne_ostrzeganie_lotnicze"],
        "members": [
            _m("Operator 9K34 Strieła-3", "Strela Gunner", "strela3_9k34", "vdv_aa", ["obrona_plot_strela3"]),
            _m("Obserwator OPL (adidasy)", "Air Spotter", "aks74", "vdv_spotter", ["wczesne_ostrzeganie_lotnicze", "przeladowanie_plot"]),
        ],
    },
    "vdv_mortar": {
        "faction": "USSR", "label": "VDV 2B14 Podnos 82 mm Mortar Team", "headcount": 4,
        "squad_abilities": ["ogien_posredni_82mm", "salwa_dymna_mozdzierza", "rozstawienie_mozdzierza"],
        "members": [
            _m("Celowniczy 2B14 Podnos", "Mortar Gunner", "podnos_2b14", "vdv_mortar", ["ogien_posredni_82mm", "rozstawienie_mozdzierza"]),
            _m("Ładowaczy 1 (kepi + tuba)", "Ammo Bearer 1", "aks74", "vdv_at_loader", ["podawanie_granatow_82mm"]),
            _m("Ładowaczy 2 (panamka + adidasy)", "Ammo Bearer 2", "aks74", "vdv_rifle_v2", ["podawanie_granatow_82mm"]),
            _m("Dowódca działonu", "Squad Leader", "aks74", "vdv_sl", ["korygowanie_ognia"]),
        ],
    },
    "vdv_engineer": {
        "faction": "USSR", "label": "VDV Sapper Detachment", "headcount": 5,
        "squad_abilities": ["naprawa_polowa", "rozminowanie_i_torowanie", "ladunki_wyburzeniowe", "budowa_umocnien"],
        "members": [
            _m("Dowódca saperów WDW", "Sapper Leader", "aks74", "vdv_sl", ["dowodzenie_druzyna"]),
            _m("Saper 1", "Sapper 1", "aks74", "vdv_engineer", ["naprawa_polowa", "ladunki_wyburzeniowe"]),
            _m("Saper 2 (panamka + adidasy)", "Sapper 2", "aks74", "vdv_rifle_v2", ["naprawa_polowa", "rozminowanie_i_torowanie"]),
            _m("Saper 3", "Sapper 3", "aks74", "vdv_engineer", ["budowa_umocnien"]),
            _m("Saper 4 (KZS + adidasy)", "Sapper 4", "aks74", "vdv_rifle_v3", ["rozminowanie_i_torowanie"]),
        ],
    },
    "vdv_medic": {
        "faction": "USSR", "label": "VDV Medical Team", "headcount": 3,
        "squad_abilities": ["opatrywanie_polowe", "ewakuacja_rannych", "zaslona_dymna"],
        "members": [
            _m("Starszy sanitariusz", "Senior Medic", "aks74", "vdv_medic", ["opatrywanie_polowe"]),
            _m("Sanitariusz 2 (panamka + adidasy)", "Medic 2", "aks74", "vdv_rifle_v2", ["opatrywanie_polowe", "ewakuacja_rannych"]),
            _m("Osłona sanitarna (KZS)", "Aid Security", "aks74", "vdv_rifle_v3", ["ewakuacja_rannych"]),
        ],
    },
    "vdv_cmd": {
        "faction": "USSR", "label": "VDV Command Group", "headcount": 4,
        "squad_abilities": ["aura_dowodzenia_c2", "wezwanie_wsparcia_artylerii", "wezwanie_zrzutu_zaopatrzenia"],
        "members": [
            _m("Dowódca kompanii WDW", "Officer", "aks74", "vdv_cmd", ["aura_dowodzenia_c2", "wezwanie_wsparcia_artylerii"]),
            _m("Radiotelegrafista WDW", "Radio Operator", "aks74", "vdv_sl", ["wezwanie_zrzutu_zaopatrzenia"]),
            _m("Ochrona sztabu 1 (KZS)", "HQ Security 1", "aks74", "vdv_rifle_v3", ["ochrona_zespolu"]),
            _m("Ochrona sztabu 2 (panamka)", "HQ Security 2", "aks74", "vdv_rifle_v2", ["ochrona_zespolu"]),
        ],
    },
}


def generate_variant_recipes() -> None:
    VAR_RECIPE_DIR.mkdir(parents=True, exist_ok=True)
    us_base = json.loads((CHARACTERS_DIR / "us_rifle.json").read_text(encoding="utf-8"))
    vdv_base = json.loads((CHARACTERS_DIR / "vdv_rifle.json").read_text(encoding="utf-8"))

    for sp in VARIANT_SPECS:
        rec = copy.deepcopy(us_base if sp["base"] == "us_rifle" else vdv_base)
        rec["card_id"] = sp["id"]
        rec["seed"] = sp["seed"]
        rec["weapon"] = sp["weapon"]
        rec["props"] = list(sp["props"])
        rec["visual_traits"] = list(sp["traits"])
        ch = rec["character"]
        ch["height"] = sp["height"]
        ch["age"] = max(25, int(sp["age"]))
        ch["weight"] = sp["weight"]
        ch["muscle"] = sp["muscle"]
        ch["beard"] = sp["beard"]
        ch["skin"] = sp["skin"]
        if sp["headwear"] is not None:
            ch["headwear"] = copy.deepcopy(sp["headwear"])
        if sp["footwear"] is not None:
            ch["footwear"] = copy.deepcopy(sp["footwear"])
        if sp["light_kit"]:
            ch["garments"] = [g for g in ch["garments"] if g.get("part") not in ("pasgt_vest", "6b2_vest")]
        camo_map = {
            "berezka": "alpen_vdv_kzs_berezka",
            "klmk": "alpen_vdv_klmk_silver",
            "butan": "alpen_vdv_ttsko_butan",
        }
        if sp.get("mat") in camo_map:
            for g in ch["garments"]:
                if g.get("part") in ("vdv_afghanka_shirt", "vdv_afghanka_trousers"):
                    g["material"] = camo_map[sp["mat"]]
                    g.pop("color", None)
        elif sp.get("mat") == "afghanka":
            for g in ch["garments"]:
                if g.get("part") in ("vdv_afghanka_shirt", "vdv_afghanka_trousers"):
                    g["material"] = "cloth"
                    g["color"] = [146, 134, 90]
        for eg in sp["extra_garments"]:
            ch["garments"].append(copy.deepcopy(eg))
        (VAR_RECIPE_DIR / f"{sp['id']}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")


def _render_fast_qc(sk, parts, qc_path: Path) -> None:
    from alpen_geometry import HIGHRES_REALISM_STYLE
    from mpx.camera import OrthoCamera, iso2to1
    from mpx.gen.humanoid import animation_poses, pose_scene
    from mpx.render import render_scene

    scene = pose_scene(sk, parts, animation_poses(sk, parts, "idle", times_sec=[0.0])[0])
    size = (260, 360)
    ppm = 175.0
    iso_cam = iso2to1(ppm * 0.88, size).anchored((0, 0, 0), (size[0] // 2, int(size[1] * 0.9)), size)
    front_cam = OrthoCamera(0.0, 6.0, ppm, size, (0.0, 0.92, 0.0))
    imgs = [
        render_scene(scene, front_cam, HIGHRES_REALISM_STYLE, "day", seed=1).image().convert("RGB"),
        render_scene(scene, iso_cam, HIGHRES_REALISM_STYLE, "day", seed=1).image().convert("RGB"),
    ]
    sheet = make_contact_sheet(imgs, cols=2, labels=["FRONT", "ISO RTS"])
    qc_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(qc_path)


def _build_one_variant(vid: str) -> dict:
    bootstrap()
    from mpx.character_export import TimedClip, export_character_glb
    from mpx.gen.equipment import item_recipe
    from mpx.gen.humanoid import animation_poses, build_humanoid
    from mpx.gen.weapon_grip import equip_weapon

    glb_path = VAR_OUT_DIR / f"{vid}.glb"
    qc_path = VAR_OUT_DIR / f"{vid}_qc_views.png"
    if glb_path.is_file() and qc_path.is_file():
        print(f"[SKIP] {vid}", flush=True)
        return {"id": vid, "status": "skipped"}

    t0 = time.time()
    rec = json.loads((VAR_RECIPE_DIR / f"{vid}.json").read_text(encoding="utf-8"))
    char = copy.deepcopy(rec["character"])
    char["detail"] = 1
    sk, parts = build_humanoid(char, seed=rec["seed"])
    _attach_role_props(sk, parts, rec.get("props", []))
    if rec.get("weapon"):
        parts = equip_weapon(parts, None, item_recipe(rec["weapon"]), dominant="r", check=False)

    VAR_OUT_DIR.mkdir(parents=True, exist_ok=True)
    _render_fast_qc(sk, parts, qc_path)

    # Instant 2-pose static rigged GLB export (full infantry animations await upcoming Kuźnia module)
    from mpx.character_export import equipped_source
    pose0 = animation_poses(sk, parts, "idle", times_sec=[0.0])[0]
    c_idle = TimedClip.from_poses([pose0, pose0], fps=2.0, loop=True)
    rep = export_character_glb(parts, {"idle": c_idle}, glb_path, sources={"idle": equipped_source(parts, "idle")})
    dt = round(time.time() - t0, 1)
    kib = glb_path.stat().st_size // 1024
    print(f"[VAR ] {vid:18s} {dt:4.1f}s  {kib:4d} KiB  tris={rep.get('triangles', '?')}", flush=True)
    return {"id": vid, "status": "ok", "kib": kib, "tris": rep.get("triangles")}


def render_variety_sheets() -> None:
    """Assemble side-by-side USA and VDV squad variety visual QC sheets (front + ISO of each new role)."""
    for side, ids in (
        ("us", [v["id"] for v in VARIANT_SPECS if v["id"].startswith("us_")]),
        ("vdv", [v["id"] for v in VARIANT_SPECS if v["id"].startswith("vdv_")]),
    ):
        tiles: list[Image.Image] = []
        labels: list[str] = []
        for vid in ids:
            tiles.append(Image.open(VAR_OUT_DIR / f"{vid}_qc_views.png").convert("RGB"))
            labels.append(vid)
        sheet = make_contact_sheet(tiles, cols=5, labels=labels)
        out = VAR_OUT_DIR / f"{side}_squad_variety_sheet.png"
        sheet.save(out)
        print(f"Rendered {out.relative_to(ROOT)}", flush=True)


def write_squad_manifest() -> None:
    total_soldiers = 0
    missing: list[str] = []
    for cid, sq in SQUAD_COMPOSITIONS.items():
        assert len(sq["members"]) == sq["headcount"], f"{cid}: member count != headcount"
        total_soldiers += sq["headcount"]
        for m in sq["members"]:
            if not (ROOT / m["model_glb"]).is_file():
                missing.append(m["model_glb"])
    if missing:
        raise FileNotFoundError(f"Missing character GLBs: {sorted(set(missing))}")
    payload = {
        "schema": "alpenfront.squad_compositions.v1",
        "squad_count": len(SQUAD_COMPOSITIONS),
        "total_soldiers": total_soldiers,
        "variant_models_count": len(VARIANT_SPECS),
        "squads": SQUAD_COMPOSITIONS,
    }
    SQUAD_MANIFEST_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {SQUAD_MANIFEST_PATH.relative_to(ROOT)} ({len(SQUAD_COMPOSITIONS)} squads, {total_soldiers} soldiers, 0 missing GLBs)")


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ids", default="", help="comma-separated variant IDs to build (default: all)")
    ap.add_argument("--finalize", action="store_true", help="render variety sheets & write squad-compositions.json")
    args = ap.parse_args()

    generate_variant_recipes()
    all_ids = [v["id"] for v in VARIANT_SPECS]
    ids = [x.strip() for x in args.ids.split(",") if x.strip()] if args.ids else all_ids
    print(f"Building {len(ids)} squad role & anti-clone variant models with 2 workers...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(_build_one_variant, ids))
    if args.finalize or not args.ids:
        render_variety_sheets()
        write_squad_manifest()
    print(f"Done: {len(results)}/{len(ids)} variants built cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
