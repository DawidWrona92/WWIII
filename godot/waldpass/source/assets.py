"""Produce original Waldpass kits through Kuźnia Assetów."""

import numpy as np

from forge.gen.architecture import build_house
from forge.gen.buildings import build_bench
from forge.gen.solids import loft, frustum, prism
from forge.gen.rocks import build_boulder, build_outcrop
from forge.gen.vegetation import build_bush, build_tree, build_tuft
from forge.materials import variant
from forge.mesh import box, cone, cylinder, cylinder_between, icosphere, merge, rotate_y, scale, translate
from forge.scene import Scene, SceneObject
from forge.scene_glb import export_scene_glb

PLASTER = variant("plaster", (203, 199, 183))
TIMBER = variant("wood", (105, 78, 57))
STONE = variant("stone", (124, 125, 115))
ROOF = variant("roof_clay_tiles", (135, 80, 60))
SHEET = variant("metal", (111, 121, 112))
CONCRETE = variant("stone", (147, 147, 130))


def add(scene, name, mesh, point, yaw=0):
    scene.add(SceneObject(name, mesh, translate(*point) @ rotate_y(yaw)))


def building(kit, spec, seed):
    rng = np.random.default_rng(seed)
    color = rng.integers(-12, 12)
    plaster = variant("plaster", tuple(spec.get("plasterRGB", (203 + int(color), 193 + int(color), 172 + int(color)))))
    residential = kit in ("house", "cottage", "inn", "shop", "farm", "hotel")
    economic = kit in ("warehouse", "garage", "workshop")
    wood = kit in ("shed", "barn")
    params = {
        **spec, "frame": False, "lit_windows": 0, "ground_wall": TIMBER if wood else plaster,
        "upper_wall": spec.get("upperMaterial", TIMBER if kit in ("farm", "cottage") else plaster),
        "roof": spec.get("roof", SHEET if economic or kit == "shed" else ROOF),
        "plinth_material": STONE, "timber": TIMBER,
        "windows": kit not in ("barn", "shed", "shelter"),
        "shutters": residential, "weathering": ({"age": spec["age"], "moisture": spec["moisture"], "exposure": 0.57} if "age" in spec else None),
        "overhang": 0.9 if residential else 0.48,
        "gable_overhang": 0.72 if residential else 0.35,
        "door_width": 4.2 if economic else (3.15 if wood else 1.15),
        "door_height": 3.0 if economic and spec["ground_h"] >= 4 else (2.65 if wood and kit == "barn" else 2.07),
        "chimney": residential,
        "win_spacing": 2.8 if residential else 5.1,
        "win_upper": (0.95, 1.18), "win_ground": (0.94, 1.08)
    }
    w, d = spec["width"], spec["depth"]
    if kit == "shelter":
        scene = Scene()
        add(scene, "walls", box((w, 2.25, 0.12), TIMBER), (0, 1.12, -d / 2))
        for sign in (-1, 1):
            add(scene, f"side_{sign}", box((0.14, 2.26, d), TIMBER), (sign * w / 2, 1.13, 0))
        add(scene, "roof", box((w + 0.45, 0.18, d + 0.55), SHEET), (0, 2.32, 0))
        add(scene, "seat", box((w - 0.25, 0.12, 0.38), TIMBER), (0, 0.5, -0.65))
        return scene
    footing = params.pop("footing", 0.0)
    scene = build_house(params, seed)
    if footing > 0:                                 # on a slope the plinth goes on down to the ground
        add(scene, "footing", box((w, footing, d), STONE), (0, -footing / 2, 0))
    if residential and spec.get("balcony", True):
        balcony_y, front = params.get("ground_h", 2.7) + 0.18, d / 2
        add(scene, "balcony_floor", box((w * 0.74, 0.16, 1.24), TIMBER), (0, balcony_y, front + 0.58))
        add(scene, "balcony_rail", box((w * 0.76, 0.12, 0.1), TIMBER), (0, balcony_y + 0.98, front + 1.12))
        for index, px in enumerate(np.linspace(-w * 0.37, w * 0.37, int(w / 0.24))):
            add(scene, f"baluster_{index}", box((0.085, 0.94, 0.075), TIMBER), (px, balcony_y + 0.5, front + 1.12))
        for sign in (-1, 1):
            add(scene, f"balcony_return_{sign}", box((0.12, 0.12, 1.1), TIMBER), (sign * w * 0.37, balcony_y + 0.98, front + 0.56))
    if economic:
        add(scene, "dock", box((w * 0.71, 0.7, 2.2), CONCRETE), (0, -0.18, d / 2 + 0.82))
        add(scene, "canopy", box((w * 0.72, 0.16, 2.72), SHEET), (0, 3.65, d / 2 + 1.02))
        for sign in (-1, 1):
            add(scene, f"column_{sign}", box((0.16, 3.6, 0.16), SHEET), (sign * w * 0.34, 1.8, d / 2 + 2.05))
    if kit == "church":
        z = -d / 2 + 2.2
        add(scene, "tower", box((3.5, 12.2, 3.55), plaster), (0, 6.1, z))
        add(scene, "cornice", box((3.9, 0.3, 3.9), STONE), (0, 12.0, z))
        add(scene, "spire", cone(2.15, 5.2, segments=8, material=SHEET), (0, 12.15, z))
        add(scene, "cross_upright", box((0.07, 0.92, 0.07), "metal_iron_wrought"), (0, 17.76, z))
        add(scene, "cross_arm", box((0.58, 0.07, 0.07), "metal_iron_wrought"), (0, 17.87, z))
        for side in (-1, 1):
            add(scene, f"louver_{side}", box((0.66, 1.22, 0.045), TIMBER), (0, 10.8, z + side * 1.8))
    return scene


def hatchback():
    """Unbranded compact, with proportions and trim of a late-1970s utility car."""
    scene = Scene()
    paint = variant("car_paint", (103, 116, 94))
    outline = (
        (-1.9, 0.63, 0.25), (-1.79, 0.78, 0.30), (-1.44, 0.82, 0.32),
        (0.76, 0.82, 0.31), (1.72, 0.76, 0.24), (1.88, 0.63, 0.18)
    )
    body = loft([{"z": z, "y": 0.58, "a": a, "b": b, "p": 5.2} for z, a, b in outline],
                n=16, subdiv=1, material=paint, part="body")
    add(scene, "body", body, (0, 0, 0))
    cabin = frustum((1.50, 2.26), (1.18, 1.58), 0.59, (0, -0.07), "glass", "cabin")
    add(scene, "cabin", cabin, (0, 0.81, -0.32))
    add(scene, "roof", box((1.21, 0.08, 1.62), paint), (0, 1.4, -0.39))
    for sign in (-1, 1):
        for z in (-1.16, 1.12):
            start = (sign * 0.67, 0.28, z)
            end = (sign * 0.85, 0.28, z)
            add(scene, f"wheel{sign}_{z}", cylinder_between(start, end, 0.29, "tyre", segments=18), (0, 0, 0))
            cap = (sign * 0.866, 0.28, z)
            add(scene, f"hub{sign}_{z}", cylinder_between(end, cap, 0.145, "metal", segments=14), (0, 0, 0))
        add(scene, f"pillar{sign}", box((0.055, 0.52, 0.055), paint), (sign * 0.69, 1.08, -0.3))
        add(scene, f"headlamp{sign}", box((0.24, 0.11, 0.06), "lamp_glass"), (sign * 0.48, 0.62, 1.822))
        add(scene, f"taillamp{sign}", box((0.31, 0.105, 0.055), "paint_red"), (sign * 0.47, 0.60, -1.866))
    for sign in (-1, 1):
        add(scene, f"bumper{sign}", box((1.26, 0.11, 0.12), "rubber"), (0, 0.41, sign * 1.912))
    return scene


def prop(kind):
    if kind == "bench":
        return build_bench(1.9)
    if kind == "hatchback":
        return hatchback()
    scene = Scene()
    if kind in ("logs", "woodpile"):
        length, radius, count = (4.4, 0.18, 7) if kind == "logs" else (0.85, 0.10, 8)
        for row in range(3):
            for col in range(count - row):
                x = (col - (count - row - 1) / 2) * radius * 2.04
                y = radius * (1 + row * 1.74)
                mesh = cylinder_between((x, y, -length / 2), (x, y, length / 2),
                                        radius, "tree_bark", segments=9)
                add(scene, f"log_{row}_{col}", mesh, (0, 0, 0))
                for end in (-1, 1):
                    a, b = end * length / 2, end * (length / 2 + 0.014)
                    disk = cylinder_between((x, y, a), (x, y, b), radius * 0.92, "wood", segments=9)
                    add(scene, f"cut_{row}_{col}_{end}", disk, (0, 0, 0))
    elif kind == "pallets":
        for level in range(3):
            for plank in range(5):
                add(scene, f"slat_{level}_{plank}", box((1.2, 0.055, 0.13), TIMBER),
                    (0, 0.13 + level * 0.14, (plank - 2) * 0.158))
            for rail in (-1, 0, 1):
                add(scene, f"rail_{level}_{rail}", box((0.11, 0.12, 0.8), TIMBER), (rail * 0.47, 0.06 + level * 0.14, 0))
    elif kind == "fountain":
        add(scene, "rim", cylinder(1.28, 0.48, segments=12, material=STONE), (0, 0, 0))
        add(scene, "water_surface", cylinder(1.13, 0.02, segments=12, material="glass"), (0, 0.49, 0))
        add(scene, "pillar", cylinder(0.19, 1.37, segments=10, material=STONE), (0, 0, 0))
    elif kind == "fence":
        for sign in (-1, 1):
            add(scene, f"post{sign}", box((0.17, 1.18, 0.15), TIMBER), (sign * 1.93, 0.36, 0), sign * 2)
        for level in (0.27, 0.68):
            add(scene, f"rail{level}", box((4.04, 0.13, 0.08), "wood_pine_aged"), (0, level, 0.08))
    elif kind == "lightpole":
        add(scene, "shaft", cylinder(0.077, 6.2, segments=12, material=SHEET), (0, 0, 0))
        add(scene, "pedestal", cylinder(0.16, 0.46, segments=12, material=CONCRETE), (0, 0, 0))
        add(scene, "arm", cylinder_between((0, 6.05, 0), (0, 6.30, 1.25), 0.049, SHEET), (0, 0, 0))
        add(scene, "hood", box((0.34, 0.16, 0.52), SHEET), (0, 6.29, 1.23))
        add(scene, "glass", box((0.28, 0.06, 0.40), "lamp_glass"), (0, 6.20, 1.23))
    elif kind == "ladder":
        for sign in (-1, 1):
            start, end = (sign * 0.27, -0.08, 0), (sign * 0.27, 2.75, -0.93)
            add(scene, f"upright{sign}", cylinder_between(start, end, 0.036, TIMBER), (0, 0, 0))
        for index in range(10):
            y = 0.23 + index * 0.26
            add(scene, f"rung{index}", box((0.56, 0.04, 0.05), TIMBER), (0, y, -y * 0.33))
    elif kind == "rainbarrel":
        add(scene, "oak_staves", cylinder(0.39, 0.88, 14, "wood_oak_riven"), (0, 0, 0))
        for band, y in enumerate((0.07, 0.47, 0.80)):
            add(scene, f"iron_band_{band}", cylinder(0.403, 0.045, 14, "metal_iron_wrought"), (0, y, 0))
        add(scene, "dark_water", cylinder(0.32, 0.02, 14, "water"), (0, 0.885, 0))
    elif kind == "planter":
        add(scene, "terracotta", frustum((0.79, 0.32), (0.96, 0.42), 0.31, (0, 0), ROOF, "pot"), (0, 0, 0))
        add(scene, "soil", box((0.86, 0.035, 0.33), "ground"), (0, 0.321, 0))
        for i, x in enumerate((-0.32, -0.02, 0.28)):
            tuft = build_tuft(seed=108 + i, height=0.20 + i * 0.045, blades=8, broad=True)
            scene.add_scene(tuft, transform=translate(x, 0.32, 0.02 * i), prefix=f"tuft{i}_")
    elif kind == "gardenbed":
        add(scene, "earth", box((1.06, 0.075, 2.45), "ground"), (0, 0.04, 0))
        for sign in (-1, 1):
            add(scene, f"edging_{sign}", box((0.055, 0.14, 2.48), "wood_pine_aged"), (sign * 0.55, 0.05, 0))
            for i, z in enumerate(np.linspace(-1, 1, 7)):
                tuft = build_tuft(seed=815 + i * 3 + sign, height=0.15 + 0.03 * (i % 3), blades=8, broad=True)
                scene.add_scene(tuft, transform=translate(sign * 0.24, 0.065, z), prefix=f"plant{sign}_{i}_")
    elif kind == "washline":
        for sign in (-1, 1):
            add(scene, f"pole_{sign}", box((0.08, 1.94, 0.08), "wood_pine_aged"), (sign * 2.32, 0.96, 0))
        for i, (x, y, width, material) in enumerate((
            (-1.6, 0.48, 0.72, "cloth_linen_travel"), (-0.65, 0.61, 0.56, "cloth_blue"),
            (0.4, 0.74, 0.81, "cloth"), (1.51, 0.53, 0.62, "cloth_ochre")
        )):
            add(scene, f"cloth_{i}", box((width, y, 0.024), material), (x, 1.73 - y / 2, i * 0.012), i * 2)
        add(scene, "line_a", cylinder_between((-2.32, 1.82, 0), (0, 1.70, 0), 0.012, "rope"), (0, 0, 0))
        add(scene, "line_b", cylinder_between((0, 1.70, 0), (2.32, 1.82, 0), 0.012, "rope"), (0, 0, 0))
    elif kind == "noticeboard":
        for sign in (-1, 1):
            add(scene, f"post_{sign}", box((0.1, 1.87, 0.13), TIMBER), (sign * 0.58, 0.89, 0))
        add(scene, "back", box((1.31, 0.78, 0.074), "wood_pine_aged"), (0, 1.41, 0.01))
        add(scene, "shingle", box((1.49, 0.09, 0.43), ROOF), (0, 1.87, 0.04))
        for i, (x, y) in enumerate(((-0.41, 1.51), (-0.05, 1.40), (0.34, 1.53))):
            add(scene, f"notice_{i}", box((0.23, 0.30 - 0.031 * i, 0.011), "paper"), (x, y, 0.054))
    elif kind == "road_post":
        add(scene, "white_post", frustum((0.115, 0.135), (0.092, 0.115), 1.03, (0.0, 0.0),
                                         "paint_white", "post"), (0, -0.07, 0))
        add(scene, "black_panel", box((0.107, 0.24, 0.018), "rubber"), (0, 0.76, 0.065))
        add(scene, "reflector", box((0.052, 0.16, 0.018), "paint_red"), (0, 0.76, 0.078))
    elif kind in ("road_town", "road_warning"):
        add(scene, "galvanized_post", cylinder(0.038, 2.48, 10, "metal"), (0, -0.06, 0))
        if kind == "road_town":
            blue = variant("paint_white", (39, 65, 110))
            add(scene, "blue_edge", box((1.68, 0.62, 0.060), blue), (0, 2.15, 0))
            add(scene, "white_panel", box((1.58, 0.52, 0.016), "paint_white"), (0, 2.15, 0.038))
        else:
            triangle = [(-0.49, 0.0), (0.49, 0.0), (0, 0.84)]
            body = prism(triangle, 0.054, "paint_red", "warning").transformed(rotate_y(-90))
            add(scene, "red_triangle", body, (0, 1.82, 0.03))
            fill = prism([(-0.35, 0), (0.35, 0), (0, 0.60)], 0.013, "paint_white", "inset").transformed(rotate_y(-90))
            add(scene, "white_inset", fill, (0, 1.90, 0.064))
            add(scene, "warning_mark", box((0.10, 0.26, 0.013), "rubber"), (0, 2.18, 0.076))
            add(scene, "warning_dot", box((0.094, 0.087, 0.013), "rubber"), (0, 1.99, 0.076))
    elif kind == "stonewall":
        rng = np.random.default_rng(8149)
        for course in range(3):
            for i in range(6):
                x = (i - 2.5) * 0.66 + (course % 2 - 0.5) * 0.23 + rng.uniform(-0.035, 0.035)
                y = 0.23 * course - 0.07 + rng.uniform(-0.04, 0.024)
                stone = build_boulder({"w": rng.uniform(0.65, 0.76), "h": rng.uniform(0.23, 0.32),
                                       "d": rng.uniform(0.34, 0.49), "kind": "limestone", "moss": 0.18 + course * 0.06},
                                      855 + course * 13 + i)
                scene.add_scene(stone, transform=translate(x, y, rng.uniform(-0.11, 0.11)) @ rotate_y(rng.uniform(-7, 8)),
                                prefix=f"stone{course}_{i}_")
    elif kind == "cutstump":
        bark = "tree_bark"
        add(scene, "bole", cylinder(0.24, 0.38, 13, bark), (0, -0.02, 0))
        add(scene, "cut", cylinder(0.214, 0.01, 13, "wood_section_ring"), (0.008, 0.36, 0))
        for i, angle in enumerate(np.linspace(0, 2 * np.pi, 6, endpoint=False)):
            a = (0, 0.12, 0)
            b = (np.cos(angle) * (0.43 + 0.09 * (i % 3)), -0.04, np.sin(angle) * 0.52)
            add(scene, f"buttress_{i}", cylinder_between(a, b, 0.062, bark, segments=7), (0, 0, 0))
    elif kind == "barrels":
        for index, (x, z) in enumerate(((0.0, 0.0), (0.63, 0.2), (-0.3, 0.63))):
            shade = "steel_painted" if index == 1 else "rust_metal"
            add(scene, f"drum{index}", cylinder(0.286, 0.88, segments=18, material=shade), (x, 0, z))
            for band, y in enumerate((0.04, 0.29, 0.59, 0.83)):
                add(scene, f"hoop{index}_{band}", cylinder(0.297, 0.045, segments=18, material=shade), (x, y, z))
    else:
        raise ValueError(f"Unknown property asset: {kind}")
    return scene


def canopy_volume(scene, seed, conifer):
    """Fill the core sprays along botanically generated branch supports.

    Coarse, shaded sprays give crowns density from an RTS camera. The Kuźnia
    leaf geometry remains in place for fine edge detail. The silhouettes follow
    actual branch paths and preserve gaps between whorls.
    """
    rng = np.random.default_rng(seed)
    units = []
    species = [variant("foliage_spruce", rgb) for rgb in
               ((39, 67, 45), (49, 80, 52), (61, 90, 58), (46, 71, 45))]
    if not conifer:
        autumn = scene.meta["species"] == "linden" and seed % 2 == 0
        species = [variant("foliage", rgb) for rgb in (
            ((101, 114, 55), (132, 125, 62), (76, 97, 52), (141, 130, 62)) if autumn else
            ((65, 92, 48), (73, 99, 49), (82, 110, 53), (63, 81, 44)))]
        # Late September: keep warm highlights within the same palette as the shaded core.
        crown = next(o.mesh for o in scene.objects() if o.id == "crown")
        palette = ((162, 134, 56), (128, 132, 66), (87, 94, 42), (172, 115, 51)) if autumn else (
            (91, 123, 59), (112, 137, 66), (61, 88, 47))
        crown.materials = [variant("foliage", rgb) for rgb in palette]
    for index, support in enumerate(scene.meta["parts"]):
        if support["kind"] != "branch" and (conifer or support["kind"] != "bough"):
            continue
        path = np.asarray(support["points_m"])
        root, tip = path[0], path[-1]
        heading = np.degrees(np.arctan2(-((tip - root)[2]), (tip - root)[0]))
        length = np.linalg.norm(tip - root)
        if length < 0.1:
            continue
        for position in ((0.55, 0.85) if conifer else (0.32, 0.79)):
            center = root * (1 - position) + tip * position
            if conifer:
                masses = (max(0.24, length * 0.34), max(0.16, length * 0.28),
                          max(0.18, length * 0.28 * (1.3 - position)))
                center[1] += 0.10
            else:
                # Follow the secondary branches instead of wrapping whole boughs in large solids.
                radius = np.clip(length * 0.72, 0.79, 1.14)
                masses = (radius, radius * 1.13, radius * 0.90)
                center[1] += 0.22
            center += rng.uniform(-0.12, 0.12, 3)
            mass = icosphere(1, subdiv=0, material=species[(index + int(position * 10)) % len(species)])
            lo, hi = (0.85, 1.12) if conifer else (0.68, 1.28)
            mass.vertices *= rng.uniform(lo, hi, size=(len(mass.vertices), 1))
            matrix = translate(*center) @ rotate_y(heading) @ scale(*masses)
            units.append(mass.transformed(matrix))
    if units:
        scene.add(SceneObject("canopy_core", merge(*units), semantic="foliage"))
    return scene


def vegetation_variants():
    # The current Kuźnia botanics have spruce and several broadleaf generators.
    # These are silhouette proxies with explicit variant recipes, not species identifications.
    for index in range(8):
        conifer = index < 6
        height = (21.5, 17.5, 24, 21, 14, 19, 16, 19)[index]
        params = {"height": height, "trunk_radius": 0.20 + height / 108,
                  "crown_radius": (2.45, 2.95, 2.7, 2.4, 1.85, 2.35, 3.8, 3.5)[index],
                  "species": "spruce" if conifer else "linden",
                  "season": "autumn" if index == 7 else "summer", "leaf_density": 0.78,
                  "wood_detail": 0.45, "max_foliage_triangles": 3000, "foliage_budget_leaf_scale": 1.95}
        if conifer:
            params.update(tier_count=13 + index % 4, branches_per_tier=5, crown_base=0.15 + 0.034 * (index % 4))
        else:
            # At RTS scale use Kuźnia leaf clusters and spend the twig budget on the silhouette.
            params.update(ppm=14, bough_count=17, branch_count=3, twig_count=0,
                          crown_taper=0.36, max_foliage_triangles=3550, foliage_budget_leaf_scale=1.55)
        yield f"tree{index}", canopy_volume(build_tree(params, 1985 + index), 1985 + index, conifer), True
    for index in range(2):
        yield f"understory{index}", build_bush({"height": 0.85 + index * 0.38, "stems": 7, "leaves": 10}, 49 + index), False
    for index in range(2):
        yield f"scree{index}", build_boulder({"w": 1.3 + index, "h": 0.76 + index * 0.52,
                                            "d": 1.3, "kind": "limestone"}, 130 + index), False
    yield "outcrop", build_outcrop({"size": 6.4, "height": 2.9, "kind": "limestone"}, 121), False
    yield "tuft", build_tuft(seed=321, height=0.44, blades=11), False


def export(scene, filename, patterns):
    return export_scene_glb(scene, filename, patterns=patterns, impostors=False,
                            navigation=None, audit="off", pack=True)


def export_cards(scene, filename):
    # Mid-distance 3D canopy cards (LOD1): keeps real 3D silhouette and lighting at ~300-600 tris.
    budget = {"screen_px": 96, "chain": [
        {"use": "mesh", "from_px": 0, "foliage_cards": {"cells": 3, "tile_px": 128}}
    ]}
    return export_scene_glb(scene, filename, budget=budget, style="painted-rts", patterns=False,
                            impostors=True, navigation=None, audit="off")


def export_impostor(scene, filename):
    # Far-distance impostor (LOD2): 8 directions x 128 px with painted-rts (no pixel-art black outline).
    budget = {"screen_px": 128, "chain": [
        {"use": "impostor", "from_px": 0, "directions": 8, "elevations_deg": [15, 42, 75]}
    ]}
    return export_scene_glb(scene, filename, budget=budget, style="painted-rts", patterns=False,
                            impostors=True, navigation=None, audit="off")
