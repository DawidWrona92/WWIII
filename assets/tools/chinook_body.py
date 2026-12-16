"""CH-47C visual airframe, with +Z forward and the ramp in closed rest coordinates."""
from dataclasses import replace
from math import cos, dist, radians, sin

SKIN = "alpen_chinook_olive"
GLASS = "alpen_chinook_glass"
TRIM = "alpen_gunmetal_worn"
DECK = "alpen_chinook_deck"
RAMP_HINGE = (0, .93, -5.00)

# Half-section from the floor centerline to the crown of the cabin. The sixth
# and seventh intervals form the straight window belt above the sponsons.
SECTION = [
    (0, .93), (.97, .93), (1.22, .97), (1.37, 1.10), (1.44, 1.31),
    (1.45, 1.59), (1.45, 1.86), (1.45, 2.44), (1.43, 2.76),
    (1.36, 3.06), (1.20, 3.34), (.92, 3.52), (.55, 3.61), (0, 3.64),
]
REAR_Z = [-5.00, -5.00, -5.05, -5.26, -5.60, -6.00, -6.53, -7.08,
          -7.59, -7.79, -7.71, -7.46, -7.20, -7.08]
NOSE_REACH = [.19, .45, .90, 1.38, 1.76, 2.10, 2.13, 1.80, 1.48,
              1.16, .86, .64, .48, .42]
COCKPIT_ROOT = 5.57
ANGLES = [0, 2, 19, 34, 37, 53, 64, 67, 83, 88, 90]


def _nose(i, angle, side):
    x, y = SECTION[i]
    if i == 0:
        x = .72
    a = radians(angle)
    return (side*x*sin(a), y, COCKPIT_ROOT+NOSE_REACH[i]*cos(a))


def _rear(i, side):
    x, y = SECTION[i]
    return (side*x*(.94 if 3 <= i <= 8 else .97), y-.035*i/13, REAR_Z[i])


def shape_chinook(spec):
    from alpen_geometry import rounded_tube_lathe
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    for name, base, rgb, alpha, roughness in (
        (SKIN, "alpen_heli_skin_us", (106, 106, 84), 1.0, .83),
        (GLASS, "glass", (91, 116, 128), .54, .16),
        (DECK, "steel_painted", (92, 96, 95), 1.0, .84),
    ):
        source = get_material(base)
        surface = replace(surface_of(source), base_color=rgb, metallic=.04, roughness=roughness)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha, surface=surface)

    # The catalog's transport has no weapon capability. Drop inherited gun
    # meshes and their clips, and retain the flight and damage nodes.
    retained = {"hull", "rotor_front", "rotor_rear", "damage_smoke_puff"}
    spec["nodes"] = [node for node in spec["nodes"] if node["name"] in retained]
    for clip in ("turret_track", "fire_cannon", "fire_rocket"):
        spec["clips"].pop(clip, None)
    spec["fx"].pop("weapon_ballistics", None)
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}

    parts = next(node for node in spec["nodes"] if node["name"] == "hull")["parts"]
    parts.clear()

    def loft(name, stations, x=0, n=20, power=3.0):
        sections = [dict(z=z, a=w, y=(lo+hi)/2, b=(hi-lo)/2, p=power)
                    for z, w, lo, hi in stations]
        parts.append(dict(part=name, loft=dict(sections=sections, n=n, subdiv=1),
                          at=[x, 0, 0], mirror=bool(x), mat=SKIN))

    def lathe(name, profile, position, axis, material, pair=False, seg=18):
        parts.append(dict(part=name, lathe=profile, axis=axis, at=position,
                          mat=material, mirror=pair, seg=seg))

    def bar(name, start, end, radius, material=TRIM, pair=True):
        for side in ((-1, 1) if pair else (1,)):
            a = (side * start[0], *start[1:])
            b = (side * end[0], *end[1:])
            parts.append(dict(part=name, mat=material,
                              at=[(p+q)/2 for p, q in zip(a, b)],
                              aim=[q-p for p, q in zip(a, b)],
                              cyl=dict(axis="z", r=radius, len=dist(a, b), seg=8)))

    def box(name, size, pos, material, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=material, mirror=pair))

    loft("fuel_sponsons", [
        (-6.89, .07, 1.14, 1.38), (-6.49, .30, .94, 1.60), (-5.85, .43, .83, 1.74),
        (-4.65, .49, .83, 1.82), (3.40, .49, .83, 1.82), (4.38, .44, .85, 1.78),
        (4.88, .33, .91, 1.71), (5.16, .09, 1.09, 1.51),
    ], x=1.42, power=2.7)
    loft("forward_pylon", [
        (2.78, .35, 3.48, 3.66), (3.63, .56, 3.52, 4.12), (4.38, .71, 3.47, 4.52),
        (4.88, .72, 3.35, 4.56), (5.53, .69, 3.25, 4.52), (5.90, .57, 3.22, 4.30),
        (6.12, .13, 3.22, 3.84),
    ])
    loft("rear_pylon", [
        (-7.79, .29, 3.15, 4.78), (-7.64, .53, 3.06, 5.26), (-7.36, .63, 3.08, 5.46),
        (-6.65, .69, 3.13, 5.50), (-6.06, .65, 3.24, 5.40), (-5.60, .59, 3.35, 5.14),
        (-5.04, .53, 3.49, 4.42), (-4.38, .34, 3.49, 3.83), (-3.82, .15, 3.52, 3.67),
    ], n=24)
    lathe("forward_mast", [(.25, 0), (.24, .12), (.14, .14), (.14, .28)],
          [0, 4.44, 4.95], "y", TRIM)
    lathe("rear_mast", [(.25, 0), (.24, .12), (.14, .14), (.14, .28)],
          [0, 5.36, -6.55], "y", TRIM)

    # Open metal exhaust rings sit just beyond the painted nacelles.
    lathe("engine_cowl", [(.38, -.91), (.43, -.60), (.48, .1), (.47, .54),
                           (.37, .82), (.24, .99), (0, .99)],
          [1.32, 3.48, -5.70], "z", SKIN, True, 24)
    lathe("exhaust_lip", [(.28, -.99), (.282, -1.28), (.32, -1.29),
                          (.36, -1.23), (.38, -.88)],
          [1.32, 3.48, -5.70], "z", "steel", True, 24)
    lathe("exhaust_depth", [(0, -.77), (.24, -.82), (.28, -1.01)],
          [1.32, 3.48, -5.70], "z", "tyre", True, 24)

    for name, z, radius, x in (("front", 5.13, .315, 1.34), ("aft", -5.57, .365, 1.64)):
        bar(name+"_strut", [x-.28, 1.02, z-.12], [x, radius, z], .07)
        bar(name+"_brace", [x-.38, .96, z+.37], [x, radius+.08, z], .033)
        for offset in ((-.105, .105) if name == "front" else (0,)):
            pos = [x+offset, radius, z]
            lathe(name+"_tyre", rounded_tube_lathe(radius, .19, cap_bevel=.045),
                  pos, "x", "tyre", True, 18)
            lathe(name+"_hub", rounded_tube_lathe(radius*.57, .199, cap_bevel=.018),
                  pos, "x", TRIM, True, 14)

    box("cargo_floor", [2.46, .10, 10.51], [0, 1.01, .22], DECK)
    box("cabin_bulkhead", [2.45, 2.20, .09], [0, 2.12, 4.79], DECK)
    for x in (-.87, .87):
        box("floor_track", [.045, .023, 9.82], [x, 1.067, -.03], TRIM)
    box("cockpit_console", [1.67, .23, .43], [0, 2.31, 6.56], TRIM)
    box("crew_seat", [.47, .16, .49], [.65, 1.83, 5.93], DECK, True)
    box("crew_back", [.47, .57, .14], [.65, 2.11, 5.70], DECK, True)
    lathe("crew_helmet", [(0, 0), (.11, .018), (.158, .098), (.145, .207), (.08, .256), (0, .265)],
          [.65, 2.51, 5.96], "y", [119, 113, 83], True, 10)
    box("crew_torso", [.37, .48, .24], [.65, 2.29, 5.96], [88, 88, 60], True)
    for z in (-3.9, -2.12, -.18, 1.76, 3.6):
        box("folding_bench", [.35, .065, 1.57], [1.00, 1.48, z], [105, 88, 61], True)
        bar("bench_support", [1.2, 1.47, z], [.88, 1.10, z], .032)
    a = _nose(7, 18, 1)
    b = _nose(9, 24, 1)
    bar("windscreen_wiper", [a[0], a[1]+.016, a[2]+.025],
        [b[0]+.025, b[1]-.016, b[2]+.062], .014)
    box("right_door_step", [.39, .075, .84], [-1.34, .94, 4.82], TRIM)
    box("ramp_hinge", [2.38, .093, .12], [0, .96, -5.01], TRIM)
    lathe("nose_lamp", [(0, 0), (.091, 0), (.106, .028), (.092, .072), (0, .076)],
          [.42, 1.24, 7.07], "z", "lamp_glass", True, 12)

    spec["nodes"].append(dict(name="cargo_ramp", parent="hull", pos=list(RAMP_HINGE), parts=[]))


class Shell:
    """Small quad builder with explicit winding and material assignment."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []
        self.vertex_indices = {}

    def _index(self, vertex):
        key = tuple(round(value, 6) for value in vertex)
        if key not in self.vertex_indices:
            self.vertex_indices[key] = len(self.vertices)
            self.vertices.append(vertex)
        return self.vertex_indices[key]

    def face(self, corners, material=0, flip=False):
        i, j, k, *last = [self._index(p) for p in (reversed(corners) if flip else corners)]
        self.faces.append((i, j, k))
        self.materials.append(material)
        if last:
            self.faces.append((i, k, last[0]))
            self.materials.append(material)

    def mesh(self, name):
        from mpx.mesh import Mesh

        return Mesh(self.vertices, self.faces, self.materials, [0]*len(self.faces),
                    [SKIN, GLASS, TRIM, DECK], [name])


def _cabin():
    body = Shell()
    # Windows are actual cutouts. The ring around each pane rejoins the
    # surrounding side panel at its rectangle, with no glass on top of metal.
    for side in (-1, 1):
        def nose(i, j):
            return _nose(i, ANGLES[j], side)

        for i in range(len(SECTION)-1):
            for j in range(len(ANGLES)-1):
                windscreen = i in (7, 8, 9) and j in (1, 2, 4, 5, 7)
                side_pane = i in (6, 7, 8, 9) and j == 8
                chin_pane = i in (4, 5) and j in (5, 6, 7)
                material = int(windscreen or side_pane or chin_pane)
                # Centerline strips, corner posts and a rib at the windshield base.
                body.face((nose(i,j+1), nose(i,j), nose(i+1,j), nose(i+1,j+1)),
                          material, flip=side > 0)

        def at(i, z):
            x, y = SECTION[i]
            return (side*x, y, z)

        def aft(i):
            return _rear(i, side)

        for i in range(1, len(SECTION)-1):
            z = -4.96
            if i != 6:
                body.face((at(i,z), at(i,COCKPIT_ROOT), at(i+1,COCKPIT_ROOT), at(i+1,z)),
                          flip=side > 0)
                body.face((aft(i),at(i,z),at(i+1,z),aft(i+1)), flip=side > 0)
            else:
                body.face((aft(i),at(i,z),at(i+1,z),aft(i+1)), flip=side > 0)
                windows = [-4.02, -2.51, -.51, 1.49, 3.46]
                if side < 0:
                    windows = [-3.63, -1.61, .65, 2.83, 4.82]
                bounds = [z, *[(a+b)/2 for a,b in zip(windows,windows[1:])], COCKPIT_ROOT]
                for left, center, right in zip(bounds, windows, bounds[1:]):
                    _porthole(body, side, left, center, right, center == 4.82)
        body.face((at(0,-5),at(0,COCKPIT_ROOT),at(1,COCKPIT_ROOT),at(1,-5)),
                  flip=side > 0)
        for j in range(len(ANGLES)-1):
            body.face((at(0,COCKPIT_ROOT), nose(0,j), nose(0,j+1)), flip=side > 0)

        # Rounded header spanning the opening under the rear pylon.
        for i in range(9, len(SECTION)-1):
            a, b = aft(i), aft(i+1)
            center_a = (0, a[1], a[2]-.07)
            center_b = (0, b[1], b[2]-(.07 if b[0] else 0))
            corners = (a,center_a,center_b,b) if b[0] else (a,center_a,b)
            body.face(corners, flip=side < 0)

        # The visible return on the cut edge hides the joint with the inner lining.
        for i in range(1, 9):
            a, b = aft(i), aft(i+1)
            inner_a = (a[0]*.967, a[1]+.020, a[2]+.071)
            inner_b = (b[0]*.967, b[1]+.020, b[2]+.071)
            body.face((a,b,inner_b,inner_a), 3, flip=side > 0)
        a = aft(9)
        body.face(((0,a[1],a[2]-.07),a,(a[0]*.967,a[1]-.053,a[2]+.071),
                   (0,a[1]-.053,a[2]+.021)), 3, flip=side < 0)
    shell = body.mesh("cabin_shell")
    # Same cutouts inside the cargo compartment, with a thin inner skin
    # turned towards the center aisle. Porthole glass remains single layer.
    from mpx.mesh import Mesh, merge

    vertices = shell.vertices.copy()
    vertices[:, 0] *= .974
    vertices[:, 1] = 2.25 + .975*(vertices[:, 1]-2.25)
    vertices[:, 2] += .041
    lining = shell.triangles[(shell.tri_material == 0) & (shell.vertices[shell.triangles, 2].max(axis=1) <= COCKPIT_ROOT)]
    lining_mesh = Mesh(vertices, lining[:, ::-1], [0]*len(lining), [0]*len(lining), [DECK], ["liner"])
    ribs = Shell()
    for z in (-4.55, -3.42, -1.63, .49, 2.46):
        for side in (-1, 1):
            bands = [[(side*x*.953, 2.25+.942*(y-2.25), z+width)
                      for x,y in SECTION[2:]] for width in (-.043, .043)]
            for a,b,c,d in zip(bands[0], bands[1], bands[1][1:], bands[0][1:]):
                ribs.face((a,b,c,d), 3, flip=side < 0)
    return merge(shell, lining_mesh, ribs.mesh("cabin_ribs")), _ramp()


def _porthole(body, side, left, center, right, door):
    def point(j, ring):
        angle = radians(22.5*j)
        c, s = cos(angle), sin(angle)
        if ring == 0:
            extend = right - center if c >= 0 else center - left
            square = max(abs(c), abs(s))
            return (side*1.45, 2.15+.29*s/square, center+extend*c/square)
        radius = [.232, .206, .192][ring-1]
        height = radius * (1.16 if door else 1.0)
        return (side*[1.45, 1.453, 1.429][ring-1], 2.15+height*s, center+radius*c)

    for i in range(16):
        for ring in range(3):
            body.face((point(i,ring),point(i+1,ring),point(i+1,ring+1),point(i,ring+1)),
                      2 if ring else 0, flip=side > 0)
        body.face(((side*1.429,2.15,center), point(i,3), point(i+1,3)),
                  1, flip=side > 0)


def _ramp():
    panel = Shell()
    for side in (-1, 1):
        outside, inside = [], []
        for i in range(1, 10):
            x, y, z = _rear(i, side)
            x -= side*.026
            z += .031
            # A shallow transverse crown in the outer panel with a planar deck inside.
            crown = .068*sin((i-1)/8*3.14159)
            outside.append([(x,y,z), (x*.52,y-crown*.74,z-.029),
                            (0,y-crown,z-(.07 if i == 9 else .039))])
            inside.append([(x*.97,.98+(-z-5)*.753,z+.036), (0,.98+(-z-5)*.753,z+.036)])
        for i in range(8):
            lower, upper = outside[i:i+2]
            for j in range(2):
                panel.face((lower[j],lower[j+1],upper[j+1],upper[j]), flip=side < 0)
            a,b = inside[i:i+2]
            panel.face((a[0],a[1],b[1],b[0]), 3, flip=side > 0)
            panel.face((lower[0],upper[0],b[0],a[0]), 2, flip=side < 0)
        for i in (0,-1):
            outer, inner = outside[i], inside[i]
            panel.face((outer[0],inner[0],inner[1],outer[-1]), 2, flip=(side > 0) == (i == 0))
    for k in range(10):
        z = -5.20 - k*.243
        y = 1.030 + (-z-5)*.753
        w = 1.05 if k == 0 else 1.15
        panel.face(((-w,y,z),(w,y,z),(w,y+.019,z-.024),(-w,y+.019,z-.024)), 2)
    mesh = panel.mesh("rear_ramp")
    mesh.vertices[:] -= RAMP_HINGE
    return mesh


def fit_chinook(vehicle):
    from mpx.mesh import merge

    hull = next(node for node in vehicle.nodes if node.name == "hull")
    ramp = next(node for node in vehicle.nodes if node.name == "cargo_ramp")
    shell, ramp.mesh = _cabin()
    hull.mesh = merge(hull.mesh, shell)
