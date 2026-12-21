"""Original 1985 civilian meshes, in metres with noses facing positive Z."""
import math

from forge.mesh import box, rotate_x, translate
from forge.scene import SceneObject
from forge.gen.solids import frustum, loft
from forge.materials import variant

from dressing_assets import BLACK, CREAM, IRON, Kit, WOOD

# length, width, height, wheelbase, wheel radius, bonnet height, glazing length
PROPORTIONS = {
    "golf1": (3.705, 1.610, 1.410, 2.400, .285, .79, 2.04),
    "golf2": (3.985, 1.665, 1.415, 2.475, .292, .81, 2.19),
    "w123": (4.725, 1.786, 1.438, 2.795, .312, .81, 2.16),
    "t3": (4.570, 1.844, 1.970, 2.460, .327, .90, 3.66),
    "postbus": (10.45, 2.48, 3.04, 5.38, .50, 1.42, 9.79),
    "tractor": (3.34, 1.72, 2.31, 2.04, .47, 1.28, 1.13),
}
COLORS = {
    "golf1": (151, 59, 43), "golf2": (68, 96, 123), "w123": (197, 183, 142),
    "t3": (221, 193, 109), "postbus": (221, 175, 47), "tractor": (114, 139, 66),
}


def vehicle(key, detailed=True):
    _, model, *options = key.split("__")
    state = options[0] if options else "parked"
    length, width, height, base, radius, belt, cabin = PROPORTIONS[model]
    driver = model == "tractor"
    bus = model == "postbus"
    van = model == "t3"
    k = Kit()
    finish = COLORS[model] if state not in ("ditch", "burnt") else (101, 109, 91) if state=="ditch" else (51, 48, 43)
    if state in ("forest", "beige"):
        finish = (86, 102, 79) if state == "forest" else (160, 143, 111)
    paint = variant("car_paint", finish)
    chrome = "metal" if model in ("w123", "golf1") else BLACK
    glass = "glass" if state != "burnt" else IRON
    body_width = width * (.72 if driver else 1)
    w, l = body_width / 2, length / 2
    for positive in (-1, 1):
        for axle in (-1, 1):
            z = axle * base / 2
            r = radius * (1.16 if driver and axle < 0 else .70 if driver else 1)
            y = r * (.77 if state == "ditch" and positive == 1 and axle == -1 else 1)
            tread = width * (.17 if driver or bus else .125)
            inner = positive * (width/2-tread)
            outer = positive * width/2
            k.rod("rounded_tyrewall",(inner,y,z),(outer,y,z),r,BLACK,24 if detailed else 12)
            k.rod("pressed_wheel",(outer,y,z),(outer+positive*.022,y,z),r*.48,"metal",18 if detailed else 9)
            for i in range(5 if detailed else 0):
                a = i * math.tau/5
                k.rod("lug",(outer,y+math.sin(a)*r*.23,z+math.cos(a)*r*.23),
                      (outer+positive*.032,y+math.sin(a)*r*.23,z+math.cos(a)*r*.23),.009 if not bus else .017,IRON,6)
    shell = [(-l, .88, .83), (-l+.17,.99,.97), (-base/2,1,1),(base/2,1,1),(l-.17,.98,.98),(l,.84,.83)]
    hull = loft([dict(z=z,y=belt*.67,a=w*wide,b=belt*.42*tall,p=6) for z,wide,tall in shell],
                n=24 if detailed else 12,subdiv=int(detailed),material=paint,part="sculpted_shell")
    k.add(hull,"body")
    centre = -.32 if driver else -.16 if model.startswith("golf") else 0
    glazing_h = height-belt-.075
    if state=="burnt":
        glazing_h *= .83
    rake = .86 if bus or van else .69
    k.add(frustum((body_width*.92,cabin),(body_width*.80,cabin*rake),glazing_h,(0,-.055),glass,"glazing"),
          "glazing", (0,belt,centre))
    k.board("roof",(body_width*.83,.067,cabin*rake*1.04),(0,belt+glazing_h+.03,centre-.055),paint)
    for s in (-1,1):
        for t in ((-.81,-.40,0,.40,.81) if bus else (-.92,0,.92)):
            bottom=(s*w*.92,belt,centre+cabin*.5*t)
            top=(s*w*.80,belt+glazing_h,centre+cabin*.5*t*rake-.055)
            k.rod("window_pillar",bottom,top,.026 if not bus else .039,paint)
        k.board("headlamp",(.26 if not bus else .32,.132,.055),(s*w*.61,belt*.79,l-.055),"lamp_glass")
        k.board("tail_lamp",(.23,.115,.045),(s*w*.68,belt*.73,-l+.024),"paint_red")
        front_z = centre+cabin*.36
        if detailed:
            k.rod("mirror_arm",(s*w*.92,belt+.12,front_z),(s*(w+.15),belt+.18,front_z),.023,IRON)
            k.board("mirror",(.105,.113,.055),(s*(w+.15),belt+.18,front_z-.012),chrome)
            k.board("rub_strip",(.027,.047,length*.85),(s*w*.985,belt*.67,0),BLACK)
            k.board("door_handle",(.024,.031,.13),(s*w*.952,belt*.98,centre-.42),chrome)
            k.rod("wiper",(s*w*.39,belt+.047,centre+cabin*.5+.003),(s*w*.55,belt+glazing_h*.43,centre+cabin*.45),.013,BLACK)
    for direction in (-1,1):
        k.board("bumper",(body_width*.81,.095 if not bus else .19,.135),(0,belt*.49,direction*(l+.018)),chrome)
        k.board("black_registration",(.343,.112,.025),(0,belt*.60,direction*(l+.04)),IRON)
        for i in ((-3,-2,-1,1,2,3) if detailed else ()):
            k.board("registration_glyph",(.018,.056,.008),(i*.040,belt*.60,direction*(l+.056)),CREAM)
    k.board("radiator_grille",(body_width*.42,.144,.045),(0,belt*.81,l-.016),IRON)
    if state in ("evacuation", "open"):
        k.board("open_driver_door",(.068,.51,.89),(-w-.39,belt*.86,centre+.04),paint,-52)
        k.board("open_door_frame",(.038,.39,.69),(-w-.38,belt+.33,centre+.05),glass,-52)
    if state=="evacuation":
        for z in (-.58,.08,.56):
            k.board("roof_rack", (body_width*.96,.035,.038),(0,height+.05,z),IRON)
        k.board("travel_case",(.61,.35,.72),(-.19,height+.25,-.16),"leather")
        k.board("rack_case",(.39,.25,.48),(.34,height+.20,.06),WOOD)
    if state=="ditch":
        k.board("loose_bumper",(.91,.10,.12),(.75,.11,l+.53),chrome,27)
        k.rod("cracked_windscreen",(-w*.54,belt+.08,centre+cabin*.49),
              (w*.24,belt+glazing_h*.48,centre+cabin*.44),.016,CREAM,6)
    if state=="burnt":
        k.board("torn_bonnet",(.73,.09,.63),(.25,belt+.16,l-.71),"rust_metal",16)
        k.board("wrecked_rear",(.46,.22,.33),(-.36,belt*.52,-l+.06),IRON,11)
    if state=="service":
        lid = rotate_x(-53)
        k.scene.add(SceneObject("raised_service_bonnet", box((body_width*.92,.065,.52),paint),
                                translate(0,belt+.26,l-.33) @ lid))
        for z in (l-.51, l-.25):
            k.board("engine_galley",(.52,.17,.16),(0,belt*.92,z),IRON)
    if state=="hatch":
        k.board("raised_hatch",(body_width*.78,.065,.66),(0,height+.13,-l+.04),paint)
    if driver:
        k.rod("exhaust",(w*.57,belt,.64),(w*.57,height*.87,.64),.036,IRON)
        k.board("front_weight",(.66,.32,.28),(0,.39,l),IRON)
    return k.scene
