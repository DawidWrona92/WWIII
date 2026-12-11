"""Bake the Eisenbrück terrain, roads, river and review maps (stage 1-2). Requires numpy and Pillow."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import eb_terrain as eb

wp = eb.wp


def paint_maps(maps, contract, layout, heights, routes, forests, road_mask, water, bridges):
    cell = layout["cellM"]
    dz, dx = np.gradient(heights, cell)
    shade = np.clip((dx + dz) * 0.5, -0.22, 0.22)
    base = np.array([121, 128, 96]) + (heights[..., None] - 310) * [0.5, 0.4, 0.3]
    base = (1 - forests[..., None] * 0.72) * base + forests[..., None] * 0.72 * [49, 77, 60]
    topo = np.clip(base * (1 + shade[..., None]), 0, 255)
    topo[np.mod(heights, 5) < (np.hypot(dx, dz) * cell + 0.2)] *= 0.78
    topo[water] = [62, 104, 140]
    topo = Image.fromarray(topo.astype(np.uint8))
    topo.save(maps / "topography.png")

    def layer(name, sites=False, ground=None):
        img = topo.copy() if ground is None else ground
        draw = ImageDraw.Draw(img)
        for route in routes:
            xy = [(p[0] / cell, p[2] / cell) for p in route["points"]]
            draw.line(xy, fill=route["mapColor"], width=2)
        for span in bridges:
            route = next(r for r in routes if f"{r['from']}->{r['to']}" == span["route"])
            xy = [(p[0] / cell, p[2] / cell) for p in route["points"][span["from"]:span["to"] + 1]]
            draw.line(xy, fill="#e8e0c8", width=4)
        if sites:
            for s in contract["sites"]:
                x, z, r = (s[k] / cell for k in ("x", "y", "radiusM"))
                draw.ellipse((x - r, z - r, x + r, z + r), outline="#f2d5a5", width=1)
                draw.text((x + 5, z - 7), s["id"].removeprefix("eb-"), fill="white", stroke_width=2, stroke_fill="#333a31")
        img.save(maps / name)
    layer("roads.png")
    layer("sectors.png", sites=True)
    walkable = np.degrees(np.arctan(np.hypot(dx, dz))) <= 32
    colors = np.where(walkable[..., None], [80, 107, 81], [116, 68, 51])
    colors = np.where(water[..., None], [52, 90, 130], colors)
    colors = np.where((road_mask > 0.85)[..., None], [182, 170, 123], colors)
    layer("navigation-grade.png", True, Image.fromarray(colors.astype(np.uint8)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=eb.ROOT / "baked")
    args = parser.parse_args()
    maps = args.out / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    contract, layout = eb.load_inputs()
    river = layout["river"]
    wp.base_ground = eb.make_ground(river)  # route profiles and grading follow the Eisenbrück ground
    routes = list(wp.route_specs(contract, layout))
    heights, roads, ditch = wp.grade_terrain(contract, layout, routes)
    x, z = wp.grid(contract, layout["cellM"])
    heights, water = eb.carve_river(heights, x, z, river)
    bridges = eb.bridge_spans(routes, river)
    wp.heightmap_png(heights, layout["heightEncodingM"], maps / "height.png")
    forests = wp.forest_cover(x, z, layout)
    (args.out / "heights.f32").write_bytes(np.asarray(heights, dtype="<f4").tobytes())
    paint_maps(maps, contract, layout, heights, routes, forests, roads, water, bridges)
    world = {
        "schema": 1, "map": contract, "routes": routes, "bridges": bridges,
        "river": {**river, "polyline": eb.river_polyline(river, contract["dimensions"]).round(2).tolist()},
        "rows": heights.shape[0], "columns": heights.shape[1], "cell": layout["cellM"],
        "heightEncodingM": layout["heightEncodingM"],
        "contractSha256": hashlib.sha256(eb.CONTRACT.read_bytes()).hexdigest(),
    }
    (args.out / "world.json").write_text(json.dumps(world))
    steep = max(r["maxAxisGrade"] for r in routes)
    print(f"Eisenbrück: {len(routes)} routes, {len(bridges)} bridges, max axis grade {steep:.3f}, "
          f"heights {heights.min():.1f}-{heights.max():.1f} m")


if __name__ == "__main__":
    main()
