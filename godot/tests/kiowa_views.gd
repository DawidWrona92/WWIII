extends "res://godot/tests/vehicle_studio.gd"

const Finish := preload("res://godot/scripts/KiowaFinish.gd")

const SHOTS := {
	"side": [Vector3(0, 1.65, -.62), Vector3(1, .015, 0), 7.0],
	"front": [Vector3(0, 1.52, -.29), Vector3(-.84, .29, 1), 7.6],
	"nose": [Vector3(0, 1.54, 2.71), Vector3(.69, .18, 1), 3.65],
	"cabin": [Vector3(0, 1.47, 2.26), Vector3(-1, .11, .26), 3.30],
	"tail": [Vector3(0, 1.92, -4.01), Vector3(.85, .21, -.47), 4.65],
	"rts": [Vector3(0, 1.51, -.7), Vector3(-.88, 1.35, 1), 20.0],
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
		model = load("res://assets/out/air/us_oh58a.glb").instantiate()
	scene.add_child(model)
	Finish.apply(model,"us_oh58a")
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.stop()
	(model.find_child("rotor_main", true, false) as Node3D).rotation_degrees.y = 25.0
	(model.find_child("rotor_tail", true, false) as Node3D).rotation_degrees.x = 34.0
	for key in SHOTS:
		var shot: Array = SHOTS[key]
		cam.position = shot[0] + shot[1].normalized() * 40
		cam.look_at(shot[0])
		cam.size = shot[2]
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
