extends "res://godot/tests/pose_audit.gd"
## Arkusz kontrolny ruchu: karta, a pod nią ten sam człowiek z przodu, z boku i zbliżenie dłoni w kilku chwilach, z wynikiem miar.
## xvfb-run godot --path . --fixed-fps 30 --script godot/tests/pose_sheet.gd -- act=map model=us_rifle out=/tmp/map.png [at=3.0,5.5]

const CELL := Vector2i(400, 420)
const TOP := 84


func _run() -> void:
	var act := "map"
	var id := "us_rifle"
	var path := "user://pose_sheet.png"
	var times: Array = []
	var photo := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("act="):
			act = arg.trim_prefix("act=")
		elif arg.begins_with("model="):
			id = arg.trim_prefix("model=")
		elif arg.begins_with("out="):
			path = arg.trim_prefix("out=")
		elif arg.begins_with("photo="):
			photo = arg.trim_prefix("photo=")
		elif arg.begins_with("at="):
			times = Array(arg.trim_prefix("at=").split(",")).map(func(t): return float(t))
	var keys: Array = SoldierPose.library()[act].keys
	if times.is_empty():
		times = _moments(keys)
	root.size = CELL
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color(0.36, 0.42, 0.44)
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.environment.ambient_light_color = Color(0.75, 0.80, 0.85)
	root.add_child(sky)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.6, 0)
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	(ground.mesh as PlaneMesh).size = Vector2(12, 12)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.42, 0.46, 0.34)
	ground.material_override = paint
	root.add_child(ground)
	var camera := Camera3D.new()
	camera.fov = 24
	root.add_child(camera)
	camera.current = true
	var layer := CanvasLayer.new()
	root.add_child(layer)
	var text := Label.new()
	text.size = Vector2(CELL)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.add_theme_font_size_override("font_size", 14)
	text.add_theme_constant_override("outline_size", 5)
	text.add_theme_color_override("font_outline_color", Color.BLACK)
	layer.add_child(text)
	var man := SoldierBody.new()
	await man.load_model(self, id)
	for k in man.node.squad.member_nodes.size():
		man.node.squad.member_nodes[k].visible = man.node.squad.member_nodes[k].is_ancestor_of(man.skeleton)
	man.node.icon.visible = false
	var body := man.skeleton.global_transform
	var words := "%s (%s). %s" % [act, id, ActCards.of(act).get("jak", "BRAK KARTY")]
	var sheet := Image.create(CELL.x * times.size(), CELL.y * 3 + TOP, false, Image.FORMAT_RGB8)
	sheet.fill(Color(0.1, 0.1, 0.1))
	await man.start(act, id)
	if photo != "":
		await _beside(man, photo, path, camera, text)
		return
	for k in times.size():
		var now := await man.at(times[k])
		var bad: PackedStringArray = []
		for rule: String in now:
			if RULES.has(rule) and now[rule] is Array and now[rule][0] > RULES[rule][0] and not _allowed(ActCards.of(act), rule):
				bad.append("%s: %.2f %s (%s)" % [RULES[rule][1], now[rule][0], RULES[rule][2], now[rule][1]])
		var middle: Vector3 = body * ((now.points.Head + now.points.Hips) * 0.5)
		middle.y = maxf(middle.y * 0.8, 0.35)
		var hands: Vector3 = body * ((now.points.LeftHand + now.points.RightHand) * 0.5)
		for view in 3:
			var turn: float = [0.45, PI * 0.5, 0.15][view]
			var aim := middle if view < 2 else hands
			var far := 5.6 if view < 2 else maxf(1.5, now.points.LeftHand.distance_to(now.points.RightHand) * 3.0 + 0.6)
			camera.position = aim + body.basis.orthonormalized() * (Vector3(sin(turn), 0.12 if view < 2 else 0.45, cos(turn)) * far)
			camera.look_at(aim)
			text.text = "%.1f s\n%s" % [times[k], "\n".join(bad) if not bad.is_empty() else "miary w normie"] if view == 0 else ["", "bok", "dłonie"][view]
			text.modulate = Color(1, 0.55, 0.45) if not bad.is_empty() else Color(0.75, 1, 0.75)
			man.pose.time = times[k]
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var shot := root.get_texture().get_image()
			shot.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, CELL), Vector2i(CELL.x * k, TOP + CELL.y * view))
	# Karta na górze arkusza
	root.size = Vector2i(CELL.x * times.size(), TOP)
	root.disable_3d = true
	text.size = Vector2(root.size)
	text.add_theme_font_size_override("font_size", 20)
	text.modulate = Color.WHITE
	text.text = words
	for wait in 3:
		await RenderingServer.frame_post_draw
	var head := root.get_texture().get_image()
	head.convert(Image.FORMAT_RGB8)
	sheet.blit_rect(head, Rect2i(0, 0, mini(head.get_width(), sheet.get_width()), TOP), Vector2i.ZERO)
	sheet.save_png(path)
	print("arkusz: ", path)
	quit()


## Pięć chwil, w których człowiek jest w różnych pozach, najchętniej tam, gdzie zostaje.
func _moments(keys: Array) -> Array:
	var picked: Array = []
	for k in keys.size():
		if picked.is_empty() or keys[k][0] - picked[-1] > keys[-1][0] / 7.0:
			picked.append(keys[k][0])
	while picked.size() > 5:
		picked.remove_at(picked.size() / 2 if picked.size() % 2 == 0 else 0)
	return picked


## Zdjęcie, to samo zdjęcie z naszym szkieletem i nasz człowiek z tej samej strony. Czerwone kreski: ile brakuje do punktu zdjęcia.
func _beside(man: SoldierBody, photo: String, path: String, camera: Camera3D, text: Label) -> void:
	var picture := Image.load_from_file(photo)
	picture.convert(Image.FORMAT_RGB8)
	var spec: Dictionary = man.spec
	var wide := picture.get_width()
	var high := picture.get_height()
	root.size = Vector2i(wide, high)
	var now := await man.at(spec.at)
	var at: Dictionary = now.where
	var seen: Dictionary = now.photo
	var to_body := man.skeleton.global_transform * Transform3D(Basis.from_scale(Vector3.ONE * man.pose.size), Vector3.ZERO)
	var one: float = to_body.basis.get_scale().x
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = high / float(seen.scale) * one
	var middle: Vector2 = (Vector2(wide, high) * 0.5 - (seen.shift as Vector2)) / float(seen.scale)
	var toward := (seen.right as Vector3).cross(seen.up)
	var spot: Vector3 = (seen.right as Vector3) * middle.x - (seen.up as Vector3) * middle.y
	var turned := to_body.basis.orthonormalized()
	camera.global_transform = Transform3D(turned * Basis(seen.right, seen.up, toward), to_body * (spot + toward * 5.0))
	text.text = ""
	man.pose.time = spec.at
	for wait in 3:
		await RenderingServer.frame_post_draw
	var ours := root.get_texture().get_image()
	ours.convert(Image.FORMAT_RGB8)
	var flat := func(p: Vector3) -> Vector2: return Vector2(p.dot(seen.right), -p.dot(seen.up)) * float(seen.scale) + (seen.shift as Vector2)
	var drawn := picture.duplicate() as Image
	for bone: Array in [["l_shoulder", "l_elbow"], ["l_elbow", "l_wrist"], ["l_wrist", "l_hand"], ["r_shoulder", "r_elbow"], ["r_elbow", "r_wrist"], ["r_wrist", "r_hand"], ["l_shoulder", "r_shoulder"], ["l_hip", "l_knee"], ["l_knee", "l_ankle"], ["l_ankle", "l_toe"], ["r_hip", "r_knee"], ["r_knee", "r_ankle"], ["r_ankle", "r_toe"], ["head", "nose"], ["butt", "muzzle"], ["map_lt", "map_rt"], ["map_rt", "map_rb"], ["map_rb", "map_lb"], ["map_lb", "map_lt"]]:
		if at.has(bone[0]):
			_line(drawn, flat.call(at[bone[0]]), flat.call(at[bone[1]]), Color.CYAN if String(bone[0]).begins_with("l_") else (Color.YELLOW if String(bone[0]).begins_with("r_") else Color.WHITE))
	for name: String in spec.points:
		_line(drawn, flat.call(at[name]), Vector2(spec.points[name][0], spec.points[name][1]), Color.RED)
	var sheet := Image.create(wide * 3, high, false, Image.FORMAT_RGB8)
	for k in 3:
		sheet.blit_rect([picture, drawn, ours][k], Rect2i(0, 0, wide, high), Vector2i(wide * k, 0))
	sheet.save_png(path)
	print("arkusz: ", path, "  błąd zdjęcia %.3f m" % seen.error)
	quit()


static func _line(image: Image, a: Vector2, b: Vector2, color: Color) -> void:
	var steps := int(a.distance_to(b)) + 1
	for k in steps + 1:
		image.fill_rect(Rect2i(Vector2i(a.lerp(b, float(k) / steps)) - Vector2i.ONE, Vector2i(3, 3)), color)
