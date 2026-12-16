"""Visual shell for the transport variant, in the original Kuźnia model space."""
from dataclasses import replace
from math import cos, dist, radians, sin


SKIN = "alpen_uh60_charcoal"
GLASS = "alpen_uh60_window"
TRIM = "alpen_gunmetal_worn"


def reset_variant_kit(spec):
    """Clear the inherited placeholders on the unarmed mission variants."""
    nodes = spec["nodes"]
    inherited_combat_nodes = {"chin_turret", "chin_gun", "gun_barrels", "muzzle_flash"}
    nodes[:] = [node for node in nodes if node["name"] not in inherited_combat_nodes]
    for clip in ("turret_track", "fire_cannon", "fire_rocket"):
        spec["clips"].pop(clip, None)
    spec["fx"].pop("weapon_ballistics", None)
    parts = next(node for node in nodes if node["name"] == "variant_kit")["parts"]
    parts.clear()
    return parts


def shape_transport(spec):
    from alpen_geometry import beveled_box_part
    from mpx.materials import get_material, register_material, surface_of

    from forge_env import _make_ramp_from_rgb

    skin, trim, rubber, glass = SKIN, TRIM, "tyre", GLASS
    for name, base, rgb, alpha, rough, metal in [
        (skin, "alpen_heli_skin_us", (94, 95, 95), 1., .81, .10),
        (glass, "glass", (123, 138, 150), .43, .15, .02),
    ]:
        source = get_material(base)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha,
                          surface=replace(surface_of(source), base_color=rgb,
                                          metallic=metal, roughness=rough))
    for node in spec["nodes"]:
        for part in node.get("parts", []):
            if part.get("mat") == "alpen_heli_skin_us":
                part["mat"] = skin
    hull = next(node for node in spec["nodes"] if node["name"] == "hull")
    # Keep the existing axles and clip targets, suppress only their duplicate geometry.
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}
    parts = hull["parts"]
    remove = {"cockpit_glass", "cabin_window", "gear_strut", "tail_strut", "nacelle", "exhaust",
              "tail_fin", "stabilator"}
    parts[:] = [p for p in parts if p["part"] not in remove]
    tail = next(p["loft"] for p in parts if p["part"] == "fuselage")
    # Profile stations from the fin root to the cabin. Specify upper and lower
    # outlines independently so the belly stays low as the dorsal line descends.
    # Extend the lower edge past the wheel, then cut back under the stabilator.
    stations = [
        # Z, half width, bottom, top, superellipse exponent
        (-9.35, .038, 1.17, 1.24, 2.0),
        (-8.88, .121, 1.11, 1.63, 2.1),
        (-8.72, .154, 1.09, 1.78, 2.2),
        (-8.36, .180, 1.05, 1.83, 2.25),
        (-7.92, .205, 1.00, 1.70, 2.3),
        (-7.72, .219,  .98, 1.61, 2.35),
        (-7.55, .239,  .97, 1.59, 2.4),
        (-6.89, .269,  .93, 1.66, 2.4),
        (-6.48, .310,  .90, 1.71, 2.4),
        (-5.25, .410,  .83, 1.93, 2.45),
        (-3.65, .590,  .85, 2.25, 2.55),
        (-2.60, .776,  .86, 2.49, 2.68),
        (-1.84, .952,  .88, 2.70, 2.9),
        (-1.54, 1.035, .89, 2.77, 3.04),
        (-1.24, 1.106, .90, 2.83, 3.25),
        (-.91,  1.16,  .92, 2.84, 3.5),
    ]
    tail.update(n=16, subdiv=0, sections=[
        dict(z=z, a=width, b=(top-bottom)/2, y=(top+bottom)/2, p=power)
        for z, width, bottom, top, power in stations
    ])
    for p in parts:
        if p["part"] in ("main_wheel", "tail_wheel"):
            p["mat"] = rubber
            p["seg"] = 16 if p["part"] == "main_wheel" else 12

    def box(name, size, pos, mat=skin, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=mat, mirror=pair))

    def loft(name, rings, n=20, x=0):
        sections = [dict(z=z, a=a, b=b, y=y, p=p) for z, a, b, y, p in rings]
        parts.append(dict(part=name, loft=dict(sections=sections, n=n), mat=skin,
                          at=[x, 0, 0], mirror=bool(x)))

    def bar(name, start, end, r, mat=trim, pair=True):
        # Kuźnia mirrors Euler angles but keeps "aim" unchanged. Reflect both endpoints.
        for sign in ([1, -1] if pair else [1]):
            scale = (sign, 1, 1)
            parts.append(dict(part=name, mat=mat,
                              at=[s*(a+b)/2 for s, a, b in zip(scale, start, end)],
                              aim=[s*(b-a) for s, a, b in zip(scale, start, end)],
                              cyl=dict(axis="z", r=r, len=dist(start, end), seg=5 if r < .06 else 8)))

    # One curved underside follows the floor and deepens behind the cockpit
    # without a step at the front of the passenger bay.
    loft("cabin_belly", [(-1.28, 1.073, .149, 1.062, 3.15),
                         (-.68, 1.169, .171, 1.055, 3.4),
                         (1.66, 1.18, .174, 1.055, 3.4),
                         (2.12, 1.18, .265, 1.141, 3.55),
                         (2.71, 1.18, .424, 1.299, 3.55),
                         (3.3, 1.18, .483, 1.356, 3.6),
                         (3.55, 1.17, .484, 1.358, 3.6)])
    loft("roof", [(-1.46, 1.04, .135, 2.654, 2.6),
                  (-1.08, 1.142, .188, 2.685, 2.65),
                  (-.61, 1.185, .241, 2.689, 2.7),
                  (2.14, 1.185, .244, 2.688, 2.7),
                  (3.17, 1.182, .23, 2.685, 2.7),
                  (3.55, 1.175, .215, 2.683, 2.82)])
    # Keep the glazing flat and make the surrounding roof and engine shroud rounder.
    loft("doghouse", [
        (-2.62, .31, .092, 2.450, 2), (-2.13, .48, .147, 2.598, 2.3),
        (-1.58, .678, .243, 2.746, 2.45), (-.46, .773, .311, 2.905, 2.65),
        (1.34, .868, .33, 3.01, 2.75), (2.42, .887, .306, 2.988, 2.8),
        (3.51, .797, .218, 2.938, 2.65), (3.94, .712, .168, 2.914, 2.45),
        (4.22, .638, .124, 2.91, 2.2), (4.43, .55, .055, 2.88, 2.1),
    ], n=16)
    loft("nacelle", [
        (-.62, .28, .265, 2.91, 2.4), (-.36, .34, .345, 2.944, 2.5),
        (.84, .36, .36, 2.99, 2.3), (1.56, .337, .347, 3.01, 2.2),
        (1.77, .31, .315, 3.01, 2),
    ], n=14, x=.98)
    parts.append(dict(part="intake_lip", at=[.98, 3.01, 1.77], axis="z", seg=16,
                      lathe=[(.31, -.04), (.312, .055), (.28, .098), (.24, .093),
                             (.22, .057), (.212, -.016)], mat=skin, mirror=True))
    bar("inlet_shadow", [.98, 3.01, 1.77], [.98, 3.01, 1.795], .236, rubber)
    parts.append(dict(part="inlet_centre", at=[.98, 3.01, 1.79], axis="z", seg=10,
                      lathe=[(.132, 0), (.119, .108), (.038, .253)], mat=trim, mirror=True))
    loft("rear_cowl", [
        (-1.83, .273, .27, 2.72, 3.6), (-1.53, .306, .305, 2.768, 3.4),
        (-.82, .33, .319, 2.868, 3.5), (-.48, .29, .265, 2.915, 3),
    ], n=10, x=.91)
    bar("exhaust_recess", [.91, 2.72, -1.85], [.91, 2.72, -1.81], .205, rubber)
    bar("roof_vent", [.80, 3.01, 2.97], [.879, 3.01, 2.97], .098, rubber)
    bar("mast_foot", [0, 3.28, 1.35], [0, 3.385, 1.35], .275, skin, False)
    for z in [1.12, 1.58]:
        bar("mast_link", [.145, 3.306, z], [.17, 3.785, z], .016)
    parts.append(dict(part="cowl_seam", at=[.98, 3.0, 1.29], mirror=True,
                      cyl=dict(axis="z", r=.36, len=.022, seg=16), mat=trim))
    box("roof_lip", [.084, .046, 1.7], [1.136, 2.598, 2.78], skin, True)
    for y in [2.78, 2.91]:
        bar("cowl_rib", [1.198, y-.05, -1.64], [1.236, y+.044, -.91], .021, trim)
    box("floor", [2.08, .10, 3.13], [0, 1.29, 3.6], skin)
    box("cabin_floor", [2.32, .09, 3.04], [0, 1.192, .58], trim)
    box("rear_bulkhead", [2.27, 1.40, .16], [0, 1.90, -.90])
    box("header", [.13, .15, 2.98], [1.124, 2.53, .58], skin, True)
    for z in [-.82, 1.98]:
        box("cabin_jamb", [.13, 1.37, .14], [1.126, 1.85, z], skin, True)
        box("door_seal", [.032, 1.265, .125], [1.198, 1.853, z], trim, True)
    box("rail", [.105, .064, 3.73], [1.209, 2.568, .19], trim, True)
    box("threshold", [.185, .091, 3.02], [1.142, 1.178, .58], skin, True)
    box("step", [.23, .052, 1.36], [1.26, 1.04, .52], trim, True)
    for z in [.02, 1.02]:
        box("bracket", [.165, .16, .055], [1.146, 1.086, z], trim, True)

    # Each leaf rides outside the shell. Its centre is the local origin in X/Z.
    for sign, side in [(1, "l"), (-1, "r")]:
        leaf = []
        spec["nodes"].append(dict(name="cabin_door_"+side, parent="hull",
                                  pos=[sign*1.265, 0, .58], parts=leaf))

        def panel(name, size, x, y, z, mat=skin):
            leaf.append(dict(part=name, box=size, at=[sign*x, y, z], mat=mat))

        panel("lower", [.084, .664, 2.79], 0, 1.538, 0)
        panel("upper", [.084, .106, 2.79], 0, 2.472, 0)
        for z in [-1.34, 0, 1.34]:
            panel("frame", [.084, .55, .11], 0, 2.144, z)
        for z in [-.67, .67]:
            panel("pane", [.018, .553, 1.235], 0, 2.144, z, glass)
        panel("runner", [.105, .06, 2.785], -.031, 2.509, 0, trim)
        panel("rub_strip", [.017, .032, 2.73], .045, 1.837, 0, trim)
        panel("grip", [.047, .057, .217], .06, 1.703, 1.12, trim)
        panel("inner_grip", [.042, .18, .044], -.06, 1.637, 1.215, trim)
        for z in [-1.352, 1.352]:
            panel("edge", [.02, 1.27, .02], .036, 1.857, z, trim)

    box("side_skin", [.12, 1.46, 1.54], [1.11, 1.91, 2.78], skin, True)
    # The shell and glazing share contours in fit_cockpit.
    bar("door_front", [1.179, 1.15, 5.11], [1.181, 1.885, 5.075], .014)
    for x, z in [(.28, 6.697), (.65, 6.602)]:
        bar("nose_latch", [x, 1.38, z], [x, 1.49, z-.019], .021)
    box("pilot_handle", [.055, .045, .18], [1.19, 1.68, 4.10], trim, True)
    box("door_seam", [.013, 1.47, .024], [1.181, 1.90, 3.87], trim, True)
    box("door_sill", [.015, .022, 1.22], [1.18, 1.165, 4.52], trim, True)
    bar("wiper", [.58, 1.897, 6.032], [.39, 2.31, 5.68], .014)
    bar("wiper_blade", [.46, 2.165, 5.797], [.28, 2.58, 5.432], .019)
    box("bulkhead", [2.28, 1.58, .08], [0, 1.84, 3.53], skin)
    box("dash", [1.76, .17, .40], [0, 1.762, 5.23], skin)
    box("seat_base", [.47, .45, .45], [.54, 1.56, 4.37], skin, True)
    parts.append(beveled_box_part((.53, .67, .125), bevel=.03, n=8, mat=trim,
                                  part="backrest", at=(.54, 2.09, 4.19), mirror=True))
    # Two facing rows against the ends of the bay. Keep the centre aisle clear.
    fabric = [111, 110, 82]
    rows = [(-.695, 1), (1.87, -1)]
    if spec["id"] == "us_uh60_c2":
        rows = rows[:1]
    elif spec["id"] == "us_uh60_med":
        rows = []
    for z, facing in rows:
        box("bench_frame", [1.84, .065, .38], [0, 1.503, z+.19*facing], trim)
        box("bench_leg", [.061, .275, .23], [.725, 1.365, z+.19*facing], trim, True)
        for sx in [-.625, 0, .625]:
            for name, size, y, offset in [
                ("seat", (.558, .102, .436), 1.58, .205),
                ("seat_back", (.518, .59, .098), 1.89, 0),
            ]:
                parts.append(beveled_box_part(size, bevel=.024, n=8, mat=fabric,
                                              part=name, at=(sx, y, z+offset*facing)))
            for side in [-1, 1]:
                box("belt", [.046, .535, .014], [sx+side*.12, 1.891, z+.049*facing], trim)
    box("ceiling_liner", [2.26, .066, 2.78], [0, 2.474, .58], trim)
    for z in [-.55, .58, 1.71]:
        box("floor_strip", [2.25, .011, .036], [0, 1.238, z], skin)
    box("headrest", [.36, .20, .13], [.54, 2.433, 4.19], trim, True)
    box("pilot_step", [.21, .061, 1.12], [1.20, 1.063, 4.04], trim, True)
    for z in [3.65, 4.43]:
        box("step_mount", [.22, .06, .05], [1.09, 1.064, z], trim, True)
    parts.append(beveled_box_part((.48, .34, 1.11), bevel=.10, n=8, mat=skin,
                                  part="fairing", at=(1.09, 1.30, 2.86), mirror=True))
    for z in [2.41, 3.28]:
        box("panel_seam", [.013, .72, .024], [1.17, 1.938, z], trim, True)
    # Connect the visible wheels at both ends, including the tailwheel below the boom.
    bar("gear", [.99, 1.50, 2.32], [1.38, .36, 2.82], .081)
    bar("brace", [1.04, 1.23, 3.38], [1.35, .43, 2.82], .048)
    bar("hub", [1.24, .36, 2.82], [1.527, .36, 2.82], .185, "paint2")
    bar("center_cap", [1.516, .36, 2.82], [1.554, .36, 2.82], .081, trim)
    # Trailing arm and fork. The tyre remains tangent to the ground plane.
    box("tail_mount", [.22, .116, .34], [0, .9, -6.54], skin)
    bar("tail_gear", [0, .905, -6.46], [0, .42, -7.27], .069, skin, False)
    bar("tail_brace", [0, .98, -6.98], [0, .574, -7.02], .041, trim, False)
    bar("strut_sleeve", [0, .738, -6.74], [0, .57, -7.02], .082, TRIM, False)
    bar("tail_joint", [-.115, .425, -7.26], [.115, .425, -7.26], .074, trim, False)
    bar("fork", [.098, .429, -7.26], [.098, .22, -7.55], .042, skin)
    bar("tail_hub", [-.101, .22, -7.55], [.101, .22, -7.55], .115, "paint2", False)
    bar("rim", [-.11, .22, -7.55], [.11, .22, -7.55], .088, SKIN, False)
    bar("tail_cap", [.09, .22, -7.55], [.136, .22, -7.55], .063, trim)
    _shape_tail(spec, parts, bar, box, loft)


def _shape_tail(spec, parts, bar, box, loft):
    # Vertical sections in the fin frame. Local +Z points up, +Y points aft.
    sections = [
        (1.36, .154, 8.16, .60), (1.68, .156, 8.29, .59),
        (2.03, .142, 8.61, .57), (2.77, .121, 9.24, .52),
        (3.61, .107, 9.94, .46), (3.80, .095, 10.04, .39),
    ]
    parts.append(dict(part="tail_fin", mat=SKIN, rot=[-90, 0, 0],
                      loft=dict(n=10, sections=[dict(z=h, a=w, y=centre, b=depth, p=2.7)
                                                for h, w, centre, depth in sections])))
    parts.append(dict(part="fin_tab", mat=SKIN,
                      prism=dict(width=.14, profile=[[-8.75, 1.91], [-9.58, 1.99],
                                                     [-9.92, 2.54], [-9.14, 2.53]])))
    for i in range(3):
        box("fin_rib", [.183, .022, .43], [0, 2.07+i*.15, -9.34-i*.11], TRIM)
    bar("fin_pivot", [-.145, 2.59, -9.52], [.145, 2.59, -9.52], .083, TRIM, False)
    bar("fin_cap", [.138, 2.59, -9.52], [.158, 2.59, -9.52], .061, SKIN)
    # Broad, drooped horizontal surface with a visible centre hinge.
    parts.append(dict(part="stabilator", mat=SKIN, at=[0, 1.82, -8.67], rot=[-27, 0, 0],
                      wing=dict(naca="0012", chord=1.16, span=2.2, taper=.78,
                                sweep_deg=3, n=8, segments=2, sym=True)))
    bar("hinge", [-.24, 1.82, -8.67], [.24, 1.82, -8.67], .099, TRIM, False)
    # Rounded asymmetric fairing on the side opposite the moving hub.
    loft("tail_cover", [
        (-10.48, .063, .056, 3.80, 2), (-10.23, .155, .155, 3.79, 2.5),
        (-9.99, .265, .264, 3.77, 2.5), (-9.77, .316, .324, 3.73, 2.3),
        (-9.55, .276, .277, 3.70, 2), (-9.39, .142, .154, 3.67, 2),
        (-9.35, .054, .068, 3.66, 2),
    ], n=12)
    parts[-1]["at"][0] = .088
    bar("cover_vent", [.36, 3.73, -9.77], [.408, 3.73, -9.77], .153, "tyre", False)
    for i in range(-3, 4):
        offset = i*.038
        length = 2*(.151**2 - offset**2)**.5
        box("vent_strip", [.009, .009, length], [.411, 3.73+offset, -9.77], SKIN)
        box("vent_cross", [.009, length, .009], [.410, 3.73, -9.77+offset], SKIN)
    bar("tail_light", [.088, 3.80, -10.51], [.088, 3.80, -10.46], .046, TRIM, False)
    bar("beacon_base", [0, 3.97, -9.82], [0, 4.12, -9.82], .078, SKIN, False)
    bar("beacon", [0, 4.11, -9.82], [0, 4.193, -9.82], .048, [207, 42, 38], False)
    bar("aerial", [.11, 3.85, -10.14], [.62, 4.75, -10.16], .009, TRIM, False)

    # Align the fixed support with the rotor's inclined local X axis.
    rotor = next(node for node in spec["nodes"] if node["name"] == "rotor_tail")
    tilt = radians(rotor["rot"][2])
    rotor["pos"] = [-.67, 4.01, -9.81]

    def axis(t):
        x, y, z = rotor["pos"]
        return [x+t*cos(tilt), y+t*sin(tilt), z]

    bar("tail_support", axis(.145), axis(.69), .103, TRIM, False)
    bar("tail_boss", axis(.31), axis(.65), .18, SKIN, False)
    bar("tail_collar", axis(.24), axis(.34), .142, TRIM, False)
    moving = rotor["parts"]
    moving.clear()
    moving.append(dict(part="tr_hub", mat=TRIM, axis="x", seg=10,
                       lathe=[(.074, -.215), (.10, -.18), (.10, -.12), (.177, -.092),
                              (.177, .08), (.12, .114), (.119, .181)]))
    moving.append(dict(part="tr_cap", mat=SKIN, at=[-.218, 0, 0],
                       cyl=dict(axis="x", r=.066, len=.032, seg=8)))
    for angle in range(16, 360, 90):
        # The stepped blade roots and retention plates move with the hub.
        a = radians(angle)
        moving.append(dict(part="tr_blade", mat=TRIM, rot=[angle, 0, 0],
                           prism=dict(width=.032, profile=[[-.074, .2], [-.082, .53],
                               [-.136, .63], [-.12, 1.65], [-.085, 1.68], [.099, 1.68],
                               [.105, .58], [.074, .47], [.074, .2]])))
        moving.append(dict(part="tr_root", mat=TRIM, rot=[angle, 0, 0],
                           at=[0, .23*cos(a), .23*sin(a)], box=[.121, .272, .177]))
        moving.append(dict(part="tr_link", mat=SKIN, rot=[angle, 0, 0],
                           at=[-.137, .157*cos(a), .157*sin(a)], box=[.038, .24, .047]))
        moving.append(dict(part="tr_pin", mat=SKIN, at=[-.10, .292*cos(a), .292*sin(a)],
                           cyl=dict(axis="x", r=.043, len=.112, seg=6)))

    # Reallocate subdivisions on the long, nearly flat main blades.
    main = next(node for node in spec["nodes"] if node["name"] == "rotor_main")
    for item in main["parts"]:
        if item["part"] == "rotor_blade":
            item["wing"].update(n=8, segments=2)
        elif item["part"] == "rotor_tip":
            item["wing"]["n"] = 6


def fit_cockpit(vehicle):
    """Wrap the pilot area with a continuous half-shell, mirrored at the centreline."""
    import numpy as np
    from mpx.mesh import Mesh, merge

    # Horizontal contours (height, X/Z pairs), from the centre of the nose aft.
    # Columns delimit the centre pane, windscreen, chin and pilot door respectively.
    rows = [
        (.855, (0, 5.42), (.20, 5.40), (.54, 5.30), (.72, 5.07), (.76, 3.92), (.76, 3.5)),
        (.938, (0, 5.96), (.25, 5.90), (.78, 5.65), (.977, 5.15), (1.013, 3.92), (1.013, 3.5)),
        (1.063, (0, 6.43), (.34, 6.35), (.866, 5.952), (1.129, 5.13), (1.128, 3.92), (1.128, 3.5)),
        (1.30, (0, 6.69), (.42, 6.607), (.943, 6.08), (1.176, 5.12), (1.18, 3.92), (1.18, 3.5)),
        (1.53, (0, 6.715), (.421, 6.62), (.966, 6.09), (1.181, 5.105), (1.18, 3.92), (1.18, 3.5)),
        (1.735, (0, 6.562), (.397, 6.49), (.991, 5.978), (1.181, 5.09), (1.18, 3.92), (1.18, 3.5)),
        (1.895, (0, 6.173), (.306, 6.115), (1.013, 5.789), (1.178, 5.075), (1.18, 3.92), (1.18, 3.5)),
        (2.681, (0, 5.313), (.254, 5.286), (.984, 5.023), (1.092, 4.875), (1.16, 3.92), (1.16, 3.5)),
        (2.837, (0, 5.122), (.247, 5.094), (.902, 4.953), (1.017, 4.714), (1.08, 3.92), (1.08, 3.5)),
        (2.939, (0, 4.569), (.232, 4.55), (.794, 4.448), (.882, 4.343), (.92, 3.92), (.92, 3.5)),
    ]
    grid = np.array([[(x, y, z) for x, z in points] for y, *points in rows])
    vertices, triangles, materials, names, ids = [], [], [], [], []

    # Interpolate intermediate sections along the curved front. Keep the
    # joints to the flat glass and belly on the original straight edges.
    nose = []
    for i in range(6):
        nose.append(grid[i,:3])
        mid = (grid[i,:3]+grid[i+1,:3])*.5
        mid[:,2] += [0, .038, .054, .026, .029, .044][i]
        mid[:,0] += [0, .004, .011, .005, .004, .006][i]
        mid[0,0] = 0
        if i < 2:
            mid[2] = (grid[i,2]+grid[i+1,2])*.5
        if i == 3:
            # Extra samples at the leading edge keep the tip round in profile.
            for t in (.25, .5, .75):
                point = (1-t)*grid[i,:3] + t*grid[i+1,:3]
                nose.append(point + 4*t*(1-t)*(mid - .5*(grid[i,:3]+grid[i+1,:3])))
        else:
            nose.append(mid)
    nose.append(grid[6,:3])
    shared = {}

    def face(name, points, mat=SKIN, mirror=True):
        if name not in names:
            names.append(name)
        for side in ([1, -1] if mirror else [1]):
            indices = []
            for point in (np.array(points) * [side, 1, 1])[::side]:
                key = (mat, *point)
                if key not in shared:
                    shared[key] = len(vertices)
                    vertices.append(point)
                indices.append(shared[key])
            for i in range(1, len(indices)-1):
                triangles.append((indices[0], indices[i], indices[i+1]))
                materials.append([SKIN, TRIM, GLASS].index(mat))
                ids.append(names.index(name))

    def window(name, corners, radius, border=.06, mirror=True, reveal=.018):
        # Rounded corners and a narrow gasket around a recessed single glass surface.
        a, b, c, d = corners
        normal = np.cross(b-a, d-a)
        normal /= np.linalg.norm(normal)

        # The lower cheek panes have a larger rounded corner. Extra samples
        # keep the outline round at the distances used by the vehicle studio.
        corner_points = 5 if name == "chin_window" else 3

        def ring(margin, depth):
            result = []
            for i, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
                r = radius[i] if isinstance(radius, tuple) else radius
                if corner_points == 3:
                    arc = [(0,r),(r*.28,r*.28),(r,0)]
                else:
                    angles = np.linspace(0,np.pi/2,corner_points)
                    arc = [(r*(1-np.cos(angle)),r*(1-np.sin(angle))) for angle in angles]
                for s,t in arc[::1 if u == v else -1]:
                    x = u + (1-2*u)*(margin+s)
                    y = v + (1-2*v)*(margin+t)
                    result.append((1-y)*((1-x)*a+x*b) + y*((1-x)*d+x*c) - depth*normal)
            return result

        rim = ring(border, 0)
        pane = ring(border+.021, reveal)
        for i in range(4):
            j = i*corner_points
            # Follow the curved cheek on both vertical sides of the lower window.
            edge = [corners[i], corners[(i+1)%4]]
            if name == "chin_window" and i in (1, 3):
                edge = grid[2:7,3] if i == 1 else [row[2] for row in nose[4:]][::-1]
            start, end = rim[j+corner_points-1], rim[(j+corner_points)%len(rim)]
            mid = len(edge)//2
            for k in range(len(edge)-1):
                face("surround", [edge[k], edge[k+1], start if k < mid else end], mirror=mirror)
            face("surround", [edge[mid], end, start], mirror=mirror)
            for k in range(j,j+corner_points-1):
                face("surround", [corners[i], rim[k+1], rim[k]], mirror=mirror)
        for i in range(len(rim)):
            face("gasket", [rim[i-1], rim[i], pane[i], pane[i-1]], TRIM, mirror)
        face(name, pane, GLASS, mirror)

    # Full nose with a rounded brow and lower lip between the two chin windows.
    previous = None
    bulge = [0, .035, .071, .106, .14, .153, .16, .167, .17, .165, .157, .139, .104, .061, 0]
    for row, depth in zip(nose, bulge, strict=True):
        a, b, c = row
        centre_shoulder = a + .5*(b-a) + depth*np.array([0, 0, .28])
        arc = [a, centre_shoulder] + [b + t*(c-b) + 4*t*(1-t)*depth*np.array([.78, 0, 1])
                     for t in (0, .25, .5, .75, 1)]
        if previous is not None:
            for j in range(len(arc)-1):
                face("nose_skin", [previous[j], previous[j+1], arc[j+1], arc[j]])
        previous = arc

    # Move the sloping front edge of the pilot window up to the windshield pillar.
    post = np.array([1.145, 1.895, 5.65])
    for i in range(len(rows)-1):
        for j in range(5):
            if (i < 6 and j < 2) or (2 <= i < 6 and j == 2):
                continue
            corners = [grid[i,j], grid[i,j+1], grid[i+1,j+1], grid[i+1,j]]
            if i == 6 and j == 0:
                a, b = grid[6,1], grid[7,1]
                window("centre", [a*[-1,1,1], a, b, b*[-1,1,1]], .051, .027, False)
            elif i == 6 and j == 2:
                face("pillar", [corners[0], post, corners[2], corners[3]])
                face("sill", [post, corners[0], corners[1]])
            elif i == 6 and j == 1:
                window("windscreen", corners, (.027,.049,.067,.041), .026)
            elif i == 6 and j == 3:
                window("pilot_window", [post, *corners[1:]], (.089,.077,.118,.123), .049)
            elif i == 8 and j == 1:
                window("skylight", corners, (.16,.183,.22,.11), .086)
            else:
                face("shell", corners)
    window("chin_window", [grid[2,2], grid[2,3], grid[6,3], grid[6,2]],
           (.37,.32,.24,.31), .027, reveal=.043)
    for i, sign in [(0, -1), (-1, 1)]:
        centre = np.array([0, grid[i,0,1], 3.5])
        for j in range(5):
            face("cap", [centre, grid[i,j], grid[i,j+1]][::sign])
    hull = next(n for n in vehicle.nodes if n.name == "hull")
    hull.mesh = merge(hull.mesh, Mesh(vertices, triangles, materials, ids, [SKIN, TRIM, GLASS], names))
