"""Soft-top exterior for gallery 08. Work on the resolved Kuźnia recipe only."""
from math import atan, cos, degrees, hypot, pi, radians, sin, tan


def shape_uaz(spec):
    from alpen_geometry import beveled_box_part, rounded_tube_lathe
    from dataclasses import replace
    from mpx.materials import get_material, register_material, surface_of

    p = spec["params"]
    body = next(node for node in spec["nodes"] if node["name"] == "body")
    # Keep the original frame, running gear, rear arch and animation sockets.
    keep = {"frame", "axle", "cab", "exhaust", "handle"}
    parts = [part for part in body["parts"] if part["part"] in keep
             and (part["part"] != "handle" or part["at"][2] < -.5)]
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
    glass = "alpen_uaz_window"
    base_glass = get_material("glass")
    register_material(glass, base_glass.ramps[0], fn=base_glass.fn, alpha=.19,
                      surface=replace(surface_of(base_glass), base_color=(104, 139, 146),
                                      roughness=.16, metallic=0.0))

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
    # Keep the rear arch but remove the full-width solid between the front seats.
    jamb, hinge = -.38, front-.065
    cab = next(part for part in parts if part["part"] == "cab")
    for point in cab["prism"]["profile"][-2:]:
        point[0] = jamb
    box("floor", [2*x-.1, .075, front-jamb], [0, .565, (front+jamb)/2], dark)
    box("threshold", [.11, .13, front-jamb], [x-.055, .565, (front+jamb)/2], "paint", True)
    box("firewall", [2*x, .665, front-hinge], [0, .835, (front+hinge)/2])
    box("rear_window_side", [.015, h, .77], [x-.11, mid, -.765], glass, True)
    for z in [-1.15, jamb]:
        box("pillar", [.085, h, .068], [x-.11, mid, z], "paint", True)
    box("sill", [.128, .06, .78], [x-.105, belt+.02, -.765], "paint", True)
    box("rear_seam", [.008, .305, .013], [x, 1.0175, -1.12], dark, True)
    for y in [.70, 1.06]:
        box("hinge", [.032, .062, .067], [x, y, -.4], "paint2", True)
        box("hinge", [.032, .062, .05], [x, y, hinge+.018], "paint2", True)

    # Recessed stops cover the clearances without filling the entryway.
    for z in [jamb+.015, hinge-.014]:
        box("door_stop", [.048, .542, .052], [x-.089, .889, z], dark, True)
    box("sill_seal", [.038, .034, hinge-jamb], [x-.092, .634, (jamb+hinge)/2], dark, True)

    # Locate the seat cushions relative to the existing crew sockets.
    seats = {s["name"]: s["pos"] for s in spec["sockets"] if s["kind"] == "seat"}
    fabric = [105, 93, 69]
    for name in ("driver", "passenger"):
        sx, sy, sz = seats[name]
        box("seat_base", [.31, .19, .33], [sx, sy-.26, sz+.065], dark)
        parts.append(beveled_box_part((.48, .12, .46), bevel=.035, n=12, mat=fabric,
                                      part="cushion", at=(sx, sy-.115, sz+.075)))
        parts.append(beveled_box_part((.47, .55, .094), bevel=.03, n=12, mat=fabric,
                                      part="backrest", at=(sx, sy+.168, sz-.15), rot=(-7, 0, 0)))
    box("dashboard", [1.50, .214, .18], [0, belt-.104, hinge-.07], "paint2")
    box("glovebox", [.46, .14, .02], [-.42, 1.069, hinge-.167], dark)
    box("tunnel", [.24, .16, .89], [0, .66, .101], "paint2")
    box("gearstick", [.022, .235, .022], [0, .83, .092], dark, pitch=-14)
    box("knob", [.05, .048, .05], [0, .946, .064], dark)
    # A thin open steering rim, tilted back towards the driver's seat.
    sx = seats["driver"][0]
    tilt = radians(28)
    radius, segments = .184, 16
    for i in range(segments):
        theta = 2*pi*i/segments
        y = radius*cos(theta)
        parts.append(dict(part="steering_rim", mat=dark,
                          box=[2*radius*tan(pi/segments)+.004, .022, .023],
                          at=[sx-radius*sin(theta), 1.178+y*cos(tilt), .199+y*sin(tilt)],
                          rot=[28, 0, degrees(theta)]))
    box("spokes", [.36, .024, .023], [sx, 1.178, .199], dark, pitch=28)
    box("column", [.048, .048, .29], [sx, 1.118, .318], dark, pitch=28)
    round_part("gauge", .065, .018, [sx, 1.087, hinge-.167], dark, False)

    # The origin sits on the outer edge, so neither the panel nor its window
    # swings into the front wing. Both leaves use the same local Z coordinates.
    for sign, side in [(1, "l"), (-1, "r")]:
        leaf = []
        spec["nodes"].append(dict(name="door_front_"+side, parent="body",
                                  pos=[sign*x, 0, hinge], parts=leaf))

        def panel(name, size, inset, y, z, pitch=0):
            leaf.append(dict(part=name, box=size, mat="paint", rot=[pitch, 0, 0],
                             at=[-sign*inset, y, z-hinge]))

        start, end = jamb+.012, hinge-.01
        center = (start+end)/2
        panel("door", [.063, belt-.639, end-start], .0315, (belt+.639)/2, center)
        panel("window_base", [.136, .063, end-start], .068, belt+.014, center)
        panel("window_back", [.055, h-.05, .035], .085, mid, start+.024)
        panel("window_top", [.055, .043, end-start-rake], .085, belt+h-.05, center-rake/2)
        panel("window_front", [.055, length-.065, .04], .085, mid, end-rake/2-.022, pitch)
        leaf.append(dict(part="side_window", mat=glass, at=[-sign*.085, 0, -hinge],
                         prism=dict(width=.012, profile=[[start+.025, belt+.04],
                             [start+.025, belt+h-.05], [end-rake-.01, belt+h-.05],
                             [end-.035, belt+.04]])))
        panel("handle", [.04, .034, .155], -.018, 1.033, jamb+.16)
        panel("inner_pull", [.05, .038, .18], .08, .93, center)
        panel("mirror_arm", [.23, .024, .027], -.005, belt+.13, end-.08)
        panel("mirror", [.086, .185, .046], -.095, belt+.205, end-.08)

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
    # Four strips leave an actual opening behind the rear glazing.
    for y in [mid+.278, mid-.23]:
        box("canvas_back", [2*x-.098, .20, .052], [0, y, rear+.018], canvas)
    box("canvas_back", [.421, .355, .052], [.630, mid+.024, rear+.018], canvas, True)
    for y in [mid+.182, mid-.134]:
        box("rear_seal", [.88, .036, .028], [0, y, rear-.019], dark)
    box("rear_seal", [.033, .335, .028], [.423, mid+.024, rear-.019], dark, True)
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
