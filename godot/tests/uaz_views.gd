extends SceneTree
## Use -- OUTPUT_DIRECTORY [--uaz-sa]. Views 6–8 show the front doors open.

func _initialize():
	run.call_deferred()

func run():
	var scene = Node3D.new()
	root.add_child(scene)
	root.msaa_3d = Viewport.MSAA_4X
	var cam = Camera3D.new()
	scene.add_child(cam)
	cam.current = true
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	var env = Environment.new()
	cam.environment = env
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("abb7bd")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("e1ecff")
	env.ambient_light_energy = 0.53
	var floor_node = MeshInstance3D.new()
	floor_node.mesh = PlaneMesh.new()
	floor_node.mesh.size = Vector2(300, 300)
	var mat = StandardMaterial3D.new()
	mat.albedo_color = Color("454b50")
	floor_node.material_override = mat
	scene.add_child(floor_node)
	for i in 2:
		var light = DirectionalLight3D.new()
		scene.add_child(light)
		light.rotation_degrees = Vector3(-52, -42, 0) if not i else Vector3(-23, 136, 0)
		light.light_energy = 1.22 if not i else 0.50
		light.light_color = Color("ffefd6") if not i else Color("daebff")
		light.shadow_enabled = i==0
		light.directional_shadow_max_distance = 80
		light.shadow_blur = 1.8
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(2)
		return
	var output := args[0]
	DirAccess.make_dir_recursive_absolute(output)
	for id in ["su_uaz", "su_uaz_c2", "su_uaz_recon"]:
		var obj = load("res://assets/out/vehicles/" + id + ".glb").instantiate()
		scene.add_child(obj)
		preload("res://godot/scripts/UazFinish.gd").apply(obj, id)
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
