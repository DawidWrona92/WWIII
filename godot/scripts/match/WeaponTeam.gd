class_name WeaponTeam
extends RefCounted
## Ładowniczy przy moździerzu i wyrzutni: podają i ładują w rytmie strzałów z symulacji. Ruch jest funkcją czasu od strzału
## i czasu do następnego, więc nabój jest nad lufą, gdy pada strzał, przy każdym tempie gry i w pauzie.

const DIR := "res://assets/out/weapons/"
## Wszystko w układzie broni z CrewWeapon.KIT (+z lufa, +x lewa). `men` = miejsca kolejnych ładowniczych, `top` = wylot.
const TEAMS := {
	"m224_mortar": {"way": "mortar", "round": "bomb_us", "box": "bomb_box_us", "top": Vector3(0, 0.972, 0.477), "axis": Vector3(0, 0.89, 0.455), "length": 0.245,
		"men": [Vector3(-0.52, 0, 0.22), Vector3(-1.25, 0, -0.42)], "box_at": Vector3(-1.52, 0, 0.18), "stand": 0.20},
	"podnos_2b14": {"way": "mortar", "round": "bomb_su", "box": "bomb_box_su", "top": Vector3(0, 1.152, 0.573), "axis": Vector3(0, 0.895, 0.445), "length": 0.33,
		"men": [Vector3(0.54, 0, 0.30), Vector3(1.28, 0, -0.36)], "box_at": Vector3(1.55, 0, 0.24), "stand": 0.12},
	"bgm71_tow": {"way": "tube", "round": "missile_tube_us", "box": "missile_tube_us", "seat": Vector3(-0.07, 1.079, 0.20), "back": 1.25, "men": [Vector3(-0.60, 0, -1.10)], "box_at": Vector3(-1.25, 0.09, -0.95), "stand": 0.12},
	"fagot_9k111": {"way": "tube", "round": "missile_tube_su", "box": "missile_tube_su", "seat": Vector3(0, 0.545, 0.0), "back": 0.0, "men": [Vector3(-0.62, 0, -0.22)], "box_at": Vector3(-1.15, 0.07, -0.05), "stand": -1.0},
}
const KNEEL := {"hips": Vector3(0, 0.50, 0), "feet": [Vector3(0.14, 0.09, 0.34), Vector3(-0.12, 0.13, -0.42)], "foot_tilt": [0.0, 0.95], "knees": [Vector3(0.25, 0.6, 1.0), Vector3(-0.15, -1.0, 0.5)]}
const NEAR_M := 0.35
const TAKE_S := 0.35

var view: Node3D
var squad: SquadController
var spec: Dictionary = {}
var gunner := -1
var helpers: Array[int] = []
var poses: Dictionary = {}           # numer -> CrewPose
var ready: Dictionary = {}           # numer -> stoi na miejscu i pracuje
var item: Node3D                     # to, co jest w rękach
var box: Array[Node3D] = []
var shot_at := -INF
var shots := 0
var cycle_s := 12.0
var working := false


## Zespół tego oddziału albo null.
static func of(owner_view: Node3D) -> WeaponTeam:
	var team := WeaponTeam.new()
	team.view = owner_view
	team.squad = owner_view.squad
	for i in team.squad.member_nodes.size():
		if not team.squad.alive_mask[i]:
			continue
		var member: Node3D = team.squad.member_nodes[i]
		if TEAMS.has(String(member.get_meta("weapon", ""))):
			team.gunner = i
			team.spec = TEAMS[String(member.get_meta("weapon"))]
		elif Array(member.get_meta("abilities", [])).any(func(a): return String(a).begins_with("podawanie") or String(a) == "przeladowanie_ppk"):
			team.helpers.append(i)
	return team if team.gunner >= 0 and not team.helpers.is_empty() else null


func weapon() -> Node3D:
	if not squad.alive_mask[gunner] or not is_instance_valid(squad.member_nodes[gunner]):
		return null
	var own := squad.member_nodes[gunner].find_child("CrewWeapon", true, false) as CrewWeapon
	return own.placed if own != null and is_instance_valid(own.placed) and own.placed.visible else null


func fired(second: float, reload_s: float) -> void:
	if reload_s > 2.0:
		cycle_s = reload_s
	elif shots > 0 and second - shot_at > 3.0 and second - shot_at < 60.0:
		cycle_s = second - shot_at
	shot_at = second
	shots += 1


func muzzle() -> Vector3:
	var tube := weapon()
	if tube == null:
		return Vector3.INF
	var end := tube.find_child("muzzle", true, false) as Node3D
	return end.global_position if end != null else tube.global_position + Vector3.UP


func serving(i: int) -> bool:
	return working and (i == gunner or helpers.has(i))


## Miejsce i kierunek patrzenia ładowniczego: [punkt, kierunek] albo pusta tablica.
func place(i: int) -> Array:
	var slot := _alive().find(i)
	var tube := weapon() if working else null
	if tube == null or slot < 0 or slot >= spec.men.size():
		return []
	var frame := tube.global_transform.orthonormalized()
	var at: Vector3 = frame * (spec.men[slot] as Vector3)
	at.y = view.terrain.height_at(at.x, at.z)
	var goal: Vector3 = frame * ((spec.top if spec.way == "mortar" else spec.seat - Vector3(0, 0, 0.45)) as Vector3) if slot == 0 else frame * (spec.box_at as Vector3)
	var face := goal - at
	face.y = 0.0
	return [at, face.normalized()]


func _alive() -> Array:
	return helpers.filter(func(i): return squad.alive_mask[i])


func tick(dt: float, near: bool, pressure: float) -> void:
	var tube := weapon()
	var cooling: bool = view._smooth_sim_s - shot_at < cycle_s
	working = near and tube != null and view.halted and not view.garrisoned and view.boarding_acts.is_empty() and pressure < 65.0 \
		and (cooling or view.sim_second < view.engaged_until or bool(view.unit.get("aiming", false)))
	var crew := _alive()
	if item != null and is_instance_valid(item):
		item.visible = false
	for k in crew.size():
		var i: int = crew[k]
		var member: Node3D = squad.member_nodes[i]
		var spot := place(i)
		var here: bool = not spot.is_empty() and not view.member_moving.has(i) and Vector2(member.global_position.x - spot[0].x, member.global_position.z - spot[0].z).length() < NEAR_M
		ready[i] = here
		var pose: CrewPose = poses.get(i)
		if here and pose == null:
			pose = CrewPose.new()
			pose.name = "LoaderPose"
			pose.influence = 0.0
			pose.active = false
			for bones: Node in member.find_children("*", "Skeleton3D", true, false):
				if (bones as Skeleton3D).find_bone("item_held") >= 0:
					bones.add_child(pose)
					break
			poses[i] = pose
		if pose == null or not is_instance_valid(pose):
			continue
		pose.influence = move_toward(pose.influence, 1.0 if here else 0.0, dt / TAKE_S)
		if pose.active != (pose.influence > 0.0):
			pose.active = pose.influence > 0.0
			for loose: Node in member.find_children("*item_prop_*", "", true, false):   # magazynek i zamek znikają razem z karabinem
				if loose is Node3D:
					loose.visible = not pose.active
		if here:
			if spec.way == "mortar":
				_mortar(k, member, pose, tube)
			else:
				_tube(member, pose, tube)
	_boxes(tube)


func fell(i: int) -> void:
	var pose: CrewPose = poses.get(i)
	if pose != null and is_instance_valid(pose):
		pose.active = false
		pose.queue_free()
	poses.erase(i)
	if i == gunner:
		_boxes(null)


func leave() -> void:
	for i: int in poses.keys():
		if is_instance_valid(poses[i]):
			poses[i].active = false
			poses[i].queue_free()
	poses.clear()
	for thing: Node3D in box + ([item] if item != null else []):
		thing.queue_free()
	box.clear()
	item = null


func _boxes(tube: Node3D) -> void:
	if tube != null and working and box.is_empty():
		for n in (1 if spec.way == "mortar" else 2):
			var thing := (load(DIR + spec.box + ".glb") as PackedScene).instantiate() as Node3D
			thing.top_level = true
			view.add_child(thing)
			_paint(thing)
			box.append(thing)
		item = (load(DIR + spec.round + ".glb") as PackedScene).instantiate() as Node3D
		item.top_level = true
		item.visible = false
		view.add_child(item)
		_paint(item)
	for n in box.size():
		box[n].visible = tube != null and view.near_camera
		if box[n].visible:
			var frame := tube.global_transform.orthonormalized()
			var at: Vector3 = frame * ((spec.box_at as Vector3) + (Vector3(-0.20 * n, 0, 0.06 * n) if spec.way == "tube" else Vector3.ZERO))
			at.y = view.terrain.height_at(at.x, at.z) + float(spec.box_at.y)
			box[n].global_transform = Transform3D(frame.basis * Basis(Vector3.UP, 0.12 * (1 - 2 * n)), at)


static func _paint(thing: Node3D) -> void:
	for part: MeshInstance3D in thing.find_children("*", "MeshInstance3D", true, false):
		part.visibility_range_end = 160.0
		for index in part.mesh.get_surface_count():
			var paint := part.mesh.surface_get_material(index) as StandardMaterial3D
			if paint != null:
				paint.vertex_color_use_as_albedo = true


## Sekunda od strzału i ułamek ładowania 0..1 (1 = gotowe, czeka na strzał).
func _phase() -> Vector2:
	if shots == 0:
		return Vector2(1000.0, 1.0)
	var since: float = maxf(view._smooth_sim_s - shot_at, 0.0)
	return Vector2(since, clampf(since / cycle_s, 0.0, 1.0))


static func _s(t: float, from: float, to: float) -> float:
	return smoothstep(from, to, t)


func _stance(member: Node3D, pose: CrewPose, kneel: bool, drop: float) -> void:
	var man := member.global_transform.orthonormalized()
	if kneel:
		pose.hips = man * (KNEEL.hips as Vector3)
		pose.hips_tilt = 0.10
		for side in 2:
			pose.feet[side] = man * (KNEEL.feet[side] as Vector3)
			pose.foot_tilt[side] = KNEEL.foot_tilt[side]
			pose.knees[side] = KNEEL.knees[side]
		pose.drop = 0.0
	else:
		pose.hips = Vector3.INF
		pose.feet[0] = Vector3.INF
		pose.feet[1] = Vector3.INF
		pose.drop = drop
	pose.look = Vector3.INF
	pose.palms[0] = 0.0
	pose.palms[1] = 0.0


func _ears(member: Node3D, pose: CrewPose, tall: float) -> void:
	var man := member.global_transform.orthonormalized()
	var head := man * Vector3(0, tall, 0.05 + sin(pose.lean) * 0.5)
	pose.hands[0] = head + man.basis.x * 0.12
	pose.hands[1] = head - man.basis.x * 0.12


func _grip(member: Node3D, pose: CrewPose, axis: Vector3, apart: float) -> void:
	var left := member.global_basis.x.normalized()
	var along := axis.normalized() * (1.0 if axis.dot(left) >= 0.0 else -1.0) * apart
	pose.hands[0] = item.global_position + along + left * 0.04 + Vector3.DOWN * 0.03
	pose.hands[1] = item.global_position - along - left * 0.04 + Vector3.DOWN * 0.03


## Granat w dłoniach nad wylotem; po strzale skulenie, sięgnięcie do podającego i z powrotem nad lufę.
func _mortar(k: int, member: Node3D, pose: CrewPose, tube: Node3D) -> void:
	if item == null:
		return
	var t := _phase()
	var frame := tube.global_transform.orthonormalized()
	var top: Vector3 = frame * (spec.top as Vector3)
	var axis: Vector3 = (frame.basis * (spec.axis as Vector3)).normalized()
	var over := top + axis * (float(spec.length) * 0.5 + 0.03)
	var hand_over := (frame * ((spec.men[0] as Vector3).lerp(spec.men[1], 0.52))) + Vector3.UP * 0.82
	var bin: Vector3 = frame * (spec.box_at as Vector3) + Vector3.UP * 0.30
	var nose_up := Basis.looking_at(axis, frame.basis.x, true)    # stabilizatorem w lufę
	var alone: bool = _alive().size() < 2 or not ready.get(_alive()[1], false)
	var pick := 0.16
	var given := 0.36
	var u := t.y
	# Gdzie jest granat.
	var from := bin if u < given else hand_over
	var at := bin.lerp(hand_over, _s(u, pick, given)) if u < given else hand_over.lerp(over, _s(u, given + 0.05, 0.62))
	item.visible = u > pick - 0.02 or t.x < 0.12
	if t.x < 0.12:
		at = over - axis * (t.x / 0.12) * float(spec.length)
	var turn := Basis(Vector3.UP, 0.0) if from == bin and u < given else nose_up
	item.global_transform = Transform3D(nose_up if u >= given or t.x < 0.12 else turn.slerp(nose_up, _s(u, pick, given)), at)
	if k == 0:
		var duck := _s(t.x, 0.10, 0.35) * (1.0 - _s(t.x, 1.3, 1.8))
		_stance(member, pose, false, float(spec.stand) + 0.24 * duck)
		pose.lean = lerpf(0.24, 0.62, duck)
		pose.look = over
		if t.x < 0.14:
			_grip(member, pose, member.global_basis.x, 0.05)
		elif duck > 0.3:
			pose.look = Vector3.INF
			_ears(member, pose, 1.66 - pose.drop)
		elif u > (given - 0.12 if not alone else pick) and item.visible:
			pose.look = item.global_position
			_grip(member, pose, member.global_basis.x, 0.05)
			if u > 0.62:
				pose.look = view._active_aim() if view._active_aim() != Vector3.INF else over
		else:
			pose.look = hand_over
			pose.hands[0] = Vector3.INF
			pose.hands[1] = Vector3.INF
	else:
		_stance(member, pose, true, 0.0)
		pose.lean = 0.35 + 0.15 * (1.0 - _s(u, pick, given))
		pose.look = bin
		if t.x > 0.0 and t.x < 1.2:
			_ears(member, pose, 1.10)
		elif u > pick - 0.08 and u < given + 0.03:
			pose.look = item.global_position if u > pick else bin
			if item.visible:
				_grip(member, pose, member.global_basis.x, 0.06)
			else:
				_rummage(member, pose, bin, 0.0)
		else:
			_rummage(member, pose, bin, 1.0)


func _rummage(member: Node3D, pose: CrewPose, bin: Vector3, much: float) -> void:
	var s: float = view._smooth_sim_s
	var left := member.global_basis.x.normalized()
	pose.hands[0] = bin + left * (0.13 + 0.04 * sin(s * 1.7) * much) + Vector3.UP * 0.04 * maxf(sin(s * 1.3), 0.0) * much
	pose.hands[1] = bin - left * (0.13 + 0.05 * sin(s * 1.2 + 1.0) * much)


## Nowa rura z pociskiem: ze stosu na ramię wyrzutni.
func _tube(member: Node3D, pose: CrewPose, tube: Node3D) -> void:
	if item == null or box.is_empty():
		return
	var t := _phase()
	var frame := tube.global_transform.orthonormalized()
	var seat: Vector3 = frame * (spec.seat as Vector3)
	var ready_at := seat - frame.basis.z * float(spec.back) - frame.basis.x * 0.30 if float(spec.back) > 0.0 else seat + Vector3.UP * 0.22 - frame.basis.x * 0.10
	var stack := box[0].global_position + Vector3.UP * 0.10
	var kneel: bool = float(spec.stand) < 0.0
	var u := t.y
	var low := _s(u, 0.14, 0.24) * (1.0 - _s(u, 0.30, 0.42))
	_stance(member, pose, kneel, float(spec.stand) + 0.36 * low)
	pose.lean = (0.30 if kneel else 0.18) + 0.45 * low
	var man := member.global_transform.orthonormalized()
	var chest := man * Vector3(0, 0.62 if kneel else 1.05, 0.36)
	var carrying := u > 0.27 and u < 0.92
	if t.x < 1.4 and shots > 0:                                  # odwrócony od podmuchu, dłonie na uszach
		pose.lean = 0.55
		_ears(member, pose, 1.06 if kneel else 1.52)
		return
	if carrying:
		var at := stack.lerp(chest, _s(u, 0.27, 0.42)).lerp(ready_at, _s(u, 0.48, 0.66)).lerp(seat, _s(u, 0.72, 0.90))
		item.global_transform = Transform3D(frame.basis.orthonormalized(), at)
		item.visible = u < 0.90
		pose.look = at
		var hold := item.global_position
		if float(spec.back) > 0.0:                                 # przy wsuwaniu dłonie zostają na tylnym końcu
			hold = item.global_position.lerp(item.global_position - frame.basis.z * 0.50, _s(u, 0.70, 0.88))
		pose.hands[0] = hold + frame.basis.z * 0.20 * signf(frame.basis.z.dot(man.basis.x)) + Vector3.DOWN * 0.07
		pose.hands[1] = hold - frame.basis.z * 0.20 * signf(frame.basis.z.dot(man.basis.x)) + Vector3.DOWN * 0.07
		return
	if u <= 0.27:
		pose.look = stack
		if u > 0.16:
			pose.hands[0] = stack + frame.basis.z * 0.20 * signf(frame.basis.z.dot(man.basis.x))
			pose.hands[1] = stack - frame.basis.z * 0.20 * signf(frame.basis.z.dot(man.basis.x))
		else:
			pose.hands[0] = Vector3.INF
			pose.hands[1] = Vector3.INF
		return
	# Gotowe: klepnięcie w ramię celowniczego i skulenie z dłońmi przy uszach.
	var mate: Node3D = squad.member_nodes[gunner]
	if t.x < 900.0 and u < 0.975:
		pose.hands[0] = Vector3.INF
		pose.hands[1] = mate.global_position + Vector3.UP * (0.40 if kneel else 1.0) - frame.basis.x * 0.18
		pose.look = pose.hands[1]
	else:
		pose.lean = 0.42
		_ears(member, pose, 1.06 if kneel else 1.56 - float(spec.stand))
