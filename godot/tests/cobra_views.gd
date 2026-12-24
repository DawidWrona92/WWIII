extends "res://godot/tests/vehicle_studio.gd"

const Finish := preload("res://godot/scripts/ReplicaFinish.gd")

const SHOTS := {
	"side": [Vector3(0, 2.0, -.60), Vector3(1, .02, 0), 9.6],
	"front": [Vector3(0, 1.94, 1.53), Vector3(-.84, .21, 1), 8.6],
	"nose": [Vector3(0, 1.86, 4.53), Vector3(.66, .18, 1), 4.7],
	"cockpit": [Vector3(0, 2.27, 3.10), Vector3(-1, .23, .36), 4.2],
	"rear": [Vector3(0, 2.36, -4.11), Vector3(.74, .24, -1), 6.6],
	"rts": [Vector3(0, 1.97, -.5), Vector3(-.88, 1.35, 1), 24.0],
}
const AFT_SHOTS := {
	"boom": [Vector3(0, 2.26, -4.85), Vector3(1, .075, -.14), 5.1],
	"fin": [Vector3(0, 2.60, -6.75), Vector3(.94, .12, -.46), 4.12],
	"exhaust": [Vector3(0, 2.51, -1.60), Vector3(-.84, .20, -1), 4.28],
	"cowling": [Vector3(0, 2.30, -.67), Vector3(1, .18, -.25), 5.43],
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
	var baseline := args[2] if args.size() > 2 and args[1] == "--aft" else ""
	if args.size() > 1 and args[1] != "--aft":
		baseline = args[1]
	if not baseline.is_empty():
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		if document.append_from_file(baseline, state) != OK:
			quit(2)
			return
		model = document.generate_scene(state)
	else:
		model = load("res://assets/out/air/us_ah1s.glb").instantiate()
	scene.add_child(model)
	Finish.apply(model,"us_ah1s")
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.stop()
	(model.find_child("rotor_main", true, false) as Node3D).rotation_degrees.y = 25.0
	var shots := AFT_SHOTS if args.has("--aft") else SHOTS
	if args.has("--aft"):
		(model.find_child("rotor_tail", true, false) as Node3D).rotation_degrees.x = 34.0
	for key in shots:
		var shot: Array = shots[key]
		cam.position = shot[0] + shot[1].normalized() * 40
		cam.look_at(shot[0])
		cam.size = shot[2]
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
