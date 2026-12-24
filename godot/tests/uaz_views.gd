extends "res://godot/tests/vehicle_studio.gd"
## Use -- OUTPUT_DIRECTORY [--uaz-sa]. Views 6–8 show the front doors open.

func _initialize():
	run.call_deferred()

func run():
	setup_studio()
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(2)
		return
	var output := args[0]
	DirAccess.make_dir_recursive_absolute(output)
	for id in ["su_uaz", "su_uaz_c2", "su_uaz_recon"]:
		var obj = load("res://assets/out/vehicles/" + id + ".glb").instantiate()
		scene.add_child(obj)
		preload("res://godot/scripts/ReplicaFinish.gd").apply(obj, id)
		var marked := obj.find_child("DoorMark", true, false) != null
		if marked != (id == "su_uaz" and args.has("--uaz-sa")):
			printerr("Unexpected marking state for ", id)
			quit(1)
			return
		var count := 0
		var tris := 0
		for m in obj.find_children("*", "MeshInstance3D", true, false):
			count += m.mesh.get_surface_count()
			tris += m.mesh.get_faces().size() / 3
		print(id, " surfaces = ", count, " tris = ", tris)
		for player in obj.find_children("*", "AnimationPlayer", true, false):
			player.pause()
		var angles = [
			Vector3(-0.83, 0.6, 1), Vector3(0, 0.35, 1), Vector3(0.83, 0.49, -1),
			Vector3(1, 0.12, 0), Vector3(-0.8, 1.3, 1), Vector3(0.83, 0.5, 1)
		]
		if id == "su_uaz":
			angles.append_array([Vector3(1, 0.28, -0.37), Vector3(0, 0.42, 1), Vector3(1, 0.32, 0.53)])
		for j in angles.size():
			if j == 6:
				for side in ["l", "r"]:
					var door := obj.find_child("door_front_" + side, true, false) as Node3D
					door.rotation_degrees.y = -62 if side == "l" else 62
			if j == 8:
				var left := obj.find_child("door_front_l", true, false) as Node3D
				var right := obj.find_child("door_front_r", true, false) as Node3D
				left.rotation_degrees.y = -46
				right.rotation.y = 0
			var center := Vector3(0, 1.06, 0)
			if j == 8:
				center = Vector3(0.65, 1.14, 0.16)
			cam.position = center + angles[j].normalized() * 40
			cam.look_at(center)
			cam.size = [3.95, 3.55, 3.8, 3.05, 15.0, 3.8, 3.0, 3.8, 2.45][j]
			await RenderingServer.frame_post_draw
			var file := output.path_join(id + "_" + str(j) + ".png")
			if root.get_texture().get_image().save_png(file) != OK:
				quit(1)
				return
		scene.remove_child(obj)
		obj.free()
	quit()
