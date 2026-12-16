"""Visual fit for the game's Black Hawk medical transport."""
from math import cos, dist, pi, sin

from blackhawk_body import SKIN, TRIM, reset_variant_kit


def shape_medical(spec):
    from alpen_geometry import beveled_box_part

    parts = reset_variant_kit(spec)
    shell = [82, 83, 75]
    rails = [140, 143, 133]
    fabric = [112, 124, 81]
    strap = [159, 126, 67]
    line = [155, 150, 128]

    def box(name, size, at, mat, pair=False):
        parts.append(dict(part=name, box=size, at=at, mat=mat, mirror=pair))

    def bar(name, a, b, radius, mat, segments=6):
        parts.append(dict(part=name, at=[(p+q)*.5 for p,q in zip(a,b)],
                          aim=[q-p for p,q in zip(a,b)], mat=mat,
                          cyl=dict(axis="z", r=radius, len=dist(a,b), seg=segments)))

    # Empty aisle at both doors and the stretcher frame in the centre of the bay.
    for z in (-.57, 1.57):
        box("floor_rail", [.82, .045, .13], [0, 1.263, z], rails)
        box("rack_post", [.152, 1.054, .115], [0, 1.784, z], rails)
    box("rack_divider", [.132, .89, 1.67], [0, 1.799, .49], shell)
    for y in (1.51, 2.035):
        parts.append(beveled_box_part((.592,.071,1.94), bevel=.026, n=5,
                                      at=(.444,y,.51), mat=fabric,
                                      part="stretcher_canvas", mirror=True))
        for sign in (-1,1):
            for x in (.141,.745):
                bar("stretcher_rail", [sign*x,y,-.645], [sign*x,y,1.654], .021, rails)
            for z in (-.645,1.654):
                bar("stretcher_handle", [sign*.141,y,z], [sign*.745,y,z], .022, rails)
        for z in (-.232,.627,1.234):
            box("stretcher_strap", [.599, .016, .072], [.444, y+.038, z], strap, True)

    parts.append(beveled_box_part((.34,.40,.55), bevel=.047, n=5, at=(.72,1.49,-.50),
                                  mat=[115,81,62], part="medical_bag", mirror=True))
    for z in (-.61,-.39):
        box("medical_bag_strap", [.349,.018,.034], [.72,1.696,z], TRIM, True)

    # The visible retrieval gear is modelled in its stowed position.
    for sign in (-1,1):
        def point(x, y, z):
            return [sign*x,y,z]

        bar("hoist_support", point(1.09,2.669,2.12), point(1.477,2.678,1.771), .069, shell, 8)
        bar("hoist_brace", point(1.19,2.521,2.167), point(1.414,2.647,1.825), .041, TRIM)
        parts.append(beveled_box_part((.274,.201,.304), bevel=.059, n=7,
                                      at=(sign*1.516,2.659,1.745), mat=shell, part="hoist_housing"))
        bar("cable_guide", point(1.526,2.633,1.721), point(1.526,2.515,1.721), .033, TRIM)
        cable = [point(1.526,2.523,1.721), point(1.492,2.296,1.767),
                 point(1.457,2.049,1.829), point(1.416,1.836,1.921),
                 point(1.343,1.722,2.082)]
        for a,b in zip(cable,cable[1:]):
            bar("hoist_cable", a, b, .009, line, 5)
        hook = [point(1.337, 1.68 + .046*cos(i*pi/4), 2.086 + .036*sin(i*pi/4))
                for i in range(7)]
        for a,b in zip(hook,hook[1:]):
            bar("hoist_hook", a, b, .012, rails, 5)
        box("hook_keeper", [.128,.126,.069], [sign*1.204,1.664,2.086], SKIN)
