"""OH-58A scout airframe in Kuźnia model space, with +Z towards the nose."""
from dataclasses import replace
from math import copysign, cos, dist, pi, radians, sin

SKIN = "alpen_kiowa_olive"
GLASS = "alpen_kiowa_glass"
CHIN_GLASS = "alpen_kiowa_chin_glass"
STEEL = "alpen_kiowa_steel"
EXHAUST = "alpen_kiowa_exhaust"
RUNNER = "alpen_kiowa_skid"
BLADE = "alpen_kiowa_rotor"
SEAL = "tyre"
ROOF = "alpen_kiowa_antiglare"
TAIL_PIVOT = (-.168, 1.878, -5.43)
STABILIZER_HALF_SPAN = (6*.3048 + 5.2*.0254)/2
FIN_TIP_HEIGHT = 8*.3048 + 1.5*.0254
# Lower the forward cabin on the standard skids.
# kiowa_wear.gdshader applies the inverse offset for the paint atlas.
CABIN_DROP = .32

# Half-section of the cabin, from the floor centerline to the roof crown.
CABIN = [
    (0,.675), (.388,.674), (.573,.708), (.680,.776), (.745,.878),
    (.776,1.05), (.781,1.274), (.779,1.487), (.752,1.787), (.727,2.025),
    (.672,2.184), (.553,2.291), (.371,2.328), (0,2.344),
]
NOSE_ROOT = 2.64
MAIN_ROTOR_Z = 1.10
# TM 55-1520-228-10, figure 2-5 item 4: 9 ft 7 in. to reservoir tops on standard skids.
STANDARD_HUB_TOP = 9*.3048 + 7*.0254
# The game model favors the mast proportions visible in photographs of 68-16687 and 69-16112.
MAIN_ROTOR_Y = STANDARD_HUB_TOP + .21 - .085
MAST_SEAT_Y = 2.413
# TM 55-1520-228-10, figure 2-5 item 16: 8 ft 10.1 in. from nose to mast.
NOSE_TIP_Z = MAIN_ROTOR_Z + 8*.3048 + 10.1*.0254
NOSE_DEPTH = [.27,.43,.65,.922,1.096,NOSE_TIP_Z-NOSE_ROOT,1.085,.697,
              .501,.304,.200,.091,.068,.053]
NOSE_RAKE = [0,0,.019,.027,.039,0,.024,.009,-.038,-.064,-.092,-.088,-.076,-.073]
NOSE_CAMBER = [0,0,.008,.015,.013,-.012,-.027,-.035,.010,.038,.057,.048,.029,0]
NOSE_ANGLES = [0, 1.20, 15, 24, 35, 46, 57, 68, 77, 80.4, 83, 90]


def boom_crown(z):
    # A straight run from the aft cabin shoulder to the tail gearbox.
    return 1.955 + .016*(z+5.25)


def shape_kiowa(spec):
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    for name, base, rgb, rough, metallic, alpha in (
        (SKIN, "alpen_heli_skin_us", (105, 107, 86), .80, .075, 1.0),
        (GLASS, "glass", (129, 152, 163), .15, .02, .44),
        (CHIN_GLASS, "glass", (93, 112, 121), .22, .02, .59),
        (STEEL, "alpen_gunmetal_worn", (134, 133, 119), .52, .55, 1.0),
        (EXHAUST, "alpen_gunmetal_worn", (125, 102, 79), .57, .60, 1.0),
        (RUNNER, "alpen_gunmetal_worn", (74, 77, 65), .67, .30, 1.0),
        (BLADE, "steel_painted", (46, 49, 44), .82, .15, 1.0),
        (ROOF, "steel_painted", (64, 66, 54), .86, .04, 1.0),
    ):
        source = get_material(base)
        surface = replace(surface_of(source), base_color=rgb, roughness=rough, metallic=metallic)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha, surface=surface)

    # The catalog's scout carries no weapons. The legacy visuals came from
    # a shared helicopter recipe and had no matching capability in the game.
    retained = {"hull", "rotor_main", "rotor_tail", "damage_smoke_puff"}
    spec["nodes"] = [node for node in spec["nodes"] if node["name"] in retained]
    for clip in ("turret_track", "fire_cannon", "fire_rocket"):
        spec["clips"].pop(clip, None)
    spec["fx"].pop("weapon_ballistics", None)
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}

    nodes = {node["name"]: node for node in spec["nodes"]}
    parts = nodes["hull"]["parts"]
    stabilizer = next(part for part in parts if part["part"] == "stabilizer")
    stabilizer["at"] = [0,1.865,-3.50]
    stabilizer["wing"].update(span=STABILIZER_HALF_SPAN, chord=.58, taper=.72, sweep_deg=5)
    parts[:] = [stabilizer]
    stabilizer["mat"] = SKIN

    def loft(name, stations, x=0, n=18, power=3.0, material=SKIN, smooth=1, on_cabin=False):
        drop = CABIN_DROP if on_cabin else 0
        sections = [dict(z=z, a=w, y=(lo+hi)/2-drop, b=(hi-lo)/2, p=power)
                    for z,w,lo,hi in stations]
        parts.append(dict(part=name, loft=dict(sections=sections, n=n, subdiv=smooth),
                          at=[x,0,0], mirror=bool(x), mat=material))

    def lathe(name, profile, position, axis, material, pair=False, seg=16, tilt=None):
        part = dict(part=name, lathe=profile, axis=axis, at=position,
                    mat=material, mirror=pair, seg=seg)
        if tilt is not None:
            part["rot"] = tilt
        parts.append(part)

    def bar(name, start, end, radius, material=STEEL, pair=False):
        for side in (-1, 1) if pair else (1,):
            a = (side*start[0], *start[1:])
            b = (side*end[0], *end[1:])
            parts.append(dict(part=name, mat=material,
                              at=[(p+q)/2 for p,q in zip(a,b)], aim=[q-p for p,q in zip(a,b)],
                              cyl=dict(axis="z", r=radius, len=dist(a,b), seg=8)))

    def box(name, size, pos, material, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=material, mirror=pair))

    # The low forward fairing forms the sill below the engine inlet.
    loft("transmission_fairing", [
        (.89,.367,2.204,2.474), (1.14,.466,2.196,2.496), (1.63,.515,2.201,2.529),
        (2.03,.453,2.209,2.513), (2.31,.351,2.215,2.472),
        (2.455,.250,2.229,2.419), (2.560,.106,2.253,2.363),
    ], n=18, power=3.12, on_cabin=True)
    # Level engine housing with a long rear fairing and a short front shoulder.
    loft("powerplant_cowling", [
        (-1.90,.109,1.960,2.039), (-1.61,.205,1.961,2.117),
        (-1.34,.293,1.966,2.229), (-1.035,.356,1.973,2.349),
        (-.745,.405,1.980,2.406), (-.39,.440,1.982,2.430),
        (.14,.453,1.982,2.442), (.47,.449,1.978,2.438),
        (.71,.420,1.974,2.416), (.88,.390,1.967,2.365),
        (1.03,.348,1.963,2.225), (1.17,.264,1.958,2.144),
    ], n=24, power=3.12)
    loft("intake_shrouds", [
        (-.340,.053,2.130,2.264), (-.170,.104,2.127,2.302),
        (.165,.120,2.129,2.316), (.467,.115,2.130,2.312),
        (.644,.084,2.138,2.284), (.731,.050,2.152,2.249),
    ], x=.347, n=14, power=2.75)
    box("cowl_vent_rim", [.026,.136,.452], [.454,2.212,.105], SKIN, True)
    box("cowl_vent_recess", [.020,.096,.399], [.463,2.212,.105], SEAL, True)
    for z in (-.032,.034,.100,.166,.232):
        box("cowl_vent_vane", [.014,.096,.018], [.475,2.212,z], ROOF, True)
    for z,x in ((-1.016,.350),(-.929,.368),(-.842,.383)):
        box("aft_cowl_slots", [.018,.089,.023], [x,2.188,z], SEAL, True)

    # Exterior stacks have steel seats, heat-tinted rims and dark interiors.
    exhaust_at = [.262,2.649-CABIN_DROP,-.533]
    exhaust_tilt = [-29,0,0]
    lathe("exhaust_mount", [(.085,-.073),(.126,-.035),(.127,.002),(.118,.031),(.096,.042)],
          exhaust_at, "y", STEEL, True, 18, exhaust_tilt)
    lathe("exhaust_stack", [(.094,.012),(.100,.042),(.103,.078),(.104,.108),(.097,.116),(.087,.116)],
          exhaust_at, "y", EXHAUST, True, 18, exhaust_tilt)
    lathe("exhaust_interior", [(.087,.116),(.079,.084),(.061,.041),(0,.024)],
          exhaust_at, "y", SEAL, True, 18, exhaust_tilt)

    # The curved two-tube undercarriage follows the height of the actual belly.
    loft("skid_runners", [
        (-.62,.032,.019,.084), (-.41,.054,.006,.117), (.79,.055,.003,.114),
        (2.47,.056,.003,.114), (2.90,.055,.022,.132), (3.15,.049,.090,.193),
        (3.31,.037,.199,.279),
    ], x=.900, n=14, power=2.15, material=RUNNER)
    for z in (.24,2.214):
        bar("cross_tube", [0,.710-CABIN_DROP,z], [.435,.691-CABIN_DROP,z], .048, RUNNER, True)
        bar("cross_tube_shoulder", [.435,.691-CABIN_DROP,z], [.666,.337,z], .047, RUNNER, True)
        bar("cross_tube_leg", [.666,.337,z], [.859,.212,z+.014], .046, RUNNER, True)
        bar("skid_mount", [.859,.212,z+.014], [.902,.100,z+.024], .045, STEEL, True)
    for z in (.24,2.22):
        box("skid_shoe", [.102,.030,.37], [.900,.026,z], STEEL, True)

    # The upper cover follows the same line as the shell from root to gearbox.
    loft("boom_cover", [(z,w,boom_crown(z)-.027,boom_crown(z)+h)
                       for z,w,h in [(-5.36,.026,.004),(-5.19,.046,.017),(-4.27,.055,.021),
                                     (-3.30,.068,.024),(-2.39,.081,.027),(-1.88,.089,.027),
                                     (-1.64,.077,.022),(-1.44,.047,.009)]],
         n=12, power=2.80)
    bar("boom_bumper", [0,1.701,-5.43], [0,1.384,-5.648], .018, RUNNER)
    bar("boom_bumper_tip", [0,1.384,-5.648], [0,1.354,-5.860], .018, RUNNER)
    loft("tail_gearbox_shoulder", [
        (-5.751,.028,1.824,1.907),(-5.641,.072,1.793,1.945),
        (-5.457,.105,1.772,1.968),(-5.273,.099,1.787,1.975),(-5.105,.069,1.824,1.967),
    ], n=16, power=2.86)
    lathe("tail_gearbox_skin", [(0,-.153),(.073,-.147),(.109,-.106),(.112,-.047),
                               (.083,.004),(0,.026)],
          [0,TAIL_PIVOT[1],TAIL_PIVOT[2]], "x", SKIN, seg=16)
    lathe("tail_gearbox_rim", [(0,-.179),(.065,-.178),(.073,-.159),(.080,-.122)],
          [0,TAIL_PIVOT[1],TAIL_PIVOT[2]], "x", STEEL, seg=16)
    lathe("rear_position_light", [(0,-.036),(.026,-.036),(.033,-.027),(.032,.009),(0,.021)],
          [0,1.864,-5.751], "z", "lamp_glass", seg=12)
    for side,color in ((-1,[147,48,38]),(1,[57,119,72])):
        lathe("stabilizer_position_light", [(0,-.017),(.023,-.010),(.023,.007),(0,.017)],
              [side*(STABILIZER_HALF_SPAN-.015),1.868,-3.656], "x", color, seg=10)
    bar("roof_aerial", [0,2.402-CABIN_DROP,2.511], [0,2.658-CABIN_DROP,2.67], .018, RUNNER)
    bar("tail_aerial", [0,boom_crown(-3.90)+.012,-3.90], [0,2.066,-4.29], .010, RUNNER)

    nodes["rotor_tail"]["pos"] = list(TAIL_PIVOT)
    nodes["rotor_tail"]["parts"].append(dict(part="hub_cap", axis="x", seg=12, mat=STEEL,
        lathe=[(0,-.16),(.034,-.159),(.065,-.135),(.067,-.109)]))
    nodes["rotor_main"]["pos"] = [0,MAIN_ROTOR_Y,MAIN_ROTOR_Z]
    lathe("mast_base", [(0,-.036),(.139,-.036),(.139,.010),(.121,.024),(.065,.031),(0,.031)],
          [0,MAST_SEAT_Y,MAIN_ROTOR_Z], "y", RUNNER)
    mast_height = MAIN_ROTOR_Y - MAST_SEAT_Y
    lathe("mast_shaft", [(0,.010),(.060,.010),(.061,.039),(.047,.054),
                         (.047,mast_height-.113),(.064,mast_height-.080),
                         (.064,mast_height),(0,mast_height)],
          [0,MAST_SEAT_Y,MAIN_ROTOR_Z], "y", STEEL)
    lathe("mast_collar", [(.052,0),(.092,0),(.102,.019),(.086,.042),(.050,.042)],
          [0,MAST_SEAT_Y+.22,MAIN_ROTOR_Z], "y", RUNNER)
    bar("main_hub_link", [.079,MAST_SEAT_Y+.242,MAIN_ROTOR_Z+.040],
        [.104,MAIN_ROTOR_Y-.018,MAIN_ROTOR_Z+.048], .011, STEEL, True)
    for rotor in ("rotor_main", "rotor_tail"):
        for part in nodes[rotor]["parts"]:
            if part["part"] in ("rotor_blade","tr_blade"):
                part["mat"] = BLADE
            elif part["part"] in ("rotor_hub","tr_hub"):
                part["mat"] = STEEL
            if part["part"] == "rotor_hub":
                part["at"] = [0,0,0]
                part["lathe"] = [(0,-.037),(.091,-.037),(.125,-.008),(.149,.015),
                                 (.155,.042),(.127,.058),(.070,.065),(.064,.085),(0,.085)]
            elif part["part"] in ("rotor_blade","rotor_tip"):
                part["at"][1] = .057

    loft("instrument_shroud", [
        (2.68,.481,1.288,1.469), (2.83,.507,1.258,1.474),
        (3.018,.474,1.237,1.441), (3.106,.330,1.237,1.376),
    ], n=16, power=4.0, material=ROOF, smooth=0, on_cabin=True)
    cabin_details_start = len(parts)
    box("cabin_floor", [1.124,.079,2.74], [0,1.042,1.64], ROOF)
    box("rear_bench_pad", [1.174,.158,.509], [0,1.203,1.10], [89,90,68])
    box("rear_bench_back", [1.165,.418,.113], [0,1.419,.866], [84,83,65])
    box("pilot_seat_pad", [.421,.139,.427], [.360,1.272,2.154], [83,84,66], True)
    box("pilot_seat_back", [.440,.461,.117], [.360,1.466,1.970], [80,81,62], True)
    box("crew_suit", [.362,.350,.239], [.360,1.474,2.146], [93,91,67], True)
    lathe("crew_helmet", [(0,0),(.107,.020),(.135,.075),(.130,.185),(.085,.226),(0,.243)],
          [.360,1.645,2.187], "y", [143,136,102], True, 12)
    box("crew_visor", [.167,.079,.047], [.361,1.769,2.283], SEAL, True)
    bar("crew_sleeve", [.492,1.523,2.162], [.469,1.398,2.491], .044, [92,89,63], True)
    bar("crew_sleeve", [.229,1.513,2.177], [.267,1.386,2.475], .045, [92,89,63], True)
    for z in (.834,1.953):
        bar("door_handle", [.788,1.411,z-.049], [.788,1.417,z+.048], .015, STEEL, True)
    for part in parts[cabin_details_start:]:
        part["at"][1] -= CABIN_DROP


class PanelMesh:
    """Indexed panels share normals along the curved outer skin."""
    palette = [SKIN, GLASS, SEAL, ROOF, CHIN_GLASS]

    def __init__(self):
        self.vertices = []
        self.vertex_ids = {}
        self.triangles = []
        self.materials = []

    def face(self, corners, material=0, flip=False):
        points = list(reversed(corners)) if flip else corners
        indices = []
        for point in points:
            key = tuple(round(v,6) for v in point)
            if key not in self.vertex_ids:
                self.vertex_ids[key] = len(self.vertices)
                self.vertices.append(point)
            indices.append(self.vertex_ids[key])
        for i in range(1,len(indices)-1):
            self.triangles.append((indices[0],indices[i],indices[i+1]))
            self.materials.append(material)

    def glazed_corner(self, corners, corner, material, flip):
        # Split the outer corner off the pane, keeping its edge on the shell.
        pivot = corners[corner]
        previous = corners[corner-1]
        following = corners[(corner+1)%4]
        cut_a = tuple(a+(b-a)*.64 for a,b in zip(pivot,previous))
        cut_b = tuple(a+(b-a)*.64 for a,b in zip(pivot,following))
        self.face((cut_a,pivot,cut_b),flip=flip)
        pane = [cut_b]
        pane.extend(corners[(corner+i)%4] for i in range(1,4))
        pane.append(cut_a)
        self.face(pane,material,flip)

    def mesh(self, name):
        from mpx.mesh import Mesh

        return Mesh(self.vertices, self.triangles, self.materials,
                    [0]*len(self.triangles), self.palette, [name])


def _cabin_shell():
    body = PanelMesh()
    root = .60
    # Aft doors, front doors, and the structural posts between them.
    stations = [root,.732,1.675,1.814,2.529,NOSE_ROOT]
    # Keep the shoulder high and allow the underside to rise into the taper.
    aft_stations = [(root,.781,.674-CABIN_DROP,2.344-CABIN_DROP),
        (.30,.774,.362,2.029),(-.11,.718,.433,2.029),(-.49,.632,.574,2.025),
        (-.87,.516,.793,2.023),(-1.19,.409,1.077,2.022),(-1.43,.317,1.336,2.019)]
    aft_stations.extend((z,width,low,boom_crown(z)) for z,width,low in [
        (-1.68,.272,1.502),(-1.98,.239,1.560),(-2.46,.211,1.601),(-3.29,.174,1.672),
        (-4.17,.141,1.747),(-5.02,.111,1.794),(-5.46,.098,1.809),(-5.64,.077,1.824),
    ])

    for side in (-1,1):
        def wall(i, z):
            x,y = CABIN[i]
            if z == NOSE_ROOT:
                z += NOSE_RAKE[i]
            return (side*x,y-CABIN_DROP,z)

        def nose(i, j):
            x,y = CABIN[i]
            if i == 0:
                x = .259
            if j == len(NOSE_ANGLES)-1:
                return (side*x,y-CABIN_DROP,NOSE_ROOT+NOSE_RAKE[i])
            angle = NOSE_ANGLES[j]
            if j in (8,9,10) and i >= 10:
                angle -= {8: 3.8, 9: 2.4, 10: 1.1}[j] * (1.45 if i == 11 else 1.0)
            a = radians(angle)
            c = cos(a)
            # A broad, crowned nose below a steeper and narrower windscreen.
            projection = c**(.78 if i <= 6 else .98)
            return (side*x*sin(a),y-CABIN_DROP+NOSE_CAMBER[i]*c,
                    NOSE_ROOT+NOSE_RAKE[i]+NOSE_DEPTH[i]*projection)

        def aft(i, station):
            z,width,low,high = station
            x,y = CABIN[i]
            return (side*x*width/.781, low+(y-.674)*(high-low)/1.67, z)

        for i in range(len(CABIN)-1):
            for j in range(len(NOSE_ANGLES)-1):
                windshield = 7 <= i <= 10
                chin = 3 <= i <= 4 and 3 <= j <= 7
                outer_seal = windshield and j in (0,9)
                material = 4 if chin else 1 if windshield and 1 <= j <= 8 else 2 if outer_seal else 0
                corners = (nose(i,j+1),nose(i,j),nose(i+1,j),nose(i+1,j+1))
                if chin and j in (3,7):
                    corner = (1 if j == 3 else 0) if i == 3 else (2 if j == 3 else 3)
                    body.glazed_corner(corners,corner,material,flip=side > 0)
                elif windshield and i == 10 and j == 8:
                    body.glazed_corner(corners,3,material,flip=side > 0)
                else:
                    body.face(corners,material,flip=side > 0)

            if i in (7,8,9):
                # The windows replace the whole band across each door. Splitting
                # at the band corners keeps the panes flush with the sloped wall.
                if i == 7:
                    for k,(a,b) in enumerate(zip(stations,stations[1:])):
                        if k in (1,3):
                            _door_glass(body, side, a, b, k == 1)
                        else:
                            for j in (7,8,9):
                                body.face((wall(j,b),wall(j,a),wall(j+1,a),wall(j+1,b)),flip=side < 0)
            else:
                for a,b in zip(stations,stations[1:]):
                    body.face((wall(i,b),wall(i,a),wall(i+1,a),wall(i+1,b)),flip=side < 0)
            for a,b in zip(aft_stations,aft_stations[1:]):
                body.face((aft(i,a),aft(i,b),aft(i+1,b),aft(i+1,a)),flip=side < 0)

        for j in range(len(NOSE_ANGLES)-1):
            body.face(((0,CABIN[0][1]-CABIN_DROP,NOSE_ROOT),nose(0,j),nose(0,j+1)),flip=side > 0)
        for i in range(len(CABIN)-1):
            a,b = aft(i,aft_stations[-1]),aft(i+1,aft_stations[-1])
            body.face(((0,1.875,a[2]),a,b),flip=side > 0)
    return body.mesh("kiowa_cabin")


def _door_glass(body, side, rear, front, wide):
    # Follow the same three vertical sections as the surrounding wall.
    lower_x, lower_y = CABIN[7]
    top_x, top_y = CABIN[10]
    center = (rear+front)/2
    reaches = (front-rear)/2
    outside = [
        (lower_x,lower_y,front),(lower_x,lower_y,center),(lower_x,lower_y,rear),
        (*CABIN[8],rear),(*CABIN[9],rear),(top_x,top_y,rear),
        (top_x,top_y,center),(top_x,top_y,front),(*CABIN[9],front),(*CABIN[8],front),
    ]
    rim_profile = [
        (1.546,.72 if wide else .59),(1.538,0),(1.556,-.83),
        (1.727,-.92),(1.939,-.92),(2.081,-.76),
        (2.100,0),(2.090,.80),(1.939,.90),(1.743,.87 if wide else .74),
    ]

    def width_at(y):
        for (x0,y0),(x1,y1) in zip(CABIN[7:10],CABIN[8:11]):
            if y <= y1:
                return x0+(x1-x0)*(y-y0)/(y1-y0)
        return top_x

    rim = [(width_at(y)+.004,y,center+t*reaches) for y,t in rim_profile]

    def reflect(row):
        return [(side*x,y-CABIN_DROP,z) for x,y,z in row]

    outer = reflect(outside)
    frame = reflect(rim)
    inner = reflect([(x-.009,1.820+(y-1.820)*.956,center+(z-center)*.951) for x,y,z in rim])
    for i in range(len(frame)):
        j = (i+1)%len(frame)
        body.face((outer[i],outer[j],frame[j],frame[i]),flip=side < 0)
        body.face((frame[i],frame[j],inner[j],inner[i]),2,flip=side < 0)
        body.face(((side*.741,1.820-CABIN_DROP,center),inner[i],inner[j]),1,flip=side < 0)


def _engine_intake():
    intake = PanelMesh()
    intake.palette = [SKIN, SEAL]
    # Each ring runs around the same rounded opening. The front rim sweeps back
    # at the sides, exposing the recess ahead of the mast in the side elevation.
    rings = []
    segments = 28
    for z, half_width, mid_y, half_height, sweep in [
        (.61,.414,2.241,.180,.032),
        (.88,.392,2.270,.149,.061),
        (1.28,.393,2.287,.139,.140),
        (1.475,.375,2.285,.129,.234),
        (1.514,.366,2.285,.120,.232),
        (1.497,.350,2.285,.105,.224),
        (1.359,.323,2.285,.090,.182),
        (1.178,.271,2.289,.071,.109),
    ]:
        ring = []
        for i in range(segments):
            angle = 2*pi*i/segments
            x, y = cos(angle), sin(angle)
            ring.append((half_width*copysign(abs(x)**.79,x),
                         mid_y+half_height*copysign(abs(y)**.84,y),
                         z-sweep*x*x+.025*y))
        rings.append(ring)

    for k,(rear,front) in enumerate(zip(rings,rings[1:])):
        material = int(k >= len(rings)-3)
        for i in range(segments):
            j = (i+1)%segments
            intake.face((rear[i],rear[j],front[j],front[i]),material)
    for i in range(segments):
        intake.face(((0,2.289,1.15),rings[-1][i],rings[-1][(i+1)%segments]),1)
    return intake.mesh("engine_intake")


def _tail_fin():
    from mpx.mesh import Mesh

    # The A model uses both a swept upper fin and a ventral fin below the hub.
    stations = [
        (1.249,-5.554,-5.749,.022),(1.296,-5.509,-5.788,.040),
        (1.463,-5.391,-5.729,.052),(1.677,-5.275,-5.641,.073),
        (1.847,-5.228,-5.615,.091),(1.948,-5.255,-5.637,.083),
        (2.074,-5.315,-5.665,.068),(2.259,-5.414,-5.724,.061),
        (2.425,-5.509,-5.772,.050),(FIN_TIP_HEIGHT,-5.548,-5.763,.040),
    ]
    n = 14
    vertices, faces = [], []
    for y,front,rear,width in stations:
        for i in range(n):
            angle = 2*pi*i/n
            vertices.append((width*sin(angle),y,(front+rear)/2+(front-rear)/2*cos(angle)))
    for k in range(len(stations)-1):
        for i in range(n):
            a,b = k*n+i,k*n+(i+1)%n
            faces.extend(((a,b+n,a+n),(a,b,b+n)))
    last = (len(stations)-1)*n
    for i in range(1,n-1):
        faces.extend(((0,i+1,i),(last,last+i,last+i+1)))
    count = len(faces)
    return Mesh(vertices,faces,[0]*count,[0]*count,[SKIN],["kiowa_fin"])


def fit_kiowa(vehicle):
    from mpx.mesh import merge

    hull = next(node for node in vehicle.nodes if node.name == "hull")
    hull.mesh = merge(hull.mesh, _cabin_shell(), _engine_intake(), _tail_fin())
