"""Soft-top exterior for gallery 08. Work on the resolved Kuźnia recipe only."""
from math import atan, degrees, hypot


def shape_uaz(spec):
    from alpen_geometry import rounded_tube_lathe

    p = spec["params"]
    body = next(node for node in spec["nodes"] if node["name"] == "body")
    # Keep the original frame, running gear, rear arch and animation sockets.
    keep = {"frame", "axle", "cab", "exhaust", "handle"}
    parts = [part for part in body["parts"] if part["part"] in keep]
    body["parts"] = parts
    spec["materials"]["rim"] = [101, 105, 85]
    for part in parts:
        if part["part"] == "handle":
            part["mat"] = "paint2"
            if part["at"][2] < -.5:
                part["at"][2] = -.99
    x = p["body_width"] / 2
    front, rear, nose = p["cab_front"], p["cab_rear"], p["zf"] - .10
    belt, top = p["belt"], p["roof_top"]
    canvas = "alpen_canvas_weathered"
    dark = "steel_dark"
    glass = [57, 78, 81]

    def box(name, size, pos, mat="paint", pair=False, pitch=0):
        parts.append(dict(part=name, box=size, at=pos, mat=mat, mirror=pair, rot=[pitch, 0, 0]))

    def round_part(name, radius, depth, pos, mat, pair=True, segments=14):
        parts.append(dict(part=name, cyl=dict(r=radius, len=depth, axis="z", seg=segments),
                          at=pos, mat=mat, mirror=pair))

    def loft(name, sections, mat="paint", offset=0):
        rings = [dict(z=z, y=y, a=a, b=b, p=power) for z, y, a, b, power in sections]
        parts.append(dict(part=name, loft=dict(sections=rings, n=20), mat=mat,
                          at=[offset, 0, 0], mirror=bool(offset)))

    # Let the arch cut through the entire front body. A separate crown catches the light.
    parts.append(dict(part="engine_bay", mat="paint", prism=dict(
        profile=[[front-.02, .50], [front-.02, .98], [nose-.09, .94], [nose, .85], [nose, .50]],
        arches=[[p["wheelbase"]/2, p["arch_y"], p["arch_r"]]], base_y=.50, width=2*x-.04)))
    loft("fender", [(front-.06, .99, .17, .092, 4), (front+.13, .99, .20, .09, 4),
                    (nose-.17, .96, .20, .09, 4), (nose-.03, .92, .18, .09, 3),
                    (nose, .88, .16, .08, 3)], offset=x-.19)
    loft("hood", [(front-.08, 1.06, x-.19, .12, 5), (front+.15, 1.06, x-.21, .12, 5),
                  (nose-.18, 1.04, x-.24, .12, 5), (nose-.035, 1.01, x-.25, .12, 4),
                  (nose, .97, x-.27, .10, 4)])
    box("grille", [1.18, .48, .055], [0, .84, nose])
    for y, h, width in [(.79, .135, .94), (.98, .082, .82)]:
        box("vent", [width, h, .025], [0, y, nose+.035], dark)
        box("slat", [width, .013, .02], [0, y, nose+.05], "paint2")
    round_part("bezel", .119, .062, [x-.247, .88, nose], dark)
    round_part("lamp", .087, .035, [x-.247, .88, nose+.033], [167, 162, 134])
    round_part("indicator", .046, .036, [x-.225, .69, nose+.016], [172, 87, 34])
    for z in [nose+.04, rear+.03]:
        box("bumper", [2*x+.06, .125, .13], [0, .565, z], dark)

    # The windshield leans back, with both outer posts and the divider on the same plane.
    h = top - .115 - belt
    rake = .215
    pitch = -degrees(atan(rake/h))
    length = hypot(h, rake)
    mid = belt+h/2
    base = front-.01
    box("windshield", [2*x-.16, length, .035], [0, mid, base-rake/2], glass, pitch=pitch)
    box("divider", [.032, length, .05], [0, mid, base-rake/2+.006], pitch=pitch)
    box("post", [.09, length+.035, .08], [x-.104, mid, base-rake/2], "paint", True, pitch)
    box("scuttle", [2*x-.06, .08, .125], [0, belt, base-.015])
    box("mirror_arm", [.23, .024, .027], [x-.005, belt+.13, base-.056], dark, True)
    box("mirror", [.086, .185, .046], [x+.095, belt+.205, base-.056], dark, True)
    parts.append(dict(part="side_window", mat=glass, mirror=True, at=[x-.11, 0, 0],
                      prism=dict(width=.035, profile=[[-1.16, belt], [-1.16, belt+h],
                                                      [base-rake, belt+h], [base, belt]])))
    for z in [-1.15, -.38]:
        box("pillar", [.085, h, .075], [x-.11, mid, z], "paint", True)
    box("sill", [.128, .06, 1.72], [x-.105, belt+.02, -.30], "paint", True)

    # Narrow panel gaps follow the side profile, ending above the rear wheel opening.
    for z, bottom in [(front-.06, .53), (-.38, .53), (-1.12, .865)]:
        box("door_seam", [.008, belt-bottom, .013], [x, (belt+bottom)/2, z], dark, True)
    for z in [front-.08, -.4]:
        for y in [.70, 1.06]:
            box("hinge", [.032, .062, .067], [x, y, z], "paint2", True)
    box("step", [.13, .047, 1.21], [x-.006, .485, -.047], dark, True)
    box("bonnet_inset", [.80, .018, .82], [0, 1.177, 1.22], "paint2", pitch=1)
    for dx in [.1, .30]:
        box("rib", [.018, .016, .79], [dx, 1.19, 1.22], "paint", True, 1)
    for dx in [-.41, .41]:
        # A diagonal blade on the inclined windshield.
        parts.append(dict(part="wiper", box=[.018, .42, .016], mat=dark,
                          at=[dx, mid+.08, base-rake/2+.011], rot=[pitch, 0, -27]))

    # Bowed canopy, canvas rear quarters and smaller inset rear window.
    loft("roof", [(rear-.03, top-.103, x-.058, .063, 4), (rear+.10, top-.085, x-.034, .084, 4),
                  (-1.12, top-.087, x-.032, .086, 5), (-.4, top-.086, x-.035, .085, 5),
                  (base-rake, top-.104, x-.05, .079, 5), (base-rake+.06, top-.12, x-.08, .052, 4)], canvas)
    box("header", [2*x-.14, .066, 1.61], [0, belt+h-.042, -.38])
    box("canvas_side", [.088, h+.07, -1.12-rear], [x-.092, mid, (rear-1.12)/2], canvas, True)
    box("canvas_back", [2*x-.098, h+.055, .052], [0, mid, rear+.018], canvas)
    box("rear_seal", [.88, .34, .028], [0, mid+.024, rear-.019], dark)
    box("rear_window", [.82, .29, .022], [0, mid+.024, rear-.037], glass)
    box("strap", [.046, h+.09, .027], [.59, mid, rear-.02], dark, True)
    for z in [rear+.11, rear+.38, -1.23]:
        box("tab", [.027, .14, .042], [x-.045, belt, z], dark, True)
    parts.append(dict(part="spare", lathe=rounded_tube_lathe(p["wheel_radius"], .19),
                      axis="z", seg=24, at=[-.28, .99, rear-.119], mat="tyre"))
    round_part("rim", .208, .052, [-.28, .99, rear-.209], "paint2", False, 20)
    round_part("hub", .08, .074, [-.28, .99, rear-.235], dark, False)
    box("rear_light", [.085, .17, .05], [x-.109, .82, rear-.023], [125, 39, 27], True)
    box("flap", [.24, .30, .032], [p["track"]/2, .37, rear+.25], "tyre", True)


def expose_rims(vehicle):
    """The stock solid tyre caps cover both smaller cylinders. Offset them outwards."""
    import numpy as np

    meshes = {node.name: node.mesh for node in vehicle.nodes}
    for wheel in vehicle.wheels:
        mesh = meshes[wheel.node]
        sign = 1 if wheel.side == "l" else -1
        for part, reach in (("rim", .56), ("hub", .68)):
            faces = mesh.tri_part == mesh.parts.index(part)
            indices = np.unique(mesh.triangles[faces])
            edge = (mesh.vertices[indices, 0] * sign).max()
            mesh.vertices[indices, 0] += sign * (reach * wheel.width - edge)
