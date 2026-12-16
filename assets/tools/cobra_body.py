"""Visual AH-1S airframe and panelled tandem canopy in Kuźnia model space."""
from dataclasses import replace
from math import cos, dist, pi, sin

SKIN = "alpen_cobra_olive"
GLASS = "alpen_cobra_glass"
STEEL = "alpen_cobra_steel"
FLANGE = "alpen_cobra_brushed_flange"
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
        (FLANGE, "steel", (168, 169, 160), .57, .46, 1.0),
        (EXHAUST, "alpen_gunmetal_worn", (125, 103, 78), .49, .63, 1.0),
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

    elevator = next(part for part in parts if part["part"] == "elevator")
    elevator["at"] = [0,1.588,-4.66]
    elevator["wing"].update(chord=.72, taper=.66, sweep_deg=12)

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
        (-6.70,.052,1.536,1.658), (-6.47,.113,1.437,1.731), (-6.18,.140,1.390,1.751),
        (-5.80,.156,1.362,1.750), (-5.30,.172,1.333,1.773),
        (-4.16,.207,1.277,1.805), (-3.10,.257,1.200,1.856), (-2.15,.354,1.082,2.025),
        (-1.24,.519,.93,2.14), (-.34,.595,.80,2.22), (.75,.561,.755,2.16),
        (1.72,.534,.753,2.11), (3.17,.515,.769,2.055), (4.38,.471,.830,2.005),
        (4.85,.442,.874,2.025), (5.19,.419,.954,1.974), (5.51,.382,1.037,1.908),
        (5.84,.337,1.110,1.802), (6.08,.295,1.172,1.712),
        (6.22,.263,1.234,1.628), (6.255,.193,1.286,1.564),
    ], n=24, power=3.55)
    loft("engine_cowl", [
        (-2.72,.125,1.79,1.958), (-2.45,.223,1.81,2.12), (-2.21,.310,1.84,2.54),
        (-2.06,.362,1.85,2.78), (-1.83,.409,1.86,2.90), (-1.43,.492,1.87,2.978),
        (-.88,.543,1.90,3.047), (-.21,.551,1.94,3.083), (.49,.510,1.98,3.088),
        (1.02,.455,2.04,3.085),
        (1.38,.396,2.08,3.02), (1.63,.346,2.17,2.89), (1.78,.211,2.24,2.66),
    ], n=20, power=2.9)
    loft("gearbox_cover", [
        (-.16,.11,2.86,3.025), (.18,.274,2.83,3.13), (.59,.358,2.84,3.207),
        (.96,.379,2.85,3.25), (1.23,.368,2.84,3.256),
        (1.46,.304,2.84,3.228), (1.67,.218,2.77,3.114), (1.79,.099,2.72,2.92),
    ], n=16, power=3.3)
    loft("engine_side_fairing", [
        (-1.63,.045,2.03,2.34), (-1.37,.124,1.99,2.59), (-.99,.174,1.94,2.71),
        (-.70,.187,1.93,2.72), (-.37,.170,1.98,2.71), (-.11,.108,2.04,2.63),
        (.10,.051,2.12,2.56),
    ], x=.401, n=14, power=3.12)
    # A painted outer shell, a bright mounting ring and a dark cavity give
    # the exhaust separate edges in silhouette and in aft three-quarter views.
    exhaust_at = [0,2.562,-2.14]
    lathe("exhaust_shroud", [(.315,-.102),(.345,-.062),(.372,.053),(.386,.165),
                            (.373,.311),(.333,.471),(.266,.589)],
          exhaust_at, "z", SKIN, seg=24)
    lathe("exhaust_collar", [(.276,-.140),(.309,-.141),(.329,-.116),(.341,-.066),(.341,-.019)],
          exhaust_at, "z", FLANGE, seg=22)
    lathe("exhaust_nozzle", [(.270,-.410),(.282,-.424),(.295,-.411),(.293,-.330),
                           (.282,-.226),(.278,-.126),(.292,-.087)],
          exhaust_at, "z", EXHAUST, seg=24)
    lathe("exhaust_shadow", [(0,.074),(.151,.049),(.222,-.095),(.252,-.258),(.270,-.410)],
          exhaust_at, "z", SEAL, seg=24)

    # Narrow louvres follow the curved rear shoulder, with a folded rim at the lower edge.
    for x,z,w in ((.350,-2.046,.072),(.391,-1.926,.076),(.433,-1.799,.076),(.471,-1.671,.070)):
        slot = dict(part="cowl_slot", box=[.071,.243,w], at=[x,2.704,z],
                    rot=[0,-16,11], mirror=True, mat=SEAL)
        parts.append(slot)
        box("cowl_slot_lip", [.034,.026,w], [x+.025,2.59,z], SKIN, True)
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
    bar("tail_bumper_bracket", [0,1.49,-6.30], [0,1.270,-6.552], .024, SKIN, False)
    bar("tail_bumper_shoe", [0,1.270,-6.552], [0,1.292,-6.932], .025, SKID, False)
    lathe("stabilizer_fairing", [(0,-.32),(.063,-.27),(.089,-.11),(.089,.12),(.052,.29),(0,.36)],
          [.192,1.59,-4.65], "z", SKIN, True, 12)

    # The fixed housing sits within the fin on one side and covers the opposite face.
    lathe("tail_gearbox", [(0,-.054),(.155,-.045),(.172,-.003),(.145,.054),
                          (.100,.108),(.076,.124),(0,.134)],
          [.065,3.17,-7.28], "x", STEEL, seg=18)
    lathe("tail_cast_cover", [(0,-.188),(.088,-.175),(.146,-.130),(.170,-.076),
                             (.143,-.036),(0,.009)],
          [0,3.17,-7.283], "x", SKIN, seg=18)
    nodes["rotor_tail"]["pos"] = [.194,3.17,-7.28]
    nodes["rotor_tail"]["parts"].append(dict(
        part="hub_cap", axis="x", seg=12, mat=FLANGE,
        lathe=[(.068,.107),(.067,.126),(.050,.138),(.033,.147),(0,.147)],
    ))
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
        (1.423,-5.94,-6.41,.108),(1.530,-5.535,-6.61,.134),(1.669,-5.434,-6.731,.153),
        (1.804,-5.651,-6.809,.128),(1.981,-5.925,-6.873,.112),
        (2.195,-6.150,-7.019,.098),(2.431,-6.387,-7.176,.088),(2.676,-6.614,-7.329,.081),
        (2.934,-6.835,-7.496,.076),(3.151,-7.014,-7.641,.071),
        (3.314,-7.152,-7.694,.055),(3.370,-7.229,-7.663,.033),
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
