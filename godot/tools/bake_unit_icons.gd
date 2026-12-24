extends SceneTree
## Unit icons for the match interface: one 128 px portrait per asset-catalog entry, rendered from the real model.
## xvfb-run -a godot --path . -s res://godot/tools/bake_unit_icons.gd   (writes assets/out/icons/<id>.png)

const CATALOG := "res://assets/asset-catalog.json"
const SQUADS := "res://godot/scenes/squads/"
const OUT := "res://assets/out/icons/"
const SIZE := Vector2i(128, 128)


func _initialize() -> void:
	await process_frame
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var entries: Array = JSON.parse_string(FileAccess.get_file_as_string(CATALOG)).entries
	var done := 0
	for entry: Dictionary in entries:
		var image := await _portrait(entry)
		if image != null:
			image.save_png(ProjectSettings.globalize_path(OUT + entry.id + ".png"))
			done += 1
	print("Unit icons: %d of %d" % [done, entries.size()])
	quit()


func _portrait(entry: Dictionary) -> Image:
	var viewport := SubViewport.new()
	viewport.size = SIZE
	viewport.transparent_bg = true
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_CLEAR_COLOR
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color(0.75, 0.75, 0.72)
	viewport.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 40, 0)
	sun.light_energy = 1.2
	viewport.add_child(sun)
	var model: Node3D
	var character: bool = entry.assetCategory == "character"
	if character:
		model = load(SQUADS + entry.id + ".tscn").instantiate()
	else:
		model = (load("res://" + entry.glb) as PackedScene).instantiate()
	viewport.add_child(model)
	await process_frame
	if character:
		# Portrait of the first three soldiers, side by side.
		var members: Array = model.member_nodes
		for i in members.size():
			members[i].visible = i < 3
			members[i].position = Vector3((i - 1) * 0.75, 0, -0.25 * absf(i - 1)) if i < 3 else members[i].position
			members[i].rotation = Vector3(0, deg_to_rad(-20), 0)
	var box := _bounds(model)
	var centre := box.get_center()
	var reach := maxf(box.size.length(), 1.0)
	var camera := Camera3D.new()
	camera.fov = 26.0
	viewport.add_child(camera)
	var eye := centre + Vector3(0.75, 0.42, 1.0).normalized() * reach * 1.85
	camera.look_at_from_position(eye, centre, Vector3.UP)
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var image := viewport.get_texture().get_image()
	viewport.queue_free()
	return image


func _bounds(node: Node3D) -> AABB:
	var result := AABB()
	var first := true
	var effects := RegEx.create_from_string("(flash|flame|smoke|puff|dust|exhaust|tracer|spark|fire|downwash|rotor)")   # wirniki poza kadrem, inaczej kadłub maleje
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null or not mesh.is_visible_in_tree() or effects.search(String(mesh.name)) != null:
			continue
		var local := (node.global_transform.affine_inverse() * mesh.global_transform) * mesh.get_aabb()
		result = local if first else result.merge(local)
		first = false
	return result
