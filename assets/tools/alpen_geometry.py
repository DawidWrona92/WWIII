"""Alpenfront 1985 — Iteration I geometry helpers, high-res/clay QC shading, and LOD generation.

Addresses Kuźnia Assetów limitations identified in Iteration I audit:
- Replaces raw sharp-edged `box` primitives with superellipse `loft` beveled/curved solids.
- Provides high-resolution smooth-shaded (`pixel_size=1`, `shading="smooth"`, 64 tones, no pixel outlines)
  inspection renders AND untextured neutral-gray clay renders (`clay_scene`).
- Generates controlled LOD1 (~50%) and LOD2 (~22%) GLB variants from full-detail LOD0 source meshes via
  `mpx.lod.decimate` without degrading source geometry.
"""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np

from forge_env import bootstrap

bootstrap()

from mpx import Mesh, Scene, SceneObject  # noqa: E402
from mpx.lod import decimate  # noqa: E402
from mpx.style import Style  # noqa: E402
from mpx.vehicle_glb import export_vehicle_glb  # noqa: E402


HIGHRES_REALISM_STYLE = Style(
    name="alpenfront_realism",
    legacy=False,
    px_per_meter=120.0,
    pixel_size=1,
    palette=None,
    tones=64,
    contrast=1.08,
    brightness=1.02,
    ambient=0.34,
    rim=0.18,
    outline_mode="none",
    outline_inner=0.0,
    dither="none",
    dither_strength=0.0,
    shading="smooth",
    smooth_angle=42.0,
    ao_strength=0.62,
    ao_radius=0.35,
    light_steps=256,
    material_palette=False,
)

CLAY_STYLE = Style(
    name="alpenfront_clay",
    legacy=False,
    px_per_meter=120.0,
    pixel_size=1,
    palette=None,
    tones=64,
    contrast=1.14,
    brightness=1.04,
    ambient=0.30,
    rim=0.22,
    outline_mode="none",
    outline_inner=0.0,
    dither="none",
    dither_strength=0.0,
    shading="smooth",
    smooth_angle=42.0,
    ao_strength=0.72,
    ao_radius=0.38,
    light_steps=256,
    material_palette=False,
)


def beveled_box_part(
    size: tuple[float, float, float],
    *,
    bevel: float = 0.04,
    p: float = 5.5,
    n: int = 20,
    mat: str = "olive_drab",
    part: str = "body",
    at: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] | None = None,
    mirror: bool = False,
) -> dict:
    """Return a Kuźnia vehicle part dict representing a chamfered/beveled box via superellipse loft.

    Eliminates razor-sharp 90-degree primitive edges while keeping crisp planar faces (`p=5.5`)
    and smooth chamfered transitions along all 12 edges.
    """
    sx, sy, sz = (float(size[0]), float(size[1]), float(size[2]))
    ax, ay, az = sx * 0.5, sy * 0.5, sz * 0.5
    b = min(float(bevel), ax * 0.35, ay * 0.35, az * 0.35)
    sections = [
        {"z": -az, "a": max(ax - b, 0.005), "b": max(ay - b, 0.005), "p": p},
        {"z": -az + b, "a": ax, "b": ay, "p": p},
        {"z": az - b, "a": ax, "b": ay, "p": p},
        {"z": az, "a": max(ax - b, 0.005), "b": max(ay - b, 0.005), "p": p},
    ]
    out: dict = {
        "loft": {"sections": sections, "n": n, "subdiv": 0},
        "mat": mat,
        "part": part,
        "at": list(at),
    }
    if rot is not None:
        out["rot"] = list(rot)
    if mirror:
        out["mirror"] = True
    return out


def rounded_tube_lathe(
    radius: float,
    length: float,
    *,
    cap_bevel: float = 0.03,
    flare_front: float = 0.0,
    flare_rear: float = 0.0,
) -> list[list[float]]:
    """Lathe profile (r, y) centered on Y for rounded tanks, rocket pods, nacelles, and launcher tubes."""
    r = float(radius)
    h = float(length) * 0.5
    cb = min(float(cap_bevel), r * 0.35, h * 0.20)
    rf = r + float(flare_front)
    rr = r + float(flare_rear)
    return [
        [0.0, -h],
        [max(rr - cb, 0.004), -h],
        [rr, -h + cb],
        [r, -h + cb * 2.0],
        [r, h - cb * 2.0],
        [rf, h - cb],
        [max(rf - cb, 0.004), h],
        [0.0, h],
    ]


def clay_mesh(mesh: Mesh, clay_mat: str = "alpen_clay") -> Mesh:
    """Return a copy of `mesh` with all materials replaced by neutral gray clay."""
    from dataclasses import replace

    return replace(
        mesh,
        tri_material=np.zeros(len(mesh.triangles), dtype=np.int32),
        materials=(clay_mat,),
    )


def clay_scene(scene: Scene, *, keep_ground: bool = False) -> Scene:
    """Clone a Scene replacing every non-ground object's material with neutral gray clay."""
    from dataclasses import replace

    out = Scene()
    objs = scene.objects() if callable(scene.objects) else scene.objects
    for obj in objs:
        if obj.semantic == "ground":
            if keep_ground:
                out.add(obj)
            continue
        out.add(replace(obj, mesh=clay_mesh(obj.mesh)))
    return out


def export_vehicle_lods(vehicle, lod_dir: Path, asset_id: str) -> dict:
    """Export LOD1 (~50% tris) and LOD2 (~22% tris) GLBs using QEM decimation (`mpx.lod.decimate`)."""
    lod_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for level, (ratio, max_err) in (("lod1", (0.50, 0.025)), ("lod2", (0.22, 0.06))):
        v_copy = copy.deepcopy(vehicle)
        tri_total = 0
        for node in v_copy.nodes:
            if node.mesh is None:
                continue
            m = node.mesh
            if len(m.triangles) > 48:
                red = decimate(m, max_error=max_err, ratio=ratio)
                node.mesh = Mesh(
                    m.vertices[red.vertices],
                    red.triangles,
                    m.tri_material[red.faces],
                    m.tri_part[red.faces],
                    m.materials,
                    m.parts,
                )
            tri_total += len(node.mesh.triangles)
        out_path = lod_dir / f"{asset_id}_{level}.glb"
        export_vehicle_glb(v_copy, out_path)
        summary[level] = {"path": str(out_path), "triangles": int(tri_total), "bytes": out_path.stat().st_size}
    return summary
