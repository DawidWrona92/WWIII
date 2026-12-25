extends SceneTree
## Wsiadanie, wysiadanie i holowanie: każdy człowiek dociera na miejsce, nikt nie zostaje niewidzialny ani w pozie z pojazdu.
## godot --headless --path . --fixed-fps 30 --script godot/tests/transport_test.gd

const UNIT_VIEW := preload("res://godot/scripts/match/UnitView.gd")
const STEP := 1.0 / 30.0

class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float: return 0.0

var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok:
		failed += 1


func _unit(type: String, unit_kind: String) -> Node3D:
	var view: Node3D = UNIT_VIEW.new()
	root.add_child(view)
	var folder := "air" if unit_kind == "air" else "vehicles"
	var entry := {"id": type, "label": type, "assetCategory": "character"} if unit_kind == "infantry" else {"id": type, "label": type, "assetCategory": "", "glb": "assets/out/%s/%s.glb" % [folder, type]}
	view.setup({"id": type, "type": type, "side": "US", "kind": unit_kind, "posture": "stand", "phase": "stationary"}, entry, Flat.new())
	view.near_camera = true
	return view


func _run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(0, 4, 12)
	for pair: Array in [["us_m35", "vehicle", "us_rifle"], ["su_gaz", "vehicle", "vdv_rifle"], ["us_uh60", "air", "us_rifle"], ["su_mi8", "air", "vdv_rifle"], ["us_ch47c", "air", "us_rifle"], ["su_btrd", "vehicle", "vdv_rifle"], ["us_m151", "vehicle", "us_scout"], ["us_m35", "vehicle", "us_mortar"], ["su_gaz", "vehicle", "vdv_fagot"], ["us_uh60", "air", "us_tow"]]:
		await _squad(pair[0], pair[1], pair[2])
	for pair: Array in [["us_m35", "us_art"], ["su_gaz", "vdv_d30"], ["su_btrd", "vdv_zu"]]:
		await _gun(pair[0], pair[1])
	_check("ciężarówka nie ciągnie za nic niż dział, a jeep niczego", not TowedGun.can("us_m151", "us_art") and not TowedGun.can("us_m35", "us_mortar"))
	print("transport_test: %s" % ("OK" if failed == 0 else "%d FAIL" % failed))
	quit(1 if failed > 0 else 0)


func _squad(type: String, type_kind: String, crew: String) -> void:
	var name_ := "%s -> %s" % [crew, type]
	var carrier := _unit(type, type_kind)
	carrier.heading = Vector3(0, 0, 1)
	var men := _unit(crew, "infantry")
	var count: int = men.squad.member_nodes.size()
	var places: Array = []
	for i in count:
		places.append(Vector3(5 + (i % 3), 0, -10 - i / 3))
	for i in 4:
		if type_kind != "air":
			carrier.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), [])
		men.pose_halted(places[0], Vector3(0, 0, 1), places)
		await process_frame
	var took := -1.0
	for frame in 1200:
		if men.board_carrier(carrier, STEP):
			took = frame * STEP
			break
		await process_frame
	_check("%s: wszyscy wsiedli (%.1f s)" % [name_, took], took > 1.0 and took < 30.0)
	_check(name_ + ": licznik zgodny", men.boarding_progress() == Vector2i(count, count))
	carrier.show_riders([[crew, count]])
	_check(name_ + ": pasażerowie na ławkach", carrier.riders.size() == (count if Boarding.spec_of(type).way == "bed" else 0))
	men.queue_free()
	await process_frame
	men = _unit(crew, "infantry")
	carrier.show_riders([])
	men.leave_carrier(carrier)
	took = -1.0
	for frame in 1200:
		men.pose_halted(places[0], Vector3(0, 0, -1), places)
		if men.passage == null:
			took = frame * STEP
			break
		await process_frame
	_check("%s: wszyscy wysiedli (%.1f s)" % [name_, took], took > 0.5 and took < 30.0)
	_check(name_ + ": wszystkich widać i nikt nie jest zajęty", men.squad.member_nodes.all(func(m): return m.visible) and men.boarding_acts.is_empty())
	men.queue_free()
	carrier.queue_free()
	await process_frame


func _gun(type: String, gun_type: String) -> void:
	var name_ := "%s za %s" % [gun_type, type]
	var carrier := _unit(type, "vehicle")
	var gun := _unit(gun_type, "team")
	for i in 4:
		carrier.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), [])
		gun.pose_halted(Vector3(6, 0, -14), Vector3(1, 0, 0), [])
		await process_frame
	var took := -1.0
	for frame in 1500:
		if gun.board_carrier(carrier, STEP):
			took = frame * STEP
			break
		await process_frame
	_check("%s: doczepione, obsługa w środku (%.1f s)" % [name_, took], took > 2.0 and took < 40.0)
	carrier.show_towed(gun_type)
	await process_frame
	var trailer: TowedGun = carrier.trailer
	_check("%s: przyczepa staje tam, gdzie doprowadziła działo obsługa (%.2f m)" % [name_, trailer.axle.distance_to(gun.position)], trailer.axle.distance_to(gun.position) < 0.15)
	gun.queue_free()
	var eye: Vector3 = TowedGun.GUNS[gun_type].eye
	var worst := 0.0
	for frame in 240:                                            # skręt w prawo pod ostrym kątem
		var turn := frame * STEP * 0.5
		carrier.pose_moving(Vector3(-9 + 9 * cos(turn), 0, 9 * sin(turn)), Vector3(-sin(turn), 0, cos(turn)), 4.5, false)
		await process_frame
		trailer.follow()
		var hook: Vector3 = carrier.model.global_transform.orthonormalized() * TowedGun.HOOKS[type]
		worst = maxf(worst, (trailer.global_transform * eye).distance_to(hook))
	_check("%s: zaczep trzyma się haka w zakręcie (%.2f m)" % [name_, worst], worst < 0.12)
	gun = _unit(gun_type, "team")
	var stood := trailer.axle
	gun.leave_carrier(carrier)
	carrier.show_towed("")
	_check(name_ + ": odczepione stoi tam, gdzie jechało", gun.position.distance_to(stood) < 0.05)
	took = -1.0
	for frame in 1200:
		gun.pose_halted(stood, gun.heading, [])
		if not gun.crew.travelling():
			took = frame * STEP
			break
		await process_frame
	_check("%s: obsługa zeszła (%.1f s)" % [name_, took], took > 0.5 and took < 30.0)
	_check(name_ + ": wszystkich widać", gun.crew.men.all(func(m): return m.node.visible and m.pose.active))
	gun.queue_free()
	carrier.queue_free()
	await process_frame
