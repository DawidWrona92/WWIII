"""Medical bay and hinged rear door for the game's Mi-8T."""
from mi8_body import TRIM

HINGE = (0, 1.16, -.56)
DECK = "alpen_mi8_med_deck"
LINER = [79, 91, 83]
FRAME = "alpen_mi8_med_frame"


def add_medical_parts(spec, box, bar):
    from dataclasses import replace
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    source = get_material(TRIM)
    for name, rgb in [(DECK, (101, 125, 134)), (FRAME, (157, 167, 162))]:
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn,
                          surface=replace(surface_of(source), base_color=rgb, roughness=.78))

    box("medical_floor", [2.28, .09, 6.42], [0, 1.115, 2.64], DECK)
    box("bay_bulkhead", [2.43, 1.91, .08], [0, 2.12, 3.27], LINER)
    box("bench", [.38, .11, 1.67], [.94, 1.64, 1.82], [74, 88, 75])
    box("cabinet", [.42, .69, .76], [.94, 1.505, .2], FRAME)
    box("cabinet_handle", [.078, .04, .23], [.693, 1.71, .2], TRIM)
    box("medical_bag", [.34, .27, .39], [.95, 1.975, .16], [137, 82, 61])
    box("medical_bag_strap", [.037, .025, .387], [.98, 2.113, .16], TRIM)
    box("liner", [.015, .57, 3.77], [1.15, 1.56, 1.39], LINER, True)
    box("bay_light", [.18, .043, 1.11], [0, 3.113, 1.43], [184, 188, 165])

    for height in (1.51, 2.13):
        box("stretcher_canvas", [.535, .063, 1.91], [-.81, height, .78], [103, 138, 139])
        for x in (-1.097, -.521):
            bar("stretcher_rail", [x, height, -.351], [x, height, 1.91], .027, FRAME, seg=6)
        for z in (-.118, .957, 1.66):
            box("stretcher_strap", [.552, .023, .074], [-.81, height + .031, z], [151, 123, 67])
        for z in (.12, 1.49):
            bar("stretcher_bracket", [-1.15, height - .16, z], [-.607, height - .035, z],
                .034, FRAME, seg=6)

    spec["nodes"].append(dict(name="medical_ramp", parent="hull", pos=list(HINGE),
                              parts=[dict(part="hinge", axis="x", at=[0, -.035, 0], mat=TRIM,
                                          cyl=dict(axis="x", r=.038, len=1.98, seg=10))]))
