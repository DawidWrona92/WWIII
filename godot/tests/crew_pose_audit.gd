extends SceneTree
## Ta sama anatomia co w pose_audit, mierzona na gotowym szkielecie: obsługi dział przez trzy strzały albo wypalone klipy modeli.
## godot --headless --path . --fixed-fps 30 -s godot/tests/crew_pose_audit.gd [-- gun=us_art | klipy=us_rifle,vdv_rifle | klipy=*]
const Unit := preload("res://godot/scripts/match/UnitView.gd")
const LIMITS := {"nadgarstek": 0.12, "bark": 0.20, "kolano": 0.10, "łokieć w tułowiu": 0.05, "pod ziemią": 0.06}
const IN_CLIPS := 0.30               # klipy są wypalone w modelu z rękawicą przy broni: do 17° zostawiamy, więcej to błąd modelu

var worst := {}
var clock := 0.0


class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float:
		return 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var guns := ["us_art", "vdv_d30", "vdv_zu"]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("klipy="):
			await _clips(arg.trim_prefix("klipy="))
			return
		if arg.begins_with("gun="):
			guns = [arg.trim_prefix("gun=")]
	var bad := 0
	for gun: String in guns:
		worst = {}
		await _gun(gun)
		for key: String in worst:
			var rule := key.get_slice("|", 1)
			if worst[key][0] > LIMITS[rule]:
				bad += 1
				print("ŹLE  %-8s %-9s %-18s %.2f  w %5.1f s  %s" % [gun, key.get_slice("|", 0), rule, worst[key][0], worst[key][1], worst[key][2]])
	print("crew_pose_audit: ", "OK" if bad == 0 else "%d błędów" % bad)
	quit(1 if bad else 0)


func _gun(gun: String) -> void:
	var cycle := 10.0 if gun == "vdv_zu" else 20.0
	var view := Unit.new()
	root.add_child(view)
	view.setup({"id": "u:1", "type": gun, "kind": "towed", "side": "US", "name": gun, "cooldownTotal": cycle, "cooldownUntil": 0.0},
		{"id": gun, "glb": "assets/out/vehicles/%s.glb" % gun, "assetCategory": "vehicle"}, Flat.new())
	view.set_game_speed(1.0)
	var crew: GunCrew = view.crew
	for man: Dictionary in crew.men:
		var skeleton: Skeleton3D = (man.pose as CrewPose).get_skeleton()
		skeleton.skeleton_updated.connect(_read.bind(man, skeleton))
	var target := Vector3(300, 0, 900) if gun != "vdv_zu" else Vector3(120, 160, 400)
	clock = 0.0
	var shots := 0
	while shots < 3 or clock < 2.0 + shots * cycle:
		view.sim_second = floorf(clock)
		view.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), [])
		view.set_combat_target(target)
		if shots < 3 and clock >= 2.0 + shots * cycle:
			view.sim_second = 2.0 + shots * cycle
			view.unit.cooldownUntil = view.sim_second + cycle
			view.shoot(0, target)
			shots += 1
		await process_frame
		clock += 1.0 / 30.0
	view.queue_free()


func _read(man: Dictionary, skeleton: Skeleton3D) -> void:
	if (man.pose as CrewPose).active and clock >= 2.0:
		_measure(man, skeleton)


func _measure(man: Dictionary, skeleton: Skeleton3D) -> void:
	var at := func(bone: String) -> Transform3D: return skeleton.get_bone_global_pose(skeleton.find_bone(bone))
	var turn := func(bone: String) -> Quaternion: return ((at.call(bone) as Transform3D).basis.orthonormalized() * skeleton.get_bone_global_rest(skeleton.find_bone(bone)).basis.orthonormalized().inverse()).get_rotation_quaternion()
	var hips: Vector3 = at.call("Hips").origin
	var chest: Vector3 = at.call("Chest").origin
	var tall := skeleton.global_transform
	for side in 2:
		var arm: Array = CrewPose.ARMS[side]
		var leg: Array = CrewPose.LEGS[side]
		var hand := "lewa" if side == 0 else "prawa"
		var m := Anatomy.wrist(turn.call(arm[1]), turn.call(arm[2]), side)
		_note(man, "nadgarstek", Anatomy.wrist_excess(m), "%s odwrócenie %d°, zgięcie %d°, odchylenie %d°" % [hand, rad_to_deg(m.x), rad_to_deg(m.y), rad_to_deg(m.z)])
		var twist := Anatomy.arm_turn(turn.call("Chest"), turn.call(arm[0]))
		_note(man, "bark", Anatomy.arm_excess(twist), "%s %d°" % [hand, rad_to_deg(twist)])
		var elbow: Vector3 = at.call(arm[1]).origin
		_note(man, "łokieć w tułowiu", 0.135 - elbow.distance_to(Geometry3D.get_closest_point_to_segment(elbow, hips, chest)), hand)
		var knee: Vector3 = at.call(leg[1]).origin
		var bend: float = PI - (at.call(leg[0]).origin - knee).angle_to(at.call(leg[2]).origin - knee)
		_note(man, "kolano", bend - Anatomy.KNEE, "%s %d°" % [hand, rad_to_deg(bend)])
		_note(man, "pod ziemią", 0.03 - minf((tall * knee).y, (tall * elbow).y), hand)


func _note(man: Dictionary, rule: String, value: float, where: String) -> void:
	var key := "%s|%s" % [man.task, rule]
	if not worst.has(key) or value > worst[key][0]:
		worst[key] = [value, clock, where]


## Klipy zapisane w modelu, bez żadnych poprawek w grze.
func _clips(which: String) -> void:
	var ids: Array = Array(which.split(","))
	if which == "*":
		ids = Array(DirAccess.get_files_at("res://assets/out/characters")).filter(func(f: String) -> bool: return f.ends_with(".glb")).map(func(f: String) -> String: return f.get_basename())
	var bad := 0
	for id: String in ids:
		var node := (load("res://assets/out/characters/%s.glb" % id) as PackedScene).instantiate()
		root.add_child(node)
		var found := node.find_children("*", "Skeleton3D", true, false)
		var players := node.find_children("*", "AnimationPlayer", true, false)
		if found.is_empty() or players.is_empty() or (found[0] as Skeleton3D).find_bone("LeftUpperArm") < 0:
			print("POMINIĘTY  ", id, " (brak szkieletu ludzkiego)")
			node.queue_free()
			continue
		var skeleton: Skeleton3D = found[0]
		var player: AnimationPlayer = players[0]
		worst = {}
		for clip: String in player.get_animation_list():
			player.play(clip)
			var long := player.get_animation(clip).length
			for k in 13:
				clock = long * k / 12.0
				player.seek(clock, true)
				_measure({"task": clip}, skeleton)
		for key: String in worst:
			var rule := key.get_slice("|", 1)
			if worst[key][0] > (IN_CLIPS if rule in ["nadgarstek", "bark"] else LIMITS[rule]):
				bad += 1
				print("ŹLE  %-14s %-12s %-18s %.2f  w %5.1f s  %s" % [id, key.get_slice("|", 0), rule, worst[key][0], worst[key][1], worst[key][2]])
		node.queue_free()
	print("klipy: %d modeli, %s" % [ids.size(), "OK" if bad == 0 else "%d błędów" % bad])
	quit(1 if bad else 0)
