class_name SoldierPose
extends CrewPose
## Ruchy żołnierza spoza klipów z Kuźni: strach, osłona, transport, gesty. Ułożenie całego ciała to pozy kluczowe w układzie
## ciała (+z przód, +x lewa strona, y nad ziemią, metry człowieka 1,80 m), a `act()` prowadzi je w czasie. Broń leży w dłoniach
## tak, jak w klipie postoju, więc te same ruchy pasują do każdego modelu i każdej broni.

const NONE := Vector3.INF
const SPINE := [Vector3(0, 0.161, -0.023), Vector3(0, 0.201, -0.031), Vector3(0, 0.211, 0.062), Vector3(0, 0.098, 0.032)]   # biodra, lędźwie, pierś, szyja, głowa
const LIPS := Vector3(0, -0.025, 0.105)   # usta względem głowy, metry
const BLEND := 0.28                 # przejście pod ogniem; na spokojnie podaje je `ease_s`
const HEAD_LEAD := 0.10             # o tyle sekund wzrok wyprzedza tułów
const FOREARM := [["forearm_tw1_l", "forearm_tw2_l", "forearm_tw3_l", "forearm_tw4_l"], ["forearm_tw1_r", "forearm_tw2_r", "forearm_tw3_r", "forearm_tw4_r"]]
const UPPER_ARM := [["upper_arm_tw0_l", "upper_arm_tw1_l", "upper_arm_tw2_l"], ["upper_arm_tw0_r", "upper_arm_tw1_r", "upper_arm_tw2_r"]]
const FINGERS := ["finger%d_%d_l", "finger%d_%d_r"]


## Jedna poza. Kąty w radianach: x pochylenie do przodu, y obrót w lewo, z przechył na prawy bok.
class P:
	var legs := true                                # fałsz: nogi i biodra z klipu, najwyżej obniżone o `drop`
	var drop := 0.0
	var hips := Vector3(0, 0.98, 0)
	var pelvis := Vector3.ZERO
	var chest := Vector3.ZERO
	var head := Vector3.ZERO
	var fl := Vector3(0.12, 0.11, 0.06)
	var fr := Vector3(-0.12, 0.11, -0.06)
	var tl := Vector3.ZERO                          # obrót stóp
	var tr := Vector3.ZERO
	var kl := Vector3(0.28, 0.35, 1.0)              # dokąd zginają się kolana i łokcie
	var kr := Vector3(-0.28, 0.35, 1.0)
	var hl := Vector3(0.27, 0.86, 0.10)             # nadgarstki
	var hr := Vector3(-0.27, 0.86, 0.10)
	var el := Vector3(0.6, -1.0, -0.4)
	var er := Vector3(-0.6, -1.0, -0.4)
	var rl := 0.0                                   # obrót dłoni
	var rr := 0.0
	var gl := 0.0                                   # 1: dłoń na broni
	var gr := 1.0
	var sl := 0.0                                   # 1: `hl`, `hr` względem głowy
	var sr := 0.0
	var on_chest := 1.0                             # 1: broń niesiona przy piersi, 0: `gun` w układzie ciała
	var gun := Vector3.ZERO
	var aim := Vector3(0.35, -0.55, 0.75)           # lufa
	var top := Vector3(0, 1, 0.3)                   # grzbiet broni
	var swing := 0.0                                # wymach wolnych rąk za przeciwną stopą z klipu
	var open := 0.0                                 # rozluźnione palce

	func _init(values: Dictionary = {}, base: P = null) -> void:
		if base != null:
			for name: String in FIELDS:
				set(name, base.get(name))
		for name: String in values:
			set(name, values[name])


const FIELDS := ["legs", "drop", "hips", "pelvis", "chest", "head", "fl", "fr", "tl", "tr", "kl", "kr", "hl", "hr", "el", "er",
	"rl", "rr", "gl", "gr", "sl", "sr", "on_chest", "gun", "aim", "top", "open", "swing"]

static var acts: Dictionary = {}

var act_name := ""
var time := 0.0                     # sekunda ruchu
var pace := 1.0
var mix: Array = []                 # [poza, waga] tej klatki
var before: Array = []              # to samo z poprzedniego ruchu, wygasa
var fade := 1.0
var want := 0.0
var tremble := 0.0
var grips: Array[Transform3D] = []  # nadgarstki względem broni
var props: Array = []               # magazynek i zamek: [węzeł, przy dłoni, względem broni]
var in_chest := Transform3D.IDENTITY
var size := 1.0
var turn := 0.0                     # obrót całego ciała względem węzła żołnierza
var shift := Vector3.ZERO           # i przesunięcie w jego układzie, np. plecami do muru
var unarmed := false                # broń zespołowa stoi obok: karabinu nie widać
var held: Node3D                    # lornetka przy oczach albo manierka w lewej dłoni
var held_r: Node3D                  # druga rzecz, w prawej dłoni (puszka) albo nic
var frozen: Array[Transform3D] = []
var ease_s := BLEND                 # długość przejść
var effort := 0.0                   # 0 spokojny oddech, 1 zdyszany
var loose := 0.0                    # 1: na luzie, ciało lekko się kołysze
var breath := randf() * TAU
var drift := randf() * 100.0        # każdy kołysze się po swojemu
var mix_head: Array = []
var skull_at := Transform3D.IDENTITY       # głowa i lewa dłoń tej klatki; szkielet po klatce oddaje już pozę z klipu
var left_hand_at := Transform3D.IDENTITY
var turned := 0.0                   # ile radianów obrócił się w miejscu, do kroków
var turning := 0.0
var freezing := false
var fine := true                    # z bliska: palce i skręt skóry na przedramieniu; z daleka tego nie widać
var fingers: Array[Array] = [[], []]
var twists: Dictionary = {}


static func of(member: Node3D) -> SoldierPose:
	for found: Node in member.find_children("*", "Skeleton3D", true, false):
		var skeleton := found as Skeleton3D
		if skeleton.find_bone("item_held") < 0 or skeleton.find_bone("Hips") < 0:
			continue
		var own := SoldierPose.new()
		own.name = "SoldierPose"
		skeleton.add_child(own)
		own.influence = 0.0
		own.active = false
		own.prepare()
		own.size = (own.rest.Hips as Transform3D).origin.y / 0.994
		own._learn_grip(member.find_child("AnimationPlayer", true, false) as AnimationPlayer)
		return own
	return null


## Chwyt broni zapisany w klipie postoju.
func _learn_grip(player: AnimationPlayer) -> void:
	var skeleton := get_skeleton()
	var kept: Array[Transform3D] = []
	for i in skeleton.get_bone_count():
		kept.append(skeleton.get_bone_pose(i))
	if player != null and player.has_animation("idle"):
		var clip := player.get_animation("idle")
		for track in clip.get_track_count():
			var bone := skeleton.find_bone(clip.track_get_path(track).get_concatenated_subnames())
			if bone < 0:
				continue
			match clip.track_get_type(track):
				Animation.TYPE_POSITION_3D: skeleton.set_bone_pose_position(bone, clip.position_track_interpolate(track, 0.0))
				Animation.TYPE_ROTATION_3D: skeleton.set_bone_pose_rotation(bone, clip.rotation_track_interpolate(track, 0.0))
	var gun := _pose("item_held")
	for hand: String in ["LeftHand", "RightHand"]:
		grips.append(gun.affine_inverse() * _pose(hand))
	for prop: String in ["item_prop_magazine", "item_prop_charging_handle"]:
		var node := skeleton.find_child(prop, true, false) as Node3D
		if node != null:
			props.append([node, node.transform, gun.affine_inverse() * _pose("RightHand") * node.transform])
	in_chest = Transform3D(_pose("Chest").basis * (rest.Chest as Transform3D).basis.inverse(), _pose("Chest").origin).affine_inverse() * gun
	for i in kept.size():
		skeleton.set_bone_pose(i, kept[i])


func _pose(bone: String) -> Transform3D:
	return get_skeleton().get_bone_global_pose(bones[bone])


## Zaczyna ruch; ten sam ruch leci dalej. `from` = sekunda, od której zacząć.
func act(next: String, speed := 1.0, from := 0.0) -> void:
	pace = speed
	var running := want > 0.0
	want = 1.0
	if next == act_name and running:
		return
	if influence > 0.02:
		before = _now_mix()
		fade = 0.0
	if running and slung():                                        # karabin już wisi, nie przekłada go drugi raz
		from = maxf(from, library()[next].get("ready", 0.0))
	act_name = next
	time = from
	active = true


## Karabin wisi na plecach.
func slung() -> bool:
	return act_name != "" and library()[act_name].get("slung", false) and time >= library()[act_name].get("ready", 0.0) * 0.5


func stop() -> void:
	want = 0.0
	turn = 0.0
	shift = Vector3.ZERO


## Po ruchu ciało zostaje w ostatniej pozie na stałe i nic już nie kosztuje.
func freeze() -> void:
	freezing = true


func _settle() -> void:
	var skeleton := get_skeleton()
	active = false
	want = 0.0
	influence = 0.0
	for i in frozen.size():
		skeleton.set_bone_pose(i, frozen[i])


func acting() -> bool:
	return want > 0.0


func length() -> float:
	return library()[act_name].keys[-1][0] if act_name != "" else 0.0


func done() -> bool:
	return act_name == "" or (not library()[act_name].has("loop") and time >= length())


func advance(dt: float) -> void:
	var skeleton := get_skeleton()
	var spin := 0.0
	if skeleton.rotation.y != turn or skeleton.position != shift:
		var was := skeleton.rotation.y
		var rate := 4.5 if ease_s <= BLEND else minf(2.6, 0.5 + absf(turn - was) * 3.0)
		skeleton.rotation.y = move_toward(was, turn, dt * rate)
		skeleton.position = skeleton.position.move_toward(shift, dt * 1.6)
		spin = absf(skeleton.rotation.y - was)
	turned += spin
	turning = move_toward(turning, 1.0 if spin > 0.002 else 0.0, dt * 5.0)
	breath += dt * TAU * lerpf(0.26, 0.62, effort)
	drift += dt
	if want <= 0.0 and influence <= 0.0:
		if active:
			active = false
			for prop: Array in props:
				(prop[0] as Node3D).transform = prop[1]
			act_name = ""
		return
	time += dt * pace
	fade = minf(fade + dt / ease_s, 1.0)
	# Rusza i dochodzi miękko, w środku szybciej.
	influence = move_toward(influence, want, dt / (ease_s * 0.65) * (0.35 + 2.6 * influence * (1.0 - influence)))


## Mieszanka pokazana w ostatniej klatce, razem z niedokończonym przejściem: nowy ruch rusza dokładnie z niej.
func _now_mix() -> Array:
	if mix.is_empty() and act_name != "":
		return _weights(time)
	return mix.filter(func(part): return absf(part[1]) > 0.004)


func _sample() -> void:
	mix = _weights(time)
	mix_head = _weights(time + HEAD_LEAD)
	if fade < 1.0:
		var k := smoothstep(0.0, 1.0, fade)
		var lead := smoothstep(0.0, 1.0, minf(fade + HEAD_LEAD / ease_s, 1.0))
		for part: Array in mix:
			part[1] *= k
		for part: Array in mix_head:
			part[1] *= lead
		for part: Array in before:
			mix.append([part[0], part[1] * (1.0 - k)])
			mix_head.append([part[0], part[1] * (1.0 - lead)])


## Pozy i ich wagi w sekundzie `t`. Ruch przechodzi przez pozy łukiem i zwalnia tylko tam, gdzie człowiek naprawdę zostaje
## (dwa razy ta sama poza), więc gest jest jednym ruchem, a nie szeregiem zatrzymań.
func _weights(t: float) -> Array:
	var clip: Dictionary = library()[act_name]
	var keys: Array = clip.keys
	var last: float = keys[-1][0]
	if t > last:
		if clip.has("loop"):
			var from: float = clip.loop
			t = from + fmod(t - from, last - from)
		else:
			t = last
	var i := 0
	while i < keys.size() - 2 and t >= keys[i + 1][0]:
		i += 1
	if keys.size() < 2:
		return [[keys[i][1], 1.0]]
	var n := keys.size()
	var long: float = keys[i + 1][0] - keys[i][0]
	var u := clampf(inverse_lerp(keys[i][0], keys[i + 1][0], t), 0.0, 1.0)
	var u2 := u * u
	var u3 := u2 * u
	var one := 2.0 * u3 - 3.0 * u2 + 1.0
	var two := 3.0 * u2 - 2.0 * u3
	var out: Array = []
	var here: P = keys[i][1]
	var next: P = keys[i + 1][1]
	if here != next:
		# Sąsiednie pozy nadają kierunek; w pętli poprzednikiem pierwszej jest przedostatnia.
		var first := i
		if i > 0:
			first = i - 1
		elif clip.has("loop") and clip.loop <= keys[0][0] and time > last:
			first = n - 2
		var then := i + 2
		if then >= n and clip.has("loop"):
			then = 1 + keys.find_custom(func(key): return key[0] >= clip.loop - 0.001)
		if first != i and keys[first][1] != here:
			var gap: float = (keys[i][0] - keys[first][0]) if first < i else (keys[n - 1][0] - keys[n - 2][0])
			var pull := 0.85 * (u3 - 2.0 * u2 + u) * long / (long + gap)
			two += pull
			out.append([keys[first][1], -pull])
		if then < n and keys[then][1] != next:
			var gap: float = (keys[then][0] - keys[i + 1][0]) if then > i else (keys[then][0] - keys[then - 1][0])
			var pull := 0.85 * (u3 - u2) * long / (long + gap)
			one -= pull
			out.append([keys[then][1], pull])
	out.append([here, one])
	out.append([next, two])
	return out


func _process_modification() -> void:
	var skeleton := get_skeleton()
	if skeleton == null or act_name == "" or influence <= 0.0:
		return
	_sample()
	var legs := 0.0
	var low := 0.0
	var hips_at := Vector3.ZERO
	var turns: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	var foot: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var tilt: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var knee: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	for part: Array in mix:
		var p: P = part[0]
		var w: float = part[1]
		legs += w if p.legs else 0.0
		low += p.drop * w
		hips_at += p.hips * w
		turns[0] += p.pelvis * w
		turns[1] += p.chest * w
		foot[0] += p.fl * w
		foot[1] += p.fr * w
		tilt[0] += p.tl * w
		tilt[1] += p.tr * w
		knee[0] += p.kl * w
		knee[1] += p.kr * w
	for part: Array in mix_head:
		turns[2] += (part[0] as P).head * part[1]
	legs = clampf(legs, 0.0, 1.0)
	# Oddech i drobne kołysanie: nikt żywy nie stoi jak posąg.
	var air := sin(breath) * lerpf(0.016, 0.045, effort)
	turns[1].x -= air
	turns[2].x += air * 0.4
	if loose > 0.0:
		turns[1] += Vector3(sin(drift * 0.53), sin(drift * 0.37 + 1.0) * 1.6, 0) * 0.014 * loose
		turns[2] += Vector3(sin(drift * 0.71) * 0.6, sin(drift * 0.43) + 0.6 * sin(drift * 0.91 + 2.0), sin(drift * 0.33) * 0.5) * 0.045 * loose
		if hips_at.y > 0.6:
			var lean := (sin(drift * 0.41) + 0.4 * sin(drift * 0.97)) * 0.014 * loose
			hips_at.x += lean
			turns[0].z += lean * 1.5
	if tremble > 0.0:
		var s := Time.get_ticks_msec() * 0.001
		turns[1] += Vector3(sin(s * 43.0), sin(s * 37.0), 0) * 0.022 * tremble
		turns[2] += Vector3(sin(s * 51.0), 0, sin(s * 47.0)) * 0.035 * tremble
	# Nogi
	var pelvis := _pose("Hips")
	var planted: Array[Transform3D] = [_pose("LeftFoot"), _pose("RightFoot")]
	var own := Transform3D(Basis.from_euler(turns[0]) * (rest.Hips as Transform3D).basis, hips_at * size)
	pelvis = pelvis.interpolate_with(own, legs)
	pelvis.origin.y -= low * size
	pelvis.origin.z -= low * 0.22 * size
	skeleton.set_bone_global_pose(bones.Hips, pelvis)
	for side in 2:
		var place := Transform3D(Basis.from_euler(tilt[side]) * (rest[LEGS[side][2]] as Transform3D).basis, foot[side] * size)
		if tilt[side].x > 0.2 and place.origin.y < 0.30 * size:          # palce nie wchodzą pod ziemię
			place.origin.y = maxf(place.origin.y, (0.075 + 0.16 * sin(clampf(tilt[side].x, 0.0, PI))) * size)
		place = planted[side].interpolate_with(place, legs)
		if turning > 0.0:                                                # przestępuje, gdy obraca się w miejscu
			place.origin.y += maxf(0.0, sin(turned * 4.5 + side * PI)) * 0.055 * turning
		if not _limb(skeleton, LEGS[side], place.origin, knee[side], Vector3.BACK).is_empty():
			skeleton.set_bone_global_pose(bones[LEGS[side][2]], Transform3D(place.basis, _pose(LEGS[side][2]).origin))
	# Tułów i głowa
	var low_q := Quaternion.from_euler(turns[0])
	var top_q := Quaternion.from_euler(turns[1])
	var head_q := Quaternion.from_euler(turns[2])
	for part: Array in [["Spine", low_q.slerp(top_q, 0.5)], ["Chest", top_q], ["LeftShoulder", null], ["RightShoulder", null], ["Neck", top_q.slerp(head_q, 0.5)], ["Head", head_q]]:
		if part[1] == null:
			skeleton.reset_bone_pose(bones[part[0]])
		else:
			skeleton.set_bone_global_pose(bones[part[0]], Transform3D(Basis(part[1] as Quaternion) * (rest[part[0]] as Transform3D).basis, _pose(part[0]).origin))
	var stride := [planted[1].origin.z - pelvis.origin.z, planted[0].origin.z - pelvis.origin.z]
	# Broń
	var trunk := Transform3D(Basis(top_q), _pose("Chest").origin)
	var skull := Transform3D(Basis(head_q), _pose("Head").origin)
	var gun_at := Vector3.ZERO
	var muzzle := Vector3.ZERO
	var ridge := Vector3.ZERO
	for part: Array in mix:
		var p: P = part[0]
		var carried := trunk * (in_chest.origin + p.gun * size)
		gun_at += (carried if p.on_chest > 0.5 else p.gun * size) * part[1]
		muzzle += ((trunk.basis * p.aim) if p.on_chest > 0.5 else p.aim).normalized() * part[1]
		ridge += ((trunk.basis * p.top) if p.on_chest > 0.5 else p.top).normalized() * part[1]
	muzzle = muzzle.normalized()
	ridge = (ridge - muzzle * ridge.dot(muzzle)).normalized()
	var gun := Transform3D(Basis(ridge, muzzle.cross(ridge), muzzle), gun_at)
	# Ręce
	for side in 2:
		var target := Vector3.ZERO
		var pole := Vector3.ZERO
		var hold := 0.0
		var roll := 0.0
		var loose := 0.0
		var cling := 0.0
		for part: Array in mix:
			var p: P = part[0]
			var w: float = part[1]
			var grip := p.gl if side == 0 else p.gr
			var on_head := p.sl if side == 0 else p.sr
			var at := p.hl if side == 0 else p.hr
			var free := skull * at if on_head > 0.5 else at * size + Vector3(0, absf(stride[side]) * 0.25, stride[side]) * p.swing
			target += free.lerp((gun * grips[side]).origin, grip) * w
			pole += (p.el if side == 0 else p.er) * w
			roll += (p.rl if side == 0 else p.rr) * w
			hold += grip * w
			loose += p.open * w
			cling += on_head * w
		hold = clampf(hold, 0.0, 1.0)
		cling = clampf(cling, 0.0, 1.0)
		_reach(skeleton, side, target, pole, gun.basis * grips[side].basis, hold, roll, skull, cling)
		if fine and loose * (1.0 - hold) > 0.02:
			_relax(skeleton, side, loose * (1.0 - hold) * 0.75)
	skeleton.set_bone_global_pose(bones.item_held, gun)
	if unarmed:
		skeleton.set_bone_pose_scale(bones.item_held, Vector3.ONE * 0.001)
	skull_at = skull
	left_hand_at = _pose("LeftHand")
	_carry(skeleton, skull)
	var hand := _pose("RightHand").affine_inverse() * gun
	for prop: Array in props:
		(prop[0] as Node3D).transform = (prop[1] as Transform3D).interpolate_with(hand * (prop[2] as Transform3D), influence)
	if freezing and frozen.is_empty() and influence >= 1.0 and (done() or library()[act_name].has("loop")):
		for i in skeleton.get_bone_count():
			frozen.append(skeleton.get_bone_pose(i))
		_settle.call_deferred()


## Przedmioty: lornetka przy oczach, mapa między dłońmi, papieros w palcach albo w ustach, reszta w lewej dłoni.
func _carry(skeleton: Skeleton3D, skull: Transform3D) -> void:
	var clip: Dictionary = library()[act_name]
	var window: Array = clip.get("prop", [INF, INF])
	if not is_instance_valid(held):
		held = null
	if not is_instance_valid(held_r):
		held_r = null
	for thing: Node3D in [held, held_r]:
		if thing != null:
			thing.visible = time >= window[0] and time <= window[1]
	if held_r != null:
		# Puszka w dłoni zawsze stoi prosto, żeby się nie wylało.
		held_r.transform = _pose("RightHand") * Transform3D((rest.RightHand as Transform3D).basis.inverse()) * Transform3D(Basis.IDENTITY, Vector3(-0.085, -0.045, 0.01) * size)
		held_r.basis = Basis(Vector3.UP, -0.6)
	if held == null:
		return
	if act_name == "binoculars":
		held.transform = skull * Transform3D(Basis.IDENTITY, Vector3(0, 0.045, 0.13) * size)
	elif act_name.begins_with("smoke"):
		var lips := skull * Transform3D(Basis(Vector3.RIGHT, 0.12), LIPS * size)
		var tips := skeleton.get_bone_global_pose(skeleton.find_bone("finger2_2_l")).origin.lerp(skeleton.get_bone_global_pose(skeleton.find_bone("finger3_2_l")).origin, 0.5)
		var wrist := _pose("LeftHand")
		var reach := (tips - wrist.origin).normalized()
		var out := (skull.origin + skull.basis.z * 0.4 - tips).slide(reach).normalized() if reach.length() > 0.5 else skull.basis.z
		var in_hand := Transform3D(Basis.looking_at(out, reach, true), tips - out * 0.022)
		var near := 1.0 - smoothstep(0.045, 0.13, tips.distance_to(lips.origin + lips.basis.z * 0.03))
		for part: Array in clip.get("lips", []):
			if time >= part[0] and time <= part[1]:
				near = 1.0
		held.transform = in_hand.interpolate_with(lips, near)
	elif act_name == "eat" and held_r != null:
		# Łyżka celuje w puszkę, a przy twarzy w usta.
		var grip := skeleton.get_bone_global_pose(skeleton.find_bone("finger2_2_l")).origin.lerp(_pose("LeftHand").origin, 0.25)
		var lips := skull * (LIPS * size)
		var bowl := (held_r.transform * Vector3(0, 0.05, 0)).lerp(lips, 1.0 - smoothstep(0.14, 0.26, grip.distance_to(lips)))
		held.transform = Transform3D(Basis.looking_at((bowl - grip).normalized(), Vector3.UP, true), grip)
	elif act_name == "map":
		var a := _pose("LeftHand").origin
		var b := _pose("RightHand").origin
		var across := (a - b).normalized()
		var face := (skull.origin - (a + b) * 0.5).slide(across).normalized()
		held.transform = Transform3D(Basis(across, across.cross(face) * -1.0, face), (a + b) * 0.5 + across.cross(face) * -0.10)
	else:
		held.transform = _pose("LeftHand")


## Ręka do celu; `hold` = na ile dłoń trzyma broń (wtedy jej obrót dyktuje chwyt), skręt rozłożony na przedramię.
func _reach(skeleton: Skeleton3D, side: int, target: Vector3, pole: Vector3, grip: Basis, hold: float, roll: float, skull: Transform3D, cling: float) -> void:
	var chain: Array = ARMS[side]
	var turns := _limb(skeleton, chain, target, pole, Vector3.FORWARD)
	if turns.is_empty():
		return
	var letter: String = chain[3]
	var upper: Quaternion = turns[0]
	var lower: Quaternion = turns[1]
	var along: Vector3 = turns[2]
	var free := Quaternion(along, roll) * lower
	var held := (grip * (rest[chain[2]] as Transform3D).basis.inverse()).get_rotation_quaternion()
	if cling > 0.02:                                             # dłoń płasko na hełmie, palce ku środkowi
		var out := (target - skull * Vector3(0, 0.08, 0)).normalized()
		var inward := skull.basis * Vector3(-1.0 if side == 0 else 1.0, 0.5, 0.0)
		inward = (inward - out * inward.dot(out)).normalized()
		var flat := _frame(inward, -out) * _frame(Vector3.RIGHT if side == 0 else Vector3.LEFT, Vector3.DOWN).transposed()
		free = free.slerp(flat.get_rotation_quaternion(), cling)
	var hand := free.slerp(held, hold)
	var twist := hand * lower.inverse()
	var angle := 2.0 * atan2(Vector3(twist.x, twist.y, twist.z).dot(along), twist.w)
	angle = clampf(wrapf(angle, -PI, PI), -2.4, 2.4)
	_turn(skeleton, chain[2], hand)
	if not fine:
		return
	# Kości skrętu wiszą na ramieniu, przedramieniu albo dłoni, więc wystarczy im obrót względem rodzica.
	var from_lower := lower.inverse()
	_twist(skeleton, "elbow_mid_" + letter, from_lower * upper.slerp(lower, 0.5))
	_twist(skeleton, "hand_mid_" + letter, hand.inverse() * (Quaternion(along, angle) * lower).slerp(hand, 0.5))
	for k in 4:
		_twist(skeleton, FOREARM[side][k], from_lower * Quaternion(along, angle * (k + 1) / 5.0) * lower)
	for k in 3:
		_twist(skeleton, UPPER_ARM[side][k], Quaternion.IDENTITY)


func _twist(skeleton: Skeleton3D, bone: String, by: Quaternion) -> void:
	if not twists.has(bone):
		if not bones.has(bone):
			return
		var parent := skeleton.get_bone_name(skeleton.get_bone_parent(bones[bone]))
		twists[bone] = [bones[bone], (rest[parent] as Transform3D).basis.get_rotation_quaternion().inverse(), (rest[bone] as Transform3D).basis.get_rotation_quaternion()]
	var part: Array = twists[bone]
	skeleton.set_bone_pose_rotation(part[0], (part[1] as Quaternion) * by * (part[2] as Quaternion))


func _relax(skeleton: Skeleton3D, side: int, by: float) -> void:
	if fingers[side].is_empty():
		for finger in range(1, 6):
			for joint in range(1, 4):
				var bone := skeleton.find_bone(FINGERS[side] % [finger, joint])
				if bone >= 0:
					fingers[side].append([bone, skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()])
	for part: Array in fingers[side]:
		skeleton.set_bone_pose_rotation(part[0], skeleton.get_bone_pose_rotation(part[0]).slerp(part[1], by))


## Punkt podany względem głowy (jak LIPS) w układzie ciała, dla pozy stojącej albo siedzącej: tak dłoń trafia do ust.
static func near_head(p: P, at: Vector3) -> Vector3:
	var low := Basis(Quaternion.from_euler(p.pelvis).slerp(Quaternion.from_euler(p.chest), 0.5))
	var top := Basis.from_euler(p.chest)
	var neck := Basis(Quaternion.from_euler(p.chest).slerp(Quaternion.from_euler(p.head), 0.5))
	var hips := p.hips if p.legs else Vector3(0, 0.98 - p.drop, 0)
	return hips + Basis.from_euler(p.pelvis) * SPINE[0] + low * SPINE[1] + top * SPINE[2] + neck * SPINE[3] + Basis.from_euler(p.head) * at


## Wszystkie ruchy: {"keys": [[sekunda, poza], ...], "loop": sekunda początku pętli}.
static func library() -> Dictionary:
	if acts.is_empty():
		preload("res://godot/scripts/match/SoldierActs.gd").fill(acts)
	return acts
