"""Medical bay and hinged rear door for the game's Mi-8T."""
from mi8_body import SKIN, TRIM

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
    box("liner", [.015, .57, 3.77], [1.269, 1.53, 1.39], LINER, True)
    box("bay_light", [.18, .043, 1.11], [0, 3.113, 1.43], [184, 188, 165])

    for height in (1.51, 2.13):
        box("stretcher_canvas", [.535, .063, 1.91], [-.81, height, .78], [103, 138, 139])
        for x in (-1.097, -.521):
            bar("stretcher_rail", [x, height, -.351], [x, height, 1.91], .027, FRAME, seg=6)
        for z in (-.118, .957, 1.66):
            box("stretcher_strap", [.552, .023, .074], [-.81, height + .031, z], [151, 123, 67])
        for z in (.12, 1.49):
            bar("stretcher_bracket", [-1.23, height - .16, z], [-.607, height - .035, z],
                .034, FRAME, seg=6)

    spec["nodes"].append(dict(name="medical_ramp", parent="hull", pos=list(HINGE),
                              parts=[dict(part="hinge", axis="x", at=[0, 0, 0], mat=TRIM,
                                          cyl=dict(axis="x", r=.058, len=1.98, seg=10))]))


def fit_medical_tail(vehicle):
    from mpx.mesh import Mesh, merge

    hull = next(node for node in vehicle.nodes if node.name == "hull")
    ramp = next(node for node in vehicle.nodes if node.name == "medical_ramp")

    # Corresponding points on the cabin and the sloped opening, viewed from the rear.
    # x, height, z. The floor at the hinge continues straight into the bay.
    front = [(-.72,.89,-.46),(.72,.89,-.46),(1.13,1.13,-.46),(1.31,1.72,-.46),
             (1.31,2.553,-.46),(1.16,3.156,-.46),(.67,3.38,-.46),
             (-.67,3.38,-.46),(-1.16,3.156,-.46),(-1.31,2.553,-.46),
             (-1.31,1.72,-.46),(-1.13,1.13,-.46)]
    opening = [(-.85,1.16,-.56),(.85,1.16,-.56),(1.023,1.331,-.803),
               (1.095,1.726,-1.364),(1.105,2.19,-2.023),(.969,2.61,-2.62),
               (.773,2.78,-2.862),(-.773,2.78,-2.862),(-.969,2.61,-2.62),
               (-1.105,2.19,-2.023),(-1.095,1.726,-1.364),(-1.023,1.331,-.803)]
    middle = [((a[0]+b[0])*.515, (a[1]+b[1])*.5+.047, (a[2]+b[2])*.5)
              for a,b in zip(front,opening)]
    # Retain the rounded upper shoulder under the boom at the rear.
    for j in (5,6,7,8):
        x,y,z = middle[j]
        middle[j] = (x,y+.12,z-.16)
    inner = [(x*.937, y*.947+.104, z+.043) for x,y,z in opening]

    def mesh_from_quads(quads, materials, name):
        vertices, triangles, indices = [], [], []
        for quad, material in quads:
            i = len(vertices)
            vertices.extend(quad)
            triangles.extend(((i,i+1,i+2),(i,i+2,i+3)))
            indices.extend((material,material))
        return Mesh(vertices,triangles,indices,[0]*len(triangles),materials,[name])

    def ring_strip(a,b,material):
        return [((a[i],b[i],b[j],a[j]),material)
                for i in range(len(a)) for j in [(i+1)%len(a)]]

    hull.mesh = merge(hull.mesh, mesh_from_quads(
        ring_strip(front,middle,0)+ring_strip(middle,opening,0)+ring_strip(opening,inner,1),
        [SKIN,FRAME], "rear_frame"))

    # Two faces joined at the rim. A shallow bulge gives the closed door its
    # curved silhouette. Structural strips sit on the interior surface.
    panel = [(x*.923, y*.936+.125, z+.056) for x,y,z in opening]
    outer = [(x*.955, y*.968+.059, z-.04) for x,y,z in opening]

    def across(x,t,depth):
        return (x, 1.16+1.62*t+depth*.82, -.56-2.302*t+depth*.57)

    quads = ring_strip(panel,outer,1)
    def across_center(point):
        x,y,z = point
        return (-x,y,z)

    for i in range(1,6):
        a,b = panel[i],panel[i+1]
        quads.append(((a,b,across_center(b),across_center(a)),0))
        a,b = outer[i],outer[i+1]
        quads.append(((a,across_center(a),across_center(b),b),2))
    for k in range(12):
        t = .085 + .07*k
        width = .77 if t < .22 or t > .82 else .915
        quads.append((tuple(across(x,u,.145) for x,u in
                            [(-width,t),(width,t),(width,t+.011),(-width,t+.011)]),1))
    local_quads = [(tuple(tuple(v-p for v,p in zip(point,HINGE)) for point in quad),m)
                   for quad,m in quads]
    ramp.mesh = merge(ramp.mesh, mesh_from_quads(local_quads,[DECK,FRAME,SKIN],"ramp_skin"))
