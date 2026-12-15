extends "res://godot/tests/vehicle_studio.gd"
## Use -- OUTPUT_DIRECTORY to capture each variant in identical poses.
const SHOTS := {
	"front": [Vector3(0, 1.94, 3.65), Vector3(-0.74, 0.32, 1), 5.0],
	"side": [Vector3(0, 2.45, -1), Vector3(1, 0.14, 0), 13.4],
	"cabin": [Vector3(0, 1.84, 2.45), Vector3(1, 0.06, 0.29), 4.65],
	"rts": [Vector3(0, 2, 0), Vector3(-0.88, 1.35, 1), 37.0],
}


func _initialize():
	run.call_deferred()


func run():
	setup_studio()
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		quit(2)
		return
	for id in ["us_uh60", "us_uh60_med", "us_uh60_c2"]:
		var model = load("res://assets/out/air/" + id + ".glb").instantiate()
		scene.add_child(model)
		var count := 0
		var tris := 0
		for m in model.find_children("*", "MeshInstance3D", true, false):
			count += m.mesh.get_surface_count()
			tris += m.mesh.get_faces().size() / 3
		print(id, " surfaces=", count, " tris=", tris)
		for player in model.find_children("*", "AnimationPlayer", true, false):
			player.pause()
		for key in SHOTS:
			var shot = SHOTS[key]
			cam.position = shot[0] + shot[1].normalized() * 40
			cam.look_at(shot[0])
			cam.size = shot[2]
			await RenderingServer.frame_post_draw
			var path := args[0].path_join(id + "_" + key + ".png")
			if root.get_texture().get_image().save_png(path) != OK:
				quit(1)
				return
		scene.remove_child(model)
		model.free()
	quit()
