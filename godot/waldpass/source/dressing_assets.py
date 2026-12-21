"""Small-scale Waldpass fittings built and exported through Kuźnia."""
import math

from forge.gen.solids import frustum, loft
from forge.materials import variant
from forge.mesh import box, cylinder, cylinder_between, rotate_y, translate
from forge.scene import Scene, SceneObject


WOOD = "wood_pine_aged"
IRON = "metal_iron_wrought"
STONE = "stone"
BLUE = variant("paint_white", (51, 76, 110))
GREEN = variant("steel_painted", (72, 92, 63))
YELLOW = variant("paint_white", (223, 173, 41))
GLAZE = variant("glass", (129, 165, 165))
BLACK = "rubber"
CREAM = variant("paint_white", (221, 213, 182))
RUST = "rust_metal"


class Kit:
    def __init__(self):
        self.scene = Scene()
        self.index = 0

    def add(self, shape, name, at=(0, 0, 0), yaw=0):
        self.index += 1
        self.scene.add(SceneObject(f"{name}_{self.index}", shape, translate(*at) @ rotate_y(yaw)))

    def board(self, name, size, at, material, yaw=0):
        self.add(box(size, material), name, at, yaw)

    def rod(self, name, a, b, radius, material, sides=10):
        self.add(cylinder_between(a, b, radius, material, segments=sides), name)

    def round(self, name, radius, h, at, material, sides=16):
        self.add(cylinder(radius, h, sides, material), name, at)

    def seat(self, width=1.65):
        for x in (-width * 0.38, width * 0.38):
            self.rod("iron_leg", (x, 0.0, -0.15), (x, 0.89, -0.25), 0.021, IRON)
            self.rod("front_leg", (x, 0, 0.18), (x, 0.44, 0.16), 0.023, IRON)
        for z in (-0.14, 0.01, 0.16):
            self.board("seat_slat", (width, 0.041, 0.12), (0, 0.46, z), WOOD)
        for y in (0.62, 0.77):
            self.board("back_slat", (width, 0.12, 0.034), (0, y, -0.23), WOOD)

    def crate(self, at, size=(0.60, 0.31, 0.39)):
        x, y, z = at
        w, h, d = size
        self.board("crate_floor", (w, 0.022, d), (x, y + 0.025, z), WOOD)
        for t in (0.28, 0.71):
            for side in (-1, 1):
                self.board("crate_face", (w, h*0.37, 0.028), (x, y+h*t, z+side*d/2), WOOD)
                self.board("crate_end", (0.028, h*0.37, d), (x+side*w/2,y+h*t,z), WOOD)
        for dx in (-w/2, w/2):
            for dz in (-d/2, d/2):
                self.board("crate_cleat", (0.036, h, 0.036), (x+dx,y+h/2,z+dz), WOOD)

    def roof_shelter(self, w, d, h):
        for x in (-w/2, w/2):
            for z in (-d/2, d/2):
                self.board("frame_post", (0.13, h+0.12, 0.13), (x,h/2,z), WOOD)
        self.board("eave", (w+0.52, 0.13, d+0.52), (0,h+0.05,0), "roof_clay_tiles")
        for i in range(-4, 5):
            self.board("roof_rib", (0.042, 0.043, d+0.53), (i*(w+0.36)/9,h+0.13,0), "roof_clay_tiles")


def civil(kind):
    k = Kit()
    if kind == "bus_shelter":
        k.roof_shelter(2.9, 1.48, 2.26)
        for j in range(10):
            k.board("backboard", (2.91, 0.19, 0.075), (0,0.22+0.198*j,-0.73), WOOD)
        k.seat(2.30)
        k.board("timetable_box", (0.47, 0.52, 0.06), (-1.02,1.52,-0.665), CREAM)
    elif kind in ("civil_board", "civil_direction", "civil_street", "civil_speed", "civil_stop", "crossing_sign"):
        material = WOOD if kind == "civil_board" else IRON
        k.rod("pole", (0,-0.05,0), (0,2.52,0), 0.048, material)
        if kind in ("civil_speed", "civil_stop"):
            k.rod("sign_disk", (0,2.14,-0.018), (0,2.14,0.026), 0.33, "paint_red" if kind=="civil_speed" else YELLOW, 32)
            k.rod("sign_face", (0,2.14,0.026), (0,2.14,0.04), 0.268, CREAM, 32)
        else:
            width, height, finish = {
                "civil_board": (1.14,0.78,WOOD), "civil_direction": (1.42,0.34,CREAM),
                "civil_street": (0.92,0.22,BLUE), "crossing_sign": (0.61,0.61,BLUE),
            }[kind]
            k.board("sign_face", (width, height, 0.052), (0,2.14,0), finish)
    elif kind == "phone_box":
        k.board("concrete_sill", (1.13,0.12,1.06), (0,0.05,0), STONE)
        k.board("back_panel", (1.0,2.18,0.065), (0,1.2,-0.49), GREEN)
        for s in (-1,1):
            for z in (-0.47,0.47):
                k.board("aluminium_rail", (0.056,2.23,0.054), (s*0.48,1.24,z), "metal")
            k.board("lower_filler", (0.05,0.67,0.95), (s*0.48,0.44,0), GREEN)
            k.board("side_glass", (0.022,1.26,0.93), (s*0.47,1.42,0), GLAZE)
        k.board("header", (1.04,0.24,1.03), (0,2.35,0), YELLOW)
        k.board("payphone", (0.28,0.46,0.16), (0.17,1.38,-0.37), IRON)
        k.board("shelf", (0.59,0.05,0.29), (0.03,1.04,-0.32), GREEN)
    elif kind in ("post_box", "letterbox", "litter_bin"):
        w,h,d,mat = {"post_box":(0.52,0.67,0.34,YELLOW),"letterbox":(0.34,0.25,0.13,GREEN),
                     "litter_bin":(0.44,0.52,0.34,GREEN)}[kind]
        y=0.48 if kind=="litter_bin" else 1.12
        k.rod("support", (0,0,0), (0,y,0), 0.044, IRON)
        k.add(frustum((w,d),(w*0.91,d*0.91),h,(0,0),mat,"housing"),"case",(0,y-h/2,0))
        k.board("slot", (w*0.67,0.044,0.018), (0,y+h*0.28,d*0.47), BLACK)
        k.board("lid", (w+0.035,0.044,d+0.03), (0,y+h*0.50,0), mat)
    elif kind in ("hydrant", "pump"):
        y=0.94 if kind=="hydrant" else 1.55
        k.round("cast_iron_base",0.17,0.11,(0,0,0),IRON)
        k.round("column",0.098,y,(0,0,0),"paint_red" if kind=="hydrant" else GREEN)
        k.round("bonnet",0.124,0.09,(0,y,0),IRON)
        k.rod("nozzle",(0,y-0.18,0),(0,y-0.18,0.28),0.065,IRON)
        if kind=="pump":
            k.rod("lever",(0,y,0),(0,y-0.35,-0.47),0.024,IRON)
    elif kind == "utility_pole":
        k.round("treated_pole",0.13,7.42,(0,-0.16,0),WOOD)
        k.board("crossarm",(1.27,0.12,0.16),(0,7.0,0),WOOD)
        for x in (-0.51,0,0.51):
            k.round("porcelain_insulator",0.055,0.22,(x,7.04,0),CREAM)
    elif kind in ("bench_iron", "picnic"):
        k.seat()
        if kind=="picnic":
            for j in range(-2,3):
                k.board("table_slat",(1.86,0.053,0.123),(0,0.79,0.83+j*0.14),WOOD)
            for x in (-0.67,0.67):
                k.rod("table_leg",(x,0,1.19),(x,0.78,0.62),0.046,WOOD)
                k.rod("table_leg",(x,0,0.46),(x,0.78,1.02),0.046,WOOD)
    elif kind in ("bike_stand", "bike", "bike_fallen"):
        if kind == "bike_stand":
            for x in (-0.65,-0.23,0.23,0.65):
                k.rod("loop", (x,0,-0.32), (x,0.42,0),0.022,IRON)
                k.rod("loop", (x,0.42,0), (x,0,0.34),0.022,IRON)
            k.board("base",(1.72,0.08,0.22),(0,0.04,0),STONE)
        else:
            for z in (-0.52,0.55):
                for i in range(24):
                    a,b=[j*math.tau/24 for j in (i,i+1)]
                    k.rod("tyre",(0,0.34+math.sin(a)*0.327,z+math.cos(a)*0.327),
                          (0,0.34+math.sin(b)*0.327,z+math.cos(b)*0.327),0.022,BLACK,6)
                    if i%2==0:
                        k.rod("spoke",(0,0.34,z),(0,0.34+math.sin(a)*0.31,z+math.cos(a)*0.31),0.005,"metal",5)
            for a,b in [((0,.34,-.52),(0,.75,-.21)),((0,.75,-.21),(0,.35,-.06)),
                        ((0,.35,-.06),(0,.34,-.52)),((0,.35,-.06),(0,.72,.44)),
                        ((0,.75,-.21),(0,.72,.44)),((0,.72,.44),(0,.34,.55)),((0,.72,.44),(0,.96,.41)),
                        ((-.23,.96,.41),(.23,.96,.41))]:
                k.rod("frame",a,b,0.026,BLUE)
            k.board("saddle",(0.18,0.06,0.23),(0,.82,-.24),BLACK)
            if kind=="bike_fallen":
                from forge.mesh import rotate_z
                folded = Scene()
                folded.add_scene(k.scene, transform=translate(0,0.24,0) @ rotate_z(82))
                return folded
    elif kind in ("produce", "delivery", "tools", "luggage", "roadworks"):
        if kind in ("produce", "delivery"):
            for x,z,y in [(-0.31,0,0),(0.32,0.05,0),(-0.32,0,0.31)]:
                k.crate((x,y,z))
            if kind=="produce":
                for i in range(8):
                    k.round("apple",0.049,0.075,(-0.50+(i%4)*0.12,.36,-.09+(i//4)*.16),"paint_red")
        elif kind=="tools":
            k.board("worktop",(1.76,.08,.70),(0,.88,0),WOOD)
            for x in (-.72,.72):
                for z in (-.26,.26):
                    k.board("leg",(.085,.88,.085),(x,.44,z),GREEN)
            k.board("steel_jaw",(.20,.17,.16),(-.60,1.0,.23),IRON)
            for i,(x,z) in enumerate(((.25,.12),(.45,-.12),(.06,-.22))):
                k.rod("tool_shaft",(x,.945,z),(x+.22,.95,z+.11),.014,"metal")
                k.board("handle",(.13,.027,.039),(x, .951,z), WOOD,i*13)
        elif kind=="luggage":
            for x,y,z,w,h,d in ((-.36,.16,0,.68,.32,.40),(.43,.17,.06,.65,.34,.47),(-.27,.43,.01,.46,.22,.33)):
                k.board("pressed_case",(w,h,d),(x,y,z),"leather")
                for t in (-1,1):
                    k.board("binding",(.032,h+.017,d+.016),(x+t*w*.35,y,z),CREAM)
                k.board("handle",(.14,.056,.043),(x,y+h/2,z),WOOD)
        else:
            for i in (-1,1):
                k.board("foot",(.085,1.14,.20),(i*.86,.53,0),WOOD)
            k.board("crossbar",(2.22,.31,.047),(0,.86,0),CREAM)
            for i in (-2,0,2):
                k.board("red_batten",(.31,.30,.015),(i*.37,.86,.032),"paint_red")
    elif kind in ("pump_island", "kiosk", "play_swing", "shrine", "greenhouse"):
        if kind == "pump_island":
            k.board("island",(1.21,.13,.94),(0,.055,0),STONE)
            k.board("pump_case",(.57,1.39,.38),(0,.80,0),"paint_red")
            k.board("counter",(.40,.27,.03),(0,1.19,.204),CREAM)
            k.board("counter_window",(.29,.09,.015),(0,1.21,.223),IRON)
            for a,b in [((.29,1.08,-.08),(.44,.45,0)),((.44,.45,0),(.50,.28,.13)),((.50,.28,.13),(.44,.89,.26))]:
                k.rod("fuel_hose",a,b,.019,BLACK)
        elif kind=="play_swing":
            for x in (-1.63,1.63):
                for z in (-.87,.87):
                    k.rod("frame",(x,0,z),(x,2.45,0),.052,IRON)
            k.rod("top_rail",(-1.75,2.45,0),(1.75,2.45,0),.064,"paint_red")
            for x in (-.70,.69):
                for dx in (-.20,.20):
                    k.rod("chain",(x+dx,.51,0),(x+dx,2.40,0),.012,IRON)
                k.board("wood_seat",(.47,.055,.27),(x,.5,0),WOOD)
        elif kind=="shrine":
            k.round("rough_foot",.31,.24,(0,0,0),STONE,8)
            k.board("post",(.16,1.86,.19),(0,.98,0),WOOD)
            k.board("cabinet",(.58,.68,.27),(0,1.85,0),WOOD)
            k.board("niche",(.44,.50,.02),(0,1.83,.146),IRON)
            k.board("cross",(.049,.39,.036),(0,1.83,.164),CREAM)
            k.board("crossarm",(.25,.046,.039),(0,1.91,.163),CREAM)
            k.board("shingle",(.76,.11,.47),(0,2.22,0),"roof_clay_tiles")
        elif kind=="greenhouse":
            k.roof_shelter(2.2,3.0,1.86)
            for s in (-1,1):
                k.board("foggy_glass",(.025,1.57,2.96),(s*1.1,.94,0),GLAZE)
                for z in (-.75,0,.75):
                    k.board("glazing_bar",(.047,1.75,.034),(s*1.11,.96,z),GREEN)
            for x in (-.52,.52):
                k.board("planting_tray",(.68,.16,2.55),(x,.26,0),WOOD)
        else:
            k.roof_shelter(2.6,1.8,2.32)
            for z in (-.9,.9):
                k.board("panel",(2.6,1.24,.10),(0,.66,z),WOOD)
            k.board("rear",(2.6,2.26,.10),(0,1.13,-.91),WOOD)
            k.board("counter",(2.28,.071,.39),(0,1.32,.93),CREAM)
    else:
        raise ValueError(f"Unknown civilian asset {kind}")
    return k.scene


def incident(kind):
    k = Kit()
    if kind == "fence_broken":
        for x in (-1.68, 1.68):
            k.rod("surviving_post",(x,0,0),(x+.11,1.08,-.12),.085,WOOD,8)
        for a,b in [((-1.73,.63,0),(-.49,.62,0)),((-1.73,.36,0),(-1.0,.13,.33)),
                    ((1.72,.59,0),(.16,.14,-.38)),((1.70,.31,0),(.88,.16,-.63)),
                    ((-.71,.08,.51),(.46,.13,.35)), ((-.21,.19,-.45),(-.70,.38,-.15))]:
            k.rod("split_rail",a,b,.066,WOOD,5)
    elif kind == "sign_bent":
        k.rod("steel_ankle",(0,0,0),(.11,.42,.18),.043,IRON)
        k.rod("bent_post",(.11,.42,.18),(.86,.61,.47),.043,IRON)
        k.board("buckled_sign",(.59,.045,.58),(.9,.67,.47),BLUE,16)
        k.board("bright_edge",(.46,.025,.052),(.92,.70,.53),CREAM,16)
    elif kind == "bin_fallen":
        k.rod("housing",(-.10,.19,.09),(.38,.17,.35),.186,GREEN,12)
        k.rod("loose_lid",(.46,.043,.41),(.49,.057,.43),.208,IRON,12)
        for x,z in ((.51,.64),(.58,.38),(.76,.19)):
            k.board("loose_paper",(.19,.012,.12),(x,.025,z),CREAM,16)
    elif kind == "spill_crate":
        k.crate((-.29,0,0))
        for a,b in [((.05,.04,.16),(.44,.30,.15)),((-.02,.13,.24),(.48,.04,.33)),
                    ((.21,.06,-.2),(.55,.02,-.04))]:
            k.rod("splintered_slat",a,b,.030,WOOD,4)
        for x,z in ((.05,.41),(.22,.62),(.38,.55),(.39,.75),(.5,.32),(.68,.57)):
            k.round("apple",.050,.075,(x,0,z),"paint_red",10)
    elif kind == "service_jack":
        k.board("jack_base",(.45,.065,.51),(0,.04,0),"paint_red")
        for a,b in [((-.16,.06,0),(.17,.33,0)),((.16,.06,0),(-.17,.33,0)),((.13,.14,0),(.56,.39,.22))]:
            k.rod("lift_arm",a,b,.021,IRON,8)
    elif kind == "car_scraps":
        from forge.gen.solids import prism
        for i in range(9):
            x = ((41*i)%37-18)*.045
            z = ((17*i)%43-21)*.056
            k.add(prism([(0,0),(.17,0),(.06,.046)],.036,GLAZE,"glass_shard"),"glass",(x,.015,z),i*37)
        k.board("broken_trim",(.58,.045,.11),(.26,.04,-.4),IRON,32)
        k.board("plastic_lens",(.14,.035,.23),(-.34,.04,.42),"paint_red",13)
    else:
        raise ValueError(f"Unknown incident asset {kind}")
    return k.scene


def rural(kind):
    k = Kit()
    if kind in ("forest_shelter", "privy", "feed_rack"):
        w,d,h = {"forest_shelter":(3,1.9,2.25),"privy":(1.11,1.15,2.0),"feed_rack":(1.76,.91,1.73)}[kind]
        k.roof_shelter(w,d,h)
        if kind=="forest_shelter":
            k.seat(2.42)
            for i in range(11):
                k.board("back_planks",(w,.16,.075),(0,.2+i*.166,-d/2),WOOD)
        elif kind=="privy":
            for j in range(8):
                x=(j-3.5)*w/8
                k.board("rear_plank",(.125,1.9,.05),(x,.99,-d/2),WOOD)
                k.board("door_plank",(.125,1.9,.05),(x,.99,d/2),WOOD)
                for side in (-1,1):
                    k.board("side_plank",(.05,1.9,.138),(side*w/2,.99,(j-3.5)*d/8),WOOD)
            k.board("latch",(.13,.042,.045),(.30,1.04,d/2+.033),IRON)
            k.board("dark_vent",(.22,.067,.012),(0,1.61,d/2+.027),BLACK)
        else:
            for j in range(-4,5):
                x=j*.18
                for s in (-1,1):
                    k.rod("open_rack",(x,.58,s*.11),(x,1.29,s*.40),.030,WOOD)
            k.board("feed_bed",(w,.12,d*.65),(0,.58,0),"wood_oak_riven")
    elif kind in ("forest_gate", "farm_gate", "guardrail"):
        dimensions = {"forest_gate":(3.2,.92),"farm_gate":(3.65,1.08),"guardrail":(4.05,.69)}
        w,h=dimensions[kind]
        for x in (-w/2,w/2):
            k.rod("post",(x,-.18,0),(x,h+.03,0),.09,WOOD if kind!="guardrail" else IRON)
        if kind=="forest_gate":
            k.board("red_bar",(w,.13,.11),(0,h-.09,0),"paint_red")
            for x in (-.88,0,.88):
                k.board("white_facing",(.34,.13,.018),(x,h-.09,.06),CREAM)
        else:
            mat = WOOD if kind=="farm_gate" else "metal"
            for y in (.39,.71):
                k.board("rail",(w,.112,.081),(0,h*y,0),mat)
            if kind=="farm_gate":
                k.rod("diagonal_brace",(-w/2+.12,.20,0),(w/2-.12,h-.18,0),.047,WOOD,6)
            else:
                k.board("reflector",(.12,.12,.038),(-w*.4,h*.82,.053),"paint_red")
    elif kind=="wood_bridge":
        for x in (-.64,.64):
            k.board("bearing_stringer",(.14,.37,5.26),(x,.06,0),WOOD)
            for z in (-2.32,0,2.32):
                k.board("handrail_post",(.12,1.07,.12),(x,.70,z),WOOD)
            k.board("handrail",(.105,.10,5.08),(x,1.23,0),WOOD)
        for i in range(-12,13):
            k.board("deck_plank",(1.48,.083,.194),(0,.267,i*.203),WOOD,((-1)**i)*.16)
        for z in (-2.73,2.73):
            from forge.mesh import rotate_x
            k.scene.add(SceneObject(f"entry_ramp_{z}",box((1.48,.095,.75),WOOD),
                                    translate(0,.15,z) @ rotate_x(12 if z>0 else -12)))
    elif kind in ("trail_board", "trail_marker"):
        h=2.18 if kind=="trail_board" else 1.05
        k.rod("rough_post",(0,0,0),(0,h+.25,0),.068,WOOD,8)
        if kind=="trail_board":
            k.board("routed_board",(1.27,.41,.075),(0,1.99,0),WOOD)
            k.board("painted_panel",(1.17,.29,.012),(0,1.99,.042),GREEN)
            k.board("rain_cap",(1.39,.084,.31),(0,2.28,0),WOOD)
        else:
            for i, mat in enumerate(("paint_red",CREAM,"paint_red")):
                k.board("trail_blaze",(.133,.042,.021),(0,.76+i*.043,.073),mat)
    elif kind=="trough":
        k.add(frustum((1.63,.43),(1.89,.59),.42,(0,0),WOOD,"carved_basin"),"outside",(0,.14,0))
        k.board("water",(1.76,.019,.46),(0,.533,0),"water")
        for x in (-.62,.62):
            k.board("sleeper",(.29,.16,.65),(x,.08,0),STONE)
    elif kind=="sawbench":
        for x in (-.51,.51):
            for side in (-1,1):
                k.rod("splayed_leg",(x,0,side*.39),(x,.70,-side*.065),.053,WOOD,7)
        k.rod("work_log",(-.93,.74,0),(.91,.74,.02),.135,"tree_bark",12)
        k.board("handsaw",(.46,.018,.12),(.01,.875,.033),IRON,-28)
        k.board("handle",(.122,.032,.144),(.30,.875,.148),WOOD,-28)
    elif kind=="branch_pile":
        for i in range(13):
            x=(i%5-2)*.22
            z=(i%4-2)*.20
            h=.06+(i%3)*.10
            a=(x-.61,h,z-.14*i/5)
            b=(x+.72,h+.12,z+.062*i)
            k.rod("branch",a,b,.036+(i%3)*.008,"tree_bark",7)
            k.rod("twig",((a[0]+b[0])/2,h+.06,z),(x+.18,h+.25,z-.56),.021,WOOD,6)
    elif kind=="hay_stack":
        from forge.mesh import cone
        hay = variant("ground",(166,137,68))
        k.round("tied_stack",.83,.88,(0,0,0),hay,15)
        k.add(cone(.85,.67,segments=16,material=hay),"crowned_top",(0,.82,0))
        for y in (.26,.77):
            k.round("binding",.836,.031,(0,y,0),"rope",16)
        for i in range(70):
            a=i*2.39
            y=.13+(i%13)*.064
            at=(.82*math.cos(a),y,.82*math.sin(a))
            k.rod("straw",at,(at[0]+.087,at[1]+.06,at[2]+.051),.014,CREAM,5)
    elif kind=="timber_trailer":
        for x in (-.68,.68):
            k.rod("tyre",(x,.34,0),(x+.16,.34,0),.33,BLACK,18)
            k.rod("hub",(x+.16,.34,0),(x+.19,.34,0),.14,IRON,14)
            k.board("stake",(.083,1.26,.092),(x,.91,-1.16),WOOD)
            k.board("stake",(.083,1.26,.092),(x,.91,1.15),WOOD)
        for z in (-1.18,0,1.16):
            k.board("frame_crossmember",(1.52,.092,.13),(0,.55,z),IRON)
        for x in (-.34,0,.34):
            k.rod("carried_timber",(x,.73,-1.44),(x,.73,1.47),.14,"tree_bark",13)
        for x in (-.68,.68):
            k.rod("drawbar",(x,.42,1.0),(0,.45,2.24),.040,IRON,8)
    elif kind=="culvert":
        k.board("dry_stone_cap",(2.22,.16,.39),(0,.56,0),STONE)
        for x in (-.84,.84):
            for i in range(3):
                k.board("cheek_stone",(.51,.21,.38),(x,.05+i*.194,0),STONE,i*4)
        k.board("dark_mouth",(1.16,.52,.06),(0,.20,-.11),IRON)
    else:
        raise ValueError(f"Unknown landscape asset {kind}")
    return k.scene
