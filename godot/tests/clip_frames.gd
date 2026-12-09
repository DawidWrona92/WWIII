extends SceneTree
## Frames of soldier clips from GLB files anywhere on disk, side by side (comparisons of bake settings).
## godot --path . -s res://godot/tests/clip_frames.gd -- --glb A.glb,B.glb --frames crouch_shoot@1.0,death@2.6 --out sheet.png
## Columns: one per GLB file; rows: one per clip@time.

const CELL := Vector2i(360, 420)


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var files := _arg(args, "--glb").split(",", false)
	var frames := _arg(args, "--frames").split(",", false)
	var out := _arg(args, "--out")
	if files.is_empty() or frames.is_empty() or out.is_empty():
		push_error("usage: --glb A.glb,B.glb --frames clip@time,... --out sheet.png")
		quit(2)
		return
	var sheet := Image.create(CELL.x * files.size(), CELL.y * frames.size(), false, Image.FORMAT_RGBA8)
	for column in files.size():
		var model := _load(files[column])
		if model == null:
			quit(2)
			return
		await _render(model, "idle", 0.0)  # warm-up: the first frame of a fresh skeleton can show the rest pose
		for row in frames.size():
			var parts := frames[row].split("@")
			var image := await _render(model, parts[0], float(parts[1]) if parts.size() > 1 else 0.0)
			sheet.blit_rect(image, Rect2i(Vector2i.ZERO, CELL), Vector2i(column * CELL.x, row * CELL.y))
		model.queue_free()
	sheet.save_png(out)
	quit()


func _arg(args: PackedStringArray, key: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else ""


func _load(path: String) -> Node3D:
	if path.begins_with("res://"):
		return (load(path) as PackedScene).instantiate()
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		push_error("Cannot read " + path)
		return null
	return document.generate_scene(state) as Node3D


func _render(model: Node3D, clip: String, time_s: float) -> Image:
	var viewport := SubViewport.new()
	viewport.size = CELL
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.own_world_3d = true
	root.add_child(viewport)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color("#c9cdc4")
	environment.environment.ambient_light_color = Color(0.7, 0.7, 0.7)
	viewport.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 35, 0)
	viewport.add_child(sun)
	var camera := Camera3D.new()
	camera.fov = 30.0
	viewport.add_child(camera)
	camera.look_at_from_position(Vector3(2.6, 1.6, 4.2), Vector3(0, 0.8, 0), Vector3.UP)
	if model.get_parent() != null:
		model.get_parent().remove_child(model)
	viewport.add_child(model)
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player != null and player.has_animation(clip):
		player.play(clip)
		player.seek(minf(time_s, player.get_animation(clip).length), true)
		player.pause()
	var label := Label.new()
	label.text = "%s @ %.1f s%s" % [clip, time_s, "" if player != null and player.has_animation(clip) else "  (brak klipu)"]
	label.add_theme_color_override("font_color", Color.BLACK)
	viewport.add_child(label)
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var image := viewport.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	viewport.remove_child(model)
	viewport.queue_free()
	return image
