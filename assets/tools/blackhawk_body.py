"""Visual shell for the transport variant, in the original Kuźnia model space."""
from dataclasses import replace
from math import dist


def shape_transport(spec):
    from alpen_geometry import beveled_box_part
    from mpx.materials import get_material, register_material, surface_of

    skin, trim, rubber = "alpen_heli_skin_us", "alpen_gunmetal_worn", "tyre"
    glass = "alpen_uh60_window"
    source = get_material("glass")
    register_material(glass, source.ramps[0], fn=source.fn, alpha=.30,
                      surface=replace(surface_of(source), base_color=(54, 86, 93),
                                      metallic=.02, roughness=.18))
    hull = next(node for node in spec["nodes"] if node["name"] == "hull")
    # Keep the existing axles and clip targets, suppress only their duplicate geometry.
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}
    parts = hull["parts"]
    remove = {"cockpit_glass", "cabin_window", "gear_strut", "tail_strut"}
    parts[:] = [p for p in parts if p["part"] not in remove]
    tail = next(p["loft"] for p in parts if p["part"] == "fuselage")
    tail["sections"] = tail["sections"][:4] + [dict(z=-.91, a=1.16, b=.96, y=1.88, p=4)]
    for p in parts:
        if p["part"] in ("main_wheel", "tail_wheel"):
            p["mat"] = rubber

    def box(name, size, pos, mat=skin, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=mat, mirror=pair))

    def loft(name, rings):
        sections = [dict(z=z, a=a, b=b, y=y, p=p) for z, a, b, y, p in rings]
        parts.append(dict(part=name, loft=dict(sections=sections, n=20), mat=skin))

    def bar(name, start, end, r, mat=trim, pair=True):
        # Kuźnia mirrors Euler angles but keeps "aim" unchanged. Reflect both endpoints.
        for sign in ([1, -1] if pair else [1]):
            scale = (sign, 1, 1)
            parts.append(dict(part=name, mat=mat,
                              at=[s*(a+b)/2 for s, a, b in zip(scale, start, end)],
                              aim=[s*(b-a) for s, a, b in zip(scale, start, end)],
                              cyl=dict(axis="z", r=r, len=dist(start, end), seg=8)))

    # Split the belly and roof so that there is open space behind the glass.
    loft("belly", [(-1.14, 1.10, .45, 1.38, 4), (-.60, 1.18, .49, 1.36, 5),
                   (3.85, 1.18, .49, 1.36, 5), (5.36, 1.08, .46, 1.36, 4),
                   (5.95, 1.00, .44, 1.36, 4), (6.52, .81, .36, 1.37, 3),
                   (6.89, .46, .22, 1.37, 2.6), (7.0, .20, .09, 1.37, 2)])
    loft("roof", [(-1.14, 1.09, .18, 2.66, 4), (-.7, 1.18, .22, 2.68, 4),
                  (3.65, 1.18, .22, 2.68, 4), (4.72, 1.12, .17, 2.66, 4),
                  (5.09, 1.03, .088, 2.57, 4)])
    box("floor", [2.26, .10, 6.65], [0, 1.77, 2.39], trim)
    box("rear_bulkhead", [2.24, 1.01, .16], [0, 2.14, -.90])
    # Sliding door silhouettes with inset windows and a common upper rail.
    box("door_lower", [.095, .72, 2.84], [1.147, 1.53, .58], skin, True)
    box("rail", [.088, .065, 3.82], [1.19, 2.61, .65], trim, True)
    box("sill", [.10, .075, 2.89], [1.17, 1.86, .58], trim, True)
    for z in [-.79, .58, 1.96]:
        box("cabin_post", [.109, .83, .107], [1.146, 2.2, z], skin, True)
    for z in [-.108, 1.27]:
        box("cabin_window", [.022, .67, 1.30], [1.143, 2.19, z], glass, True)
    for z in [-.82, 1.98]:
        box("door_gap", [.025, .74, .023], [1.20, 1.54, z], trim, True)
    box("grip", [.042, .046, .205], [1.212, 1.71, 1.69], trim, True)
    box("side_skin", [.12, 1.46, 1.54], [1.11, 1.91, 2.78], skin, True)
    box("pilot_door", [.098, .76, 1.43], [1.116, 1.52, 4.24], skin, True)
    box("pilot_window", [.026, .74, 1.41], [1.105, 2.18, 4.24], glass, True)
    for z in [3.56, 4.95]:
        box("pilot_post", [.12, .91, .095], [1.09, 2.13, z], skin, True)
    box("pilot_seal", [.11, .049, 1.43], [1.123, 1.89, 4.24], trim, True)
    box("pilot_handle", [.055, .045, .18], [1.18, 1.74, 3.87], trim, True)
    # Taper the divided windscreen from nose to roof.
    parts.append(dict(part="windscreen", mat=glass, at=[0, 2.13, 5.96],
                      frustum=dict(bottom=[1.99, .045], top=[2.09, .045],
                                   height=.82, shift=[0, -.99])))
    parts.append(dict(part="quarter_glass", mat=glass, mirror=True, at=[1.041, 0, 0],
                      prism=dict(width=.035, profile=[[4.94, 1.75], [4.94, 2.54], [5.96, 1.75]])))
    for x, r in [(0, .042), (1.035, .064)]:
        bar("frame", [x, 1.715, 5.98], [x, 2.56, 4.95], r, skin, x != 0)
    bar("seal", [-1.04, 1.76, 5.94], [1.04, 1.76, 5.94], .052, trim, False)
    loft("cowling", [(4.88, 1.115, .18, 1.62, 5), (5.70, 1.09, .18, 1.61, 6),
                     (5.98, 1.07, .17, 1.59, 5), (6.28, .96, .13, 1.57, 4),
                     (6.59, .73, .084, 1.54, 3)])
    bar("wiper", [.24, 1.808, 5.94], [.71, 2.238, 5.426], .015)
    bar("wiper_blade", [.57, 2.092, 5.60], [.89, 2.403, 5.228], .021)
    box("dash", [1.94, .19, .40], [0, 1.885, 5.34], trim)
    for z in [4.19, .96]:
        parts.append(beveled_box_part((.53, .67, .125), bevel=.03, n=12, mat=trim,
                                      part="backrest", at=(.54, 2.09, z), mirror=True))
    box("headrest", [.36, .20, .13], [.54, 2.433, 4.19], trim, True)
    box("pilot_step", [.21, .061, 1.12], [1.20, 1.063, 4.04], trim, True)
    for z in [3.65, 4.43]:
        box("step_mount", [.22, .06, .05], [1.09, 1.064, z], trim, True)
    parts.append(beveled_box_part((.48, .34, 1.11), bevel=.10, n=12, mat=skin,
                                  part="fairing", at=(1.09, 1.30, 2.86), mirror=True))
    for z in [2.41, 3.28]:
        box("panel_seam", [.013, .72, .024], [1.17, 1.938, z], trim, True)
    # Connect the visible wheels at both ends, including the tailwheel below the boom.
    bar("gear", [.99, 1.50, 2.32], [1.38, .36, 2.82], .081)
    bar("brace", [1.04, 1.23, 3.38], [1.35, .43, 2.82], .048)
    bar("hub", [1.24, .36, 2.82], [1.527, .36, 2.82], .185, "paint2")
    bar("center_cap", [1.516, .36, 2.82], [1.554, .36, 2.82], .081, trim)
    bar("tail_gear", [0, 2.24, -6.94], [0, .22, -7.55], .061, trim, False)
    bar("tail_brace", [0, 2.13, -7.91], [0, .93, -7.31], .041, trim, False)
    bar("tail_hub", [-.094, .22, -7.55], [.094, .22, -7.55], .116, "paint2", False)
