"""Bake the Eisenbrück 2200x1500m real-city blockout (v3): smooth Gaussian-blended district ground
transitions, Old Town spanning both banks via a 3rd central Alte Brücke, realistic bases (Altes Werk
West & fortified Ostmarkt East), and 9 tall Recon Vantage towers across the city."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import city_layout as cl
import eb_terrain as eb

wp = eb.wp

BUILDING_STYLE = {
    "old_town":   ((174, 86, 64),   (112, 48, 36)),
    "civic":      ((146, 74, 62),   (92, 42, 34)),
    "vantage":    ((208, 178, 122), (82, 62, 36)),   # tall recon vantages: bright limestone/tower roof + long shadow
    "blocks":     ((156, 158, 152), (96, 98, 94)),
    "school":     ((168, 154, 134), (104, 92, 78)),
    "workers":    ((168, 98, 72),   (110, 58, 42)),
    "villas":     ((182, 106, 76),  (118, 66, 46)),
    "rail":       ((126, 120, 114), (78, 72, 68)),
    "industrial": ((104, 114, 124), (62, 68, 76)),
    "airfield":   ((132, 138, 144), (82, 86, 90)),
    "wagon":      ((136, 92, 68),   (64, 44, 34)),
}


def _draw_building(draw, b, scale, x0=0.0, z0=0.0, shadow=True):
    col, outline = BUILDING_STYLE.get(b["category"], ((150, 130, 120), (90, 80, 70)))
    if b["category"] == "wagon":
        h = hash(b["name"]) % 4
        col = [(134, 78, 56), (74, 94, 72), (112, 116, 120), (156, 122, 68)][h]
    sh = (42, 48, 38)
    s_off = max(1.2, b["h"] * (0.24 if b.get("recon") else 0.16)) * scale
    if b.get("radius"):
        cx, cz = (b["x"] - x0) * scale, (b["z"] - z0) * scale
        r = max(1.8, b["radius"] * scale)
        if shadow:
            draw.ellipse((cx - r + s_off, cz - r + s_off, cx + r + s_off, cz + r + s_off), fill=sh)
        draw.ellipse((cx - r, cz - r, cx + r, cz + r), fill=col, outline=outline)
    else:
        corners = cl._obb_corners(b["x"] - x0, b["z"] - z0, b["w"], b["d"], b["angle"])
        if shadow:
            draw.polygon([(p[0] * scale + s_off, p[1] * scale + s_off) for p in corners], fill=sh)
        draw.polygon([(p[0] * scale, p[1] * scale) for p in corners], fill=col, outline=outline)


def render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                cell=4, scale=1.0, crop=None):
    W_m, H_m = contract["dimensions"]["widthM"], contract["dimensions"]["heightM"]
    x0, z0, x1, z1 = (0.0, 0.0, float(W_m), float(H_m)) if crop is None else crop
    W, H = int(round((x1 - x0) * scale)), int(round((z1 - z0) * scale))

    dz, dx = np.gradient(heights, cell)
    shade = np.clip(1.0 + (dx + dz) * 0.65, 0.72, 1.24)
    gx = np.clip(np.linspace(x0 / cell, x1 / cell, W, endpoint=False).astype(int), 0, heights.shape[1] - 1)
    gz = np.clip(np.linspace(z0 / cell, z1 / cell, H, endpoint=False).astype(int), 0, heights.shape[0] - 1)
    sh_c = shade[np.ix_(gz, gx)]
    wa_c = water[np.ix_(gz, gx)]
    he_c = heights[np.ix_(gz, gx)]

    # 1. Softly-blended district ground layer (Gaussian blur eliminates hard rectangular seams!)
    ground = Image.new("RGB", (W, H), (116, 132, 86))
    gdraw = ImageDraw.Draw(ground)

    def g_rect(xa, za, xb, zb, fill):
        gdraw.rectangle(((xa - x0) * scale, (za - z0) * scale, (xb - x0) * scale, (zb - z0) * scale), fill=fill)

    g_rect(235, 540, 760, 1425, (118, 136, 86))     # Villenviertel lush garden lawns
    g_rect(685, 225, 1055, 555, (128, 132, 112))    # Northern Plattenbau courtyards
    g_rect(755, 555, 1405, 920, (146, 140, 128))    # Historic Old Town (BOTH sides of the river!)
    g_rect(735, 955, 1105, 1410, (124, 132, 104))   # Southern workers' yards
    g_rect(1220, 445, 1985, 1030, (126, 132, 110))  # Eastern housing & school blocks
    g_rect(1220, 1075, 1405, 1420, (124, 130, 106)) # SE workers' yards
    g_rect(1425, 1040, 2020, 1245, (118, 112, 104)) # Railyard ballast & gravel
    g_rect(1465, 1255, 2005, 1455, (110, 112, 114)) # Eisenwerk concrete yard
    g_rect(65, 665, 235, 855, (126, 122, 114))      # US:HOME Altes Werk West old industrial yard
    g_rect(2000, 668, 2155, 852, (150, 144, 132))   # VDV:HOME Ostmarkt paved market square

    park_poly = [(1452, 448), (1538, 278), (1742, 262), (1925, 352), (1965, 535), (1895, 655), (1655, 672), (1465, 645)]
    gdraw.polygon([((px - x0) * scale, (pz - z0) * scale) for px, pz in park_poly], fill=(96, 132, 74))

    # Smooth Gaussian blend so every district melts organically into its neighbours!
    ground = ground.filter(ImageFilter.GaussianBlur(radius=max(6, int(round(22 * scale)))))
    draw = ImageDraw.Draw(ground)

    def rect(xa, za, xb, zb, fill, outline=None):
        draw.rectangle(((xa - x0) * scale, (za - z0) * scale, (xb - x0) * scale, (zb - z0) * scale),
                       fill=fill, outline=outline)

    def ell(cx, cz, rx, rz, fill, outline=None):
        draw.ellipse(((cx - rx - x0) * scale, (cz - rz - z0) * scale,
                      (cx + rx - x0) * scale, (cz + rz - z0) * scale), fill=fill, outline=outline)

    # Crisp civic features on top of the smoothly blended ground
    zx, zz, zrx, zrz = zones["park_pond"]
    ell(zx, zz, zrx, zrz, (58, 98, 130), (88, 116, 82))
    zx, zz, zrx, zrz = zones["cemetery"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (98, 118, 82), (76, 88, 66))
    zx, zz, zrx, zrz = zones["helipad_field"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (108, 136, 82), (82, 102, 66))
    for skey in ("school_n_field", "school_e_field"):
        zx, zz, zrx, zrz = zones[skey]
        rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (162, 104, 82), (132, 82, 64))
        rect(zx - zrx + 7, zz - zrz + 6, zx + zrx - 7, zz + zrz - 6, (88, 138, 72), (225, 225, 220))
    zx, zz, zrx, zrz = zones["marktplatz"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (168, 160, 144), (122, 116, 104))

    arr = np.asarray(ground, dtype=float) * sh_c[..., None]
    contours = (np.mod(he_c, 5.0) < 0.22) & ~wa_c
    arr[contours] *= 0.93
    arr[wa_c] = np.array([50, 90, 126], dtype=float)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)

    # 2. Railway tracks
    for t in rails:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in t["points"]]
        draw.line(xy, fill=(108, 100, 90), width=max(2, int(round(5.0 * scale))))
        draw.line(xy, fill=(54, 50, 48), width=max(1, int(round(1.8 * scale))))

    # 3. City street hierarchy
    order = {"park_path": 0, "lane": 1, "street": 2, "collector": 3, "avenue": 4, "arterial": 5}
    colors = {
        "park_path": (176, 168, 142),
        "lane":      (132, 128, 118),
        "street":    (102, 104, 102),
        "collector": (86, 88, 88),
        "avenue":    (74, 78, 78),
        "arterial":  (64, 68, 70),
    }
    for r in sorted(roads, key=lambda x: order.get(x["class"], 2)):
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in r["points"]]
        w = max(2, int(round(r["widthM"] * scale)))
        if r["class"] != "park_path":
            draw.line(xy, fill=(156, 154, 146), width=w + max(2, int(round(2.4 * scale))))
        draw.line(xy, fill=colors[r["class"]], width=w)

    # 4. Autobahn A9
    for ramp in highways["ramps"]:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in ramp]
        draw.line(xy, fill=(142, 142, 136), width=max(3, int(round(9.0 * scale))))
        draw.line(xy, fill=(68, 72, 74), width=max(2, int(round(6.6 * scale))))
    for lane in highways["lanes"]:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in lane]
        draw.line(xy, fill=(168, 168, 160), width=max(4, int(round(11.5 * scale))))
        draw.line(xy, fill=(62, 66, 70), width=max(3, int(round(8.6 * scale))))

    # 5. Bridges (3 city road bridges + Autobahn viaduct + railway truss bridge)
    for b in bridges:
        wa, ea = b["westAbutment"], b["eastAbutment"]
        xy = [((wa[0] - x0) * scale, (wa[1] - z0) * scale), ((ea[0] - x0) * scale, (ea[1] - z0) * scale)]
        bw = max(6, int(round((b["widthM"] + 3.0) * scale)))
        draw.line(xy, fill=(214, 210, 198), width=bw)
        draw.line(xy, fill=(76, 80, 84), width=max(4, bw - 4))
    rx_r = float(eb.river_x(1018.0))
    hw_r = float(eb.river_half_width(1018.0)) + 16.0
    draw.line([((rx_r - hw_r - x0) * scale, (1018.0 - z0) * scale),
               ((rx_r + hw_r - x0) * scale, (1018.0 - z0) * scale)],
              fill=(92, 98, 102), width=max(4, int(round(10.0 * scale))))

    # 6. Buildings & freight wagons with cast shadows
    for b in buildings:
        if b["x"] < x0 - 90 or b["x"] > x1 + 90 or b["z"] < z0 - 90 or b["z"] > z1 + 90:
            continue
        _draw_building(draw, b, scale, x0=x0, z0=z0, shadow=True)

    # 7. Urban, park & hill trees
    for tx, tz, tr in trees:
        if tx < x0 - 15 or tx > x1 + 15 or tz < z0 - 15 or tz > z1 + 15:
            continue
        px, pz, pr = (tx - x0) * scale, (tz - z0) * scale, max(1.6, tr * scale)
        draw.ellipse((px - pr + 1.5, pz - pr + 1.5, px + pr + 1.5, pz + pr + 1.5), fill=(42, 54, 38))
        draw.ellipse((px - pr, pz - pr, px + pr, pz + pr), fill=(62, 92, 52), outline=(44, 68, 38))

    return img


def _assign_asset(b, idx):
    t, c = b.get("type", ""), b.get("category", "")
    if t in ("church", "water_tower", "highrise", "grain_silo", "lookout_tower",
             "control_tower", "clock_tower", "chimney", "school", "gym", "townhall",
             "market_hall", "stall", "office", "station", "platform", "depot",
             "warehouse", "hangar", "furnace", "gasometer"):
        return t
    if t in ("hall", "old_factory"):
        return "factory_hall"
    if t == "utility":
        return "office"
    if c == "old_town":
        return f"old_town_{idx % 4}"
    if c == "blocks":
        return f"block_{idx % 3}"
    if c == "workers":
        return f"worker_{idx % 2}"
    if c == "villas":
        return f"villa_{idx % 2}"
    if c == "wagon":
        return ["wagon_box", "wagon_green", "wagon_tank"][idx % 3]
    return "office"


def _sample_height(heights, x, z, cell):
    fx, fz = x / cell, z / cell
    ix = int(np.clip(fx, 0, heights.shape[1] - 2))
    iz = int(np.clip(fz, 0, heights.shape[0] - 2))
    tx, tz = np.clip(fx - ix, 0.0, 1.0), np.clip(fz - iz, 0.0, 1.0)
    h00, h10 = heights[iz, ix], heights[iz, ix + 1]
    h01, h11 = heights[iz + 1, ix], heights[iz + 1, ix + 1]
    return float((1 - tz) * ((1 - tx) * h00 + tx * h10) + tz * ((1 - tx) * h01 + tx * h11))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=eb.ROOT.parents[2] / "Skills")
    parser.add_argument("--out", type=Path, default=eb.ROOT / "baked")
    parser.add_argument("--no-models", action="store_true", help="Skip 3D GLB export")
    parser.add_argument("--rebuild-models", action="store_true", help="Force re-export of all GLBs")
    args = parser.parse_args()
    maps = args.out / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    contract = eb.load_contract()
    cell = 4

    x, z, heights, water = eb.build_terrain(contract, cell=cell)
    bridges = eb.bridge_spans()
    # Include the railway truss bridge in the 3D bridge list
    rx_r = float(eb.river_x(1018.0))
    hw_r = float(eb.river_half_width(1018.0)) + 16.0
    bridges.append({
        "id": "railway-bridge", "highway": False, "rail": True,
        "center": [round(rx_r, 2), 1018.0],
        "westAbutment": [round(rx_r - hw_r, 2), 1018.0],
        "eastAbutment": [round(rx_r + hw_r, 2), 1018.0],
        "widthM": 9.0, "deckY": 303.6, "lengthM": round(hw_r * 2.0, 1),
    })

    highways = cl.build_autobahn()
    rails, wagons = cl.build_railway()
    roads = cl.build_road_network()
    buildings, zones, trees, recon_vantages = cl.build_city(contract, highways, rails, wagons, roads)

    for idx, b in enumerate(buildings):
        b["asset"] = _assign_asset(b, idx)
        b["y"] = round(_sample_height(heights, b["x"], b["z"], cell), 2)
    trees_3d = [[t[0], round(_sample_height(heights, t[0], t[1], cell), 2), t[1], t[2],
                 "tree_conifer" if (t[1] < 130 or idx % 5 == 0) else "tree_broadleaf"]
                for idx, t in enumerate(trees)]

    wp.heightmap_png(heights, [290, 365], maps / "height.png")
    (args.out / "heights.f32").write_bytes(np.asarray(heights, dtype="<f4").tobytes())

    # 3D terrain albedo texture (streets, sidewalks, Autobahn, rails, sports fields, plazas — NO 2D buildings/trees!)
    ground_albedo = render_city(contract, heights, water, highways, rails, roads, [], [], zones, [],
                                cell=cell, scale=1.0)
    ground_albedo.save(args.out / "ground_albedo.png")

    overview = render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                           cell=cell, scale=0.85)
    overview.save(maps / "city-overview.png")

    sec = overview.copy().convert("RGBA")
    ov = Image.new("RGBA", sec.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(ov)
    scale = 0.85
    for s in contract["sites"]:
        sx, sz, sr = s["x"] * scale, s["y"] * scale, s["radiusM"] * scale
        fill = (245, 218, 152, 34) if s["role"] == "sector" else (168, 210, 240, 26)
        stroke = (250, 224, 156, 220) if s["role"] == "sector" else (200, 228, 248, 200)
        odraw.ellipse((sx - sr, sz - sr, sx + sr, sz + sr), fill=fill, outline=stroke, width=2)
        odraw.text((sx + 6, sz - 8), s["id"].removeprefix("eb-"), fill=(255, 255, 255, 250),
                   stroke_width=2, stroke_fill=(24, 28, 24, 240))
    for rv in recon_vantages:
        rx, rz = rv["x"] * scale, rv["z"] * scale
        d = 6
        odraw.polygon([(rx, rz - d), (rx + d, rz), (rx, rz + d), (rx - d, rz)],
                      fill=(255, 196, 64, 210), outline=(40, 28, 12, 240))
        odraw.text((rx + 8, rz - 6), f"{rv['name'].replace('_', ' ')} ({int(rv['heightM'])}m)",
                   fill=(255, 232, 160, 245), stroke_width=2, stroke_fill=(28, 24, 16, 230))
    Image.alpha_composite(sec, ov).convert("RGB").save(maps / "sectors.png")

    render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                cell=cell, scale=1.5, crop=(700, 340, 1560, 1140)).save(maps / "zoom-downtown.png")
    render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                cell=cell, scale=1.5, crop=(1340, 960, 2040, 1480)).save(maps / "zoom-railyard.png")

    dz, dx = np.gradient(heights, cell)
    shade = np.clip((dx + dz) * 0.65, -0.24, 0.24)
    base = np.array([124, 136, 96]) + (heights[..., None] - 310) * [0.95, 0.72, 0.48]
    topo = np.clip(base * (1 + shade[..., None]), 0, 255)
    topo[np.mod(heights, 5) < (np.hypot(dx, dz) * cell + 0.2)] *= 0.78
    topo[water] = [52, 92, 130]
    Image.fromarray(topo.astype(np.uint8)).save(maps / "topography.png")

    library = {}
    if not args.no_models:
        import eb_assets
        library = eb_assets.export_library(args.skills, args.out / "models", rebuild=args.rebuild_models)

    counts = {}
    for b in buildings:
        counts[b["category"]] = counts.get(b["category"], 0) + 1

    world = {
        "schema": 4, "map": contract, "bridges": bridges, "highways": highways,
        "rails": rails, "roads": roads, "buildings": buildings, "zones": zones,
        "trees": trees_3d, "reconVantages": recon_vantages, "assets": library,
        "river": {**eb.RIVER, "polyline": eb.river_polyline(contract["dimensions"]).round(2).tolist()},
        "rows": heights.shape[0], "columns": heights.shape[1], "cell": cell,
        "heightEncodingM": [290, 365],
        "contractSha256": hashlib.sha256(eb.CONTRACT.read_bytes()).hexdigest(),
    }
    (args.out / "world.json").write_text(json.dumps(world))
    print(f"Eisenbrück 3D bake: {len(roads)} streets, {len(bridges)} bridges, {len(rails)} rail tracks, "
          f"{len(buildings)} structures, {len(trees_3d)} trees, {len(library)} GLB kits")


if __name__ == "__main__":
    main()

