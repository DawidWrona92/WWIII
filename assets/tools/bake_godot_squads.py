#!/usr/bin/env python3
"""Alpenfront 1985 — Bake ALL 23 Full Infantry Squads as Godot 4.3 .tscn Prefabs + WARNO-Style Armory Scene.

Generates:
  1. godot/scenes/squads/<squad_id>.tscn (23 full squad scenes, 93 soldiers total)
     - Organic WARNO-style staggered formation (front specialists + flanking fireteam + rear support)
     - Direct res://assets/out/characters/...glb instances (zero asset duplication)
     - SquadController.gd attached with exported squad_id, faction, headcount, squad_abilities
     - Per-member metadata (role_pl, role_en, weapon, abilities, slot_index)
  2. godot/scenes/SquadArmoryViewer.tscn
     - Concrete hangar deck with yellow safety stripes, 3-point hangar lighting, orbit camera, HUD
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "assets" / "squad-compositions.json"
SQUADS_OUT_DIR = ROOT / "godot" / "scenes" / "squads"
ARMORY_SCENE_PATH = ROOT / "godot" / "scenes" / "SquadArmoryViewer.tscn"


def _armory_slots(headcount: int) -> list[tuple[float, float, float]]:
    """Return organic WARNO-style staggered armory showcase slots: (x_m, z_m, yaw_deg).
    Camera looks from +Z toward -Z, so +Z is foreground and -Z is background (toward parked vehicle).
    """
    layouts: dict[int, list[tuple[float, float, float]]] = {
        2: [
            (-0.62, 0.35, 10.0),
            (0.68, -0.25, -14.0),
        ],
        3: [
            (0.00, 0.55, 4.0),
            (-1.15, -0.10, 14.0),
            (1.18, -0.35, -16.0),
        ],
        4: [
            (-0.42, 0.65, 8.0),
            (0.82, 0.30, -12.0),
            (-1.55, -0.35, 16.0),
            (1.85, -0.55, -14.0),
        ],
        5: [
            (0.00, 0.72, 3.0),
            (-1.22, 0.28, 12.0),
            (1.25, 0.18, -10.0),
            (-2.15, -0.55, 18.0),
            (2.05, -0.68, -16.0),
        ],
        6: [
            (-0.35, 0.78, 6.0),
            (0.95, 0.45, -10.0),
            (-1.55, 0.15, 14.0),
            (2.10, -0.15, -15.0),
            (-0.78, -0.72, 8.0),
            (0.88, -0.85, -8.0),
        ],
        7: [
            (0.00, 0.85, 2.0),
            (-1.25, 0.48, 12.0),
            (1.28, 0.42, -11.0),
            (-2.35, -0.05, 16.0),
            (2.38, -0.18, -16.0),
            (-0.82, -0.78, 7.0),
            (0.85, -0.82, -9.0),
        ],
        8: [
            (-0.42, 0.88, 5.0),
            (0.88, 0.65, -8.0),
            (-1.68, 0.32, 13.0),
            (2.05, 0.18, -14.0),
            (-2.65, -0.38, 18.0),
            (-0.85, -0.65, 6.0),
            (0.62, -0.78, -7.0),
            (2.45, -0.72, -16.0),
        ],
        9: [
            (0.00, 0.92, 3.0),
            (-1.28, 0.62, 10.0),
            (1.30, 0.56, -10.0),
            (-2.42, 0.10, 15.0),
            (2.48, 0.02, -14.0),
            (-1.65, -0.78, 9.0),
            (-0.42, -0.88, 4.0),
            (0.75, -0.82, -6.0),
            (1.92, -0.92, -12.0),
        ],
    }
    if headcount in layouts:
        return layouts[headcount]
    # Fallback for any other headcount
    out = []
    for i in range(headcount):
        col = i - (headcount - 1) * 0.5
        out.append((col * 1.15, 0.3 if i % 2 == 0 else -0.5, -col * 3.0))
    return out


def _transform3d_str(x: float, y: float, z: float, yaw_deg: float) -> str:
    rad = math.radians(yaw_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    return f"Transform3D({c:.5f}, 0, {s:.5f}, 0, 1, 0, {-s:.5f}, 0, {c:.5f}, {x:.3f}, {y:.3f}, {z:.3f})"


def _safe_node_name(idx: int, role_en: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", role_en).strip("_")
    return f"Member_{idx}_{slug}"


def _escape_gd(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def bake_squad_tscn(sid: str, sq: dict) -> Path:
    members = sq["members"]
    slots = _armory_slots(len(members))

    # Deduplicate external PackedScene GLB resources
    ext_lines: list[str] = [
        '[ext_resource type="Script" path="res://godot/scripts/SquadController.gd" id="1_ctrl"]',
    ]
    glb_to_id: dict[str, str] = {}
    res_counter = 2
    for m in members:
        res_path = "res://" + m["model_glb"]
        if res_path not in glb_to_id:
            rid = f"{res_counter}_{m['model_id']}"
            glb_to_id[res_path] = rid
            ext_lines.append(f'[ext_resource type="PackedScene" path="{res_path}" id="{rid}"]')
            res_counter += 1

    load_steps = len(ext_lines) + 1
    abilities_gd = ", ".join(f'"{_escape_gd(a)}"' for a in sq["squad_abilities"])

    lines: list[str] = [
        f"[gd_scene load_steps={load_steps} format=3]",
        "",
        *ext_lines,
        "",
        f'[node name="{sid}" type="Node3D"]',
        'script = ExtResource("1_ctrl")',
        f'squad_id = "{_escape_gd(sid)}"',
        f'faction = "{_escape_gd(sq["faction"])}"',
        f'squad_label = "{_escape_gd(sq["label"])}"',
        f'headcount = {sq["headcount"]}',
        f"squad_abilities = PackedStringArray({abilities_gd})",
        "",
    ]

    for idx, (m, (x, z, yaw)) in enumerate(zip(members, slots)):
        res_path = "res://" + m["model_glb"]
        rid = glb_to_id[res_path]
        nname = _safe_node_name(idx, m["role_en"])
        m_abs = ", ".join(f'"{_escape_gd(a)}"' for a in m["abilities"])
        lines.extend([
            f'[node name="{nname}" parent="." instance=ExtResource("{rid}")]',
            f"transform = {_transform3d_str(x, 0.0, z, yaw)}",
            f'metadata/slot_index = {idx}',
            f'metadata/role_pl = "{_escape_gd(m["role_pl"])}"',
            f'metadata/role_en = "{_escape_gd(m["role_en"])}"',
            f'metadata/weapon = "{_escape_gd(m["weapon"])}"',
            f"metadata/abilities = PackedStringArray({m_abs})",
            "",
        ])

    SQUADS_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SQUADS_OUT_DIR / f"{sid}.tscn"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def bake_armory_viewer_tscn() -> Path:
    """Create the WARNO-style Hangar Armory 3D Showcase scene (concrete deck, yellow stripes, 3-point lights, HUD)."""
    content = """[gd_scene load_steps=11 format=3]

[ext_resource type="Script" path="res://godot/scripts/SquadArmoryViewer.gd" id="1_viewer"]

[sub_resource type="ProceduralSkyMaterial" id="SkyMat_1"]
sky_top_color = Color(0.16, 0.20, 0.26, 1)
sky_horizon_color = Color(0.28, 0.32, 0.38, 1)
ground_bottom_color = Color(0.14, 0.15, 0.16, 1)
ground_horizon_color = Color(0.24, 0.26, 0.28, 1)

[sub_resource type="Sky" id="Sky_1"]
sky_material = SubResource("SkyMat_1")

[sub_resource type="Environment" id="Env_1"]
background_mode = 2
sky = SubResource("Sky_1")
ambient_light_source = 2
ambient_light_color = Color(0.42, 0.46, 0.52, 1)
ambient_light_energy = 0.65
tonemap_mode = 2
ssao_enabled = true

[sub_resource type="StandardMaterial3D" id="Mat_Concrete"]
albedo_color = Color(0.32, 0.34, 0.35, 1)
roughness = 0.88

[sub_resource type="PlaneMesh" id="Mesh_Floor"]
material = SubResource("Mat_Concrete")
size = Vector2(40, 40)

[sub_resource type="StandardMaterial3D" id="Mat_Stripe"]
albedo_color = Color(0.84, 0.66, 0.16, 1)
roughness = 0.72

[sub_resource type="BoxMesh" id="Mesh_Stripe"]
material = SubResource("Mat_Stripe")
size = Vector3(14.0, 0.01, 0.14)

[sub_resource type="StandardMaterial3D" id="Mat_Wall"]
albedo_color = Color(0.18, 0.20, 0.23, 1)
roughness = 0.82
metallic = 0.25

[sub_resource type="BoxMesh" id="Mesh_BackWall"]
material = SubResource("Mat_Wall")
size = Vector3(36.0, 12.0, 0.5)

[node name="SquadArmoryViewer" type="Node3D"]
script = ExtResource("1_viewer")

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]
environment = SubResource("Env_1")

[node name="SunKeyLight" type="DirectionalLight3D" parent="."]
transform = Transform3D(0.84, -0.38, 0.39, 0.0, 0.72, 0.69, -0.54, -0.58, 0.60, 8.0, 10.0, 8.0)
light_color = Color(1.0, 0.96, 0.88, 1)
light_energy = 1.65
shadow_enabled = true

[node name="HangarWarmFill" type="OmniLight3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -4.5, 4.8, 3.5)
light_color = Color(1.0, 0.86, 0.68, 1)
light_energy = 1.4
omni_range = 18.0

[node name="HangarCoolRim" type="OmniLight3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 5.0, 5.2, -5.5)
light_color = Color(0.68, 0.80, 1.0, 1)
light_energy = 1.6
omni_range = 22.0

[node name="HangarFloor" type="MeshInstance3D" parent="."]
mesh = SubResource("Mesh_Floor")

[node name="DeckStripeFront" type="MeshInstance3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0.006, 2.2)
mesh = SubResource("Mesh_Stripe")

[node name="DeckStripeRear" type="MeshInstance3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0.006, -2.4)
mesh = SubResource("Mesh_Stripe")

[node name="HangarBackWall" type="MeshInstance3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 6.0, -11.5)
mesh = SubResource("Mesh_BackWall")

[node name="SquadMount" type="Node3D" parent="."]

[node name="VehicleMount" type="Node3D" parent="."]

[node name="CameraPivot" type="Node3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1.15, 0)

[node name="Camera3D" type="Camera3D" parent="CameraPivot"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 6.2)
fov = 42.0

[node name="HUD" type="CanvasLayer" parent="."]

[node name="Panel" type="PanelContainer" parent="HUD"]
offset_left = 18.0
offset_top = 18.0
offset_right = 560.0
offset_bottom = 290.0

[node name="VBox" type="VBoxContainer" parent="HUD/Panel"]
layout_mode = 2

[node name="TitleLabel" type="Label" parent="HUD/Panel/VBox"]
layout_mode = 2
text = "Alpenfront 1985 — Armory"

[node name="RolesLabel" type="Label" parent="HUD/Panel/VBox"]
layout_mode = 2
text = ""

[node name="AbilitiesLabel" type="Label" parent="HUD/Panel/VBox"]
layout_mode = 2
text = ""
"""
    ARMORY_SCENE_PATH.parent.mkdir(parents=True, exist_ok=True)
    ARMORY_SCENE_PATH.write_text(content, encoding="utf-8")
    return ARMORY_SCENE_PATH


def main() -> int:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    squads = data["squads"]
    for sid, sq in squads.items():
        p = bake_squad_tscn(sid, sq)
        print(f"[TSCN] {p.relative_to(ROOT)} ({sq['headcount']} members)")
    arm = bake_armory_viewer_tscn()
    print(f"[VIEW] {arm.relative_to(ROOT)}")
    print(f"Done: baked {len(squads)} full Godot 4.3 squad scenes + SquadArmoryViewer.tscn.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
