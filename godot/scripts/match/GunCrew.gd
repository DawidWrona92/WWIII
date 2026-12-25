class_name GunCrew
extends Node3D
## Obsługa działa holowanego: ludzie z obsady jednostki w symulacji, każdy ze swoim zadaniem.
## Ruchy są funkcją czasu od ostatniego strzału i czasu ładowania z symulacji, więc zgrywają się z szybkostrzelnością
## przy każdym tempie gry i w pauzie: kto ma zdążyć przed strzałem, ten zdąży.

const DIR := "res://assets/out/"
const HIDE_M := 700.0
const WALK_MPS := 1.4               # tempo, dla którego klipy kroku i biegu nie ślizgają stóp
const RUN_MPS := 3.4
const EMPTIES := 10

## Obsada w kolejności listy załogi w symulacji (`roles` karty) i zadania; czasy w sekundach cyklu wzorcowego `cycle`.
## Położenia w układzie działa: +z lufa, +x lewa strona, y nad ziemią.
const GUNS := {
	"us_art": {
		"cycle": 20.0, "men": ["us_sl", "us_rifle_v5", "us_rifle_v3", "us_rifle_v2", "us_rifle_v6", "us_rifle_v4"],
		"tasks": ["lead", "gunner", "loader", "breech", "supply", "supply2"],
		"round": "gun_round_105", "charge": "", "empty": "gun_empty_105", "crate": "gun_crate_us",
		"crate_at": Vector3(-2.05, 0, -3.0), "crate_yaw": 0.35, "rack": Vector3(-1.95, 0.62, -2.85),
		"lead": Vector3(2.1, 0, -2.7), "gunner": Vector3(0.95, 0, -0.80), "breech": Vector3(0.88, 0, -1.55),
		"load": Vector3(-0.90, 0, -1.72), "wait": Vector3(-1.35, 0, -2.05), "pick": Vector3(-1.50, 0, -2.55), "charge_load": Vector3.ZERO, "charge_wait": Vector3.ZERO, "charge_pick": Vector3.ZERO,
		"supply": Vector3(-2.65, 0, -2.75), "supply2": Vector3(-2.35, 0, -3.95),
		"sight": Vector3(0.36, 0.30, 0.36), "wheel": Vector3(0.52, 0.62, -0.78), "wheel_r": 0.14,
		"lever": Vector3(0.24, 0.0, -0.28), "bore": Vector3(0, 0.02, -0.34), "length": 0.80, "falls": Vector3(0.0, 0.06, -2.1),
		"elevation": [22.0, 40.0], "load_at": 10.0,
		"push": [
			[Vector3(0.55, 0, -3.7), Vector3(0.24, 0.5, -3.18), Vector3(0.04, 0.68, -3.5), 1.35, 0.17],
			[Vector3(0.95, 0, -0.8), Vector3(1, 0.7, -0.18), Vector3(0.8, 0.7, -0.18), 0.75, 0.06],
			[Vector3(-0.95, 0, -0.8), Vector3(-0.8, 0.7, -0.18), Vector3(-1, 0.7, -0.18), 0.75, 0.06],
			[Vector3(-0.55, 0, -3.7), Vector3(-0.04, 0.68, -3.5), Vector3(-0.24, 0.5, -3.18), 1.35, 0.17],
			[Vector3(0.88, 0, -2.05), Vector3(0.6, 0.55, -1.5), Vector3(0.55, 0.54, -1.72), 1.35, 0.17],
			[Vector3(-0.88, 0, -2.05), Vector3(-0.55, 0.54, -1.72), Vector3(-0.6, 0.55, -1.5), 1.35, 0.17]],
	},
	"vdv_d30": {
		"cycle": 20.0, "men": ["vdv_sl", "vdv_rifle_v6", "vdv_rifle_v2", "vdv_rifle_v3", "vdv_rifle_v5", "vdv_rifle_v4"],
		"tasks": ["lead", "gunner", "loader", "charge", "breech", "supply"],
		"round": "gun_shell_122", "charge": "gun_charge_122", "empty": "gun_empty_122", "crate": "gun_crate_su",
		"crate_at": Vector3(0, 0, -4.7), "crate_yaw": PI, "rack": Vector3(-0.36, 0.30, -4.6),
		"lead": Vector3(2.0, 0, -2.6), "gunner": Vector3(0.88, 0, -0.62), "breech": Vector3(-0.78, 0, -1.10),
		"load": Vector3(-0.52, 0, -2.12), "wait": Vector3(-1.05, 0, -2.75), "pick": Vector3(-0.50, 0, -4.05), "charge_load": Vector3(0.52, 0, -2.12), "charge_wait": Vector3(1.0, 0, -2.85), "charge_pick": Vector3(0.50, 0, -4.05),
		"supply": Vector3(0.05, 0, -5.45), "supply2": Vector3(-1.3, 0, -4.7),
		"sight": Vector3(0.40, 0.33, -0.36), "wheel": Vector3(0.48, 0.84, -0.34), "wheel_r": 0.14,
		"lever": Vector3(-0.27, -0.10, -1.10), "bore": Vector3(0, 0.0, -1.34), "length": 0.56, "falls": Vector3(0.45, 0.07, -2.6),
		"elevation": [20.0, 32.0], "load_at": 8.0,
		"push": [
			[Vector3(0.95, 0, -0.85), Vector3(0.94, 0.76, -0.24), Vector3(0.76, 0.76, -0.24), 0.7, 0.04],
			[Vector3(-0.95, 0, -0.85), Vector3(-0.76, 0.76, -0.24), Vector3(-0.94, 0.76, -0.24), 0.7, 0.04],
			[Vector3(0.34, 0, -2.02), Vector3(0.17, 0.9, -1.36), Vector3(0.04, 0.8, -1.42), 0.55, 0],
			[Vector3(-0.34, 0, -2.02), Vector3(-0.04, 0.8, -1.42), Vector3(-0.17, 0.9, -1.36), 0.55, 0],
			[Vector3(0.66, 0, -1.52), Vector3(0.22, 0.88, -1), Vector3(0.2, 0.82, -1.2), 0.55, 0],
			[Vector3(-0.66, 0, -1.52), Vector3(-0.2, 0.82, -1.2), Vector3(-0.22, 0.88, -1), 0.55, 0]],
	},
	"vdv_zu": {
		"cycle": 10.0, "men": ["vdv_rifle_v4", "vdv_rifle_v2", "vdv_rifle_v3", "vdv_rifle_v5"],
		"tasks": ["seat_l", "seat_r", "box_l", "box_r"],
		"round": "gun_magazine_23", "charge": "gun_magazine_23", "empty": "", "crate": "gun_crate_zu",
		"push": [
			[Vector3(0.92, 0, -0.85), Vector3(0.92, 0.68, -0.24), Vector3(0.76, 0.68, -0.24), 0.78, 0.06],
			[Vector3(-0.92, 0, -0.85), Vector3(-0.76, 0.68, -0.24), Vector3(-0.92, 0.68, -0.24), 0.78, 0.06],
			[Vector3(0.42, 0, -2.35), Vector3(0.04, 0.54, -1.85), Vector3(0.02, 0.54, -2.08), 1.35, 0.17],
			[Vector3(-0.42, 0, -2.8), Vector3(-0.02, 0.54, -2.53), Vector3(-0.04, 0.54, -2.3), 1.35, 0.17]],
	},
}
## Kto przejmuje zadanie poległego: najpierw bez czego działo nie strzeli.
const NEEDED := ["loader", "gunner", "seat_l", "charge", "breech", "box_l", "box_r", "seat_r"]
const SPARE := ["supply2", "supply", "lead"]

var view: Node3D
var model: Node3D
var kit: Dictionary
var type := ""
var men: Array[Dictionary] = []     # {node, player, pose, task, at, yaw, clip, alive}
var things: Dictionary = {}         # nabój, ładunek, skrzynie
var empties: Array[Node3D] = []
var spent := 0
var shot_at := -INF
var shots := 0
var cycle_s := 20.0
var range_m := 900.0
var now := 0.0
var breech: Node3D
var boxes: Dictionary = {}
var ejected := false
var stowed := true                  # w marszu amunicja jedzie gdzie indziej
var last_yaw := 0.0
var crank := 0.0
var placed := false


var folded := 0.0                   # 1: działo w położeniu marszowym
var trip: Dictionary = {}           # {"carrier", "spec", "out", "t", "step"}: doczepianie działa i wsiadanie albo na odwrót
const PUSH_MPS := 1.3
const TURN_RPS := 0.55
const NEXT_S := 0.8                 # odstęp między ludźmi wchodzącymi na pojazd


static func serves(id: String) -> bool:
	return GUNS.has(id)


func setup(owner_view: Node3D, gun: Node3D, id: String) -> void:
	view = owner_view
	model = gun
	type = id
	kit = GUNS[id]
	cycle_s = kit.cycle
	name = "GunCrew"
	breech = gun.find_child("breech_block", true, false) as Node3D
	for side: String in ["l", "r"]:
		boxes[side] = gun.find_child("ammo_box_" + side, true, false)
	for i in kit.men.size():
		_enlist(i)
	for what: String in ["round", "charge", "crate"]:
		if kit[what] != "":
			things[what] = _thing(kit[what])
	if type == "vdv_zu":
		things["crate_r"] = _thing(kit.crate)
	else:
		things["glasses"] = _thing("binocular")


static func _man(crew: Dictionary, i: int) -> Node3D:
	var path := ""
	for folder: String in ["characters/variants/", "characters/"]:
		if path == "" and ResourceLoader.exists(DIR + folder + crew.men[i] + ".glb"):
			path = DIR + folder + crew.men[i] + ".glb"
	if path == "":
		path = DIR + "characters/%s_rifle.glb" % crew.men[i].get_slice("_", 0)
	var man := (load(path) as PackedScene).instantiate() as Node3D
	preload("res://godot/scripts/SoldierWear.gd").apply(man)
	return man


## Sami ludzie obsługi (na ławkach ciągnika).
static func men_of(id: String) -> Node3D:
	var group := Node3D.new()
	for i in GUNS[id].men.size():
		var node := _man(GUNS[id], i)
		node.name = "Member_%d" % i
		for loose: Node in node.find_children("*item_prop_*", "", true, false):
			if loose is Node3D:
				loose.visible = false
		group.add_child(node)
	return group


func _enlist(i: int) -> void:
	var node := _man(kit, i)
	node.top_level = true
	add_child(node)
	var player := node.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var skeleton: Skeleton3D
	for found: Node in node.find_children("*", "Skeleton3D", true, false):
		skeleton = found as Skeleton3D
	for loose: Node in node.find_children("*item_prop_*", "", true, false):
		if loose is Node3D:
			loose.visible = false
	var pose := CrewPose.new()
	skeleton.add_child(pose)
	pose.prepare()
	for clip: String in ["idle", "walk", "run"]:
		if player.has_animation(clip):
			player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	player.play("idle")
	player.seek(i * 0.71, true)
	men.append({"node": node, "player": player, "pose": pose, "task": kit.tasks[i], "at": Vector3.ZERO, "yaw": 0.0, "clip": "idle", "alive": true, "lift": 0.0})


func _thing(id: String) -> Node3D:
	var node := (load(DIR + "weapons/" + id + ".glb") as PackedScene).instantiate() as Node3D
	node.top_level = true
	node.visible = false
	add_child(node)
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var paint := part.mesh.surface_get_material(index) as StandardMaterial3D
			if paint != null:
				paint.vertex_color_use_as_albedo = true
	return node


## Działo wystrzeliło: od tej chwili liczy się ładowanie.
func fired(second: float, reload_s: float) -> void:
	shot_at = second
	shots += 1
	ejected = false
	if reload_s > 0.5:
		cycle_s = reload_s


## Sekunda cyklu wzorcowego; poza ładowaniem zatrzymana na końcu, w gotowości.
func phase() -> float:
	return clampf((now - shot_at) / cycle_s, 0.0, 1.0) * float(kit.cycle)


func engaged() -> bool:
	return phase() < kit.cycle or view._active_aim() != Vector3.INF or bool(view.unit.get("aiming", false))


## Uniesienie lufy haubicy w stopniach: do strzału stromo, do ładowania nisko.
func elevation(distance: float) -> float:
	if distance >= 0.0:
		range_m = distance
	var high: float = lerpf(kit.elevation[0], kit.elevation[1], clampf(range_m / 2200.0, 0.0, 1.0))
	var t := phase()
	return lerpf(high, kit.load_at, _s(t, 0.9, 2.6) * (1.0 - _s(t, 11.6, 16.2)))


func fell(member: int, how: String, instant: bool, bodies: Node3D, lie_s: float) -> void:
	if member < 0 or member >= men.size() or not men[member].alive:
		return
	var man := men[member]
	man.alive = false
	var node: Node3D = man.node
	var player: AnimationPlayer = man.player
	(man.pose as CrewPose).active = false
	man.pose.queue_free()
	if man.task in NEEDED:                                       # ktoś mniej potrzebny przejmuje robotę
		for spare: String in SPARE:
			var heir := men.filter(func(m): return m.alive and m.task == spare)
			if not heir.is_empty():
				heir[0].task = man.task
				break
	if instant:
		node.visible = false
		return
	var ground: float = view.terrain.height_at(node.global_position.x, node.global_position.z)
	node.global_position.y = ground
	player.speed_scale = 1.0
	for hand: Node in node.find_children("*", "Skeleton3D", true, false):
		var held := (hand as Skeleton3D).find_bone("item_held")
		if held >= 0:
			(hand as Skeleton3D).set_bone_pose_scale(held, Vector3.ONE * 0.001)
	if player.has_animation("death"):
		player.get_animation("death").loop_mode = Animation.LOOP_NONE
		player.play("death", 0.1)
	node.set_meta("fallen", how)
	if bodies != null:
		node.reparent(bodies, true)
	if how != "death":
		var tween := node.create_tween()
		tween.tween_interval(lie_s)
		tween.tween_property(node, "position:y", ground - 1.2, 1.5)
		tween.tween_callback(node.queue_free)


func alive() -> int:
	return men.filter(func(m): return m.alive).size()


static func _s(t: float, from: float, to: float) -> float:
	return smoothstep(from, to, t)


## Punkt układu działa na mapie: kierunek z działa, wysokość z ziemi pod punktem.
func _ground(at: Vector3, around: Node3D = null) -> Vector3:
	var forward: Vector3 = (around if around != null else model).global_basis.z
	var turn := Basis(Vector3.UP, atan2(forward.x, forward.z))
	var p := model.global_position + turn * Vector3(at.x, 0.0, at.z)
	p.y = view.terrain.height_at(p.x, p.z) + at.y
	return p


## Punkt i osie kołyski (uniesionej razem z lufą).
func _cradle(at: Vector3) -> Vector3:
	return (view.cradle_node as Node3D).global_transform * at


func _hull(at: Vector3) -> Vector3:
	return model.global_transform * at


func _process(delta: float) -> void:
	if view == null or not is_instance_valid(model) or view.terrain == null or not view.initialized:
		return
	var dt := delta * maxf(view.game_speed, 0.0)
	now = view._smooth_sim_s
	var camera := get_viewport().get_camera_3d()
	visible = camera == null or camera.global_position.distance_to(model.global_position) < HIDE_M
	if not visible:
		placed = false
		return
	var marching: bool = not view.halted or view.clip == "drive" or not trip.is_empty()
	var fold_to := 1.0 if marching else 0.0
	if folded != fold_to or not placed:
		folded = move_toward(folded, fold_to, dt / 1.8) if placed else fold_to
		TowedGun.fold(model, type, folded)
	var yaw := model.global_rotation.y
	if view.turret_node != null:
		yaw = (view.turret_node as Node3D).global_rotation.y
	crank += clampf(wrapf(yaw - last_yaw, -PI, PI), -0.2, 0.2) * 9.0
	last_yaw = yaw
	if stowed != marching or not placed:
		_stow(marching)
	var t := phase()
	if type != "vdv_zu":
		if breech != null:
			breech.position.y = -0.17 * _s(t, 1.3, 1.9) * (1.0 - _s(t, 10.4, 11.0)) if shots > 0 else 0.0
		if shots > 0 and not ejected and t >= 1.8 and t < 10.0:
			ejected = true
			_eject()
	for thing: String in ["round", "charge", "glasses"]:
		if things.has(thing):
			things[thing].visible = false
	if trip.get("out", false):
		trip.t += dt
	for i in men.size():
		if men[i].alive and not _travelling(men[i], i, dt):
			_direct(men[i], i, t, marching, dt)
	if type == "vdv_zu":
		for side: String in ["l", "r"]:
			if boxes[side] != null:
				boxes[side].visible = marching or not _swapping(side, t)
	placed = true


## Obsługa podprowadza działo do haka i wsiada. Zwraca prawdę, gdy wszyscy są w środku; wołane co klatkę.
func hitch(carrier: Node3D, dt: float) -> bool:
	if carrier.model == null or not TowedGun.can(carrier.unit.type, type):
		return true
	if trip.is_empty():
		trip = {"carrier": carrier, "spec": Boarding.spec_of(carrier.unit.type), "out": false, "t": 0.0, "step": "push"}
	var goal := TowedGun.parked(carrier.model, carrier.unit.type, type, view.terrain)
	if trip.step == "push" and dt > 0.0:
		var to: Vector3 = goal[0]
		var away: Vector3 = ((carrier.model as Node3D).global_basis.z * Vector3(-1, 0, -1)).normalized()
		var from: Vector3 = view.position
		var side := (from - to).slide(Vector3.UP)
		var off_line := (side - away * side.dot(away)).length()
		var stage := to + away * clampf(off_line * 1.2, 0.0, 3.5)  # najpierw na wprost haka, potem do niego
		var gap := Vector2(stage.x - from.x, stage.z - from.z)
		var turned: bool = (view.heading as Vector3).angle_to(goal[1]) < 0.02
		if off_line < 0.06 and side.length() < 0.06 and turned:
			trip.step = "climb"
			trip.t = 0.0
		else:
			var pace := maxf(PUSH_MPS, gap.length() / 8.0)
			var step := gap.normalized() * minf(gap.length(), pace * dt)
			var p := from + Vector3(step.x, 0, step.y)
			p.y = view.terrain.height_at(p.x, p.z)
			view.position = p
			view._turn_towards(goal[1], TURN_RPS * maxf(1.0, pace / 2.0) * dt)
			view._orient(true)
			view.initialized = true
	elif trip.step == "climb":
		trip.t += dt
		return men.all(func(m): return not m.alive or m.get("aboard", false))
	return false


## Działo właśnie odczepiono: stoi tam gdzie jechało, a ludzie schodzą z pojazdu jeden po drugim.
func unhitch(carrier: Node3D) -> void:
	if carrier.model == null or not TowedGun.can(carrier.unit.type, type):
		return
	trip = {"carrier": carrier, "spec": Boarding.spec_of(carrier.unit.type), "out": true, "t": 0.0, "step": "climb"}
	for man in men:
		man.aboard = true
		(man.node as Node3D).visible = false


func travelling() -> bool:
	return not trip.is_empty()


func end_trip() -> void:
	trip = {}
	for man in men:
		if not man.alive:
			continue
		man.erase("aboard")
		(man.node as Node3D).visible = true
		_let_go(man)


func _let_go(man: Dictionary) -> void:
	if man.has("act") and is_instance_valid(man.act):
		(man.act as SoldierPose).influence = 0.0
		(man.act as SoldierPose).stop()
		(man.act as SoldierPose).active = false
	man.erase("climbing")
	(man.pose as CrewPose).active = true


## Człowiek w drodze na pojazd albo z niego; fałsz: robi to co zwykle.
func _travelling(man: Dictionary, index: int, dt: float) -> bool:
	if trip.is_empty() or trip.step != "climb":
		return false
	if not is_instance_valid(trip.carrier) or trip.carrier.wrecked:
		end_trip()
		return false
	var order := men.slice(0, index).filter(func(m): return m.alive).size()
	var side := 1.0 if order % 2 == 0 else -1.0
	var frame := (trip.carrier.model as Node3D).global_transform.orthonormalized()
	var ahead := Vector3(frame.basis.z.x, 0, frame.basis.z.z).normalized()
	var foot := frame * Vector3(side * 0.74, 0, float(trip.spec.rear) - 0.62)
	foot.y = view.terrain.height_at(foot.x, foot.z)
	var node: Node3D = man.node
	if man.has("climbing") and man.act != null:
		man.climbing += dt
		(man.act as SoldierPose).advance(dt)
	if trip.out:
		if not man.get("aboard", false) and not man.has("climbing"):
			return false
		if not man.has("climbing"):
			if trip.t < order * NEXT_S * 0.6:
				return true
			man.climbing = 0.0
			node.visible = true
			_perform(man, "jump:" + String(trip.carrier.unit.type), true)
		var landing := foot - ahead * 0.35
		landing.y = view.terrain.height_at(landing.x, landing.z)
		node.global_transform = Transform3D(Basis.looking_at(-ahead, Vector3.UP, true), landing)
		if man.act == null or (man.act as SoldierPose).done():
			man.at = landing
			man.yaw = atan2(-ahead.x, -ahead.z)
			man.erase("aboard")
			_let_go(man)
			if men.all(func(m): return not m.alive or not m.get("aboard", false)):
				trip = {}
		return true
	if man.get("aboard", false):
		return true
	if man.has("climbing"):
		node.global_transform = Transform3D(Basis.looking_at(ahead, Vector3.UP, true), foot)
		if man.act == null or (man.act as SoldierPose).done():
			man.aboard = true
			node.visible = false
			trip.carrier.count_rider(type, men.filter(func(m): return m.get("aboard", false)).size())
		return true
	# W kolejce do burty, po dwóch.
	var ahead_of_him := men.slice(0, index).filter(func(m): return m.alive and not m.get("aboard", false) and float(m.get("climbing", 0.0)) < 1.1).size()
	var queue := foot - ahead * (0.9 * int(ahead_of_him / 2)) + frame.basis.x * side * 0.25 * minf(ahead_of_him, 1.0)
	var want := {"at": queue, "face": queue + ahead * 3.0, "l": Vector3.INF, "r": Vector3.INF, "rl": 0.0, "rr": 0.0, "lean": 0.03, "drop": 0.0, "look": Vector3.INF, "by": 0.0, "seat": Vector3.INF}
	_carry_out(man, want, 0.0, dt)
	if ahead_of_him < 2 and Vector2(man.at.x - foot.x, man.at.z - foot.z).length() < 0.3 and trip.t >= float(trip.get("next%d" % int(side), 0.0)):
		trip["next%d" % int(side)] = trip.t + NEXT_S * 2.0
		man.climbing = 0.0
		_perform(man, "climb:" + String(trip.carrier.unit.type), false)
	return true


func _perform(man: Dictionary, name_: String, at_once: bool) -> void:
	if not man.has("act"):
		man.act = SoldierPose.of(man.node)
	var act: SoldierPose = man.act
	if act == null:
		return
	(man.pose as CrewPose).active = false
	(man.player as AnimationPlayer).play("idle", 0.1)
	man.clip = "idle"
	act.unarmed = true
	act.act(name_)
	if at_once:
		act.influence = 1.0


func _stow(marching: bool) -> void:
	stowed = marching
	for crate: String in ["crate", "crate_r"]:
		if not things.has(crate):
			continue
		var node: Node3D = things[crate]
		node.visible = not marching
		var at: Vector3 = kit.get("crate_at", Vector3(1.75 if crate == "crate" else -1.75, 0, -1.9))
		node.global_transform = Transform3D(Basis(Vector3.UP, model.global_rotation.y + kit.get("crate_yaw", 0.3 if crate == "crate" else -0.4)), _ground(at))
	if marching:
		for empty: Node3D in empties:                            # łuski zostają na starym stanowisku dopóki ich nie zabraknie
			empty.set_meta("left", true)


## Łuska wylatuje do tyłu z otwartej komory i toczy się po ziemi.
func _eject() -> void:
	var node: Node3D
	if empties.size() < EMPTIES:
		node = _thing(kit.empty)
		empties.append(node)
	else:
		node = empties[spent % EMPTIES]
	spent += 1
	node.visible = true
	var from := _cradle(kit.bore - Vector3(0, 0, 0.25))
	var falls: Vector3 = kit.falls
	var to := _ground(falls + Vector3(randf_range(-0.28, 0.28), 0.0, randf_range(-0.45, 0.45)))
	var start := (view.cradle_node as Node3D).global_basis.orthonormalized()
	var end := Basis(Vector3.UP, randf() * TAU)
	var tween := create_tween()
	tween.set_speed_scale(maxf(view.game_speed, 0.01))
	tween.tween_method(func(k: float) -> void:
		var p := from.lerp(to, k)
		p.y = from.y + (to.y - from.y) * k * k + 0.12 * sin(k * PI)
		node.global_transform = Transform3D(Basis(start.get_rotation_quaternion().slerp(end.get_rotation_quaternion(), k)), p), 0.0, 1.0, 0.55)


## Strona, której skrzynkę wymienia się po tej serii: na zmianę lewa i prawa.
func _swapping(side: String, t: float) -> bool:
	return shots > 0 and (shots % 2 == 1) == (side == "l") and t > 2.0 and t < 7.2


## Zadanie człowieka w tej chwili: dokąd idzie, na co patrzy, gdzie trzyma ręce.
func _direct(man: Dictionary, index: int, t: float, marching: bool, dt: float) -> void:
	var want := {"at": Vector3.ZERO, "face": Vector3.INF, "l": Vector3.INF, "r": Vector3.INF, "rl": 0.0, "rr": 0.0, "lean": 0.03, "drop": 0.0, "look": Vector3.INF, "by": 0.0, "seat": Vector3.INF}
	if marching:
		_push(want, index)
	else:
		var ready := t >= float(kit.cycle) * 0.88
		match String(man.task):
			"lead": _lead(want, t, ready, man)
			"gunner": _gunner(want, t)
			"breech": _breech(want, t, ready)
			"loader": _loader(want, t, ready, "round", 0.0, man)
			"charge": _loader(want, t, ready, "charge", 2.4, man)
			"supply", "supply2": _supply(want, man.task, t, ready)
			"seat_l", "seat_r": _seat(want, man.task == "seat_l", t)
			"box_l", "box_r": _box(want, man.task == "box_l", t)
	_carry_out(man, want, t, dt)


func _push(want: Dictionary, index: int) -> void:
	var spot: Array = kit.push[index]                            # gdzie stoi, lewa dłoń, prawa dłoń, skłon, przysiad
	want.at = _ground(spot[0])
	want.face = want.at + model.global_basis.z * 4.0
	want.look = want.face + Vector3.UP * 1.2
	want.l = _ground(spot[1])
	want.r = _ground(spot[2])
	want.lean = spot[3]
	want.drop = spot[4]


func _lead(want: Dictionary, t: float, ready: bool, man: Dictionary) -> void:
	want.at = _ground(kit.lead)
	want.face = _cradle(Vector3(0, 0, 1.0))
	want.look = view._active_aim() if view._active_aim() != Vector3.INF and t > 3.0 and not ready else want.face
	if not engaged():
		return
	var head: Vector3 = want.at + Vector3.UP * 1.5
	var right := (want.face - want.at as Vector3).normalized().cross(Vector3.UP)
	if ready or t < 0.35:                                        # ręka w górze, przy strzale opada
		var up := _s(t, kit.cycle * 0.88, kit.cycle * 0.93) if ready else 1.0 - _s(t, 0.0, 0.35)
		want.r = head + right * 0.30 + Vector3.UP * lerpf(-0.45, 0.62, up)
	elif t > 4.0 and t < 11.0:                                   # lornetka przy oczach
		var gaze := ((want.look - head) as Vector3).normalized()
		var skeleton: Skeleton3D = man.pose.get_skeleton()
		var skull := skeleton.global_transform * skeleton.get_bone_global_pose(man.pose.bones.Head)
		var eyes := skull.origin + Vector3.UP * 0.045 + gaze * 0.12
		want.l = eyes - right * 0.075 + gaze * 0.07 + Vector3.DOWN * 0.02
		want.r = eyes + right * 0.075 + gaze * 0.07 + Vector3.DOWN * 0.02
		if t > 4.5 and t < 10.7 and man.yaw != 0.0:
			_show(things.glasses, Transform3D(_along(gaze), eyes))


func _gunner(want: Dictionary, t: float) -> void:
	var sight := _cradle(kit.sight)
	want.at = _ground(kit.gunner)
	want.face = _hull(Vector3(0.1, 1.0, kit.gunner.z + 0.30))
	want.look = sight + model.global_basis.z * 0.6
	want.drop = 0.30
	want.lean = 0.16
	if not engaged():
		want.drop = 0.0
		want.look = Vector3.INF
		return
	var winding := clampf(_s(t, 0.9, 1.1) - _s(t, 2.5, 2.7) + _s(t, 11.5, 11.8) - _s(t, 16.1, 16.4), 0.0, 1.0)
	var angle := t * 5.5 * winding + crank
	want.l = sight - model.global_basis.z * 0.05
	want.r = _hull(kit.wheel + Vector3(0.0, cos(angle), sin(angle)) * float(kit.wheel_r))
	if t < 0.7 and shots > 0:                                    # odchylenie przed odrzutem
		want.lean = 0.16 - 0.30 * _s(t, 0.0, 0.08) * (1.0 - _s(t, 0.3, 0.7))


func _breech(want: Dictionary, t: float, ready: bool) -> void:
	want.at = _ground(kit.breech)
	want.face = _cradle(kit.bore)
	want.look = want.face
	want.lean = 0.10
	if shots == 0 and not engaged():
		want.look = Vector3.INF
		return
	var lever := _cradle(kit.lever)
	var inward := (want.face - want.at as Vector3)
	inward.y = 0.0
	inward = inward.normalized()
	var hand := "l" if (kit.breech as Vector3).x < 0.0 else "r"
	if (t > 0.9 and t < 2.3) or (t > 9.9 and t < 11.4):          # otwarcie i zamknięcie zamka
		var pull := _s(t, 1.3, 1.9) if t < 5.0 else 1.0 - _s(t, 10.4, 11.0)
		want[hand] = lever + Vector3.DOWN * 0.20 * pull - (view.cradle_node as Node3D).global_basis.z * 0.10 * pull
		want.lean = 0.30
	elif ready or t < 0.6:                                       # linka spustowa: napięta, szarpnięcie przy strzale
		var jerk := _s(t, 0.0, 0.10) if t < 0.6 and shots > 0 else 0.0
		want[hand] = want.at + inward * (0.42 - 0.34 * jerk) + Vector3.UP * (1.08 + 0.10 * jerk)
		want.lean = 0.08 - 0.10 * jerk


## Nabój ze skrzyni do komory. `later` = o ile sekund później niż pierwszy idzie drugi ładowniczy.
func _loader(want: Dictionary, t: float, ready: bool, what: String, later: float, man: Dictionary) -> void:
	var split: bool = kit.charge != ""
	var prefix := "charge_" if what == "charge" else ""
	var quick := 0.82 if split else 1.0                          # pocisk i ładunek muszą się zmieścić w tym samym czasie
	var u := (t - later) / quick
	var breech_way := _cradle(kit.bore + Vector3(0, 0, -1.0)) - _cradle(kit.bore)
	var axis := -breech_way.normalized()
	var length: float = kit.length if what == "round" else 0.40
	var item: Node3D = things[what]
	want.face = _cradle(kit.bore)
	want.look = want.face
	var loading: bool = shots > 0 and t < kit.cycle
	if loading and u > 0.4 and u < 4.2:                          # do skrzyni i schylenie po nabój
		want.at = _ground(kit[prefix + "pick"])
		want.by = 2.6 * quick + later
		want.face = (things.crate as Node3D).global_position
		want.look = want.face
		if u > 2.6:
			var low := _s(u, 2.6, 3.3) * (1.0 - _s(u, 3.6, 4.2))
			want.drop = 0.34 * low
			want.lean = 0.62 * low
			var rack := _ground(Vector3(kit.rack.x * (-1.0 if what == "charge" else 1.0), kit.rack.y, kit.rack.z))
			_hold(want, man, rack, model.global_basis.x, 0.15)
			if u > 3.4:
				_show(item, Transform3D(_along(_chest_axis(man)), _chest(man)).interpolate_with(Transform3D(_along(axis), rack), 1.0 - _s(u, 3.4, 4.2)))
				_hold(want, man, item.global_position, item.global_basis.z, 0.15)
		return
	if loading and u >= 4.2 and u < 9.6:                         # do zamka, wyrównanie, dosłanie
		want.at = _ground(kit[prefix + "load"])
		want.by = 6.6 * quick + later
		var way := _s(u, 6.7, 7.9)
		var slide := _s(u, 8.1, 8.9)
		var behind := _cradle(kit.bore + Vector3(0, 0, -0.06 - length * 0.55))
		if u < 8.95:
			var carried := Transform3D(_along(_chest_axis(man)), _chest(man))
			var ready_at := Transform3D(_along(axis), behind)
			var now_at := carried.interpolate_with(ready_at, way)
			now_at.origin += axis * slide * (length + 0.10)
			_show(item, now_at)
		want.lean = 0.42 * way + 0.12 * slide - 0.35 * _s(u, 9.0, 9.6)
		want.drop = 0.10 * way
		if u < 8.0:
			_hold(want, man, item.global_position, item.global_basis.z, minf(0.17, length * 0.36))
		else:                                                    # pięść za dnem, druga ręka cofnięta
			var fist := behind + axis * (slide * (length * 0.55 + 0.02) - length * 0.5 - 0.02)
			var near := "l" if (want.at - _cradle(kit.bore)).dot(model.global_basis.x) < 0.0 else "r"
			want[near] = fist if u < 9.1 else Vector3.INF
		return
	want.at = _ground(kit[prefix + "wait"])
	if engaged() and (ready or t < 0.5):
		_ears(want, man)


func _supply(want: Dictionary, task: String, t: float, ready: bool) -> void:
	want.at = _ground(kit[task])
	var crate: Vector3 = (things.crate as Node3D).global_position
	want.face = crate
	want.look = crate + Vector3.UP * 0.3
	if engaged() and (ready or (t < 0.5 and shots > 0)):
		want.drop = 0.25
		_ears(want, {})
		return
	var beat := now * 0.9 + (0.0 if task == "supply" else 2.0)
	want.drop = 0.44
	want.lean = 0.45 + 0.06 * sin(beat)
	var across := (crate - want.at as Vector3).normalized().cross(Vector3.UP)
	var top := crate + Vector3.UP * (0.60 if type == "us_art" else 0.36) - (crate - want.at as Vector3).normalized() * 0.18
	want.l = top - across * (0.16 + 0.05 * sin(beat * 1.7))
	want.r = top + across * (0.14 + 0.07 * sin(beat * 1.3 + 1.0)) + Vector3.UP * 0.05 * maxf(sin(beat * 1.3), 0.0)


## Siodełko przy armatach: człowiek obraca się razem z wieżyczką.
func _seat(want: Dictionary, left: bool, t: float) -> void:
	var s := 1.0 if left else -1.0
	var turret: Node3D = view.turret_node
	var frame := turret.global_transform
	want.seat = frame * Vector3(s * 0.38, 0.27, -0.80)
	want.at = want.seat
	want.face = want.seat + frame.basis.z * 4.0
	want.look = view._active_aim() if view._active_aim() != Vector3.INF else want.face + Vector3.UP * 1.5
	want.fl = frame * Vector3(s * 0.38 + 0.13, 0.02, -0.44)
	want.fr = frame * Vector3(s * 0.38 - 0.13, 0.02, -0.44)
	var angle := crank + (0.35 * sin(now * 2.1) if engaged() else 0.0)
	var wheel := frame * Vector3(s * 0.40, 0.56, -0.42)
	want[("r" if left else "l")] = wheel + frame.basis.y * 0.12 * cos(angle) + frame.basis.z * 0.12 * sin(angle)
	want[("l" if left else "r")] = wheel - frame.basis.y * 0.12 * cos(angle) - frame.basis.z * 0.12 * sin(angle)
	want.lean = 0.10
	if shots > 0 and t < 1.3:                                    # drgania serii
		want.lean = 0.10 + 0.025 * sin(t * 60.0) * (1.0 - _s(t, 0.9, 1.3))


## Skrzynka z taśmą: zdjęcie pustej, odłożenie, przyniesienie pełnej, założenie.
func _box(want: Dictionary, left: bool, t: float) -> void:
	var s := 1.0 if left else -1.0
	var side := "l" if left else "r"
	var turret: Node3D = view.turret_node
	var at_gun := _ground(Vector3(s * 0.98, 0, -0.70), turret)
	var crate: Node3D = things["crate" if left else "crate_r"]
	var stack := crate.global_position
	var from_gun := stack - model.global_position
	from_gun.y = 0.0
	var at_stack := stack - from_gun.normalized() * 0.62
	at_stack.y = view.terrain.height_at(at_stack.x, at_stack.z)
	var seat := (view.cradle_node as Node3D).global_transform * Transform3D(Basis.IDENTITY, Vector3(s * 0.57, 0.015, -0.02))
	want.look = seat.origin
	want.face = seat.origin
	var mine := shots > 0 and (shots % 2 == 1) == left and t < 8.6
	if not mine:
		want.at = at_gun if engaged() else _ground(Vector3(s * 1.35, 0, -1.45))
		if engaged():
			want.drop = 0.12
			want.lean = 0.12
			want["l" if left else "r"] = seat.origin + turret.global_basis.x * s * 0.16
		return
	var item: Node3D = things["round" if left else "charge"]
	var low := Transform3D(crate.global_basis, stack + Vector3.UP * 0.66)
	var carried := _body_box(want)
	if t < 2.9:                                                  # ręce na pustej, zdjęcie
		want.at = at_gun
		want.lean = 0.28 * _s(t, 1.0, 1.7)
		if t > 1.2:
			var off := _s(t, 2.0, 2.8)
			carried = _held_box(want.at, want.face)
			_show(item, seat.interpolate_with(carried, off)) if t > 2.0 else null
			_grip_box(want, item.global_transform if t > 2.0 else seat)
	elif t < 5.4:                                                # do stosu: pusta w dół, pełna w górę
		want.at = at_stack
		want.by = 3.9
		want.face = stack
		want.look = stack
		var down := _s(t, 3.8, 4.4) * (1.0 - _s(t, 4.8, 5.3))
		want.drop = 0.36 * down
		want.lean = 0.45 * down
		_show(item, _man_box(want, left).interpolate_with(low, down))
		_grip_box(want, item.global_transform)
	else:                                                        # z powrotem i założenie
		want.at = at_gun
		want.by = 6.5
		var on := _s(t, 6.5, 7.2)
		want.lean = 0.28 * on * (1.0 - _s(t, 7.6, 8.4))
		if t < 7.2:
			_show(item, _man_box(want, left).interpolate_with(seat, on))
			_grip_box(want, item.global_transform)
		elif t < 8.0:
			_grip_box(want, seat)


func _man_box(_want: Dictionary, left: bool) -> Transform3D:
	for man in men:
		if man.alive and man.task == ("box_l" if left else "box_r"):
			var turn := Basis(Vector3.UP, man.yaw)
			return Transform3D(turn, man.at + turn * Vector3(0, 0.98 - man.pose.drop, 0.40))
	return Transform3D.IDENTITY


func _body_box(want: Dictionary) -> Transform3D:
	return _held_box(want.at, want.face)


func _held_box(at: Vector3, face: Vector3) -> Transform3D:
	var to := face - at
	var turn := Basis(Vector3.UP, atan2(to.x, to.z))
	return Transform3D(turn, at + turn * Vector3(0, 1.0, 0.40))


## Dłonie na bokach skrzynki bliższych człowiekowi.
func _grip_box(want: Dictionary, box: Transform3D) -> void:
	var to := (box.origin - want.at) as Vector3
	to.y = 0.0
	var right := to.normalized().cross(Vector3.UP)
	want.l = box.origin - right * 0.16 - Vector3.UP * 0.06
	want.r = box.origin + right * 0.16 - Vector3.UP * 0.06


func _show(item: Node3D, at: Transform3D) -> void:
	item.visible = true
	item.global_transform = at


static func _along(axis: Vector3) -> Basis:
	return Basis.looking_at(axis, Vector3.UP, true)


func _chest(man: Dictionary) -> Vector3:
	return man.at + Basis(Vector3.UP, man.yaw) * Vector3(0.0, 1.04 - man.pose.drop, 0.34)


func _chest_axis(man: Dictionary) -> Vector3:
	return Basis(Vector3.UP, man.yaw) * Vector3(1.0, 0.12, 0.0).normalized()


## Obie dłonie od spodu na przedmiocie długim w osi `axis`.
func _hold(want: Dictionary, man: Dictionary, at: Vector3, axis: Vector3, apart: float) -> void:
	var left := Basis(Vector3.UP, man.yaw) * Vector3.RIGHT
	var along := axis * (1.0 if axis.dot(left) >= 0.0 else -1.0) * apart
	want.l = at + along + Vector3.DOWN * 0.05
	want.r = at - along + Vector3.DOWN * 0.05
	want.rl = 1.1
	want.rr = -1.1


func _ears(want: Dictionary, _man: Dictionary) -> void:
	want.ears = true
	want.lean = 0.22
	want.drop = maxf(want.drop, 0.10)


## Ruch do miejsca, obrót, klip kroku i ułożenie ciała.
func _carry_out(man: Dictionary, want: Dictionary, t: float, dt: float) -> void:
	var node: Node3D = man.node
	var pose: CrewPose = man.pose
	var player: AnimationPlayer = man.player
	var seated: bool = want.seat != Vector3.INF
	var gap := Vector2(want.at.x - man.at.x, want.at.z - man.at.z)
	var speed := 0.0
	if not placed or gap.length() > 25.0:
		man.at = want.at
		gap = Vector2.ZERO
	elif gap.length() > 0.02 and dt > 0.0:
		var hurry := 1.5 if gap.length() < 1.6 else 2.6
		if want.by > 0.0 and t < want.by:                       # zdążyć na swoją sekundę cyklu
			hurry = clampf(gap.length() / maxf((want.by - t) * cycle_s / float(kit.cycle), 0.05), 1.0, 4.2)
		if seated and gap.length() < 0.7:
			hurry = 6.0
		if not view.halted:
			hurry = maxf(hurry, 4.0)
		var step := minf(gap.length(), hurry * dt)
		speed = minf(hurry, gap.length() / dt)
		gap = gap.normalized()
		man.at += Vector3(gap.x, 0.0, gap.y) * step
	if seated:
		man.at.y = want.seat.y
	else:
		man.at.y = view.terrain.height_at(man.at.x, man.at.z)
	var facing: Vector3 = (want.face - man.at) if want.face != Vector3.INF else model.global_basis.z
	if speed > 0.6 and view.halted and not seated:
		facing = Vector3(gap.x, 0.0, gap.y)
	var yaw := atan2(facing.x, facing.z)
	man.yaw = yaw if not placed else lerp_angle(man.yaw, yaw, clampf(dt * 9.0, 0.0, 1.0))
	var k := clampf(dt * 9.0, 0.0, 1.0) if placed else 1.0
	var clip := "idle" if speed < 0.25 or seated else ("walk" if speed < 2.3 else "run")
	if not player.has_animation(clip):
		clip = "walk" if player.has_animation("walk") else "idle"
	if clip != man.clip:
		man.clip = clip
		player.play(clip, 0.18)
	var pace := 1.0 if clip == "idle" else speed / (WALK_MPS if clip == "walk" else RUN_MPS)
	player.speed_scale = maxf(view.game_speed, 0.0) * clampf(pace, 0.5, 1.8)
	pose.swinging = lerpf(pose.swinging, clampf(speed / 1.4, 0.0, 1.6), k)
	pose.swing = TAU * player.current_animation_position / maxf(player.current_animation_length, 0.1) if clip != "idle" else 0.0
	pose.lean = lerpf(pose.lean, want.lean + (0.10 if clip == "run" else 0.0), k)
	var origin: Vector3 = man.at
	if seated:
		var ground: float = view.terrain.height_at(man.at.x, man.at.z)
		origin.y = ground
		pose.drop = (pose.rest.Hips as Transform3D).origin.y - (want.seat.y - ground)
		pose.feet[0] = want.fl
		pose.feet[1] = want.fr
	else:
		pose.drop = lerpf(pose.drop, want.drop if speed < 0.6 or not view.halted else 0.0, k)
		pose.feet[0] = Vector3.INF
		pose.feet[1] = Vector3.INF
	node.global_transform = Transform3D(Basis(Vector3.UP, man.yaw), origin)
	pose.look = want.look if speed < 0.6 else Vector3.INF
	if want.has("ears") and speed < 0.6:
		var turn := Basis(Vector3.UP, man.yaw)
		var head: Vector3 = origin + turn * Vector3(0, 1.70 - pose.drop - 0.05, 0.05 + sin(pose.lean) * 0.55 - pose.drop * 0.22)
		want.l = head + turn * Vector3(0.12, 0.0, 0.0)
		want.r = head - turn * Vector3(0.12, 0.0, 0.0)
	for side in 2:
		var key := "l" if side == 0 else "r"
		var to: Vector3 = want[key]
		var rest_at: Vector3 = origin + Basis(Vector3.UP, man.yaw) * Vector3(0.27 if side == 0 else -0.27, 0.86 - pose.drop, 0.12)
		if to != Vector3.INF and pose.hands[side] == Vector3.INF:
			man["h%d" % side] = rest_at - to                        # dłoń dochodzi do celu, nie przeskakuje
		elif to == Vector3.INF and pose.hands[side] != Vector3.INF:
			man["b%d" % side] = pose.hands[side] - rest_at
		if to != Vector3.INF:
			man["h%d" % side] = (man.get("h%d" % side, Vector3.ZERO) as Vector3) * (1.0 - k)
			pose.hands[side] = to + man["h%d" % side]
		elif man.has("b%d" % side) and (man["b%d" % side] as Vector3).length() > 0.05:
			man["b%d" % side] = (man["b%d" % side] as Vector3) * (1.0 - k)
			pose.hands[side] = rest_at + man["b%d" % side]
		else:
			man.erase("b%d" % side)
			pose.hands[side] = Vector3.INF
		pose.rolls[side] = lerpf(pose.rolls[side], want["r" + key], k)
