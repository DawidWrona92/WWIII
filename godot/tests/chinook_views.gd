extends "res://godot/tests/vehicle_studio.gd"

const Finish := preload("res://godot/scripts/ReplicaFinish.gd")

const SHOTS := {
	"side": [Vector3(0, 2.85, 0), Vector3(1, .02, 0), 11.6],
	"front": [Vector3(0, 2.65, 1.6), Vector3(-.84, .25, 1), 11.5],
	"nose": [Vector3(0, 2.32, 6), Vector3(-.64, .18, 1), 5.3],
	"rear": [Vector3(0, 2.5, -4.5), Vector3(.69, .27, -1), 8.0],
	"open": [Vector3(0, 2.35, -4.9), Vector3(.29, .13, -1), 6.8],
	"rts": [Vector3(0, 2, 0), Vector3(-.88, 1.35, 1), 28.0],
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
	if args.size() > 1:
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		if document.append_from_file(args[1], state) != OK:
			quit(2)
			return
		model = document.generate_scene(state)
	else:
		model = load("res://assets/out/air/us_ch47c.glb").instantiate()
	scene.add_child(model)
	Finish.apply(model, "us_ch47c")
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.stop()
	(model.find_child("rotor_front", true, false) as Node3D).rotation_degrees.y = 31.0
	(model.find_child("rotor_rear", true, false) as Node3D).rotation_degrees.y = -14.0
	var ramp := model.find_child("cargo_ramp", true, false) as Node3D
	for key in SHOTS:
		if ramp:
			ramp.rotation.x = Finish.RAMP_OPEN if key == "open" else 0.0
		var shot: Array = SHOTS[key]
		cam.position = shot[0] + shot[1].normalized() * 40
		cam.look_at(shot[0])
		cam.size = shot[2]
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
