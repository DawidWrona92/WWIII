"""Bake the Eisenbrück 2200x1500m real-city blockout: valley topography, open river Eisen,
Autobahn A9 + interchange, ÖBB downtown railway + Hauptbahnhof + eastern railyard with freight
wagons + Eisenwerk factory, historic Old Town, Plattenbau housing estates with schools & sports
fields, western Villenviertel, eastern Stadtpark with pond, and aerial review maps."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import city_layout as cl
import eb_terrain as eb

wp = eb.wp

BUILDING_STYLE = {
    "old_town":   ((174, 86, 64),  (112, 48, 36)),   # terracotta Bavarian/Austrian pitched roofs
    "civic":      ((142, 62, 54),  (88, 36, 30)),    # church & Rathaus slate/copper/deep red
    "blocks":     ((156, 158, 152), (96, 98, 94)),   # 1960s-80s Plattenbau concrete/gravel flat roofs
    "school":     ((168, 154, 134), (104, 92, 78)),  # school & gymnasium roofs
    "workers":    ((168, 98, 72),  (110, 58, 42)),   # tiled gable roofs
    "villas":     ((182, 106, 76), (118, 66, 46)),   # spacious villa roofs
    "rail":       ((126, 120, 114), (78, 72, 68)),   # stations, depots, freight warehouses
    "industrial": ((104, 114, 124), (62, 68, 76)),   # steelworks halls, furnaces, chimneys
    "airfield":   ((132, 138, 144), (82, 86, 90)),   # hangars
    "wagon":      ((136, 92, 68),  (64, 44, 34)),    # parked freight cars
}


def _draw_building(draw, b, scale, x0=0.0, z0=0.0, shadow=True):
    col, outline = BUILDING_STYLE.get(b["category"], ((150, 130, 120), (90, 80, 70)))
    if b["category"] == "wagon":
        # Varied freight car colours (rust brown, dark green, grey, ochre)
        h = hash(b["name"]) % 4
        col = [(134, 78, 56), (74, 94, 72), (112, 116, 120), (156, 122, 68)][h]
    sh = (46, 52, 42)
    s_off = max(1.2, b["h"] * 0.16) * scale
    if b.get("radius"):
        cx, cz = (b["x"] - x0) * scale, (b["z"] - z0) * scale
        r = max(1.5, b["radius"] * scale)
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

    # 1. Base valley ground: natural Austrian green hills transitioning to urban ground in the valley.
    img = Image.new("RGB", (W, H), (116, 132, 86))
    draw = ImageDraw.Draw(img)

    def rect(xa, za, xb, zb, fill, outline=None):
        draw.rectangle(((xa - x0) * scale, (za - z0) * scale, (xb - x0) * scale, (zb - z0) * scale),
                       fill=fill, outline=outline)

    def ell(cx, cz, rx, rz, fill, outline=None):
        draw.ellipse(((cx - rx - x0) * scale, (cz - rz - z0) * scale,
                      (cx + rx - x0) * scale, (cz + rz - z0) * scale), fill=fill, outline=outline)

    # District ground surfaces (real urban fabric covering the valley — not isolated circles on farmland!)
    rect(210, 565, 750, 1425, (118, 136, 86))       # Villenviertel lush garden lawns
    rect(725, 220, 1055, 550, (128, 132, 114))      # Northern Plattenbau courtyards & green
    rect(755, 550, 1125, 920, (148, 142, 130))      # Old Town cobbled & courtyard ground
    rect(755, 965, 1100, 1410, (124, 132, 104))     # Southern workers' yards
    rect(1220, 440, 1980, 1030, (126, 132, 112))    # Eastern housing & school blocks
    rect(1220, 1075, 1395, 1420, (124, 130, 106))   # Eastern workers' yards
    rect(1425, 1040, 2020, 1245, (116, 110, 102))   # Railyard ballast & gravel apron
    rect(1465, 1255, 2005, 1455, (108, 110, 112))   # Eisenwerk steelworks concrete yard

    # Parks, sports fields, cemetery, Marktplatz & pond (organic Stadtpark polygon — no compass circle!)
    park_poly = [(1452, 448), (1538, 278), (1742, 262), (1925, 352), (1965, 535), (1895, 655), (1655, 672), (1465, 645)]
    draw.polygon([((px - x0) * scale, (pz - z0) * scale) for px, pz in park_poly], fill=(96, 132, 74))
    zx, zz, zrx, zrz = zones["park_pond"]
    ell(zx, zz, zrx, zrz, (58, 98, 130), (88, 116, 82))
    zx, zz, zrx, zrz = zones["cemetery"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (98, 118, 82), (76, 88, 66))
    zx, zz, zrx, zrz = zones["helipad_field"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (108, 136, 82), (82, 102, 66))
    # School sports fields (running track + green pitch)
    for skey in ("school_n_field", "school_e_field"):
        zx, zz, zrx, zrz = zones[skey]
        rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (162, 104, 82), (132, 82, 64))
        rect(zx - zrx + 7, zz - zrz + 6, zx + zrx - 7, zz + zrz - 6, (88, 138, 72), (225, 225, 220))
    # Old Town Marktplatz cobbled plaza
    zx, zz, zrx, zrz = zones["marktplatz"]
    rect(zx - zrx, zz - zrz, zx + zrx, zz + zrz, (168, 160, 144), (122, 116, 104))

    # Apply subtle valley relief hillshade & river water
    arr = np.asarray(img, dtype=float) * sh_c[..., None]
    contours = (np.mod(he_c, 5.0) < 0.22) & ~wa_c
    arr[contours] *= 0.93
    arr[wa_c] = np.array([50, 90, 126], dtype=float)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)

    # 2. Railway tracks (ballast + dark steel rails + rail bridge over river)
    for t in rails:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in t["points"]]
        draw.line(xy, fill=(108, 100, 90), width=max(2, int(round(5.0 * scale))))
        draw.line(xy, fill=(54, 50, 48), width=max(1, int(round(1.8 * scale))))

    # 3. City street hierarchy (park paths -> local streets -> collectors -> avenues -> arterials)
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
            draw.line(xy, fill=(156, 154, 146), width=w + max(2, int(round(2.4 * scale))))  # sidewalks
        draw.line(xy, fill=colors[r["class"]], width=w)

    # 4. Autobahn A9 (dual carriageway + median strip + interchange ramps)
    for ramp in highways["ramps"]:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in ramp]
        draw.line(xy, fill=(142, 142, 136), width=max(3, int(round(9.0 * scale))))
        draw.line(xy, fill=(68, 72, 74), width=max(2, int(round(6.6 * scale))))
    for lane in highways["lanes"]:
        xy = [((p[0] - x0) * scale, (p[1] - z0) * scale) for p in lane]
        draw.line(xy, fill=(168, 168, 160), width=max(4, int(round(11.5 * scale))))
        draw.line(xy, fill=(62, 66, 70), width=max(3, int(round(8.6 * scale))))

    # 5. Bridges (2 city road bridges + Autobahn viaduct + railway truss bridge)
    for b in bridges:
        wa, ea = b["westAbutment"], b["eastAbutment"]
        xy = [((wa[0] - x0) * scale, (wa[1] - z0) * scale), ((ea[0] - x0) * scale, (ea[1] - z0) * scale)]
        bw = max(6, int(round((b["widthM"] + 3.0) * scale)))
        draw.line(xy, fill=(214, 210, 198), width=bw)
        draw.line(xy, fill=(76, 80, 84), width=max(4, bw - 4))
    # Railway bridge over the river at z=1018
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

    # 7. Urban, park & riverside trees (with subtle canopy shadow)
    for tx, tz, tr in trees:
        if tx < x0 - 15 or tx > x1 + 15 or tz < z0 - 15 or tz > z1 + 15:
            continue
        px, pz, pr = (tx - x0) * scale, (tz - z0) * scale, max(1.6, tr * scale)
        draw.ellipse((px - pr + 1.5, pz - pr + 1.5, px + pr + 1.5, pz + pr + 1.5), fill=(42, 54, 38))
        draw.ellipse((px - pr, pz - pr, px + pr, pz + pr), fill=(62, 92, 52), outline=(44, 68, 38))

    return img


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=eb.ROOT / "baked")
    args = parser.parse_args()
    maps = args.out / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    contract = eb.load_contract()
    cell = 4

    x, z, heights, water = eb.build_terrain(contract, cell=cell)
    bridges = eb.bridge_spans()
    highways = cl.build_autobahn()
    rails, wagons = cl.build_railway()
    roads = cl.build_road_network()
    buildings, zones, trees = cl.build_city(contract, highways, rails, wagons, roads)

    wp.heightmap_png(heights, [290, 365], maps / "height.png")
    (args.out / "heights.f32").write_bytes(np.asarray(heights, dtype="<f4").tobytes())

    # 1. Clean aerial city overview (no game markers!)
    overview = render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                           cell=cell, scale=0.85)
    overview.save(maps / "city-overview.png")

    # 2. Tactical POI overlay on top of the real city (no StarCraft lines!)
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
    Image.alpha_composite(sec, ov).convert("RGB").save(maps / "sectors.png")

    # 3. Close-up zooms: Downtown (Old Town + Hauptbahnhof + Bridges + Blocks) & Railyard + Factory
    render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                cell=cell, scale=1.5, crop=(700, 340, 1560, 1140)).save(maps / "zoom-downtown.png")
    render_city(contract, heights, water, highways, rails, roads, bridges, buildings, zones, trees,
                cell=cell, scale=1.5, crop=(1340, 960, 2040, 1480)).save(maps / "zoom-railyard.png")

    # 4. Pure topography map
    dz, dx = np.gradient(heights, cell)
    shade = np.clip((dx + dz) * 0.65, -0.24, 0.24)
    base = np.array([124, 136, 96]) + (heights[..., None] - 310) * [0.95, 0.72, 0.48]
    topo = np.clip(base * (1 + shade[..., None]), 0, 255)
    topo[np.mod(heights, 5) < (np.hypot(dx, dz) * cell + 0.2)] *= 0.78
    topo[water] = [52, 92, 130]
    Image.fromarray(topo.astype(np.uint8)).save(maps / "topography.png")

    counts = {}
    for b in buildings:
        counts[b["category"]] = counts.get(b["category"], 0) + 1

    world = {
        "schema": 2, "map": contract, "bridges": bridges, "highways": highways,
        "rails": rails, "roads": roads, "buildings": buildings, "zones": zones, "trees": trees,
        "river": {**eb.RIVER, "polyline": eb.river_polyline(contract["dimensions"]).round(2).tolist()},
        "rows": heights.shape[0], "columns": heights.shape[1], "cell": cell,
        "heightEncodingM": [290, 365],
        "contractSha256": hashlib.sha256(eb.CONTRACT.read_bytes()).hexdigest(),
    }
    (args.out / "world.json").write_text(json.dumps(world))
    print(f"Eisenbrück real-city blockout: {len(roads)} streets, {len(rails)} rail tracks, "
          f"{len(buildings)} structures ({counts}), {len(trees)} trees, "
          f"heights {heights.min():.1f}-{heights.max():.1f} m")


if __name__ == "__main__":
    main()
