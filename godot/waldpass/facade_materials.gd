extends RefCounted
## A metre-based PBR surface replaces the legacy painted atlas on selected facade parts.
const MATERIAL_DIR := "res://godot/waldpass/materials/"
const WEATHERED := preload("res://godot/waldpass/house_finish.gdshader")
const WINDOWS := preload("res://godot/waldpass/window_life.gdshader")
const CURTAINS := [Color("#d0bd9b"), Color("#b09e8a"), Color("#b2b69a"), Color("#d6c6a9")]


const SMALL_M := 140.0            # beyond this a house number and a bell are less than a pixel
const SIGN_M := 420.0
var finishes: Dictionary
var window_life := ShaderMaterial.new()
var war: Node3D                   # war_wear.gd, or none: every house whole
var plaster_mean := Color.WHITE  # linear mean of the plaster texture: the paint is divided by it, so a wall gets the colour it was given


func _init() -> void:
	window_life.shader = WINDOWS
	finishes["plaster"] = _finish("facade-plaster", 0.53)
	plaster_mean = _mean_colour("facade-plaster-color.jpg")
	finishes["wood"] = _finish("facade-wood", 0.51)


func _finish(key: String, tile_scale: float) -> StandardMaterial3D:
	var brush := StandardMaterial3D.new()
	brush.uv1_scale = Vector3.ONE * tile_scale
	brush.uv1_triplanar = true
	brush.uv1_world_triplanar = true
	brush.albedo_texture = _import_texture(key + "-color.jpg")
	brush.normal_enabled = true
	brush.normal_texture = _import_texture(key + "-normal.jpg")
	brush.normal_scale = 0.37
	brush.roughness_texture = _import_texture(key + "-roughness.jpg")
	brush.roughness = 0.93
	return brush


func _mean_colour(filename: String) -> Color:
	var image := Image.load_from_file(MATERIAL_DIR + filename)
	if image == null or image.is_empty():
		return Color.WHITE
	image.convert(Image.FORMAT_RGB8)
	image.srgb_to_linear()
	image.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
	return image.get_pixel(0, 0)


func _paint(rgb: Array) -> Color:
	var wanted := Color8(rgb[0], rgb[1], rgb[2]).srgb_to_linear()
	# 0.72: sunlit lime plaster below the clipping point of the summer light.
	return (Color(wanted.r / plaster_mean.r, wanted.g / plaster_mean.g, wanted.b / plaster_mean.b) * 0.72).linear_to_srgb()


func _import_texture(filename: String) -> ImageTexture:
	var image := Image.load_from_file(MATERIAL_DIR + filename)
	if image == null or image.is_empty():
		push_error("Missing face material: " + filename)
		return null
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func dress(node: Node3D, building: Dictionary) -> void:
	var color: Array = building.get("facadeRGB", [207, 202, 189])
	var plaster: StandardMaterial3D = finishes.plaster.duplicate()
	plaster.albedo_color = _paint(color)
	var wood: StandardMaterial3D = finishes.wood.duplicate()
	wood.albedo_color = Color("#ada090")
	var panes := SurfaceTool.new()
	panes.begin(Mesh.PRIMITIVE_TRIANGLES)
	var state: Dictionary = war.building(node.transform) if war != null else {"harm": 0.0}
	var burnt := PackedVector4Array()
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index)
			if base == null:
				continue
			if base.resource_name.begins_with("plaster"):
				part.set_surface_override_material(index, plaster)
			elif base.resource_name.begins_with("wood") and "wall_" in part.name:
				part.set_surface_override_material(index, wood)
			elif base.resource_name.begins_with("window_dark"):
				var bounds := part.get_aabb()
				var seed := absi((str(building.asset) + str(part.name)).hash())
				var left := 0.0
				if state.harm > 0.0:
					var luck: float = state.dice.randf()
					if luck < state.glass:
						left = 3.0 if state.struck and luck < 0.22 and burnt.size() < 4 else (2.0 if luck < 0.05 else 1.0)
				var curtained: bool = building.kit in ["house", "cottage", "inn", "hotel", "farm"] and seed % 3 != 0
				if curtained or left > 0.0:
					var cloth: Color = CURTAINS[seed % CURTAINS.size()].srgb_to_linear() if curtained else Color(0.03, 0.04, 0.045)
					cloth.a = float(seed % 2 == 0)
					var at := _add_panes(panes, part, node, bounds, cloth, Vector2(left, float(seed % 997)))
					if left == 3.0:
						var top := at * (bounds.get_center() + Vector3.UP * bounds.size.y * 0.5)
						burnt.append(Vector4(top.x, top.y, top.z, maxf(bounds.size.x, bounds.size.z) * 0.5))
					part.queue_free()
	burnt.resize(4)
	state["burnt"] = burnt
	node.set_meta("war", state)
	var windows := MeshInstance3D.new()
	windows.name = "Windows"
	windows.mesh = panes.commit()
	if windows.mesh.get_surface_count() > 0:
		windows.material_override = window_life
		windows.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(windows)
	else:
		windows.free()
	if building.has("number"):
		_attach_entry(node, building)
	if building.has("sign"):
		_attach_sign(node, building)


## The window of a part into the one mesh of the house's windows: UV its place in the pane, colour its curtain (alpha: parted).
func _add_panes(panes: SurfaceTool, part: MeshInstance3D, node: Node3D, bounds: AABB, cloth: Color, left := Vector2.ZERO) -> Transform3D:
	var at := Transform3D.IDENTITY
	var up: Node = part
	while up != node:
		at = up.transform * at
		up = up.get_parent()
	for index in part.mesh.get_surface_count():
		var arrays := part.mesh.surface_get_arrays(index)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		for i: int in arrays[Mesh.ARRAY_INDEX]:
			var p := points[i]
			panes.set_uv(Vector2((p.x - bounds.position.x) / maxf(bounds.size.x, 0.05), (p.y - bounds.position.y) / maxf(bounds.size.y, 0.05)))
			panes.set_uv2(left)
			panes.set_color(cloth)
			panes.set_normal(at.basis * normals[i])
			panes.add_vertex(at * p)
	return at


## `state` from war.building: the hits it draws come back in state.hits.
func weather_merged(mesh: ArrayMesh, profile: Dictionary, state := {"harm": 0.0}) -> void:
	state["hits"] = PackedVector4Array()
	# Override after batching so the house keeps one shared plaster surface.
	for index in mesh.get_surface_count():
		var base := mesh.surface_get_material(index) as StandardMaterial3D
		if base == null or base.albedo_texture == null:
			continue
		# Kuźnia uses the stone variant on the plinth and step, limestone on the chimney.
		if base.resource_name.begins_with("stone:"):
			base.albedo_color = Color("#b39979")
			continue
		var roof := base.resource_name.begins_with("roof_")
		if not roof and base.albedo_texture != finishes.plaster.albedo_texture:
			continue
		var material := ShaderMaterial.new()
		material.shader = WEATHERED
		material.set_shader_parameter("finish", base.albedo_texture)
		material.set_shader_parameter("roof", roof)
		material.set_shader_parameter("wear", Vector2(profile.age, profile.moisture))
		if roof:
			var points: PackedVector3Array = mesh.surface_get_arrays(index)[Mesh.ARRAY_VERTEX]
			var bounds := AABB(points[0], Vector3.ZERO)
			for point in points:
				bounds = bounds.expand(point)
			material.set_shader_parameter("roof_span", Vector2(bounds.position.y, bounds.end.y + 0.001))
		else:
			material.set_shader_parameter("paint", base.albedo_color)
			material.set_shader_parameter("relief", base.normal_texture)
			material.set_shader_parameter("rough_map", base.roughness_texture)
		if state.harm > 0.0:
			var corners: PackedInt32Array = mesh.surface_get_arrays(index)[Mesh.ARRAY_INDEX]
			var spots: PackedVector3Array = mesh.surface_get_arrays(index)[Mesh.ARRAY_VERTEX]
			var faces := PackedVector3Array()
			for corner in corners:
				faces.append(spots[corner])
			var count: int = (1 + state.dice.randi() % 2) if state.struck else 0      # only a shell that fell on the house
			var hits: PackedVector4Array = war.strikes(spots if corners.is_empty() else faces, state, mini(count, 4), Vector2(1.1, 2.2) if roof else Vector2(0.45, 1.25), not roof)
			state.hits.append_array(hits)
			material.set_shader_parameter("harm", state.harm)
			material.set_shader_parameter("harm_seed", state.seed)
			material.set_shader_parameter("hits", hits)
			material.set_shader_parameter("soot", state.burnt)
			material.set_shader_parameter("blast", state.blast)
		mesh.surface_set_material(index, material)


func _attach_entry(node: Node3D, building: Dictionary) -> void:
	var position_z := float(building.depth) * 0.5 + 0.092
	var number := Label3D.new()
	number.name = "Hausnummer"
	number.text = building.number
	number.font_size = 27
	number.pixel_size = 0.005
	number.modulate = Color("#e8e3cc")
	number.outline_size = 10
	number.outline_modulate = Color("#20364b")
	number.shaded = true
	number.position = Vector3(0.90, 1.67, position_z)
	number.visibility_range_end = SMALL_M
	node.add_child(number)
	var bell := BoxMesh.new()
	bell.size = Vector3(0.079, 0.135, 0.033)
	var plate := MeshInstance3D.new()
	plate.mesh = bell
	var brass := StandardMaterial3D.new()
	brass.albedo_color = Color("#746349")
	brass.metallic = 0.38
	brass.roughness = 0.62
	plate.material_override = brass
	plate.position = Vector3(0.80, 1.22, position_z - 0.012)
	plate.visibility_range_end = SMALL_M
	plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(plate)


func _attach_sign(node: Node3D, building: Dictionary) -> void:
	var sign := Label3D.new()
	var text: String = building.sign
	var front := float(building.depth) / 2.0
	var y := 2.66 if building.kit != "warehouse" else 4.8
	var plank := BoxMesh.new()
	plank.size = Vector3(maxf(1.35, text.length() * 0.132 + 0.32), 0.37, 0.074)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color("#362e26")
	paint.roughness = 0.91
	var board := MeshInstance3D.new()
	board.mesh = plank
	board.material_override = paint
	board.position = Vector3(0, y, front + 0.13)
	board.visibility_range_end = SIGN_M
	node.add_child(board)
	sign.name = "HouseSign"
	sign.text = text
	sign.font_size = 34
	sign.pixel_size = 0.0061
	sign.modulate = Color("#e6d9bb")
	sign.outline_size = 0
	sign.shaded = true
	sign.position = Vector3(0, y + 0.015, front + 0.177)
	sign.visibility_range_end = SIGN_M
	node.add_child(sign)
