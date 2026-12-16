"""Art-only exterior and cabin fit for the fictional UH-60 command transport."""
from blackhawk_body import TRIM


def shape_c2(spec):
    from alpen_geometry import beveled_box_part

    nodes = spec["nodes"]
    inherited_combat_nodes = {"chin_turret", "chin_gun", "gun_barrels", "muzzle_flash"}
    nodes[:] = [node for node in nodes if node["name"] not in inherited_combat_nodes]
    for clip in ("turret_track", "fire_cannon", "fire_rocket"):
        spec["clips"].pop(clip, None)
    spec["fx"].pop("weapon_ballistics", None)

    parts = next(node for node in nodes if node["name"] == "variant_kit")["parts"]
    parts.clear()
    fairing = [73, 78, 70]
    shell = [62, 67, 63]
    radome = [42, 48, 47]

    def lathe(name, origin, profile, material, axis="z", segments=16):
        parts.append(dict(part=name, axis=axis, at=origin, lathe=profile, seg=segments, mat=material))

    # A small protruding nose cover with a distinct rounded forward cap.
    lathe("nose_mount", [0, 1.423, 6.61],
          [(.224,-.075),(.244,0),(.227,.096),(.196,.181),(.174,.218)], fairing)
    lathe("nose_radome", [0, 1.423, 6.795],
          [(.179,-.014),(.202,.044),(.207,.146),(.192,.225),
           (.144,.283),(.068,.316),(.016,.321)], radome)
    lathe("radome_seal", [0, 1.423, 6.825],
          [(.190,-.016),(.202,0),(.201,.018)], TRIM)

    # A low rounded dorsal housing and short blades read clearly in profile.
    parts.append(dict(part="dorsal_housing", mat=fairing, loft=dict(n=12, sections=[
        dict(z=-2.51, a=.139, b=.069, y=2.564, p=2),
        dict(z=-2.33, a=.277, b=.146, y=2.704, p=2.4),
        dict(z=-1.85, a=.363, b=.199, y=2.912, p=2.45),
        dict(z=-1.46, a=.361, b=.167, y=3.023, p=2.5),
        dict(z=-1.21, a=.242, b=.089, y=3.026, p=2.5),
    ])))
    lathe("roof_cap", [-.17, 3.252, .243],
          [(.104,-.055),(.12,0),(.111,.078),(.073,.113)], shell, "y", 12)
    parts.append(dict(part="rear_aerial", mat=shell, at=[0, 2.307, -2.95],
                      prism=dict(width=.046, profile=[[-.172,0],[-.194,.193],
                                                       [-.116,.297],[.006,.311],[.174,0]])))
    parts.append(dict(part="belly_aerial", mat=radome, at=[0, .933, -1.584],
                      prism=dict(width=.048, profile=[[-.25,0],[.24,0],[.151,-.178],[-.16,-.197]])))
    for x in (-.708,.708):
        parts.append(beveled_box_part((.17,.155,.235), bevel=.037, n=5, mat=shell,
                                      part="cheek_cover", at=(x,1.235,6.087)))

    # Interior dressing stays against the forward bulkhead, away from the door travel.
    parts[:] += [
        dict(part="console_base", mat=[66,70,65], box=[.93,.53,.27], at=[0,1.49,2.035]),
        beveled_box_part((.93,.31,.222), bevel=.024, n=5, mat=shell,
                         part="console_face", at=(0,1.916,2.008)),
    ]
    for x in (-.257,.254):
        parts.append(dict(part="screen", mat=[64,92,79], box=[.303,.139,.019], at=[x,1.951,1.882]))
        parts.append(dict(part="keys", mat=TRIM, box=[.286,.021,.109], at=[x,1.815,1.854]))
