"""Build and QC-render the 6 Alpenfront 1985 benchmark models (Etap 6-7)."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from forge_env import (
    ASSETS_ROOT,
    CHARACTERS_DIR,
    bootstrap,
    build_vehicle,
    make_contact_sheet,
    render_character_qc,
    render_vehicle_qc,
)

bootstrap()

from mpx import iso2to1, render_scene  # noqa: E402
from mpx.character_export import bake_equipped, export_character_glb  # noqa: E402
from mpx.gen.equipment import item_recipe  # noqa: E402
from mpx.gen.humanoid import animation_scenes, build_humanoid  # noqa: E402
from mpx.gen.weapon_grip import equip_weapon  # noqa: E402
from mpx.vehicle_glb import export_vehicle_glb  # noqa: E402


OUT_DIR = ASSETS_ROOT / "out" / "benchmarks"


def build_character_benchmark(name: str) -> dict:
    rec = json.loads((CHARACTERS_DIR / f"{name}.json").read_text(encoding="utf-8"))
    char = copy.deepcopy(rec["character"])
    sk, parts = build_humanoid(char, seed=rec["seed"])
    if rec.get("weapon"):
        parts = equip_weapon(parts, None, item_recipe(rec["weapon"]), dominant="r")

    qc_views = render_character_qc(sk, parts, OUT_DIR / f"{name}_qc_views.png")

    # Render animation pose check sheet (idle, walk mid-stride, aim, shoot)
    pose_imgs, pose_labels = [], []
    cam = iso2to1(135, (220, 300)).anchored((0, 0, 0), (110, 270), (220, 300))
    for anim in ("idle", "walk", "aim", "shoot"):
        try:
            scenes = animation_scenes(sk, parts, anim)
            idx = len(scenes) // 3 if anim == "walk" else (1 if anim == "shoot" and len(scenes) > 1 else 0)
            pose_imgs.append(render_scene(scenes[idx], cam, "neutral", "day", seed=1).image().convert("RGB"))
            pose_labels.append(anim.upper())
        except Exception as exc:
            print(f"  [warn] {name} anim {anim}: {exc}")
    if pose_imgs:
        make_contact_sheet(pose_imgs, cols=len(pose_imgs), labels=pose_labels).save(OUT_DIR / f"{name}_qc_poses.png")

    # Export RTS GLB with walk + idle clips
    clips, sources = {}, {}
    for clip_name in ("idle", "walk"):
        c, _, src = bake_equipped(parts, clip_name)
        clips[clip_name] = c
        sources[clip_name] = src

    glb_path = OUT_DIR / f"{name}.glb"
    rep = export_character_glb(parts, clips, glb_path, sources=sources)
    size_kib = glb_path.stat().st_size // 1024
    print(f"[CHAR] {name}: GLB {size_kib} KiB, tris={rep.get('triangles', '?')}, views={qc_views['path']}")
    return {"id": name, "kind": "character", "glb": str(glb_path), "size_kib": size_kib, "report": {k: v for k, v in rep.items() if isinstance(v, (int, float, str, bool))}}


def build_vehicle_benchmark(name: str) -> dict:
    v = build_vehicle(name)
    glb_path = OUT_DIR / f"{name}.glb"
    side = export_vehicle_glb(v, glb_path)
    qc = render_vehicle_qc(v, OUT_DIR / f"{name}_qc_views.png")
    size_kib = glb_path.stat().st_size // 1024
    print(f"[VEH ] {name}: {len(v.nodes)} nodes, {len(side['clips'])} clips, GLB {size_kib} KiB, dims(WxHxL)={qc['width_x_m']}x{qc['height_y_m']}x{qc['length_z_m']} m")
    return {"id": name, "kind": v.kind, "glb": str(glb_path), "size_kib": size_kib, "nodes": len(v.nodes), "clips": list(side["clips"].keys()), "qc": qc}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for cname in ("us_rifle", "vdv_rifle"):
        results.append(build_character_benchmark(cname))
    for vname in ("us_m151", "su_bmd1", "us_uh60", "us_art"):
        results.append(build_vehicle_benchmark(vname))
    (OUT_DIR / "benchmark_report.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print("Benchmark build complete ->", OUT_DIR / "benchmark_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
