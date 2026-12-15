"""Visual shell for the transport variant, in the original Kuźnia model space."""
from dataclasses import replace
from math import dist


SKIN = "alpen_uh60_charcoal"
GLASS = "alpen_uh60_window"
TRIM = "alpen_gunmetal_worn"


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

    # Lower the passenger floor between two fixed frames. The cockpit stays raised.
    loft("cabin_belly", [(-1.14, 1.10, .145, 1.053, 4), (-.60, 1.18, .16, 1.03, 5),
                         (2.12, 1.18, .16, 1.03, 5)])
    loft("belly", [(2.03, 1.17, .49, 1.36, 5), (3.55, 1.18, .49, 1.36, 5)])
    loft("roof", [(-1.14, 1.09, .18, 2.66, 4), (-.7, 1.18, .22, 2.68, 4),
                  (3.55, 1.18, .22, 2.68, 4)])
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
    bar("door_front", [1.181, 1.15, 4.90], [1.181, 1.85, 4.90], .014)
    for x, z in [(.28, 6.53), (.65, 6.405)]:
        bar("nose_latch", [x, 1.38, z+.012], [x, 1.49, z+.026], .021)
    box("pilot_handle", [.055, .045, .18], [1.19, 1.68, 3.87], trim, True)
    box("door_seam", [.013, 1.47, .024], [1.181, 1.90, 3.61], trim, True)
    box("door_sill", [.015, .022, 1.22], [1.18, 1.165, 4.22], trim, True)
    bar("wiper", [.58, 1.857, 5.97], [.39, 2.29, 5.732], .014)
    bar("wiper_blade", [.46, 2.15, 5.81], [.28, 2.567, 5.55], .019)
    box("bulkhead", [2.28, 1.58, .08], [0, 1.84, 3.53], skin)
    box("dash", [1.76, .17, .40], [0, 1.762, 5.23], skin)
    box("seat_base", [.47, .45, .45], [.54, 1.56, 4.37], skin, True)
    parts.append(beveled_box_part((.53, .67, .125), bevel=.03, n=12, mat=trim,
                                  part="backrest", at=(.54, 2.09, 4.19), mirror=True))
    # Two facing rows against the ends of the bay. Keep the centre aisle clear.
    fabric = [111, 110, 82]
    for z, facing in [(-.695, 1), (1.87, -1)]:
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


def fit_cockpit(vehicle):
    """Wrap the pilot area with a continuous half-shell, mirrored at the centreline."""
    import numpy as np
    from mpx.mesh import Mesh, merge

    # Horizontal contours (height, X/Z pairs), from the centre of the nose aft.
    # Columns delimit the centre pane, windscreen, chin and pilot door respectively.
    rows = [
        (.88, (0, 5.11), (.16, 5.1), (.48, 5.02), (.68, 4.72), (.76, 3.65), (.76, 3.5)),
        (.94, (0, 5.89), (.24, 5.88), (.72, 5.61), (.96, 4.87), (1.03, 3.65), (1.03, 3.5)),
        (1.08, (0, 6.29), (.29, 6.26), (.78, 5.82), (1.14, 4.9), (1.15, 3.65), (1.15, 3.5)),
        (1.33, (0, 6.56), (.35, 6.53), (.85, 5.93), (1.18, 4.9), (1.18, 3.65), (1.18, 3.5)),
        (1.52, (0, 6.58), (.35, 6.55), (.88, 5.94), (1.18, 4.9), (1.18, 3.65), (1.18, 3.5)),
        (1.72, (0, 6.41), (.34, 6.38), (.91, 5.89), (1.18, 4.9), (1.18, 3.65), (1.18, 3.5)),
        (1.85, (0, 6.07), (.29, 6.05), (.98, 5.78), (1.18, 4.9), (1.18, 3.65), (1.18, 3.5)),
        (2.68, (0, 5.45), (.25, 5.43), (.96, 5.18), (1.12, 4.86), (1.16, 3.65), (1.16, 3.5)),
        (2.82, (0, 5.31), (.24, 5.29), (.92, 5.09), (1.03, 4.75), (1.08, 3.65), (1.08, 3.5)),
        (2.9, (0, 4.55), (.23, 4.54), (.78, 4.45), (.87, 4.3), (.92, 3.65), (.92, 3.5)),
    ]
    grid = np.array([[(x, y, z) for x, z in points] for y, *points in rows])
    vertices, triangles, materials, names, ids = [], [], [], [], []

    # Interpolate intermediate sections along the curved front. Keep the
    # joints to the flat glass and belly on the original straight edges.
    nose = []
    for i in range(6):
        nose.append(grid[i,:3])
        mid = (grid[i,:3]+grid[i+1,:3])*.5
        mid[:,2] += [0, .024, .023, .033, .027, .026][i]
        mid[:,0] += [0, .004, .011, .005, .004, .006][i]
        mid[0,0] = 0
        if i < 2:
            mid[2] = (grid[i,2]+grid[i+1,2])*.5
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

    def window(name, corners, radius, border=.06, mirror=True):
        # Rounded corners and a narrow gasket around a recessed single glass surface.
        a, b, c, d = corners
        normal = np.cross(b-a, d-a)
        normal /= np.linalg.norm(normal)

        def ring(margin, depth):
            result = []
            for u, v in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                for s, t in [(0, radius), (radius*.28, radius*.28), (radius, 0)][::1 if u == v else -1]:
                    x = u + (1-2*u)*(margin+s)
                    y = v + (1-2*v)*(margin+t)
                    result.append((1-y)*((1-x)*a+x*b) + y*((1-x)*d+x*c) - depth*normal)
            return result

        rim = ring(border, 0)
        pane = ring(border+.022, .018)
        for i in range(4):
            j = i*3
            # Follow the curved cheek on both vertical sides of the lower window.
            edge = [corners[i], corners[(i+1)%4]]
            if name == "chin_window" and i in (1, 3):
                edge = grid[2:7,3] if i == 1 else [row[2] for row in nose[4:]][::-1]
            start, end = rim[j+2], rim[(j+3)%12]
            mid = len(edge)//2
            for k in range(len(edge)-1):
                face("surround", [edge[k], edge[k+1], start if k < mid else end], mirror=mirror)
            face("surround", [edge[mid], end, start], mirror=mirror)
            for k in [j, j+1]:
                face("surround", [corners[i], rim[k+1], rim[k]], mirror=mirror)
        for i in range(12):
            face("gasket", [rim[i-1], rim[i], pane[i], pane[i-1]], TRIM, mirror)
        face(name, pane, GLASS, mirror)

    # Round off the shoulders while keeping a flatter centre below the windscreen.
    previous = None
    bulge = [0, .045, .081, .112, .123, .127, .131, .13, .12, .103, .08, .045, 0]
    for row, depth in zip(nose, bulge):
        a, b, c = row
        arc = [a] + [b + t*(c-b) + 4*t*(1-t)*depth*np.array([.78, 0, 1])
                     for t in (0, .25, .5, .75, 1)]
        if previous is not None:
            for j in range(len(arc)-1):
                face("nose_skin", [previous[j], previous[j+1], arc[j+1], arc[j]])
        previous = arc

    # Move the sloping front edge of the pilot window up to the windshield pillar.
    post = np.array([1.13, 1.85, 5.58])
    for i in range(len(rows)-1):
        for j in range(5):
            if (i < 6 and j < 2) or (2 <= i < 6 and j == 2):
                continue
            corners = [grid[i,j], grid[i,j+1], grid[i+1,j+1], grid[i+1,j]]
            if i == 6 and j == 0:
                a, b = grid[6,1], grid[7,1]
                window("centre", [a*[-1,1,1], a, b, b*[-1,1,1]], .03, .04, False)
            elif i == 6 and j == 2:
                face("pillar", [corners[0], post, corners[2], corners[3]])
                face("sill", [post, corners[0], corners[1]])
            elif i == 6 and j == 1:
                window("windscreen", corners, .026, .035)
            elif i == 6 and j == 3:
                window("pilot_window", [post, *corners[1:]], .094)
            elif i == 8 and j == 1:
                window("skylight", corners, .14)
            else:
                face("shell", corners)
    window("chin_window", [grid[2,2], grid[2,3], grid[6,3], grid[6,2]], .24)
    for i, sign in [(0, -1), (-1, 1)]:
        centre = np.array([0, grid[i,0,1], 3.5])
        for j in range(5):
            face("cap", [centre, grid[i,j], grid[i,j+1]][::sign])
    hull = next(n for n in vehicle.nodes if n.name == "hull")
    hull.mesh = merge(hull.mesh, Mesh(vertices, triangles, materials, ids, [SKIN, TRIM, GLASS], names))
