extends SceneTree
## Zachowanie ludzi pod ogniem, ładowniczy, rzut dymem i ranny. Sprawdza stan, nie obraz.
## godot --headless --path . --fixed-fps 30 --script godot/tests/soldier_life_test.gd [-- rifle|us_mortar|vdv_mortar|us_tow|vdv_fagot]

const UNIT_VIEW := preload("res://godot/scripts/match/UnitView.gd")
const PLACES := [Vector3(0, 0, 0), Vector3(-2.5, 0, -0.5), Vector3(2.5, 0, -1), Vector3(0.8, 0, -3), Vector3(-4, 0, -2), Vector3(4, 0, -2), Vector3(-1.5, 0, -4), Vector3(2.5, 0, -4.5), Vector3(5, 0, -4)]

class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float: return 0.0

var failed := 0
var checked := 0
var clock := 0.0


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	checked += 1
	print(("PASS " if ok else "FAIL ") + what)
	if not ok:
		failed += 1


func _squad(type: String) -> Node3D:
	var view: Node3D = UNIT_VIEW.new()
	root.add_child(view)
	view.setup({"id": type, "type": type, "side": "US", "kind": "infantry", "posture": "stand", "phase": "stationary", "suppression": 0}, {"id": type, "label": type, "assetCategory": "character"}, Flat.new())
	var fallen := Node3D.new()
	root.add_child(fallen)
	view.bodies = fallen
	return view


func _wait(view: Node3D, seconds: float) -> void:
	for step in int(seconds * 30.0):
		if step % 30 == 0:
			view.member_busy.clear()             # liczone zegarem ściennym, a test biegnie szybciej
		clock += 1.0 / 30.0
		view.near_camera = true
		view.sim_second = floor(clock)
		view._smooth_sim_s = clock
		view.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), PLACES)
		await process_frame


func _acts(view: Node3D) -> Array:
	return range(view.squad.member_nodes.size()).filter(func(i): return view.squad.alive_mask[i]).map(func(i): return view.life.act_of(i))


func _run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(0, 4, 12)

	var only := OS.get_cmdline_user_args()
	if only.is_empty() or only.has("rifle"):
		await _rifle()
	for pair: Array in [["us_mortar", 20.0], ["vdv_mortar", 20.0], ["us_tow", 15.0], ["vdv_fagot", 15.0]]:
		if only.is_empty() or only.has(pair[0]):
			await _team(pair[0], pair[1])
	var expected := (13 if only.is_empty() or only.has("rifle") else 0) + 6 * (4 if only.is_empty() else only.size() - int(only.has("rifle")))
	var ok := failed == 0 and checked == expected
	print("soldier_life_test: ", "OK" if ok else "%d błędów, %d z %d sprawdzeń" % [failed, checked, expected])
	quit(0 if ok else 1)


func _rifle() -> void:
	var rifle := _squad("us_rifle")
	await _wait(rifle, 5.0)
	rifle.unit.suppression = 90
	rifle.unit.posture = "prone"
	await _wait(rifle, 6.0)
	var scared := _acts(rifle)
	_check("przyduszeni: każdy coś robi %s" % [scared], not scared.has(""))
	_check("przyduszeni: nie wszyscy to samo", scared.any(func(a): return a != scared[0]))
	rifle.unit.suppression = 0
	rifle.unit.posture = "stand"
	rifle.life.stress = 0.0
	await _wait(rifle, 6.0)
	_check("po ostrzale nikt nie leży skulony %s" % [_acts(rifle)], not _acts(rifle).any(func(a): return a in ["panic", "cower", "prone_nervous"]))
	rifle.life.quiet = SquadLife.QUIET_S + 1.0
	await _wait(rifle, 3.0)
	var bold: Array = range(rifle.squad.member_nodes.size()).filter(func(i): return rifle.life.nerve[i] > 0.5)
	_check("spokój: broń na plecach tylko u części ludzi", bold.size() < rifle.squad.member_nodes.size() and range(rifle.squad.member_nodes.size()).all(func(i): return not rifle.life.poses.has(i) or not rifle.life.poses[i].slung() or bold.has(i) or rifle.life.act_of(i) in ["drink", "binoculars"]) and _acts(rifle).has("slung_stand"))
	rifle.unit.suppression = 50
	await _wait(rifle, 1.5)
	_check("ostrzał: broń wraca do rąk", not range(rifle.squad.member_nodes.size()).any(func(i): return rifle.life.poses.has(i) and rifle.life.act_of(i) != "" and rifle.life.poses[i].slung()))
	rifle.unit.suppression = 0
	await _wait(rifle, 3.0)
	rifle.life.throw_smoke(Vector3(0, 0, 18))
	_check("dym: rzuca jeden człowiek", rifle.life.errands.size() == 1)
	await _wait(rifle, 1.2)
	_check("dym: granat w locie", rifle.life.errands.values().any(func(job): return job.has("gone")))
	await _wait(rifle, 2.0)
	_check("dym: człowiek wrócił do oddziału", rifle.life.errands.is_empty())
	rifle.fell(3, "wound")
	var body: Node3D = rifle.squad.member_nodes[3]
	await _wait(rifle, 5.0)
	_check("ranny: ktoś przy nim klęczy", _acts(rifle).has("tend"))
	_check("ranny: zwija się z bólu", rifle.settling.any(func(own): return is_instance_valid(own) and own.act_name == "hurt" and body.is_ancestor_of(own)))
	await _wait(rifle, 4.0)
	_check("ranny: nie wstaje po zakończeniu ruchu", _hips(body) < 0.45)
	await _wait(rifle, 10.0)
	_check("ranny: opieka się kończy", not _acts(rifle).has("tend"))
	rifle.engaged_until = INF
	rifle.fell(4, "wound")
	var dragged: Node3D = rifle.squad.member_nodes[4]
	var from := dragged.global_position
	await _wait(rifle, 11.0)
	_check("ranny pod ogniem: odciągnięty o %.1f m" % from.distance_to(dragged.global_position), absf(from.distance_to(dragged.global_position) - SquadLife.DRAG_M) < 0.2)
	rifle.queue_free()


func _hips(body: Node3D) -> float:
	for skeleton: Skeleton3D in body.find_children("*", "Skeleton3D", true, false):
		if skeleton.find_bone("Hips") >= 0:
			return (skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("Hips"))).origin.y
	return INF


func _team(type: String, reload_s: float) -> void:
	var view := _squad(type)
	view.unit.aiming = true
	view.unit.cooldownTotal = reload_s
	var team: WeaponTeam = view.life.team
	_check(type + ": jest ładowniczy", team != null)
	if team == null:
		return
	await _wait(view, 8.0)
	_check(type + ": ładowniczowie na miejscach", not team.helpers.is_empty() and team.helpers.slice(0, team.spec.men.size()).all(func(i): return team.ready.get(i, false)))
	view.shoot(1, Vector3(0, 0, 200), true)
	_check(type + ": strzał zauważony", team.shots == 1 and is_equal_approx(team.cycle_s, reload_s))
	await _wait(view, 0.5)
	_check(type + ": po strzale nabój zniknął z rąk", not team.item.visible)
	await _wait(view, reload_s * 0.55)
	_check(type + ": w połowie ładowania nabój w rękach", team.item.visible)
	view.fell(team.gunner, "wound")
	await _wait(view, 5.0)
	var after: WeaponTeam = view.life.team
	_check(type + ": broń przejmuje kolega", after == null or (after != team and view.squad.alive_mask[after.gunner] and after.weapon() != null))
	view.queue_free()
