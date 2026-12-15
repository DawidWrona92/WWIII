"""Visual shell of the game's Mi-24D in Kuźnia model space (+Z forward)."""
from dataclasses import replace
from math import cos, dist, radians, sin

SKIN = "alpen_mi24_skin"
GLASS = "alpen_mi24_glass"
TRIM = "alpen_gunmetal_worn"
DARK = "tyre"
RED = [183, 47, 39]


def shape_mi24(spec):
    from forge_env import _make_ramp_from_rgb
    from mpx.materials import get_material, register_material, surface_of

    for name, base, rgb, alpha, rough in [
        (SKIN, "alpen_heli_skin_su", (158, 154, 119), 1., .78),
        (GLASS, "glass", (102, 127, 139), .44, .14),
    ]:
        source = get_material(base)
        register_material(name, _make_ramp_from_rgb(rgb), fn=source.fn, alpha=alpha,
                          surface=replace(surface_of(source), base_color=rgb,
                                          metallic=.07, roughness=rough))
    nodes = {n["name"]: n for n in spec["nodes"]}
    parts = nodes["hull"]["parts"]
    replace_parts = {"fuselage", "gunner_bubble", "pilot_bubble", "engine_nacelle",
                     "tail_fin", "stabilizer", "nose_strut", "main_strut"}
    parts[:] = [p for p in parts if p["part"] not in replace_parts]
    for axle in spec["axles"]:
        axle["wheel"] = {"style": "none"}
    for part in parts:
        if part["part"] in ("main_wheel", "nose_wheel"):
            part.update(mat=DARK, seg=16)
        if part["mat"] == "alpen_heli_skin_su":
            part["mat"] = SKIN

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

    loft("boom", [(-9.78,.13,2.38,2.67), (-9.41,.295,2.23,2.86),
                  (-8.38,.36,2.12,2.92), (-6,.48,1.88,2.98),
                  (-3.75,.65,1.55,3.10), (-2.53,.85,1.24,3.19),
                  (-1.68,1.04,.83,3.22), (-1.26,1.1,.71,3.23),
                  (-.65,1.12,.69,3.23)], power=2.45)
    loft("belly", [(-1.16,1.06,.72,1.82), (-.68,1.12,.69,1.86),
                   (3.47,1.12,.69,1.86), (3.70,1.075,.69,2.50),
                   (4.11,1.01,.71,2.77), (4.85,.915,.73,2.55),
                   (5.48,.838,.76,2.30), (5.78,.803,.78,2.18),
                   (6.14,.79,.8,1.95), (6.96,.71,.87,1.69),
                   (7.23,.668,.93,1.67), (7.44,.558,1.00,1.62),
                   (7.59,.396,1.08,1.54), (7.64,.204,1.19,1.42)], power=3.25)
    # Asymmetric lower silhouette under the two seats. Fixed, purely cosmetic.
    loft("chin_cheek", [(5.61,.12,.76,1.14),(5.95,.275,.55,1.22),
                       (6.34,.318,.53,1.28),(6.68,.275,.63,1.24),
                       (6.86,.13,.86,1.19)], x=.323,n=12,power=2.55)
    parts.append(dict(part="belly_blister", at=[.275,.524,6.34], axis="y", seg=12,
                      lathe=[(.149,-.237),(.222,-.2),(.232,.02),(.198,.11)], mat=TRIM))
    parts.append(dict(part="lower_fairing", at=[-.29,.54,6.34], axis="y", seg=12,
                      lathe=[(.13,-.107),(.212,-.053),(.228,.035),(.19,.109)], mat=SKIN))
    loft("roof", [(-1.11,1.01,2.38,3.18), (-.56,1.09,2.38,3.23),
                  (3.41,1.09,2.38,3.26), (3.77,1.025,2.28,3.21),
                  (4.01,.85,2.34,3.13), (4.18,.72,2.41,3.02)], n=10)
    # Window belt between the roof and the lower cabin.
    box("end_wall", [2.07,.96,.32], [0,2.1,3.71])
    # Four small recessed panes per side, with a solid belt above and below.
    box("sill", [.128,.486,4.27], [1.046,1.723,1.485], SKIN, True)
    box("lintel", [.128,1.152,4.27], [1.046,2.852,1.485], SKIN, True)
    edge = -.65
    for z in [.49,1.31,2.21,3.01]:
        left = z-.157
        box("post", [.128,.31,left-edge], [1.046,2.121,(left+edge)/2], SKIN, True)
        edge = z+.157
        box("window", [.022,.33,.33], [1.069,2.121,z], GLASS, True)
        for h in [1.977,2.265]:
            box("beading", [.027,.023,.315], [1.09,h,z], TRIM, True)
    box("door_post", [.128,.31,3.62-edge], [1.046,2.121,(edge+3.62)/2], SKIN, True)
    for z in [1.77,3.36]:
        box("door_edge", [.024,1.72,.026], [1.112,1.77,z], TRIM, True)
    box("grip", [.076,.048,.215], [1.13,1.63,3.135], TRIM, True)
    box("step", [.23,.061,1.24], [1.08,.72,2.64], TRIM, True)
    # Deep seats and panels visible through the two canopies.
    for z, h in [(4.35,2.39),(5.97,1.86)]:
        box("seat_back", [.56,.624,.115], [0,h+.25,z], TRIM)
        box("headrest", [.36,.24,.14], [0,h+.62,z], DARK)
        box("seat", [.55,.102,.48], [0,h,z+.19], DARK)
        box("dash", [.85,.466,.22], [0,h-.065,z+.84], TRIM)
        # Static crew, merged into the existing hull, in seat-local coordinates.
        for label, offset, profile, colour in [
            ("jacket", .295, [(.196,.02),(.25,.41),(.204,.49),(.086,.552)], [78,84,66]),
            ("face", .36, [(.078,.49),(.127,.587),(.124,.71)], [169,121,88]),
            ("helmet", .325, [(.163,.618),(.17,.715),(.122,.795),(.05,.83)], [167,163,138]),
            ("visor", .414, [(.127,.611),(.135,.688),(.129,.728)], DARK),
        ]:
            parts.append(dict(part=label, at=[0,h,z+offset], axis="y", seg=8,
                              lathe=profile, mat=colour))
        bar("earpiece", [.138,h+.63,z+.31], [.18,h+.63,z+.31], .082, TRIM, True, 6)
        bar("sleeve", [.193,h+.414,z+.305], [.254,h+.17,z+.545], .085, [78,84,66], True)
        bar("strap", [.14,h+.49,z+.407], [.098,h+.17,z+.53], .029, DARK, True, 5)
    bar("windshield_wiper", [.32,1.658,7.30], [-.269,1.729,7.277], .015, seg=5)
    bar("rear_wiper", [.269,2.69,5.765], [-.239,2.749,5.732], .014, seg=5)
    # Broad, single domed cowling falling away behind the mast.
    loft("spine", [(-3.16,.33,2.94,3.17), (-2.03,.72,2.75,3.33),
                   (-1.49,.92,2.65,3.60), (-.80,1.092,2.63,3.92),
                   (.27,1.111,2.62,4.095), (1.54,1.111,2.64,4.12),
                   (2.12,1.111,2.66,4.08),(2.62,1.111,2.68,3.96),
                   (3.43,1.111,2.76,3.84),(3.62,1.11,2.78,3.78),
                   (3.96,.707,2.91,3.39)], power=4.2)
    loft("nacelles", [(1.74,.547,2.87,4.01), (2.58,.557,2.893,4.0),
                      (3.19,.535,2.94,3.96), (3.89,.486,3.01,3.954),
                      (4.11,.448,3.07,3.904)], x=.507, n=16, power=2.27)
    for x in [-.507,.507]:
        parts.append(dict(part="intake", at=[x,3.49,4.09], axis="z", seg=16, mat=SKIN,
                          lathe=[(.44,-.12),(.462,.042),(.438,.119),(.396,.153),(.382,.073)]))
        parts.append(dict(part="intake_core", at=[x,3.49,4.14], axis="z", seg=16,
                          lathe=[(.356,0),(.368,.11),(.343,.20),(.244,.306),(.103,.355)],
                          mat=[142,157,145]))
    for i in range(4):
        bar("cooling_louvre", [1.11,3.26+i*.062,-.63], [1.11,3.26+i*.062,-.29], .019, TRIM, True, 5)
    bar("inlet", [.507,3.49,4.08], [.507,3.49,4.186], .4, DARK, True, 16)
    for side in (-1, 1):
        parts.append(dict(part="outlet_rim", at=[side*1.174,3.44,2.21],
                          aim=[side*.982,0,-.19], axis="z", seg=16, mat=[93,88,78],
                          lathe=[(.471,-.185),(.466,.099),(.46,.129),(.423,.129),(.411,.018)]))
    bar("outlet", [1.175,3.44,2.21], [1.214,3.44,2.202], .42, DARK, True, 16)
    for z in [2.12,3.16]:
        bar("step_mount", [.914,.973,z], [1.098,.718,z], .038, TRIM, True, 6)
    bar("mast_base", [0,3.86,1.55], [0,4.065,1.55], .37, SKIN, seg=12)
    bar("mast_ring", [0,4.03,1.55], [0,4.12,1.55], .278, TRIM, seg=12)
    bar("mast_link", [.31,3.89,1.41], [.245,4.49,1.41], .026, TRIM, True)
    # Three ground contact points. The built-in axle meshes were duplicates.
    bar("nose_brace", [0,.9,5.63], [0,.47,5.166], .042)
    bar("nose_leg", [0,1.06,5.08], [0,.49,5.17], .079)
    bar("nose_fork", [.162,.55,5.136], [.162,.28,5.2], .038, SKIN, True)
    bar("fork_pin", [-.19,.54,5.14], [.19,.54,5.14], .046)
    bar("nose_hub", [-.18,.28,5.2], [.18,.28,5.2], .126, SKIN, seg=12)
    bar("main_leg", [.909,1.44,.62], [1.412,.38,.65], .092, TRIM, True)
    bar("main_brace", [.91,1.01,-.16], [1.39,.45,.65], .054, SKIN, True)
    bar("main_hub", [1.32,.38,.65], [1.696,.38,.65], .197, SKIN, True, 12)
    bar("hub_cap", [1.689,.38,.65], [1.722,.38,.65], .103, TRIM, True)

    bar("nose_cap", [.175,.28,5.2], [.198,.28,5.2], .072, TRIM, True)
    # Raised fin with a rounded crown, and a continuous connection to the rotor.
    fin = [(2.34,8.94,.76,.237), (2.86,8.94,.72,.24), (3.4,9.34,.66,.197),
           (4.39,10.03,.53,.158), (4.84,10.27,.418,.14), (4.98,10.32,.29,.12)]
    parts.append(dict(part="fin", rot=[-90,0,0], mat=SKIN, loft=dict(n=12, sections=[
        dict(z=h,y=c,a=w,b=d,p=2.6) for h,c,d,w in fin])))
    parts.append(dict(part="stabilizer", mat=SKIN, at=[0,2.38,-7.95],
                      wing=dict(naca="0012",chord=1.05,span=1.74,taper=.63,
                                sweep_deg=12,n=8,segments=2,sym=True)))
    loft("tail_cover", [(-10.74,.073,4.71,4.9),(-10.41,.2,4.59,5.033),
                        (-10.09,.222,4.58,5.047),(-9.85,.158,4.66,4.98),
                        (-9.8,.081,4.75,4.9)], n=12, power=2.2)
    bar("tail_mount", [0,4.82,-10.1], [.454,4.82,-10.1], .126, TRIM, seg=12)
    bar("tail_boss", [0,4.82,-10.1], [.318,4.82,-10.1], .204, SKIN, seg=12)
    bar("skid", [.128,2.41,-8.60], [0,1.29,-9.64], .037, SKIN, True)
    bar("skid_rear", [0,2.54,-9.49], [0,1.29,-9.64], .042, SKIN)
    bar("skid_foot", [0,1.34,-9.56], [0,1.27,-9.84], .041)
    bar("beacon", [0,5,-10.32], [0,5.12,-10.32], .064, RED)
    for i in range(4):
        box("vent", [.405,.028,.226], [0,3.54+.074*i,-9.4-.047*i], TRIM)
    rotor = nodes["rotor_tail"]
    rotor["pos"][0] = .53
    rotor["pos"][2] += .87
    bar("tail_light", [-.203,4.82,-10.10], [-.244,4.82,-10.10], .08, TRIM)
    bar("fin_seam", [.141,4.46,-10.06], [.149,4.75,-10.24], .013, TRIM, True)
    moving = rotor["parts"]
    moving.clear()
    moving.append(dict(part="tr_hub",mat=TRIM, axis="x",seg=12,
                       lathe=[(.091,-.127),(.152,-.054),(.151,.128),(.08,.206)]))
    for angle in range(15,360,120):
        a = radians(angle)
        for label, h, span, chord, thickness, mat in [
            ("root",.196,.257,.142,.094,TRIM), ("blade",1.046,1.478,.246,.035,SKIN),
            ("stripe",1.798,.046,.246,.037,RED), ("tip",1.864,.095,.246,.035,SKIN),
            ("end",1.929,.042,.246,.036,RED)]:
            moving.append(dict(part="tr_"+label,mat=mat,rot=[angle,0,0],
                               at=[0,h*cos(a),h*sin(a)],box=[thickness,span,chord]))


def fit_canopies(vehicle):
    """Two stepped open-bottom shells with structural arches and longitudinal seals."""
    import numpy as np
    from mpx.mesh import Mesh, merge

    hull = next(n for n in vehicle.nodes if n.name == "hull")
    # z, half width, sill and crown. The taller aft bubble overlaps the
    # forward brow. Narrow pairs of sections carry the transverse frames.
    for name, rings, hoops, brow in [
        ("rear_canopy", [
            (3.98,.665,2.48,2.99),(4.16,.727,2.44,3.18),
            (4.31,.769,2.40,3.30),(4.60,.792,2.31,3.395),
            (4.82,.786,2.25,3.41),(4.90,.779,2.22,3.40),
            (5.13,.746,2.16,3.34),(5.32,.709,2.10,3.245),
            (5.395,.691,2.09,3.18),(5.64,.598,2.07,2.87),
            (5.74,.519,2.06,2.69),(5.78,.476,2.06,2.61)
        ], (0,1,4,7,10), 8),
        ("front_canopy", [
            (5.40,.578,2.02,2.50),(5.56,.674,1.99,2.63),
            (5.71,.718,1.94,2.684),(5.97,.746,1.789,2.74),
            (6.28,.736,1.61,2.731),(6.56,.71,1.51,2.687),
            (6.82,.682,1.475,2.60),(6.94,.665,1.471,2.505),
            (7.014,.646,1.48,2.43),(7.16,.607,1.49,2.10),
            (7.271,.561,1.51,1.70),(7.30,.53,1.52,1.61)
        ], (0,1,7,10), 8),
    ]:
        section = [(.94,0),(.971,.079),(1,.315),(.978,.545),
                   (.911,.715),(.806,.84),(.74,.884),(.49,.96),(.25,.99),(0,1)]
        arch = [(-x,y) for x,y in section[:-1]] + section[::-1]
        vertices = [(x*w, low+(high-low)*y,
                     z - max(0, abs(x)-.74)*max(0,i-brow+1)*.25)
                    for i,(z,w,low,high) in enumerate(rings) for x,y in arch]
        faces, mats = [], []
        stride = len(arch)
        for i in range(len(rings)-1):
            for j in range(stride-1):
                k = i*stride+j
                faces.extend([(k,k+stride,k+1),(k+1,k+stride,k+stride+1)])
                border = min(j,stride-2-j)
                frame = (i in hoops and (i != brow-1 or border >= 5)) or border == 0 or (
                    border == 5 and (name == "front_canopy" or i >= brow-1))
                mats.extend([int(not frame)]*2)
        # Glazed arches end on solid pressure frames instead of leaving open ends.
        for start in [0, (len(rings)-1)*stride]:
            for k in range(1, stride-1):
                tri = (start,start+k,start+k+1)
                faces.append(tri if start == 0 else tri[::-1])
                mats.append(0)
        hull.mesh = merge(hull.mesh, Mesh(vertices,faces,mats,[0]*len(faces),[SKIN,GLASS],[name]))

    # Fit the 17.51 m fixed silhouette without scaling the wheels or the rotors.
    # Only the straight boom section takes up the excess length.
    z = hull.mesh.vertices[:, 2]
    z += .87 * np.clip((-z-2.53)/(8.38-2.53), 0, 1)
