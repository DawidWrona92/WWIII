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
FORGE_ROOT = SKILLS_ROOT / "asset-forge"

if str(FORGE_ROOT) not in sys.path:
    sys.path.insert(0, str(FORGE_ROOT))

from forge import OrthoCamera, Scene, SceneObject, box, iso2to1, render_scene, translate  # noqa: E402
from forge import material_library, vehicle_spec  # noqa: E402
from forge.gen import equipment, vehicles  # noqa: E402

MATERIALS_DIR = ASSETS_ROOT / "materials"
WEAPONS_DIR = ASSETS_ROOT / "recipes" / "weapons"
CHARACTERS_DIR = ASSETS_ROOT / "recipes" / "characters"
VEHICLES_DIR = ASSETS_ROOT / "recipes" / "vehicles"

CAMO_TEX_DIR = ASSETS_ROOT / "textures" / "camo"

_BOOTSTRAPPED = False


def _make_ramp_from_rgb(rgb: tuple[int, int, int]) -> list[tuple[int, int, int]]:
    factors = (0.58, 0.78, 1.00, 1.18, 1.34)
    return [tuple(int(min(255, max(0, round(c * f)))) for c in rgb) for f in factors]


def _register_image_camo_materials() -> None:
    """Register real seamless image-backed triplanar camo textures from assets/textures/camo/."""
    from forge.materials import register_material

    # (material_name, filename, palette_centroids_rgb, tile_m)
    specs = [
        ("alpen_us_m81_woodland", "us_m81_woodland.png",
         [(76, 102, 72), (104, 78, 54), (178, 158, 118), (40, 42, 40)], 0.62),
        ("alpen_vdv_klmk_silver", "vdv_klmk_silver.png",
         [(96, 134, 86), (206, 212, 206)], 0.50),
        ("alpen_vdv_kzs_berezka", "vdv_kzs_yellow.png",
         [(84, 88, 62), (168, 160, 74)], 0.50),
        ("alpen_vdv_ttsko_butan", "vdv_ttsko_butan.png",
         [(34, 62, 54), (96, 86, 76), (172, 188, 162)], 0.58),
    ]
    for mat_name, fname, centroids, tile_m in specs:
        tex_path = CAMO_TEX_DIR / fname
        if not tex_path.is_file():
            continue
        im = Image.open(tex_path).convert("RGB").resize((256, 256), Image.Resampling.NEAREST)
        arr = np.asarray(im, dtype=np.float32)  # (256, 256, 3)
        pal = np.asarray(centroids, dtype=np.float32)  # (K, 3)
        # Pre-quantize texture once to exact K camo color indices
        diff = arr[:, :, None, :] - pal[None, None, :, :]
        idx_map = np.argmin(np.sum(diff * diff, axis=-1), axis=-1).astype(np.int32)  # (256, 256)
        ramps = [_make_ramp_from_rgb(c) for c in centroids]

        def _make_sampler(imap: np.ndarray, t_m: float):
            h, w = imap.shape

            def _fn(xyz, nrm, band, seed, obj):
                x = xyz[:, 0]
                y = xyz[:, 1]
                z = xyz[:, 2]
                nx = np.abs(nrm[:, 0])
                nz = np.abs(nrm[:, 2])
                u = np.where(nx > nz, z, x)
                v = y
                ui = np.floor((u / t_m) * w).astype(np.int64) % w
                vi = np.floor((-v / t_m) * h).astype(np.int64) % h
                variant = imap[vi, ui]
                out = np.clip(band, 0, 4)
                return out, variant

            return _fn

        register_material(
            mat_name,
            ramps[0],
            fn=_make_sampler(idx_map, tile_m),
            extra_ramps=ramps[1:],
            cloth=True,
            family=("textile",),
            surface={"roughness": 0.90, "metallic": 0.0, "pattern_scale_m": 0.025},
        )


def bootstrap() -> None:
    """Register Alpenfront 1985 materials and weapon/vehicle recipe directories in Kuźnia Assetów."""
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED:
        return
    material_library.load_all()
    for p in sorted(MATERIALS_DIR.glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        material_library.register_recipe(rec)
    _register_image_camo_materials()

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
    if spec["id"] == "us_oh58a":
        from kiowa_body import fit_kiowa, shape_kiowa
        shape_kiowa(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_kiowa(vehicle)
        return vehicle
    if spec["id"] == "us_ah1s":
        from cobra_body import fit_cobra, shape_cobra
        shape_cobra(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_cobra(vehicle)
        return vehicle
    if spec["id"] == "us_ch47c":
        from chinook_body import fit_chinook, shape_chinook
        shape_chinook(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_chinook(vehicle)
        return vehicle
    if spec["id"] in {"su_mi8", "su_mi8_med"}:
        from mi8_body import shape_mi8, fit_cabin
        shape_mi8(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_cabin(vehicle)
        return vehicle
    if spec["id"] == "su_mi24":
        from mi24_body import shape_mi24, fit_canopies
        shape_mi24(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_canopies(vehicle)
        return vehicle
    if spec["id"] in {"us_uh60", "us_uh60_c2", "us_uh60_med"}:
        from blackhawk_body import fit_cockpit, shape_transport
        shape_transport(spec)
        if spec["id"] == "us_uh60_c2":
            from blackhawk_c2 import shape_c2
            shape_c2(spec)
        elif spec["id"] == "us_uh60_med":
            from blackhawk_med import shape_medical
            shape_medical(spec)
        vehicle = vehicles.build_vehicle(spec)
        fit_cockpit(vehicle)
        return vehicle
    if spec["id"] == "su_uaz" and not params:
        # Fixed gallery dimensions. Preserve the parametric family for custom wheelbases.
        from uaz_body import expose_rims, shape_uaz
        shape_uaz(spec)
        vehicle = vehicles.build_vehicle(spec)
        expose_rims(vehicle)
        return vehicle
    vehicle = vehicles.build_vehicle(spec)
    if vehicle.id == "us_m35":
        _truck_finishes(vehicle)
    elif vehicle.id in ("su_bmd1", "su_bmd1k"):
        _bmd_wheel_finishes(vehicle)
    return vehicle


def _bmd_wheel_finishes(vehicle):
    """D03/D08 (01/02): dedicated Forge PBR finishes (semi-matte 4BO armor, gunmetal, glass, rubber, olive-steel) + sculpted dished wheels."""
    from dataclasses import replace
    import math
    from forge import box, cylinder, lathe, merge, rotate_z, translate
    from forge.materials import get_material, register_material, surface_of

    # Source, local finish key, sRGB, roughness, metallic (matching WARNO 4BO + us_m35 material separation)
    finishes = [
        ("alpen_su_4bo_green", "alpen_bmd_4bo", (74, 83, 55), 0.56, 0.16),
        ("car_paint:363e2a", "alpen_bmd_4bo_trim", (56, 63, 42), 0.68, 0.12),
        ("alpen_gunmetal_worn", "alpen_bmd_gunmetal", (46, 48, 46), 0.44, 0.58),
        ("lamp_glass", "alpen_bmd_glass", (168, 180, 174), 0.14, 0.08),
        ("rubber", "alpen_bmd_rubber", (30, 32, 30), 0.92, 0.0),
        ("steel_dark", "alpen_bmd_wheel_steel", (76, 86, 58), 0.56, 0.30),
    ]
    names = {}
    for source, key, rgb, roughness, metallic in finishes:
        base = get_material(source)
        surface = replace(surface_of(base), base_color=rgb, roughness=roughness, metallic=metallic)
        register_material(key, _make_ramp_from_rgb(rgb), fn=base.fn, extra_ramps=base.ramps[1:],
                          family=base.family, cloth=base.cloth, surface=surface)
        names[source] = key
    # Keep track links / sprockets on oxidized steel rather than olive wheel rim
    hull_map = {k: v for k, v in names.items() if k != "steel_dark"}

    def _dished_wheel(r: float, w: float, seg: int = 18):
        # Lathe around Y, then rotate_z(-90) so wheel axle is along X.
        rubber_ring = lathe([
            (r * 0.78, -w * 0.48), (r * 0.98, -w * 0.48), (r, -w * 0.42),
            (r, w * 0.42), (r * 0.98, w * 0.48), (r * 0.78, w * 0.48),
        ], seg, "alpen_bmd_rubber", "rim")
        rim = lathe([
            (0.0, -w * 0.505), (r * 0.79, -w * 0.505), (r * 0.80, -w * 0.49),
            (r * 0.80, w * 0.49), (r * 0.79, w * 0.505), (0.0, w * 0.505),
        ], seg, "alpen_bmd_wheel_steel", "rim")
        dish_ring = lathe([
            (r * 0.34, -w * 0.512), (r * 0.68, -w * 0.512),
            (r * 0.68, w * 0.512), (r * 0.34, w * 0.512),
        ], seg, "alpen_bmd_rubber", "rim")
        hub = cylinder(r * 0.28, w * 1.12, 12, "alpen_bmd_wheel_steel", "hub").transformed(translate(0, -w * 0.56, 0))
        parts = [rubber_ring, rim, dish_ring, hub]
        for k in range(6):
            ang = math.radians(k * 60.0)
            cx = math.cos(ang) * r * 0.51
            cz = math.sin(ang) * r * 0.51
            rib = box((r * 0.44, w * 1.06, r * 0.11), "alpen_bmd_wheel_steel", "hub")
            ca, sa = math.cos(ang), math.sin(ang)
            rot_y = np.array([[ca, 0, -sa, cx], [0, 1, 0, 0], [sa, 0, ca, cz], [0, 0, 0, 1]], dtype=float)
            parts.append(rib.transformed(rot_y))
        return merge(*[p.transformed(rotate_z(-90)) for p in parts])

    for node in vehicle.nodes:
        if node.mesh is None:
            continue
        if node.name.startswith("road_"):
            node.mesh = _dished_wheel(0.25, 0.25, 18)
        elif node.name.startswith("idler_"):
            node.mesh = _dished_wheel(0.23, 0.22, 16)
        elif node.name.startswith("roller_"):
            node.mesh.materials = [names.get(name, name) for name in node.mesh.materials]
        else:
            node.mesh.materials = [hull_map.get(name, name) for name in node.mesh.materials]


def _truck_finishes(vehicle):
    """Give the cargo truck its own PBR surfaces without replacing shared Forge recipes."""
    from dataclasses import replace
    from forge.materials import get_material, register_material, surface_of

    # Source, local finish, sRGB, roughness, metallic.
    finishes = [
        ("alpen_us_carc_green", "paint", (95, 106, 77), 0.67, 0.06),
        ("glass", "window", (65, 87, 97), 0.16, 0.0),
        ("rubber", "mudflap", (42, 42, 39), 0.91, 0.0),
        ("tyre", "tyre", (43, 42, 39), 0.88, 0.0),
        ("alpen_canvas_weathered", "canvas", (137, 131, 109), 0.98, 0.0),
    ]
    names = {}
    for source, finish, rgb, roughness, metallic in finishes:
        key = f"alpen_m35_{finish}"
        base = get_material(source)
        surface = replace(surface_of(base), base_color=rgb, roughness=roughness, metallic=metallic)
        register_material(key, _make_ramp_from_rgb(rgb), fn=base.fn, extra_ramps=base.ramps[1:],
                          family=base.family, cloth=base.cloth, surface=surface)
        names[source] = key
    for node in vehicle.nodes:
        if node.mesh is not None:
            node.mesh.materials = [names.get(name, name) for name in node.mesh.materials]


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
    from forge.gen.humanoid import animation_poses, pose_scene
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

