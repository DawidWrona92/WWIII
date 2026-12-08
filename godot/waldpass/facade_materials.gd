extends RefCounted
## A metre-based PBR surface replaces the legacy painted atlas on selected facade parts.
const MATERIAL_DIR := "res://materials/"

var finishes: Dictionary


func _init() -> void:
	finishes["plaster"] = _finish("facade-plaster", 0.53)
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
	plaster.albedo_color = Color8(color[0], color[1], color[2])
	var wood: StandardMaterial3D = finishes.wood.duplicate()
	wood.albedo_color = Color("#ada090")
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index)
			if base == null:
				continue
			if base.resource_name.begins_with("plaster"):
				part.set_surface_override_material(index, plaster)
			elif base.resource_name.begins_with("wood") and "wall_" in part.name:
				part.set_surface_override_material(index, wood)
	if building.has("sign"):
		_attach_sign(node, building)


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
	node.add_child(board)
	sign.name = "HouseSign"
	sign.text = text
	sign.font_size = 34
	sign.pixel_size = 0.0061
	sign.modulate = Color("#e6d9bb")
	sign.outline_size = 0
	sign.shaded = true
	sign.position = Vector3(0, y + 0.015, front + 0.177)
	node.add_child(sign)
