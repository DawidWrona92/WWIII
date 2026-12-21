"""Original vegetation and roadside cover meshes made with Kuźnia primitives."""
import math

import numpy as np

from forge.gen.vegetation import build_tuft, grass_field
from forge.materials import variant
from forge.mesh import box, cylinder_between, merge, translate
from forge.scene import Scene, SceneObject


def model(key):
    scene = Scene()
    if key in ("grass_tall", "reed_tall"):
        reed = key == "reed_tall"
        points = [(.43*math.cos(i*2.39), .42*math.sin(i*2.39)) for i in range(8)]
        height = (.68, 1.65) if reed else (.51, 1.37)
        leaf = variant("grass_blade", (113, 130, 65) if reed else (118, 127, 71))
        scene.add(SceneObject("stems", grass_field(points, None, 428 if reed else 918,
                                                   height, 7, .14, material=leaf), semantic="foliage"))
        if reed:
            mesh = [cylinder_between((a*.55, 1.2, b*.55),(a*.65,1.52,b*.65),.027,"wood_pine_aged",segments=5)
                    for a, b in points[::2]]
            scene.add(SceneObject("seedheads", merge(*mesh), semantic="foliage"))
    elif key == "fern_colony":
        for i in range(5):
            phi = i * 2.39
            bunch = build_tuft(63 + i, .65 + .04 * i, 9, broad=True,
                               material=variant("foliage", (70, 99, 49)))
            scene.add_scene(bunch, transform=translate(.44*math.cos(phi),0,.41*math.sin(phi)), prefix=f"frond{i}_")
    elif key == "bramble":
        rng = np.random.default_rng(152)
        n = 48
        p = np.arange(n) * 2.399 + rng.uniform(-.35,.35,n)
        reach = np.sqrt(np.linspace(.015,1,n))
        points = np.column_stack((reach*np.cos(p)*1.12, reach*np.sin(p)*1.05))
        def branch_height(x, z):
            return .19 + .83 * np.maximum(.05, 1.0 - (x*x + z*z) / 1.57) + .09 * np.sin(x*12 + z*8)
        foliage = ((87,107,65), (78,98,52), (110,124,71))
        for i, tint in enumerate(foliage):
            leaves = grass_field(points[i::3], branch_height, 152+i, (.27,.55), 7, .093,
                                 broad=True, material=variant("foliage",tint))
            scene.add(SceneObject(f"sprays{i}", leaves, semantic="foliage"))
        branches = [cylinder_between((x*.28,.08,z*.28),(x,branch_height(x,z)+.1,z),.018,
                                     "tree_bark",segments=5) for x,z in points[1::3]]
        scene.add(SceneObject("branch_fan",merge(*branches)))
    elif key == "sapling":
        dark_bark = variant("tree_bark", (99, 86, 62))
        young_bark = variant("tree_bark", (153, 138, 108))
        parts = [
            cylinder_between((0,0,0),(.07,1.43,-.04),.038,young_bark,segments=8),
            cylinder_between((.07,1.41,-.04),(.13,2.44,-.06),.022,young_bark,segments=7),
        ]
        for i in range(10):
            angle = i * 2.399
            crown_y = .65 + i * .155
            span = .54 + .27 * math.sin(i / 9 * math.pi) - .32 * (i / 9)**3
            x, z = math.cos(angle) * span, math.sin(angle) * span
            trunk = (.10, crown_y, -.04)
            tip = (x, crown_y + .15, z)
            parts.append(cylinder_between(trunk, tip, .019 - i * .001, dark_bark, segments=6))
            spray = [(x * reach + .08 * math.sin(phi), z * reach + .08 * math.cos(phi))
                     for reach in (.52,.70,.85,1.0,1.08) for phi in (angle-.65,angle+.65)]
            def twig_height(x_v, z_v, base=crown_y):
                return np.full_like(x_v, base+.16)
            tint = ((110,132,62), (88,116,57), (133,142,73))[i % 3]
            leaves = grass_field(spray, twig_height, 174+i, (.19,.39), 5, .069,
                                 broad=True, material=variant("foliage",tint))
            scene.add(SceneObject(f"leaf_spray_{i}", leaves, semantic="foliage"))
        scene.add(SceneObject("young_wood", merge(*parts)))
    elif key == "concrete_kerb":
        scene.add(SceneObject("body", box((3.10,.93,.62), "stone"), translate(0,.41,0)))
        scene.add(SceneObject("cap", box((3.12,.10,.65), "stone"), translate(0,.89,0)))
        for x in (-1.04, 0, 1.04):
            scene.add(SceneObject(f"joint{x}", box((.027,.69,.012), "stone_granite_field"), translate(x,.43,.315)))
    elif key == "fallenwood":
        orange = variant("wood", (140, 113, 73))
        scene.add(SceneObject("trunk", cylinder_between((0,.24,-3.18),(.05,.35,3.19),.25,"tree_bark",segments=12)))
        scene.add(SceneObject("cut", cylinder_between((0,.24,-3.20),(0,.24,-3.18),.215,orange,segments=12)))
        for i in range(6):
            z = -1.6 + i * .72
            side = (-1)**i
            scene.add(SceneObject(f"branch{i}", cylinder_between((0,.32,z),(side*(.56+.09*i),.57,z+.42),
                                                                 .055,"tree_bark",segments=7)))
    else:
        raise ValueError(f"Unknown tactical asset {key}")
    combined = Scene()
    combined.add(SceneObject(key, scene.merged_mesh()))
    return combined
