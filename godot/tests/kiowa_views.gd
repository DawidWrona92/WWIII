extends "res://godot/tests/vehicle_studio.gd"

const Finish := preload("res://godot/scripts/ReplicaFinish.gd")

const SHOTS := {
	"side": [Vector3(0, 1.65, -.62), Vector3(1, .015, 0), 7.0],
	"front": [Vector3(0, 1.52, -.29), Vector3(-.84, .29, 1), 7.6],
	"nose": [Vector3(0, 1.54, 2.71), Vector3(.69, .18, 1), 3.65],
	"cabin": [Vector3(0, 1.47, 2.26), Vector3(-1, .11, .26), 3.30],
	"tail": [Vector3(0, 1.92, -4.01), Vector3(.85, .21, -.47), 4.65],
	"rts": [Vector3(0, 1.51, -.7), Vector3(-.88, 1.35, 1), 20.0],
}
const NOSE_SHOTS := {
	"quarter": [Vector3(0, 1.47, 2.96), Vector3(.74, .10, 1), 3.25],
	"profile": [Vector3(0, 1.50, 2.69), Vector3(1, .015, 0), 3.45],
	"head": [Vector3(0, 1.47, 2.71), Vector3(0, .055, 1), 3.14],
}
const AFT_SHOTS := {
	"profile": [Vector3(0, 1.80, -.93), Vector3(1, .025, 0), 6.45],
	"boom": [Vector3(0, 1.94, -3.27), Vector3(1, .075, -.12), 4.65],
	"fin": [Vector3(0, 1.94, -5.05), Vector3(-1, .14, -.39), 2.92],
	"cowling": [Vector3(0, 2.29, .47), Vector3(.82, .40, -.51), 3.46],
	"exhaust": [Vector3(0, 2.33, -.03), Vector3(-.69, .39, -.78), 3.19],
}
const MAST_SHOTS := {
	"profile": [Vector3(0, 2.56, 1.04), Vector3(1, .035, .01), 2.24],
	"quarter": [Vector3(0, 2.54, 1.13), Vector3(.76, .23, 1), 2.24],
	"airframe": [Vector3(0, 1.55, -.89), Vector3(1, .045, 0), 6.40],
	"flight_angle": [Vector3(0, 1.65, -.92), Vector3(-1, .19, .16), 6.40],
}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		quit(2)
		return
	setup_studio()
	cam.environment.ambient_light_energy = .66
	var model: Node3D
	var shots := SHOTS
	var index := 1
	if args.has("--nose"):
		shots = NOSE_SHOTS
		index = 2
	elif args.has("--aft"):
		shots = AFT_SHOTS
		index = 2
	elif args.has("--mast"):
		shots = MAST_SHOTS
		index = 2
	var baseline := args[index] if args.size() > index else ""
	if not baseline.is_empty():
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		if document.append_from_file(baseline, state) != OK:
			quit(2)
			return
		model = document.generate_scene(state)
	else:
		model = load("res://assets/out/air/us_oh58a.glb").instantiate()
	scene.add_child(model)
	Finish.apply(model,"us_oh58a")
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.stop()
	var main_rotor := model.find_child("rotor_main", true, false) as Node3D
	(model.find_child("rotor_tail", true, false) as Node3D).rotation_degrees.x = 34.0
	for key in shots:
		var shot: Array = shots[key]
		cam.position = shot[0] + shot[1].normalized() * 40
		cam.look_at(shot[0])
		cam.size = shot[2]
		main_rotor.rotation_degrees.y = 25.0
		if key == "flight_angle":
			main_rotor.rotation_degrees.y = 80.0
			cam.rotate_object_local(Vector3.BACK, deg_to_rad(5.5))
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
