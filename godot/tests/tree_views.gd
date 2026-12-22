extends SceneTree
## Inspect the three actual Waldpass batches at equal apparent scale.
const PROP_FIELD := preload("res://godot/waldpass/prop_field.gd")
const Map := preload("res://godot/waldpass/waldpass.gd")
const LOOK := preload("res://godot/landscape_look/landscape_look.gd")
const LEVELS := ["near", "mid", "lod"]
const ANGLES := [0, 45, 90, 135]

func _initialize() -> void:
	_review.call_deferred()


func _review() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2 or DisplayServer.get_name() == "headless":
		printerr("Needs a display and -- OUTPUT_DIRECTORY TREE_KEY ...")
		quit(2)
		return
	var output := args[0]
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		quit(2)
		return
	var world := Map.new()
	world.manifest = JSON.parse_string(FileAccess.get_file_as_string(world.bake_dir + "/world.json"))
	world._build_lighting(false)
	for child in world.get_children():
		world.remove_child(child)
		root.add_child(child)
	var env := world.landscape_environment
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#99a8bd")
	env.fog_enabled = false
	env.glow_enabled = false
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 24.0
	for key in args.slice(1):
		if not world._prepare_batch(key):
			quit(3)
			return
		for level in LEVELS:
			var group := Node3D.new()
			root.add_child(group)
			var parts: Array = world.assets[key][level]
			var field: Node3D = PROP_FIELD.new()
			group.add_child(field)
			field.set_process(false)                      # one tree, whatever its distance
			world.prop_field = field
			world._far_trees = {}
			for part: Dictionary in parts:
				if part.has("impostor"):
					world._far_trees[key] = {"part": part, "rows": [[Transform3D.IDENTITY, LOOK.tree_tint(0, 0)]]}
				else:
					field.put(field.add_layer(part.mesh, 0, 0, false, true), part.transform, LOOK.tree_tint(0, 0))
			world._build_far_trees()
			field.build()
			var triangles := 0
			for part in parts:
				triangles += 2 if part.has("impostor") else part.mesh.get_faces().size() / 3
			print(key, " ", level, ": ", triangles, " triangles")
			for angle in ANGLES:
				var aim := Vector3(0, 10, 0)
				camera.position = aim + Vector3(0, 65, 200).rotated(Vector3.UP, deg_to_rad(angle))
				camera.look_at(aim)
				for frame in 2:
					await RenderingServer.frame_post_draw
				var img := root.get_texture().get_image()
				var side := img.get_height()
				var crop := img.get_region(Rect2i((img.get_width() - side) / 2, 0, side, side))
				if crop.save_png(output.path_join("%s_%s_%03d.png" % [key, level, angle])) != OK:
					quit(4)
					return
			group.free()
	world.free()
	quit()
