"""Export spatial QA diagrams. The grid is an audit view of the existing bake."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from audit_bake import PROJECT


CELL_M = 8
GRID_M = 200
EYE_M = 1.68


def read_bake(path):
    world = json.loads((path / "world.json").read_text())
    heights = np.fromfile(path / "heights.f32", "<f4").reshape(world["rows"], world["columns"])
    step = CELL_M // world["cell"]
    heights = heights[::step, ::step]
    with Image.open(path / "surface-index.png") as image:
        surfaces = np.asarray(image)[::CELL_M, ::CELL_M].copy()
    with Image.open(path / "maps/topography.png") as image:
        backdrop = image.resize(heights.shape[::-1], Image.Resampling.BILINEAR)
    return world, heights, surfaces, backdrop


def effective_props(world):
    props = world["props"]
    for group in world.get("dressing", {}).values():
        removed = {(kind,x,z) for kind,x,z in group["remove"]}
        props = [row for row in props if (row[0], row[1], row[3]) not in removed] + group["props"]
    return props + world["tactical"]["props"]


def disk(image, x, z, radius, value):
    a, b = x / CELL_M, z / CELL_M
    radius = max(0.7, radius / CELL_M)
    ImageDraw.Draw(image).ellipse((a-radius,b-radius,a+radius,b+radius),fill=value)


def build_layers(world, heights, surfaces):
    shape = heights.shape[::-1]
    hard = Image.new("L", shape)
    soft = Image.new("L", shape)
    blocked = Image.new("L", shape)
    tops = Image.new("F", shape)
    authored = Image.new("L", shape)
    all_props = effective_props(world)
    tactical = world["tactical"]
    cover = tactical["coverClasses"]
    concealment = {"understory0":[1.25,.85],"understory1":[1.6,1.23],"tuft":[.52,.44],
                   **tactical["visualConcealment"]}
    counts = np.zeros(heights.shape, np.uint16)
    for building in world["buildings"]:
        outline = [(x/CELL_M,z/CELL_M) for x,z in building["footprint"]]
        for image, value in [(hard,255),(blocked,255),(tops,building["wallHeight"])]:
            ImageDraw.Draw(image).polygon(outline,fill=value)
    for key,x,_,z,yaw,scale in all_props:
        col = min(shape[0]-1,max(0,round(x/CELL_M)))
        row = min(shape[1]-1,max(0,round(z/CELL_M)))
        counts[row,col] += 1
        if key in concealment:
            disk(soft,x,z,concealment[key][0]*scale,255)
        kind = "rock" if key.startswith(("scree","outcrop")) else key
        grade = cover.get(kind,"partial" if key.startswith("vehicle__") else "none")
        radius = 2.4 * scale if grade == "physical" else 1.6 * scale
        if grade != "none":
            disk(hard,x,z,radius,255 if grade=="physical" else 128)
            disk(blocked,x,z,radius,255)
            if grade == "physical":
                disk(tops,x,z,radius,2.4 if kind=="rock" else 1.0)
        elif key.startswith("tree"):
            disk(blocked,x,z,.36*scale,255)
    for _,x,_,z,_,_ in tactical["props"]:
        disk(authored,x,z,1.8,255)
    # Roadside ditches: partial cover for prone infantry, cut into the terrain itself.
    for line in world.get("ditches", []):
        ImageDraw.Draw(hard).line([(x/CELL_M,z/CELL_M) for x,z in line],fill=128,width=1)

    roads = Image.new("L",shape)
    transport = Image.new("L",shape)
    new_roads = Image.new("L",shape)
    road_colors = {"road":255,"dirt":201,"offroad":148,"mountain_trail":98}
    for route in world["routes"]:
        coords = [(x/CELL_M,z/CELL_M) for x,_,z in route["points"]]
        ImageDraw.Draw(roads).line(coords,fill=road_colors[route["surface"]],width=2)
        if route["vehiclePassable"]:
            ImageDraw.Draw(transport).line(coords,fill=255,width=1)
        if route.get("via"):
            ImageDraw.Draw(new_roads).line(coords,fill=255,width=2)
    for lane in world["propertyLanes"]:
        coords = [(x/CELL_M,z/CELL_M) for x,z in lane["points"]]
        ImageDraw.Draw(roads).line(coords,fill=road_colors[lane.get("surface","road")],width=1)
    dz,dx = np.gradient(heights, CELL_M)
    slope = np.hypot(dx,dz)
    obstacles = np.asarray(blocked) > 0
    vehicle = (slope <= .26) & ~obstacles & ~np.isin(surfaces,[7,8])
    infantry = (slope <= .65) & ~obstacles & (surfaces!=8)
    return {
        "hard":np.asarray(hard), "soft":np.asarray(soft), "obstacles":obstacles, "roofs":np.asarray(tops),
        "new_props":np.asarray(authored), "counts":counts, "roads":np.asarray(roads),
        "vehicle_routes":np.asarray(transport), "new_routes":np.asarray(new_roads),
        "vehicle":vehicle, "infantry":infantry, "slope":slope,
    }


def line_of_sight(world, heights, roof):
    z,x = np.indices(heights.shape)
    totals = np.zeros(heights.shape,dtype=np.uint8)
    anchor_ids = ("wp-north-ridge","wp-pass-village","wp-south-forest","wp-east-depot")
    for anchor_id in anchor_ids:
        site = next(site for site in world["map"]["sites"] if site["id"] == anchor_id)
        origin_x, origin_z = int(round(site["x"]/CELL_M)), int(round(site["y"]/CELL_M))
        source = float(heights[origin_z,origin_x]) + EYE_M
        target = heights + EYE_M
        visible = np.ones(heights.shape,dtype=bool)
        count = np.maximum(1,np.maximum(abs(x-origin_x),abs(z-origin_z)))
        # Every sampled ray uses the same discrete spacing as the height raster.
        for i in range(1,int(count.max())):
            t = np.minimum(1.0,i/count)
            sx = np.rint(origin_x+(x-origin_x)*t).astype(int)
            sz = np.rint(origin_z+(z-origin_z)*t).astype(int)
            blocking = (heights+roof)[sz,sx] >= source+(target-source)*t
            visible &= ~(blocking & (i < count-1) & (i > 1))
        totals += visible
    return totals


def palette(values, colors):
    return Image.fromarray(np.asarray([tuple(bytes.fromhex(c)) for c in colors],dtype=np.uint8)[values])


def mask_overlay(backdrop, mask, color):
    blank = Image.new("RGB",backdrop.size,"#"+color)
    alpha = Image.fromarray(np.asarray(mask,dtype=np.uint8),"L")
    return Image.composite(blank,backdrop,alpha)


def draw_sheet(image, title, note, legend):
    scale = 3
    rendered = image.resize((image.width*scale,image.height*scale),Image.Resampling.NEAREST)
    result = Image.new("RGB",(rendered.width+32,rendered.height+132),"#232821")
    result.paste(rendered,(16,83))
    d = ImageDraw.Draw(result)
    try:
        regular = ImageFont.truetype("DejaVuSans.ttf",16)
        large = ImageFont.truetype("DejaVuSans.ttf",27)
    except OSError:
        regular = ImageFont.load_default()
        large = regular
    d.text((16,12),title,font=large,fill="#f3edda")
    d.text((16,50),note,font=regular,fill="#cfccb8")
    d.text((16,rendered.height+99),legend,font=regular,fill="#cfccb8")
    return result


def grid_audit(out, layers):
    grid_step = GRID_M//CELL_M
    marked = Image.new("L",layers["slope"].shape[::-1])
    affected = Image.fromarray(layers["roads"]>0)
    near = np.asarray(affected.convert("L").filter(ImageFilter.MaxFilter(19)))>0
    rows = []
    for z in range(0,marked.height-1,grid_step):
        for x in range(0,marked.width-1,grid_step):
            sub = np.s_[z:z+grid_step,x:x+grid_step]
            cover = (layers["hard"][sub]>0).mean()
            concealment = (layers["soft"][sub]>0).mean()
            status = "Przegląd osłon przy drodze" if near[sub].mean() > .2 and cover < .025 else "Teren zróżnicowany"
            if near[sub].mean() < .08 and cover + concealment < .08:
                status = "Otwarta przestrzeń"
            rows.append({"x_m":x*CELL_M,"z_m":z*CELL_M,"sąsiadujące_pola":sum((
                x>0,z>0,x+grid_step<marked.width-1,z+grid_step<marked.height-1)),
                "fizyczne_proc":round(cover*100,1),"ukrycie_proc":round(concealment*100,1),
                "ruch_pieszy_proc":round(layers["infantry"][sub].mean()*100,1),
                "ruch_pojazdów_proc":round(layers["vehicle"][sub].mean()*100,1),
                "elementy":int(layers["counts"][sub].sum()),"ocena":status})
            intensity = {"Przegląd osłon przy drodze":180,"Otwarta przestrzeń":45,"Teren zróżnicowany":0}[status]
            ImageDraw.Draw(marked).rectangle((x,z,x+grid_step,z+grid_step),fill=intensity,outline=125)
    with (out/"siatka-200m.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    return marked


APPROACH_REACH_M = 25.0      # one bound sideways from the route axis to the cover
APPROACH_MAX_GAP_M = 80.0    # longest stretch an infantry squad may cross without cover
APPROACH_MIN_COVERED = 85.0  # share of approach samples with cover within reach
FOREST_TRUNKS = 3            # trunks within 12 m make a sample count as forest cover


def approach_cover_audit(world, layers):
    """Bounding cover along every infantry route. Only built cover, vehicles, rocks and forest
    trunks count; grass and shrubs conceal but do not stop fire, so they are reported apart."""
    hard = np.argwhere(layers["hard"] > 0)[:, ::-1] * CELL_M
    soft = np.argwhere(layers["soft"] > 0)[:, ::-1] * CELL_M
    trunks = np.asarray([(x, z) for key, x, _, z, *_ in effective_props(world) if key.startswith("tree")])
    routes, marks = [], []
    for route in world["routes"]:
        if not route.get("infantryPassable", True):
            continue
        pts = np.asarray(route["points"], dtype=float)[:, [0, 2]]
        chain = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        u = np.arange(5.0, chain[-1], 10.0)
        samples = np.c_[np.interp(u, chain, pts[:, 0]), np.interp(u, chain, pts[:, 1])]
        def within(cloud, reach):
            if not len(cloud):
                return np.zeros(len(samples), dtype=bool)
            return np.array([(((cloud - p) ** 2).sum(axis=1) <= reach ** 2).any() for p in samples])
        built = within(hard, APPROACH_REACH_M)
        forest = np.array([(((trunks - p) ** 2).sum(axis=1) <= 144).sum() >= FOREST_TRUNKS for p in samples]) \
            if len(trunks) else np.zeros(len(samples), dtype=bool)
        covered = built | forest
        concealed = within(soft, APPROACH_REACH_M) & ~covered
        gap = longest = 0.0
        for ok in covered:
            gap = 0.0 if ok else gap + 10.0
            longest = max(longest, gap)
        routes.append({"route": f"{route['from']} → {route['to']}", "surface": route["surface"],
                       "length_m": round(float(chain[-1])), "covered_pct": round(100 * covered.mean(), 1),
                       "forest_only_pct": round(100 * (forest & ~built).mean(), 1),
                       "concealment_only_pct": round(100 * concealed.mean(), 1), "max_gap_m": longest,
                       "passes": bool(longest <= APPROACH_MAX_GAP_M)})
        marks.extend((x, z, ok) for (x, z), ok in zip(samples, covered))
    total = sum(r["length_m"] for r in routes)
    overall = sum(r["covered_pct"] * r["length_m"] for r in routes) / max(1, total)
    summary = {"routes_audited": len(routes), "covered_corridor_pct": round(overall, 1),
               "max_gap_m": max(r["max_gap_m"] for r in routes),
               "limits": {"reach_m": APPROACH_REACH_M, "max_gap_m": APPROACH_MAX_GAP_M,
                          "min_covered_pct": APPROACH_MIN_COVERED},
               "passes": bool(overall >= APPROACH_MIN_COVERED and all(r["passes"] for r in routes)),
               "routes": routes}
    return summary, marks


def approach_sheet(backdrop, marks):
    image = backdrop.copy()
    pen = ImageDraw.Draw(image)
    for x, z, ok in marks:
        a, b = x / CELL_M, z / CELL_M
        pen.rectangle((a - .6, b - .6, a + .6, b + .6), fill="#9fdc7c" if ok else "#e0543f")
    return image


def render_report(bake, out, baseline):
    world, height, surface, topo = read_bake(bake)
    base = json.loads(baseline.read_text()) if baseline else None
    h = build_layers(world,height,surface)
    out.mkdir(parents=True,exist_ok=True)
    view = line_of_sight(world,height,h["roofs"])
    diagram = {
        "01-oslony": ("Osłona fizyczna i częściowa", "Złoto • mur, skała, budynek   |   ciemne złoto • pojazd, drewno, wyposażenie",
                     mask_overlay(topo,h["hard"],"f1c16c")),
        "02-ukrycie": ("Ukrycie roślinne", "Zieleń • przestrzenny zasięg traw, krzewów i podszytu",
                       mask_overlay(topo,h["soft"],"a6d68d")),
        "03-gestosc-roslin": ("Gęstość niskiej roślinności", "Od zieleni ciemnej do jasnej • gęstość w sąsiedztwie 40 m",
                              mask_overlay(topo,np.asarray(Image.fromarray(h["soft"]).filter(ImageFilter.GaussianBlur(2.5))),"d8f39e")),
        "04-nawierzchnie": ("Rodzaje nawierzchni", "Szary • asfalt   |   brązy • grunt i szuter   |   błękit • woda   |   zielenie • gleba i roślinność",
                           palette(surface,[record["color"][1:] for record in world["surfaceCatalog"]])),
        "05-pojazdy": ("Przejezdność pojazdów", "Zieleń • filtr rzeźby   |   jasna linia • korytarz dopuszczony w grafie",
                       mask_overlay(mask_overlay(topo,h["vehicle"]*100,"6a956b"),h["vehicle_routes"],"f7e1a1")),
        "06-piechota": ("Dostępność dla piechoty", "Jasne pola • filtr stoku, wody i przeszkód   |   przebieg rozkazów wynika z grafu stanowisk",
                        mask_overlay(topo,h["infantry"]*100,"aad1aa")),
        "07-nachylenie": ("Nachylenie terenu", "Zieleń • do 26%   |   ochra • 26–65%   |   cegła • ponad 65%",
                          palette(np.digitize(h["slope"],[.10,.26,.45,.65]),["5f805b","779367","c5b07a","ae7755","7c483c"])),
        "08-przeszkody": ("Przeszkody środowiskowe", "Czerwony • obrysy próbkowane z nalotu, klasy geometryczne i fizyczne",
                          mask_overlay(topo,h["obstacles"]*255,"c66657")),
        "09-los": ("Widoczność geometryczna", "0–4 obserwacje ze wsi, grani, lasu i składu   |   przybliżenie terenu i dużych przeszkód",
                   palette(view,["39443c","5f766a","7f9e89","abbd96","e8d5a5"])),
        "10-drogi": ("Hierarchia dróg", "Białe • asfalt   |   złoto • grunt   |   brązy • drogi gospodarcze i szlaki",
                     mask_overlay(topo,h["roads"],"f1d4a0")),
        "11-zageszczenie": ("Zagęszczenie elementów", "Pomarańcz • miejsca zajęte przez sumę rekwizytów i roślin",
                            mask_overlay(topo,np.minimum(h["counts"]*65,255),"ecad73")),
        "12-przeglad": ("Siatka kontrolna 200 × 200 m", "Jasny brąz • sprawdzić osłony przy drodze   |   ciemny brąz • celowo otwarta przestrzeń",
                        mask_overlay(topo,grid_audit(out,h),"f2a651")),
        "13-nowe-elementy": ("Nowe elementy i połączenia", "Zieleń • roślinność i rekwizyty   |   złoto • nowe lokalne trasy",
                            mask_overlay(mask_overlay(topo,h["new_props"],"9cd46f"),h["new_routes"],"ffe29f")),
    }
    if base:
        old_and_new = Image.new("RGB",(topo.width*2,topo.height))
        for i,phase in enumerate([base,world]):
            compare = topo.copy()
            pen = ImageDraw.Draw(compare)
            for route in phase["routes"]:
                color = "#ffcc7a" if route.get("via") else "#cfceaa"
                pen.line([(x/CELL_M,z/CELL_M) for x,_,z in route["points"]],fill=color,width=1)
            old_and_new.paste(compare,(i*topo.width,0))
        draw_sheet(old_and_new, "Sieć dróg przed i po", "Poprzednia sieć po lewej. Obecna po prawej.",
                   "Złoto • lokalne łączniki").save(out/"14-siec-przed-i-po.png")
    dims = world["map"]["dimensions"]
    for key,(title,note,image) in diagram.items():
        draw_sheet(image,title,f"WALDPASS   /   obszar gry {dims['widthM']} × {dims['heightM']} m   /   próbka {CELL_M} m",note).save(out/(key+".png"))
    approach, marks = approach_cover_audit(world, h)
    draw_sheet(approach_sheet(topo, marks), "Osłona na podejściach",
               f"WALDPASS   /   próbka co 10 m   /   osłona w zasięgu {APPROACH_REACH_M:.0f} m od osi trasy",
               "Zieleń • mur, rów, drewno, pojazd, skała, budynek lub las w zasięgu skoku   |   czerwień • odsłonięty odcinek"
               ).save(out/"15-podejscia.png")
    cells = -(-dims["widthM"] // GRID_M) * -(-dims["heightM"] // GRID_M)
    return {"areas":cells,"routes":len(world["routes"]),"new_routes":sum("via" in route for route in world["routes"]),
            "site_count":len(world["map"]["sites"]),"tactical_props":len(world["tactical"]["props"]),
            "surfaces":len(world["surfaceCatalog"]), "approach_cover": approach}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bake",type=Path,default=PROJECT/"baked")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--before",type=Path)
    parser.add_argument("--check",action="store_true",help="Fail when approach cover misses the limits")
    args = parser.parse_args()
    summary = render_report(args.bake,args.out,args.before)
    (args.out/"podsumowanie.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    approach = summary["approach_cover"]
    for row in approach["routes"]:
        print(f"{'OK ' if row['passes'] else 'ŹLE'} {row['route']:<40} {row['covered_pct']:5.1f}%  luka {row['max_gap_m']:4.0f} m")
    print(f"Podejścia: {approach['covered_corridor_pct']}% osłoniętych, najdłuższa luka {approach['max_gap_m']:.0f} m")
    if args.check and not approach["passes"]:
        raise SystemExit("Audyt osłon na podejściach nie przeszedł")
