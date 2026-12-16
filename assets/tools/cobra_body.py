"""Visual AH-1S airframe and panelled tandem canopy in Kuźnia model space."""
from dataclasses import replace
from math import cos, dist, pi, sin

SKIN = "alpen_cobra_olive"
GLASS = "alpen_cobra_glass"
STEEL = "alpen_cobra_steel"
EXHAUST = "alpen_cobra_exhaust"
BLADE = "alpen_cobra_rotor"
SKID = "alpen_cobra_skid"
SEAL = "tyre"


def shape_cobra(spec):
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    for name, base, rgb, rough, metallic, alpha in (
        (SKIN, "alpen_heli_skin_us", (99, 102, 82), .80, .07, 1.0),
        (GLASS, "glass", (110, 125, 131), .18, .02, .47),
        (STEEL, "alpen_gunmetal_worn", (112, 115, 113), .44, .68, 1.0),
        (EXHAUST, "alpen_gunmetal_worn", (101, 90, 81), .54, .62, 1.0),
        (BLADE, "steel_painted", (47, 49, 45), .79, .13, 1.0),
        (SKID, "alpen_gunmetal_worn", (72, 75, 66), .63, .34, 1.0),
    ):
        source = get_material(base)
        surface = replace(surface_of(source), base_color=rgb, roughness=rough, metallic=metallic)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha, surface=surface)

    nodes = {node["name"]: node for node in spec["nodes"]}
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}

    parts = nodes["hull"]["parts"]
    replaced = {"fuselage", "canopy", "engine_deck", "tail_fin", "skid",
                "skid_toe", "skid_strut_f", "skid_strut_r", "mast", "tow_sight"}
    parts[:] = [part for part in parts if part["part"] not in replaced]
    for part in parts:
        if part["mat"] == "alpen_heli_skin_us":
            part["mat"] = SKIN

    next(part for part in parts if part["part"] == "elevator")["at"] = [0,1.61,-4.80]

    def loft(name, stations, x=0, n=20, power=3.0, material=SKIN, smooth=1):
        sections = [dict(z=z, a=w, y=(lo+hi)/2, b=(hi-lo)/2, p=power)
                    for z, w, lo, hi in stations]
        parts.append(dict(part=name, loft=dict(sections=sections, n=n, subdiv=smooth),
                          at=[x,0,0], mirror=bool(x), mat=material))

    def lathe(name, profile, position, axis, material, pair=False, seg=18):
        parts.append(dict(part=name, lathe=profile, axis=axis, at=position,
                          mat=material, mirror=pair, seg=seg))

    def bar(name, start, end, radius, material=STEEL, pair=True):
        for side in (-1, 1) if pair else (1,):
            a = (side*start[0], *start[1:])
            b = (side*end[0], *end[1:])
            parts.append(dict(part=name, mat=material,
                              at=[(p+q)/2 for p,q in zip(a,b)], aim=[q-p for p,q in zip(a,b)],
                              cyl=dict(axis="z", r=radius, len=dist(a,b), seg=9)))

    def box(name, size, pos, material, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=material, mirror=pair))

    # Belly and shoulder of the pod converge into a single tapered tail boom.
    loft("fuselage", [
        (-7.35,.105,1.43,1.72), (-6.44,.151,1.39,1.766), (-5.44,.183,1.35,1.76),
        (-4.20,.214,1.31,1.79), (-3.00,.259,1.25,1.84), (-2.15,.347,1.10,1.99),
        (-1.24,.519,.93,2.14), (-.34,.595,.80,2.22), (.75,.561,.755,2.16),
        (1.72,.534,.753,2.11), (3.17,.515,.769,2.055), (4.38,.471,.830,2.005),
        (4.85,.442,.874,2.025), (5.19,.419,.954,1.974), (5.51,.382,1.037,1.908),
        (5.84,.337,1.110,1.802), (6.08,.295,1.172,1.712),
        (6.22,.263,1.234,1.628), (6.255,.193,1.286,1.564),
    ], n=24, power=3.55)
    loft("engine_cowl", [
        (-2.73,.125,1.77,1.94), (-2.35,.221,1.81,2.17), (-2.09,.295,1.82,2.58),
        (-1.73,.389,1.83,2.77), (-1.19,.492,1.88,2.92), (-.64,.533,1.91,3.00),
        (-.04,.539,1.95,3.05), (.57,.497,1.98,3.075), (1.02,.452,2.04,3.085),
        (1.38,.396,2.08,3.02), (1.63,.346,2.17,2.89), (1.78,.211,2.24,2.66),
    ], n=20, power=2.9)
    loft("gearbox_cover", [
        (-.16,.11,2.86,3.025), (.18,.274,2.83,3.13), (.59,.358,2.84,3.207),
        (.96,.379,2.85,3.25), (1.23,.368,2.84,3.256),
        (1.46,.304,2.84,3.228), (1.67,.218,2.77,3.114), (1.79,.099,2.72,2.92),
    ], n=16, power=3.3)
    loft("engine_side_fairing", [
        (-1.83,.046,1.91,2.23), (-1.53,.125,1.88,2.44), (-1.18,.181,1.86,2.58),
        (-.62,.196,1.87,2.66), (-.12,.174,1.94,2.65), (.32,.125,2.00,2.55),
        (.62,.048,2.10,2.42),
    ], x=.397, n=14, power=2.65)
    # Recessed mouth and worn metal surround on the aft end of the engine.
    lathe("exhaust_outer", [(.255,-.30),(.297,-.21),(.31,-.03),(.294,.14),(.278,.34)],
          [0,2.51,-1.98], "z", EXHAUST, seg=22)
    lathe("exhaust_return", [(0,.12),(.20,.05),(.224,-.22),(.255,-.30)],
          [0,2.51,-1.98], "z", SEAL, seg=22)
    box("cowl_grille_frame", [.031,.244,.326], [.578,2.423,-.81], SKIN, True)
    box("cowl_grille_recess", [.039,.182,.264], [.586,2.423,-.81], SEAL, True)
    for z in (-.912,-.844,-.776,-.708):
        box("cowl_grille_vane", [.024,.152,.014], [.609,2.423,z], EXHAUST, True)
    loft("nose_optics_fairing", [
        (6.035,.273,1.169,1.628), (6.145,.274,1.201,1.625),
        (6.245,.245,1.229,1.594), (6.273,.213,1.249,1.565),
    ], n=20, power=4.1, smooth=0)
    box("nose_dark_panel", [.343,.208,.021], [0,1.406,6.273], SEAL)
    box("nose_panel_glass", [.124,.148,.019], [.055,1.408,6.282], GLASS)
    for z,y,x in ((2.79,1.951,.498),(4.20,1.869,.466)):
        bar("canopy_handle", [x,y,z-.063], [x-.012,y-.006,z+.066], .015)
    for z,y,x in ((1.821,1.99,.517),(3.68,1.944,.489)):
        bar("canopy_lower_hinge", [x,y,z-.046], [x,y+.001,z+.044], .019, SKIN)

    # Real runners and cross tubes in place of the generic axle geometry.
    loft("skid_runners", [
        (-.76,.040,.021,.101), (-.43,.053,.005,.111), (1.62,.054,.005,.114),
        (3.21,.052,.006,.109), (3.55,.052,.063,.168), (3.77,.050,.185,.285),
        (3.88,.032,.277,.342),
    ], x=.93, n=14, power=2.0, material=SKID)
    for z in (.12, 2.72):
        bar("skid_crossbeam", [0,.776,z], [.48,.738,z], .052)
        bar("skid_strut", [.48,.738,z], [.81,.292,z+.008], .051)
        bar("skid_junction", [.81,.292,z+.008], [.93,.106,z+.042], .052)
        box("runner_wear_strip", [.093,.028,.33], [.933,.015,z+.06], STEEL, True)
    bar("tail_bumper", [0,1.41,-6.68], [0,1.19,-7.11], .026, EXHAUST, False)

    # The fin's separate cast head is also the tail rotor mount.
    lathe("tail_gearbox", [(0,-.096),(.121,-.091),(.162,-.05),(.145,.055),(.082,.139),(0,.14)],
          [.069,3.17,-7.28], "x", STEEL, seg=16)
    nodes["rotor_tail"]["pos"] = [.194,3.17,-7.28]
    lathe("mast_collar", [(.166,0),(.166,.094),(.111,.115),(.094,.221),(.076,.240),(.076,.361)],
          [0,3.149,1.20], "y", STEEL, seg=16)
    bar("mast_link", [.145,3.216,1.24], [.180,3.512,1.23], .019)
    for rotor in ("rotor_main","rotor_tail"):
        for part in nodes[rotor]["parts"]:
            if part["part"] in ("rotor_blade","tr_blade"):
                part["mat"] = BLADE
            elif part["part"] in ("rotor_hub","tr_hub"):
                part["mat"] = STEEL

    for z,y in ((2.34,2.02),(4.03,1.81)):
        box("seat_pad", [.43,.13,.43], [0,y,z], [72,76,57])
        box("seat_back", [.425,.51,.115], [0,y+.275,z-.23], [69,73,55])
        box("pilot_torso", [.34,.36,.25], [0,y+.22,z], [83,86,60])
        lathe("helmet", [(0,0),(.096,.012),(.136,.071),(.136,.173),(.08,.209),(0,.222)],
              [0,y+.405,z+.039], "y", [130,125,94], seg=12)
        box("visor", [.167,.083,.045], [0,y+.51,z+.145], SEAL)
        box("instrument_shroud", [.51,.16,.28], [0,y+.18,z+.63], SEAL)
        bar("pilot_arms", [.153,y+.28,z+.037], [.105,y+.12,z+.31], .046, [88,90,64])
    box("cabin_deck", [.67,.065,3.14], [0,1.906,3.21], SEAL)


# Each station has a lower side, a roof corner, and a point on the centerline
# of the shallow canopy roof. These are structural corners of flat panes.
CANOPY = [
    ((.507,2.006,1.245),(.322,2.751,1.451),(0,2.835,1.451)),
    ((.521,2.013,1.543),(.348,2.803,1.686),(0,2.878,1.686)),
    ((.512,1.994,3.235),(.341,2.814,2.990),(0,2.892,2.990)),
    ((.501,1.972,3.412),(.328,2.787,3.069),(0,2.857,3.069)),
    ((.420,1.934,5.274),(.272,2.491,4.259),(0,2.553,4.259)),
]


def fit_cobra(vehicle):
    from mpx.mesh import Mesh, merge

    vertices, triangles, materials = [], [], []

    def face(corners, material=0, reverse=False):
        i = len(vertices)
        vertices.extend(reversed(corners) if reverse else corners)
        triangles.append((i,i+1,i+2))
        materials.append(material)
        if len(corners) == 4:
            triangles.append((i,i+2,i+3))
            materials.append(material)

    def cut_pane(corners, inset=.09, reverse=False):
        from numpy import asarray, cross, linalg, mean

        def bevel(points, corner):
            rim = []
            for j, point in enumerate(points):
                rim.append(point + (points[j-1]-point)*corner)
                rim.append(point + (points[(j+1)%4]-point)*corner)
            return asarray(rim)

        points = asarray(corners)
        center = mean(points, axis=0)
        normal = cross(points[2]-points[0], points[3]-points[1])
        normal *= (-1 if reverse else 1)/linalg.norm(normal)
        edge = bevel(points, .064)
        frame = bevel(points+(center-points)*inset, .100)
        gasket = frame+(center-frame)*.041
        glass = gasket+(center-gasket)*.016-normal*.014
        glass_center = mean(glass, axis=0)

        for j in range(len(edge)):
            k = (j+1)%len(edge)
            face((edge[j],edge[k],frame[k],frame[j]), reverse=reverse)
            face((frame[j],frame[k],gasket[k],gasket[j]), 2, reverse)
            face((gasket[j],gasket[k],glass[k],glass[j]), 2, reverse)
            face((glass_center,glass[j],glass[k]), 1, reverse)
        for j in range(4):
            face((points[j],edge[2*j+1],edge[2*j]), reverse=reverse)

    for side in (-1,1):
        bands = [tuple((side*x,y,z) for x,y,z in row) for row in CANOPY]
        for i, (a,b) in enumerate(zip(bands,bands[1:])):
            foot, ridge, crown = a
            next_foot, next_ridge, next_crown = b
            corners = (foot,ridge,next_ridge,next_foot)
            if i in (1,3):
                cut_pane(corners, .080 if i == 1 else .096, reverse=side < 0)
            else:
                face(corners, reverse=side < 0)
            roof = (ridge,crown,next_crown,next_ridge)
            if i in (1,3):
                cut_pane(roof, .265, reverse=side < 0)
            else:
                face(roof, reverse=side < 0)
            apron_a = (foot[0]*.936,foot[1]-.35,foot[2])
            apron_b = (next_foot[0]*.936,next_foot[1]-.35,next_foot[2])
            face((apron_a,foot,next_foot,apron_b), reverse=side < 0)

        foot, ridge, crown = bands[-1]
        windshield_base = (0,foot[1]+.078,foot[2]+.016)
        cut_pane((windshield_base,foot,ridge,crown), .094, side < 0)
        # Bridge the lower windshield rail into the crowned nose skin.
        outer_nose = (side*.251,1.727,5.721)
        nose_crown = (0,1.836,5.729)
        face((windshield_base,nose_crown,outer_nose,foot), reverse=side < 0)
        foot, ridge, crown = bands[0]
        face((foot,(0,foot[1],foot[2]),crown,ridge), reverse=side < 0)

    hull = next(node for node in vehicle.nodes if node.name == "hull")
    canopy = Mesh(vertices,triangles,materials,[0]*len(triangles),[SKIN,GLASS,SEAL],["tandem_canopy"])
    hull.mesh = merge(hull.mesh, canopy, _tail_fin())


def _tail_fin():
    from mpx.mesh import Mesh

    # Height, forward edge, aft edge and half-thickness at each section.
    stations = [
        (1.45,-6.34,-7.49,.117),(1.60,-5.91,-7.52,.127),(1.74,-5.73,-7.53,.125),
        (1.92,-6.11,-7.54,.103),(2.21,-6.41,-7.58,.091),(2.60,-6.67,-7.61,.081),
        (2.94,-6.91,-7.64,.073),(3.17,-7.072,-7.642,.070),(3.32,-7.149,-7.608,.052),
        (3.38,-7.249,-7.554,.027),
    ]
    n = 14
    vertices, faces = [], []
    for y,front,rear,width in stations:
        for i in range(n):
            angle = 2*pi*i/n
            x = width*sin(angle)
            z = (front+rear)/2 + (front-rear)/2*cos(angle)
            vertices.append((x,y,z))
    for k in range(len(stations)-1):
        for i in range(n):
            a,b = k*n+i,k*n+(i+1)%n
            faces.extend(((a,b+n,a+n),(a,b,b+n)))
    last = (len(stations)-1)*n
    for i in range(1,n-1):
        faces.extend(((0,i+1,i),(last,last+i,last+i+1)))
    count = len(faces)
    return Mesh(vertices,faces,[0]*count,[0]*count,[SKIN],["tail_fin"])
