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
        (GLASS, "glass", (102, 127, 141), .15, .02, .44),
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
        (5.18,.410,.969,1.901), (5.62,.354,1.075,1.809), (6.01,.296,1.153,1.665),
        (6.18,.263,1.220,1.557), (6.22,.184,1.282,1.509),
    ], n=24, power=3.35)
    loft("engine_cowl", [
        (-2.21,.246,1.78,2.43), (-1.86,.373,1.86,2.69), (-1.37,.482,1.91,2.94),
        (-.83,.527,1.94,3.04), (-.24,.550,1.97,3.19), (.48,.502,1.99,3.24),
        (1.02,.443,2.04,3.24), (1.29,.411,2.11,3.19), (1.52,.343,2.17,3.01),
        (1.72,.210,2.25,2.69),
    ], n=22, power=2.8)
    loft("engine_side_fairing", [
        (-1.64,.073,1.90,2.33), (-1.28,.17,1.86,2.58), (-.66,.196,1.84,2.68),
        (.13,.163,1.94,2.65), (.58,.076,2.08,2.50),
    ], x=.397, n=16, power=2.65)
    # Recessed mouth and worn metal surround on the aft end of the engine.
    lathe("exhaust_outer", [(.255,-.30),(.297,-.21),(.31,-.03),(.294,.14),(.278,.34)],
          [0,2.51,-1.98], "z", EXHAUST, seg=22)
    lathe("exhaust_return", [(0,.12),(.20,.05),(.224,-.22),(.255,-.30)],
          [0,2.51,-1.98], "z", SEAL, seg=22)
    box("cowl_grille_recess", [.029,.254,.366], [.578,2.36,-.76], SEAL, True)
    for z in (-.899,-.816,-.733,-.650):
        box("cowl_grille_vane", [.029,.209,.017], [.600,2.36,z], EXHAUST, True)
    loft("nose_optics_fairing", [
        (5.96,.237,1.187,1.552), (6.143,.238,1.205,1.563),
        (6.239,.212,1.246,1.525), (6.269,.174,1.266,1.496),
    ], n=18, power=4.2, smooth=0)
    box("nose_dark_panel", [.286,.166,.024], [0,1.392,6.268], SEAL)
    box("nose_panel_glass", [.114,.119,.021], [.048,1.396,6.278], GLASS)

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
    ((.506,2.006,1.225),(.312,2.730,1.450),(0,2.821,1.450)),
    ((.523,2.014,1.581),(.352,2.778,1.721),(0,2.865,1.721)),
    ((.508,1.992,3.278),(.344,2.794,3.024),(0,2.885,3.024)),
    ((.495,1.965,3.478),(.334,2.763,3.087),(0,2.851,3.087)),
    ((.464,1.912,4.811),(.288,2.514,4.184),(0,2.588,4.184)),
    ((.385,1.878,5.380),(.250,2.460,4.298),(0,2.504,4.298)),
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
        # Frame and seal share a boundary with the pane, with a slight recess
        # on the flat inner surface rather than glass laid over the outside.
        center = tuple(sum(p[k] for p in corners)/4 for k in range(3))
        frame = [tuple(a+(b-a)*inset for a,b in zip(p,center)) for p in corners]
        seal = [tuple(a+(b-a)*.065 for a,b in zip(p,center)) for p in frame]
        for j in range(4):
            k = (j+1)%4
            face((corners[j],corners[k],frame[k],frame[j]), reverse=reverse)
            face((frame[j],frame[k],seal[k],seal[j]), 2, reverse)
        face(seal, 1, reverse)

    for side in (-1,1):
        bands = [tuple((side*x,y,z) for x,y,z in row) for row in CANOPY]
        for i, (a,b) in enumerate(zip(bands,bands[1:])):
            foot, ridge, crown = a
            next_foot, next_ridge, next_crown = b
            corners = (foot,ridge,next_ridge,next_foot)
            if i in (1,3):
                cut_pane(corners, reverse=side < 0)
            elif i == 4:
                cut_pane(corners, .14, reverse=side < 0)
            else:
                face(corners, reverse=side < 0)
            roof = (ridge,crown,next_crown,next_ridge)
            if i in (1,3):
                cut_pane(roof, .22, reverse=side < 0)
            else:
                face(roof, reverse=side < 0)
            apron_a = (foot[0]*.936,foot[1]-.35,foot[2])
            apron_b = (next_foot[0]*.936,next_foot[1]-.35,next_foot[2])
            face((apron_a,foot,next_foot,apron_b), reverse=side < 0)

        foot, ridge, crown = bands[-1]
        cut_pane(((0,foot[1]+.016,foot[2]+.025),foot,ridge,crown), .082, side < 0)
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
