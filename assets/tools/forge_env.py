"""Alpenfront 1985 — Kuźnia Assetów bootstrap, material registration, and QC render utilities."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw

WWIII_ROOT = Path(__file__).resolve().parents[2]
ASSETS_ROOT = WWIII_ROOT / "assets"
SKILLS_ROOT = WWIII_ROOT.parent / "Skills"
MPX_ROOT = SKILLS_ROOT / "modern-pixel"

if str(MPX_ROOT) not in sys.path:
    sys.path.insert(0, str(MPX_ROOT))

from mpx import OrthoCamera, Scene, SceneObject, box, iso2to1, render_scene, translate  # noqa: E402
from mpx import material_library, vehicle_spec  # noqa: E402
from mpx.gen import equipment, vehicles  # noqa: E402

MATERIALS_DIR = ASSETS_ROOT / "materials"
WEAPONS_DIR = ASSETS_ROOT / "recipes" / "weapons"
CHARACTERS_DIR = ASSETS_ROOT / "recipes" / "characters"
VEHICLES_DIR = ASSETS_ROOT / "recipes" / "vehicles"

_BOOTSTRAPPED = False


def bootstrap() -> None:
    """Register Alpenfront 1985 materials and weapon/vehicle recipe directories in Kuźnia Assetów."""
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED:
        return
    material_library.load_all()
    for p in sorted(MATERIALS_DIR.glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        material_library.register_recipe(rec)

    # Prepend Alpenfront weapons dir so item_recipe() resolves our custom weapons first.
    if hasattr(equipment, "RECIPE_DIRS"):
        dirs = list(equipment.RECIPE_DIRS)
        if WEAPONS_DIR not in dirs:
            equipment.RECIPE_DIRS = (WEAPONS_DIR, *dirs)

    _BOOTSTRAPPED = True


def resolve_vehicle_spec(name_or_path: str | Path, params: dict | None = None) -> dict:
    """Resolve a vehicle recipe from Alpenfront recipes/vehicles/ or Skills recipes/vehicles/, supporting `extends` across both."""
    bootstrap()
    p = Path(name_or_path)
    if not p.suffix:
        cand = VEHICLES_DIR / f"{name_or_path}.json"
        if cand.is_file():
            p = cand
        else:
            p = vehicle_spec.RECIPES / f"{name_or_path}.json"

    # Load and resolve `extends` manually across both directories so Alpenfront variants can extend either local or Skills bases.
    def _load_merged(path: Path, seen: set[Path]) -> dict:
        path = path.resolve()
        if path in seen:
            raise ValueError(f"extends cycle at {path}")
        seen.add(path)
        raw = json.loads(path.read_text(encoding="utf-8"))
        ext = raw.pop("extends", None)
        if ext is None:
            return raw
        ext_path = VEHICLES_DIR / f"{ext}.json"
        if not ext_path.is_file():
            ext_path = vehicle_spec.RECIPES / f"{ext}.json"
        base = _load_merged(ext_path, seen)
        return vehicle_spec.merge(base, raw)

    merged = _load_merged(p, set())
    return vehicles.load_spec(merged, params)


def build_vehicle(name_or_path: str | Path, params: dict | None = None):
    spec = resolve_vehicle_spec(name_or_path, params)
    return vehicles.build_vehicle(spec)


def make_contact_sheet(images: list[Image.Image], cols: int, labels: list[str] | None = None) -> Image.Image:
    w, h = images[0].size
    rows = -(-len(images) // cols)
    out = Image.new("RGB", (w * cols, h * rows), (32, 36, 40))
    draw = ImageDraw.Draw(out)
    for i, im in enumerate(images):
        ox, oy = (i % cols) * w, (i // cols) * h
        out.paste(im.convert("RGB"), (ox, oy))
        if labels and i < len(labels):
            draw.rectangle([ox + 4, oy + 4, ox + 10 + 7 * len(labels[i]), oy + 22], fill=(16, 18, 22))
            draw.text((ox + 8, oy + 7), labels[i], fill=(245, 245, 240))
    return out


def render_character_qc(
    skeleton,
    parts,
    out_path: Path,
    *,
    ppm: float = 200.0,
    size: tuple[int, int] = (320, 420),
    include_clay: bool = True,
) -> dict:
    """Render 6-view (front, right, back, left, iso textured, iso clay) high-res smooth-shaded QC sheet."""
    from mpx.gen.humanoid import animation_poses, pose_scene
    from alpen_geometry import CLAY_STYLE, HIGHRES_REALISM_STYLE, clay_scene

    scene = pose_scene(skeleton, parts, animation_poses(skeleton, parts, "idle", times_sec=[0.0])[0])
    iso_cam = iso2to1(ppm * 0.88, size).anchored((0, 0, 0), (size[0] // 2, int(size[1] * 0.9)), size)
    views = [
        ("FRONT (0)", OrthoCamera(0.0, 6.0, ppm, size, (0.0, 0.92, 0.0))),
        ("RIGHT (90)", OrthoCamera(90.0, 6.0, ppm, size, (0.0, 0.92, 0.0))),
        ("BACK (180)", OrthoCamera(180.0, 6.0, ppm, size, (0.0, 0.92, 0.0))),
        ("LEFT (270)", OrthoCamera(270.0, 6.0, ppm, size, (0.0, 0.92, 0.0))),
        ("ISO RTS", iso_cam),
    ]
    imgs = [render_scene(scene, cam, HIGHRES_REALISM_STYLE, "day", seed=1).image().convert("RGB") for _, cam in views]
    labels = [v[0] for v in views]
    if include_clay:
        cscene = clay_scene(scene)
        imgs.append(render_scene(cscene, iso_cam, CLAY_STYLE, "day", seed=1).image().convert("RGB"))
        labels.append("CLAY ISO")
    sheet = make_contact_sheet(imgs, cols=len(imgs), labels=labels)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return {"views": labels, "path": str(out_path)}


def render_vehicle_qc(
    vehicle,
    out_path: Path,
    *,
    size: tuple[int, int] = (520, 400),
    pose=None,
    clay_out_path: Path | None = None,
) -> dict:
    """Render high-res smooth-shaded 6-view QC sheet (front, right, back, left, ISO textured, ISO clay) + measure 3D bounds."""
    from alpen_geometry import CLAY_STYLE, HIGHRES_REALISM_STYLE, clay_scene

    pts = np.concatenate([
        n.mesh.transformed(vehicle.world_matrix(n.name, pose)).vertices
        for n in vehicle.nodes if n.mesh is not None
    ])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    dims = hi - lo
    center = (lo + hi) / 2.0
    max_span = max(float(dims[0]), float(dims[2]), float(dims[1]) * 1.35, 1.0)
    ppm = 0.72 * min(size[0], size[1]) / max_span

    sc_ground = vehicle.scene(pose)
    sc_ground.add(SceneObject("ground", box((60, 0.2, 60), "ground", origin="bottom"), translate(0, -0.2, 0), semantic="ground"))
    sc_clay = clay_scene(vehicle.scene(pose), keep_ground=False)

    target = (float(center[0]), float(center[1]), float(center[2]))
    views = [
        ("FRONT", OrthoCamera(0.0, 12.0, ppm, size, target), sc_ground, HIGHRES_REALISM_STYLE),
        ("RIGHT", OrthoCamera(90.0, 12.0, ppm, size, target), sc_ground, HIGHRES_REALISM_STYLE),
        ("BACK", OrthoCamera(180.0, 12.0, ppm, size, target), sc_ground, HIGHRES_REALISM_STYLE),
        ("LEFT", OrthoCamera(270.0, 12.0, ppm, size, target), sc_ground, HIGHRES_REALISM_STYLE),
        ("ISO RTS (45)", OrthoCamera(45.0, 32.0, ppm * 0.94, size, target), sc_ground, HIGHRES_REALISM_STYLE),
        ("CLAY ISO (225)", OrthoCamera(225.0, 32.0, ppm * 0.94, size, target), sc_clay, CLAY_STYLE),
    ]
    imgs = [render_scene(sc, cam, st, "day", seed=1).image().convert("RGB") for _, cam, sc, st in views]
    sheet = make_contact_sheet(imgs, cols=3, labels=[v[0] for v in views])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    if clay_out_path is not None:
        clay_views = [
            ("CLAY FRONT", OrthoCamera(0.0, 12.0, ppm, size, target)),
            ("CLAY RIGHT", OrthoCamera(90.0, 12.0, ppm, size, target)),
            ("CLAY ISO (45)", OrthoCamera(45.0, 32.0, ppm * 0.94, size, target)),
        ]
        c_imgs = [render_scene(sc_clay, cam, CLAY_STYLE, "day", seed=1).image().convert("RGB") for _, cam in clay_views]
        clay_out_path.parent.mkdir(parents=True, exist_ok=True)
        make_contact_sheet(c_imgs, cols=3, labels=[v[0] for v in clay_views]).save(clay_out_path)
    return {
        "bounds_min_m": [round(float(x), 3) for x in lo],
        "bounds_max_m": [round(float(x), 3) for x in hi],
        "width_x_m": round(float(dims[0]), 3),
        "height_y_m": round(float(dims[1]), 3),
        "length_z_m": round(float(dims[2]), 3),
        "path": str(out_path),
    }

