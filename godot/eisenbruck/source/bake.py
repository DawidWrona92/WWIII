"""Bake the Eisenbrück blockout (Step 1) using Kuźnia Map (Skills/modern-pixel/mpx) for audited urban
and village districts, combined with the 3400x2200m valley terrain, river + vaulted steelworks culvert,
two road bridges, rail yard, and WARNO-style agricultural strip patchwork."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import eb_terrain as eb
import mapforge_districts as mfd
import urban

wp = eb.wp
PLAN = Path(__file__).with_name("plan.json")

BUILDING_COLOR = {
    "altstadt":    (176, 94, 72),
    "civic":       (148, 66, 56),
    "arbeiter":    (162, 114, 96),
    "einfamilien": (186, 108, 78),
    "dorf":        (178, 100, 74),
    "gewerbe":     (128, 134, 142),
    "industrial":  (102, 108, 116),
    "rail":        (118, 110, 104),
    "airfield":    (132, 138, 144),
    "outbuilding": (144, 118, 96),
    "allotment":   (156, 118, 84),
}

PARCEL_COLOR = {
    "yard":    (134, 132, 112),
    "square":  (154, 150, 138),
    "green":   (104, 128, 78),
    "meadow":  (118, 136, 84),
    "pasture": (128, 140, 88),
    "field":   (156, 144, 92),
    "orchard": (98, 122, 74),
    "forest":  (58, 84, 54),
    "grove":   (72, 98, 62),
    "nursery": (84, 112, 68),
    "waste":   (126, 120, 102),
    "wetland": (88, 114, 92),
}


def _draw_building(draw, b, scale, shadow=True):
    col = BUILDING_COLOR.get(b["category"], (150, 130, 120))
    outline = tuple(max(0, c - 48) for c in col)
    sh = (42, 48, 38)
    s_off = max(1.2, b["h"] * 0.14) * scale
    if b.get("radius"):
        cx, cz = b["x"] * scale, b["z"] * scale
        r = max(1.5, b["radius"] * scale)
        if shadow:
            draw.ellipse((cx - r + s_off, cz - r + s_off, cx + r + s_off, cz + r + s_off), fill=sh)
        draw.ellipse((cx - r, cz - r, cx + r, cz + r), fill=col, outline=outline)
    else:
        corners = urban._obb_corners(b["x"], b["z"], b["w"], b["d"], b["angle"])
        if shadow:
            sp = [(p[0] * scale + s_off, p[1] * scale + s_off) for p in corners]
            draw.polygon(sp, fill=sh)
        pts = [(p[0] * scale, p[1] * scale) for p in corners]
        draw.polygon(pts, fill=col, outline=outline)


def render_urban_canvas(contract, layout, plan, heights, routes, streets, rails, bridges,
                        buildings, fields, forests, water, mf_districts, scale=0.5, crop=None):
    """Render a WARNO-style aerial overview (scale = px per metre). Optional crop=(x0,z0,x1,z1) in metres."""
    cell = layout["cellM"]
    W_m, H_m = contract["dimensions"]["widthM"], contract["dimensions"]["heightM"]
    x0, z0, x1, z1 = (0.0, 0.0, float(W_m), float(H_m)) if crop is None else crop
    W = int(round((x1 - x0) * scale))
    H = int(round((z1 - z0) * scale))

    dz, dx = np.gradient(heights, cell)
    shade = np.clip(1.0 + (dx + dz) * 0.55, 0.72, 1.24)
    gx = np.clip(np.linspace(x0 / cell, x1 / cell, W, endpoint=False).astype(int), 0, heights.shape[1] - 1)
    gz = np.clip(np.linspace(z0 / cell, z1 / cell, H, endpoint=False).astype(int), 0, heights.shape[0] - 1)
    sh_c = shade[np.ix_(gz, gx)]
    fo_c = forests[np.ix_(gz, gx)]
    wa_c = water[np.ix_(gz, gx)]
    he_c = heights[np.ix_(gz, gx)]

    # 1. Agricultural strip field patchwork.
    field_img = Image.new("RGB", (W, H), (118, 130, 86))
    fdraw = ImageDraw.Draw(field_img)
    for f in fields:
        poly = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in f["poly"]]
        fdraw.polygon(poly, fill=f["color"], outline=(82, 92, 62))
        if f["hedgerow"]:
            fdraw.line([poly[0], poly[1]], fill=(54, 72, 44), width=max(1, int(round(2.4 * scale))))

    # 2. Real Kuźnia Map urban parcel polygons (yards, squares, greens, orchards — outer fields blend with valley).
    urban_uses = {"yard", "square", "green", "orchard", "grove", "nursery"}
    for d in mf_districts:
        for p in d["parcels"]:
            if p["use"] not in urban_uses:
                continue
            poly = [((pt[0] - x0) * scale, (pt[1] - z0) * scale) for pt in p["polygon"]]
            if len(poly) >= 3:
                col = PARCEL_COLOR.get(p["use"], (124, 130, 96))
                fdraw.polygon(poly, fill=col, outline=(88, 94, 72))

    # 3. Industrial plant yard & airfield apron/strip.
    plant_poly = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in plan["plant"]["fence"]]
    fdraw.polygon(plant_poly, fill=(108, 110, 108), outline=(66, 68, 66))
    for y in plan["plant"]["yards"]:
        yp = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in y["poly"]]
        fdraw.polygon(yp, fill=(84, 82, 78))
    apron = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in plan["airfield"]["apron"]]
    fdraw.polygon(apron, fill=(138, 140, 136))
    strip = plan["airfield"]["strip"]
    fdraw.line([((strip[0][0] - x0) * scale, (strip[0][1] - z0) * scale),
                ((strip[1][0] - x0) * scale, (strip[1][1] - z0) * scale)],
               fill=(104, 124, 84), width=max(2, int(round(plan["airfield"]["stripWidthM"] * scale))))

    arr = np.asarray(field_img, dtype=float)
    arr *= sh_c[..., None]
    forest_rgb = np.array([44, 68, 46], dtype=float) * sh_c[..., None]
    pm_img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(pm_img).polygon(plant_poly, fill=255)
    fo_eff = np.where(np.asarray(pm_img) > 0, 0.0, fo_c)
    arr = arr * (1.0 - fo_eff[..., None] * 0.82) + forest_rgb * (fo_eff[..., None] * 0.82)
    contours = (np.mod(he_c, 5.0) < 0.22) & ~wa_c
    arr[contours] *= 0.91
    arr[wa_c] = np.array([52, 88, 122], dtype=float)

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)

    # 4. Vaulted river culvert portals under steelworks.
    cz0, cz1 = layout["river"]["culvertZ"]
    for cz in (cz0, cz1):
        rx = float(eb.river_x(cz, layout["river"]))
        hw = float(eb.river_half_width(cz, layout["river"]))
        draw.line([((rx - hw - 4 - x0) * scale, (cz - z0) * scale),
                   ((rx + hw + 4 - x0) * scale, (cz - z0) * scale)],
                  fill=(72, 74, 72), width=max(2, int(round(5 * scale))))

    # 5. Rail network: gravel ballast + dark steel tracks.
    for t in rails:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in t["points"]]
        draw.line(xy, fill=(112, 104, 94), width=max(2, int(round(5.2 * scale))))
        draw.line(xy, fill=(58, 54, 52), width=max(1, int(round(1.8 * scale))))

    # 6. Kuźnia Map district roads, footpaths, fences, and gates.
    for d in mf_districts:
        for r in d["roads"]:
            xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in r["points"]]
            if len(xy) < 2:
                continue
            cls = r["class"]
            w = 6.4 if cls in ("highway", "road") else (4.8 if cls == "street" else 2.2)
            col = (84, 86, 84) if cls in ("highway", "road", "street") else (152, 142, 120)
            draw.line(xy, fill=col, width=max(1, int(round(w * scale))))
        for b in d["boundaries"]:
            xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in b["points"]]
            if len(xy) >= 2:
                col = (56, 78, 46) if "hedge" in b["kind"] else (92, 76, 56)
                draw.line(xy, fill=col, width=max(1, int(round(1.6 * scale))))
            for gx_g, gz_g in b.get("gates", []):
                px, pz = (gx_g - x0) * scale, (gz_g - z0) * scale
                draw.ellipse((px - 1.8, pz - 1.8, px + 1.8, pz + 1.8), fill=(224, 198, 128))

    # 7. Service streets and contract main arteries.
    for st in streets:
        if st["class"] == "service" or st["typology"] == "gewerbe":
            xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in st["points"]]
            col = urban.STREET_COLOR.get(st["class"], "#646765")
            draw.line(xy, fill=col, width=max(1, int(round(st["widthM"] * scale))))
    for r in routes:
        xy = [((p[0] - x0) * scale, (p[2] - z0) * scale) for p in r["points"]]
        w = max(2, int(round(r["widthM"] * scale)))
        draw.line(xy, fill=(92, 90, 82), width=w + 2)
        draw.line(xy, fill=r["mapColor"], width=w)

    # 8. Two canonical road bridges (west abutment -> east abutment).
    for span in bridges:
        if span.get("unexpected"):
            continue
        wa, ea = span["westAbutment"], span["eastAbutment"]
        xy = [((wa[0] - x0) * scale, (wa[1] - z0) * scale),
              ((ea[0] - x0) * scale, (ea[1] - z0) * scale)]
        bw = max(5, int(round((span["widthM"] + 2.5) * scale)))
        draw.line(xy, fill=(216, 212, 198), width=bw)
        draw.line(xy, fill=(84, 88, 90), width=max(3, bw - 3))

    # 9. Buildings with cast shadows.
    for b in buildings:
        if b["x"] < x0 - 80 or b["x"] > x1 + 80 or b["z"] < z0 - 80 or b["z"] > z1 + 80:
            continue
        shifted = dict(b, x=b["x"] - x0, z=b["z"] - z0)
        _draw_building(draw, shifted, scale, shadow=True)

    return img


def paint_maps(maps, contract, layout, plan, heights, routes, streets, rails, bridges,
               buildings, fields, forests, road_mask, water, mf_districts):
    cell = layout["cellM"]
    blockout = render_urban_canvas(
        contract, layout, plan, heights, routes, streets, rails, bridges,
        buildings, fields, forests, water, mf_districts, scale=0.5,
    )
    blockout.save(maps / "urban-blockout.png")

    sec = blockout.copy().convert("RGBA")
    ov = Image.new("RGBA", sec.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(ov)
    scale = 0.5
    for s in contract["sites"]:
        x, z, r = s["x"] * scale, s["y"] * scale, s["radiusM"] * scale
        fill = (242, 213, 165, 28) if s["role"] == "sector" else (180, 210, 235, 22)
        stroke = (245, 222, 168, 210) if s["role"] == "sector" else (210, 230, 245, 190)
        odraw.ellipse((x - r, z - r, x + r, z + r), fill=fill, outline=stroke, width=2)
        odraw.text((x + 6, z - 8), s["id"].removeprefix("eb-"), fill=(255, 255, 255, 245),
                   stroke_width=2, stroke_fill=(32, 38, 30, 230))
    Image.alpha_composite(sec, ov).convert("RGB").save(maps / "sectors.png")

    zoom = render_urban_canvas(
        contract, layout, plan, heights, routes, streets, rails, bridges,
        buildings, fields, forests, water, mf_districts, scale=1.0, crop=(780, 380, 2680, 1960),
    )
    zoom.save(maps / "zoom-city.png")

    dz, dx = np.gradient(heights, cell)
    shade = np.clip((dx + dz) * 0.55, -0.24, 0.24)
    base = np.array([124, 134, 98]) + (heights[..., None] - 310) * [0.85, 0.65, 0.45]
    base = (1 - forests[..., None] * 0.68) * base + forests[..., None] * 0.68 * [49, 77, 60]
    topo = np.clip(base * (1 + shade[..., None]), 0, 255)
    topo[np.mod(heights, 5) < (np.hypot(dx, dz) * cell + 0.2)] *= 0.78
    topo[water] = [56, 98, 138]
    Image.fromarray(topo.astype(np.uint8)).save(maps / "topography.png")

    rr = Image.fromarray((topo * 0.65 + 45).astype(np.uint8))
    rdraw = ImageDraw.Draw(rr)
    s_cell = 1.0 / cell
    for t in rails:
        rdraw.line([(p[0] * s_cell, p[1] * s_cell) for p in t["points"]], fill="#2e2624", width=2)
    for d in mf_districts:
        for r in d["roads"]:
            rdraw.line([(p[0] * s_cell, p[1] * s_cell) for p in r["points"]], fill="#b8aa8f", width=1)
    for r in routes:
        rdraw.line([(p[0] * s_cell, p[2] * s_cell) for p in r["points"]], fill="#f2e6c8", width=2)
    for span in bridges:
        if span.get("unexpected"):
            continue
        wa, ea = span["westAbutment"], span["eastAbutment"]
        rdraw.line([(wa[0] * s_cell, wa[1] * s_cell), (ea[0] * s_cell, ea[1] * s_cell)], fill="#ff5533", width=4)
    rr.save(maps / "roads-rail.png")

    walkable = np.degrees(np.arctan(np.hypot(dx, dz))) <= 32
    colors = np.where(walkable[..., None], [80, 107, 81], [116, 68, 51])
    colors = np.where(water[..., None], [52, 90, 130], colors)
    colors = np.where((road_mask > 0.85)[..., None], [182, 170, 123], colors)
    nav = Image.fromarray(colors.astype(np.uint8))
    ndraw = ImageDraw.Draw(nav)
    for b in buildings:
        _draw_building(ndraw, b, s_cell, shadow=False)
    nav.save(maps / "navigation-grade.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=eb.ROOT.parents[2] / "Skills")
    parser.add_argument("--out", type=Path, default=eb.ROOT / "baked")
    parser.add_argument("--rebuild-plans", action="store_true", help="Re-run Kuźnia Map district generation instead of using cached plans")
    args = parser.parse_args()
    maps = args.out / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    contract, layout = eb.load_inputs()
    plan = json.loads(PLAN.read_text())
    river = layout["river"]

    wp.base_ground = eb.make_ground(river)
    routes = list(wp.route_specs(contract, layout))
    heights, roads, ditch = wp.grade_terrain(contract, layout, routes)
    x, z = wp.grid(contract, layout["cellM"])
    heights, water = eb.carve_river(heights, x, z, river)
    bridges = eb.bridge_spans(routes, river)
    wp.heightmap_png(heights, layout["heightEncodingM"], maps / "height.png")
    forests = wp.forest_cover(x, z, layout)
    (args.out / "heights.f32").write_bytes(np.asarray(heights, dtype="<f4").tobytes())

    mf_districts, mf_audit = mfd.generate_districts(args.skills, args.out / "plans", rebuild=args.rebuild_plans)
    streets = urban.build_streets(plan)
    rails = urban.build_rails(plan)
    buildings = urban.build_buildings(plan, routes, streets, rails, river, contract["dimensions"], mf_districts=mf_districts)
    fields = urban.build_fields(contract["dimensions"], plan["seed"])
    audit = urban.audit_blockout(contract, routes, bridges, buildings, rails, river, mf_audit=mf_audit)

    paint_maps(maps, contract, layout, plan, heights, routes, streets, rails, bridges,
               buildings, fields, forests, roads, water, mf_districts)
    world = {
        "schema": 1, "map": contract, "routes": routes, "bridges": bridges,
        "river": {**river, "polyline": eb.river_polyline(river, contract["dimensions"]).round(2).tolist()},
        "streets": streets, "rails": rails, "buildings": buildings,
        "kuzniaMapDistricts": mf_districts, "districts": plan["districts"],
        "plant": plan["plant"], "airfield": plan["airfield"], "audit": audit,
        "rows": heights.shape[0], "columns": heights.shape[1], "cell": layout["cellM"],
        "heightEncodingM": layout["heightEncodingM"],
        "contractSha256": hashlib.sha256(eb.CONTRACT.read_bytes()).hexdigest(),
    }
    (args.out / "world.json").write_text(json.dumps(world))
    steep = max(r["maxAxisGrade"] for r in routes)
    tot_parcels = sum(len(d["parcels"]) for d in mf_districts)
    tot_bounds = sum(len(d["boundaries"]) for d in mf_districts)
    print(f"Eisenbrück blockout (Kuźnia Map): {len(mf_districts)} audited districts "
          f"({tot_parcels} parcels, {tot_bounds} fences/hedges), {len(routes)} routes, "
          f"{len(rails)} rail tracks, {audit['bridges']} bridges, {len(buildings)} buildings, "
          f"max grade {steep:.3f}, heights {heights.min():.1f}-{heights.max():.1f} m")
    print(f"Audit ok={audit['ok']}: {audit['buildingsByCategory']}")
    if audit["issues"]:
        for issue in audit["issues"]:
            print(f"  ISSUE: {issue}")


if __name__ == "__main__":
    main()
