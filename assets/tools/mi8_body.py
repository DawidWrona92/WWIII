"""Visual shell of the game's Mi-8T in Kuźnia model space (+Z forward)."""
from dataclasses import replace
from math import cos, dist, radians, sin

SKIN = "alpen_mi8_skin"
GLASS = "alpen_mi8_glass"
TRIM = "alpen_gunmetal_worn"
DARK = "tyre"
RED = [183, 47, 39]


def shape_mi8(spec):
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    for name, base, rgb, alpha, rough in [
        (SKIN, "alpen_heli_skin_su", (163, 153, 114), 1., .78),
        (GLASS, "glass", (102, 127, 139), .44, .14),
    ]:
        source = get_material(base)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha,
                          surface=replace(surface_of(source), base_color=rgb,
                                          metallic=.07, roughness=rough))
    medical = spec["id"] == "su_mi8_med"
    # Use the same unarmed airframe for both variants.
    transport_nodes = {"hull", "rotor_main", "rotor_tail", "damage_smoke_puff"}
    spec["nodes"] = [node for node in spec["nodes"] if node["name"] in transport_nodes]
    spec["fx"].pop("weapon_ballistics", None)
    for clip in ("turret_track", "fire_cannon", "fire_rocket"):
        spec["clips"].pop(clip, None)

    nodes = {n["name"]: n for n in spec["nodes"]}
    parts = nodes["hull"]["parts"]
    parts.clear()

    # The generic axle pass would duplicate the three wheel stations.
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}

    def loft(name, stations, x=0, n=16, power=3.5):
        # z, half-width, lower and upper silhouette
        sections = [dict(z=z, a=w, b=(hi-lo)/2, y=(hi+lo)/2, p=power)
                    for z, w, lo, hi in stations]
        parts.append(dict(part=name, loft=dict(sections=sections, n=n),
                          at=[x, 0, 0], mirror=bool(x), mat=SKIN))

    def box(name, size, pos, mat=SKIN, pair=False):
        parts.append(dict(part=name, box=size, at=pos, mat=mat, mirror=pair))

    def bar(name, a, b, r, mat=TRIM, pair=False, seg=8):
        for side in ([1, -1] if pair else [1]):
            scale = (side, 1, 1)
            parts.append(dict(part=name, mat=mat,
                              at=[s*(u+v)/2 for s, u, v in zip(scale, a, b)],
                              aim=[s*(v-u) for s, u, v in zip(scale, a, b)],
                              cyl=dict(axis="z", r=r, len=dist(a, b), seg=seg)))

    # The rear clamshell curves up into the high, tapered boom.
    if not medical:
        loft("aft", [(-2.97,.23,2.69,3.24),(-2.77,.57,2.12,3.32),
                     (-2.43,.88,1.58,3.37),(-1.92,1.11,1.19,3.38),
                     (-1.29,1.27,.97,3.38),(-.56,1.321,.89,3.38),(-.415,1.293,.896,3.37)], power=2.65)
    loft("boom", [(-9.92,.18,2.83,3.37),(-9.29,.31,2.79,3.46),
                  (-6.5,.433,2.78,3.68),(-3.2,.573,2.73,3.91),
                  (-1.67,.67,2.66,4.0),(-.77,.73,2.71,3.96)], power=2.15)
    parts.append(dict(part="fin", rot=[-90,0,0], mat=SKIN, loft=dict(n=12, sections=[
        dict(z=h,y=c,a=w,b=d,p=2.4) for h,c,d,w in [
            (2.84,9.45,.38,.16),(3.17,9.62,.52,.264),(3.5,9.91,.54,.24),
            (4.72,10.72,.38,.155),(4.97,10.77,.31,.141),(5.07,10.8,.185,.092)]])))
    parts.append(dict(part="plane", at=[0,3.21,-8.17], mat=SKIN,
                      wing=dict(naca="0012",chord=.86,span=1.54,taper=.69,n=8,segments=2,sym=True)))
    bar("tail_mount",[-.18,4.9,-10.65],[.46,4.9,-10.65],.153,TRIM,seg=12)
    bar("skid",[.146,2.88,-8.33],[0,1.88,-9.12],.031,TRIM,True)
    bar("skid_leg",[0,2.93,-9.23],[0,1.88,-9.12],.041)
    bar("foot",[0,1.94,-8.99],[0,1.85,-9.34],.035)
    for z in [-6,-4.47]:
        bar("aerial",[0,3.56,z],[0,4.19,z-.24],.031)
    tail = nodes["rotor_tail"]["parts"]
    tail[:] = [tail[0]]
    for degree in (12,132,252):
        a = radians(degree)
        for y,span,width,mat in [(.21,.32,.107,TRIM),(1.095,1.45,.248,[97,106,108]),
                                 (1.885,.13,.245,RED)]:
            tail.append(dict(part="blade",box=[.044,span,width],mat=mat,rot=[degree,0,0],
                             at=[0,y*cos(a),y*sin(a)]))

    loft("cowls", [(1.37,.461,3.13,4.06),(2.9,.525,3.09,4.079),
                   (4.4,.475,3.16,4.01),(4.99,.391,3.24,3.947)],x=.52,power=2.27)
    for x in [-.52,.52]:
        parts.append(dict(part="lip",axis="z",at=[x,3.607,4.98],mat=SKIN,seg=16,
                          lathe=[(.38,-.08),(.394,.08),(.342,.19),(.285,.18),(.269,.04)]))
    bar("intake",[.52,3.607,4.97],[.52,3.607,5.04],.29,DARK,True,16)
    bar("roundel",[.52,3.607,5.02],[.52,3.607,5.10],.09,TRIM,True)
    bar("upper",[0,4.07,2.92],[0,4.07,3.22],.26,SKIN,seg=12)
    bar("throat",[0,4.07,3.21],[0,4.07,3.24],.19,DARK,seg=12)
    for s in (-1,1):
        parts.append(dict(part="rim",axis="z",aim=[s,0,-.28],at=[s*1.25,3.713,2.63],
                          mat=[107,103,84],seg=16,lathe=[(.32,-.24),(.349,.17),(.29,.17),(.278,.05)]))
    bar("exhaust",[1.236,3.713,2.63],[1.323,3.713,2.61],.302,DARK,True,16)
    bar("mast",[0,4.21,2.2],[0,4.79,2.2],.155,TRIM,seg=12)
    for h in [4.42,4.57]:
        bar("collar",[0,h,2.2],[0,h+.071,2.2],.304,TRIM,seg=12)
    for z in [-.17,-.01,.15,.31]:
        bar("vent",[1.301,3.56,z],[1.268,3.86,z-.11],.019,TRIM,True,6)

    # Tanks with rolled ends, two attachment bands, and tripod undercarriage.
    for s in (-1,1):
        parts.append(dict(part="tank",axis="z",at=[s*1.351,1.235,2.032],mat=SKIN,seg=16,
                          lathe=[(.092,-1.815),(.248,-1.719),(.331,-1.57),(.36,-1.34),
                                 (.36,1.34),(.326,1.58),(.24,1.723),(.085,1.81)]))
    for z in [.957,3.08]:
        bar("band",[1.351,1.235,z],[1.351,1.235,z+.047],.369,TRIM,True,16)
    for z,x,r,w in [(.83,1.985,.439,.163),(5.51,.155,.312,.122)]:
        parts.append(dict(part="tyre",axis="x",at=[x,r,z],mat=DARK,mirror=True,seg=16,
                          lathe=[(.74*r,-w),(.92*r,-w),(r,-w*.53),(r,w*.53),(.92*r,w),(.74*r,w)]))
        bar("hub",[x-w-.009,r,z],[x+w+.009,r,z],r*.557,SKIN,True,12)
        bar("cap",[x+w,r,z],[x+w+.046,r,z],r*.301,TRIM,True,10)
    for anchor in [[1.273,2.755,1.627],[1.01,1.04,2.2],[1.01,1.19,.166]]:
        bar("leg",anchor,[1.812,.439,.83],.061,TRIM,True)
    bar("piston",[1.36,2.58,1.566],[1.655,1.271,1.138],.098,SKIN,True)
    bar("nose_leg",[0,1.13,5.54],[0,.31,5.51],.092)
    bar("brace",[.287,.97,5.02],[0,.498,5.51],.042,TRIM,True)
    bar("axle",[-.198,.312,5.51],[.198,.312,5.51],.074)
    for z in [4.22,5.37]:
        bar("door",[1.313,1.37,z],[1.313,2.784,z],.019,TRIM,True,6)
        bar("step_leg",[1.07,1.24,z],[1.394,.827,z],.036,TRIM,True)
    bar("step",[1.394,.827,4.176],[1.394,.827,5.41],.045,TRIM,True)
    box("handle",[.083,.048,.207],[1.338,1.862,5.119],TRIM,True)
    for y in [1.36,2.775]:
        bar("door_track",[1.308,y,4.21],[1.308,y,5.385],.021,TRIM,True,6)
    bar("door_rail",[1.297,2.857,3.18],[1.297,2.857,5.431],.028,TRIM,True,6)
    bar("wiper",[.061,2.073,7.651],[.437,2.583,7.226],.015,TRIM,True,5)
    bar("wiper_blade",[.16,2.209,7.558],[.543,2.727,7.052],.017,TRIM,True,5)
    if medical:
        from mi8_med_body import add_medical_parts
        add_medical_parts(spec, box, bar)
    else:
        seam = [(0,.906,-.538),(0,.961,-1.299),(0,1.175,-1.925),
                (0,1.566,-2.445),(0,2.12,-2.786),(0,2.724,-2.993)]
        for a,b in zip(seam,seam[1:]):
            bar("clamshell",a,b,.024,TRIM,seg=6)
        for y,z in [(1.74,-.98),(2.65,-1.29)]:
            box("hinge",[.092,.083,.234],[1.208,y,z],TRIM,True)
        box("floor",[2.12,.074,6.13],[0,1.195,2.845],TRIM)
        box("bench",[.461,.149,4.59],[.839,1.54,1.966],TRIM,True)
    box("panel",[1.46,.234,.265],[0,1.922,6.927],TRIM)
    box("back",[.531,.916,.102],[.524,1.955,5.846],DARK,True)
    for name,y,z,r,h,mat in [("suit",1.58,6.16,.237,.66,[77,79,56]),
                             ("face",2.21,6.204,.131,.224,[172,123,83]),
                             ("visor",2.347,6.269,.142,.094,DARK),
                             ("helmet",2.354,6.16,.174,.196,[175,166,135])]:
        parts.append(dict(part=name,axis="y",at=[.524,y,z],mirror=True,mat=mat,seg=10,
                          lathe=[(.77*r,0),(r,.25*h),(r,.7*h),(.624*r,h)]))
    bar("arms",[.736,2.094,6.11],[.704,1.928,6.577],.087,[77,79,56],True)
    bar("arms",[.329,2.094,6.11],[.369,1.928,6.577],.087,[77,79,56],True)


def fit_cabin(vehicle):
    """Continuous nose, paired window belts and a curved roof in hull coordinates."""
    from mpx.mesh import Mesh, merge

    hull = next(n for n in vehicle.nodes if n.name == "hull")
    points, faces, materials = [], [], []

    def quad(a,b,c,d,material=0):
        if s < 0:
            b,d = d,b
        i = len(points)
        points.extend((a,b,c,d))
        faces.extend(((i,i+1,i+2),(i,i+2,i+3)))
        materials.extend((material,material))

    # Height, transverse radius and forward reach from the cockpit bulkhead.
    rings = [(.89,.71,.24),(.958,.978,1.121),(1.112,1.145,1.817),
             (1.24,1.192,2.007),(1.316,1.228,2.081),(1.65,1.282,2.279),
             (1.711,1.293,2.289),(1.99,1.31,2.23),(2.071,1.31,2.154),
             (2.559,1.31,1.849),(2.877,1.249,1.551),(2.946,1.224,1.486),
             (3.156,1.158,1.222),(3.30,.951,.701),(3.38,.67,.193)]
    angles = [0,1.54,14,26,29,44,55,59,76,87,90]
    for s in (-1,1):
        def nose(i,j):
            y,x,d = rings[i]
            # Splay the windscreen posts and curve the lower glazing inward.
            angle = angles[j]
            if j in (2,3,4,5,6,7):
                angle += min(5, max(0, 8-i)*1.25) - max(0, min(3,i-8))*1.1
            a = radians(angle)
            return (s*x*sin(a),y,5.48+d*cos(a))

        for i in range(len(rings)-1):
            for j in range(len(angles)-1):
                glass = (i in (8,9) and j not in (0,3,6,9)) or (
                    i in (4,6) and j in (1,2,4,5))
                quad(nose(i,j),nose(i,j+1),nose(i+1,j+1),nose(i+1,j),int(glass))
            if i < 9 and i not in (7,8):
                x,y,z = nose(i,-1)
                u,v,_ = nose(i+1,-1)
                quad((x,y,z),(x,y,-.49),(u,v,-.49),(u,v,z))

        # A square-to-circle strip joins each porthole to the next without
        # covering the transparent pane. Corners are sampled at 45 degrees.
        for k in range(6):
            center = 5.48-(k+.5)*.995
            def pane(j,ring):
                a = radians(-22.5*j)
                c,t = cos(a),sin(a)
                if ring == 0:
                    m = max(abs(c),abs(t))
                    return (s*1.31,2.2745+.2845*t/m,center+.4975*c/m)
                r = [0,.246,.222,.202][ring]
                return (s*[0,1.31,1.333,1.289][ring],2.2745+r*t,center+r*c)
            for j in range(16):
                for band in range(3):
                    quad(pane(j,band),pane(j+1,band),pane(j+1,band+1),pane(j,band+1),
                         2 if band == 2 else 0)
            for j in range(1,15,2):
                quad(pane(0,3),pane(j,3),pane(j+1,3),pane(j+2,3),1)

        for i in [0,-1]:
            y,x,_ = rings[i]
            if i == 0:
                quad((0,y,-.49),(s*x,y,-.49),(s*x,y,5.48),(0,y,5.48))
            for j in range(len(angles)-1):
                k = len(points)
                points.extend(((0,y,5.48),nose(i,j),nose(i,j+1)))
                faces.append((k,k+1,k+2) if (s>0) == (i==-1) else (k,k+2,k+1))
                materials.append(0)

    hull.mesh = merge(hull.mesh, Mesh(points,faces,materials,[0]*len(faces),
                                      [SKIN,GLASS,TRIM],["greenhouse"]))

    hull.mesh = merge(hull.mesh, _upper_cabin(rings[9:]))


def _upper_cabin(cockpit_rings):
    """Continuous skin from the window belt to the rounded gearbox roof."""
    from mpx.mesh import Mesh

    # Start on the cockpit silhouette and merge into the boom behind the cabin.
    # Each section runs from one window belt across the roof to the other.
    cockpit = [(x,y) for y,x,_ in cockpit_rings]
    cockpit += [(.49,3.38),(.34,3.38),(.23,3.38),(.13,3.38),(0,3.38)]
    shoulder = [(1.31,2.559),(1.31,2.877),(1.309,2.946),(1.307,3.156),
                (1.304,3.355),(1.300,3.535),(1.277,3.80),(1.217,4.025),
                (1.062,4.235),(.724,4.36),(0,4.39)]
    intake = [(1.31,2.559),(1.302,2.877),(1.285,2.946),(1.182,3.156),
              (1.094,3.265),(.958,3.36),(.754,3.428),(.586,3.46),
              (.418,3.49),(.22,3.50),(0,3.50)]
    forward_transition = [(1.31,2.559),(1.307,2.877),(1.302,2.946),(1.265,3.156),
                          (1.22,3.35),(1.161,3.52),(1.077,3.723),(.954,3.926),
                          (.82,4.072),(.57,4.22),(0,4.26)]
    rear_transition = [(1.31,2.559),(1.309,2.85),(1.306,2.945),(1.303,3.155),
                       (1.298,3.352),(1.288,3.531),(1.243,3.769),(1.166,3.967),
                       (.985,4.135),(.646,4.241),(0,4.267)]
    rear = [(1.178,2.873),(1.174,2.987),(1.167,3.077),(1.136,3.216),
            (1.074,3.349),(.977,3.485),(.843,3.594),(.701,3.708),
            (.551,3.80),(.351,3.866),(0,3.892)]
    boom = [(.42,3.02),(.45,3.067),(.464,3.115),(.48,3.16),(.485,3.215),
            (.48,3.27),(.455,3.335),(.405,3.404),(.311,3.512),(.177,3.585),(0,3.614)]
    sections = [(5.48,cockpit),(4.36,intake),(3.36,intake),(3.02,forward_transition),
                (2.53,shoulder),(.08,shoulder),(-.49,rear_transition),(-1.045,rear),(-1.8,boom)]

    vertices, triangles = [], []
    for z, section in sections:
        vertices.extend((x,y,z) for x,y in section)
        vertices.extend((-x,y,z) for x,y in reversed(section[:-1]))
    width = 2*len(shoulder)-1
    for ring in range(len(sections)-1):
        for i in range(width-1):
            a = ring*width+i
            b = a+width
            triangles.extend(((a,b,b+1),(a,b+1,a+1)))
    count = len(triangles)
    return Mesh(vertices,triangles,[0]*count,[0]*count,[SKIN],["upper_cabin"])
