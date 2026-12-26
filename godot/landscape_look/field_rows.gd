extends RefCounted
## Uprawy z płatów zamiast pełnych modeli: ta sama kępa, te same rzędy, około 50 razy mniej trójkątów.

const LOOK := preload("res://godot/landscape_look/field_rows.gdshader")
const FIELDS := preload("res://godot/landscape_look/fields.png")
## kolumna atlasu, wysokość, szerokość płatu, odstęp rzędów, odstęp płatów w poprzek rzędu (0: brak), wychylenie na wietrze
const CROPS := {
	"crop_grain": [0, 1.14, 1.55, 0.34, 0.50, 0.11], "crop_hay": [1, 0.92, 1.30, 0.40, 0.55, 0.11],
	"crop_maize": [2, 2.52, 1.60, 0.75, 0.50, 0.11], "crop_potatoes": [3, 0.56, 1.15, 0.75, 0.42, 0.0],
	"crop_stubble": [4, 0.20, 1.55, 0.28, 0.0, 0.0],
}
const NARROW_M := {"crop_maize": 0.9, "crop_potatoes": 0.62}      # płaty w poprzek rzędu nie zasłaniają bruzdy


static func kind(key: String) -> String:
	for crop: String in CROPS:
		if key.begins_with(crop):
			return crop
	return ""


## `parts`: kępa z Kuźni; jej obrys zostaje, a z siatki zostaje sama ziemia
static func planted(key: String, parts: Array, far: bool, pits: Texture2D = null) -> Array:
	var crop := kind(key)
	var plan: Array = CROPS[crop]
	var edge := key.ends_with("_edge")
	var size := Vector2(1.5 if edge else 3.0, (0.75 if crop in ["crop_maize", "crop_potatoes"] else 1.0) if edge else 2.0)
	var named := key.trim_prefix(crop + "_").split("x")              # crop_grain_6x4: a patch of 6 by 4 metres
	if named.size() == 2:
		size = Vector2(float(named[0]), float(named[1]))
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(crop)
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var gap: float = plan[3] * (1.7 if far and plan[3] < 0.5 else 1.0)
	var rows := maxi(1, roundi((size.y if plan[3] < 0.5 else size.y + 0.25) / gap))
	var along := maxi(1, roundi(size.x / 1.5))
	var card := 0
	for row in rows:
		var z := (row - (rows - 1) * 0.5) * gap
		for index in along:
			var x := (index - (along - 1) * 0.5) * 1.5
			_card(surface, Vector2(x, z + dice.randf_range(-0.04, 0.04)), dice.randf_range(-0.10, 0.10), plan[2], plan[1], dice.randf_range(-0.16, 0.16), plan[0], card)
			card += 1
	if plan[4] > 0.0:
		var steps := maxi(1, roundi(size.x / (plan[4] * (2.0 if far else 1.0))))
		var wide: float = NARROW_M.get(crop, minf(plan[2], size.y * 0.55))
		var lines := rows if NARROW_M.has(crop) else maxi(1, roundi(size.y))
		for index in steps:
			for line in lines:
				var at := Vector2((index + 0.5) / steps * size.x - size.x * 0.5, (line - (lines - 1) * 0.5) * (gap if NARROW_M.has(crop) else 1.0))
				_card(surface, at, PI * 0.5 + dice.randf_range(-0.5, 0.5), wide, plan[1] * 0.94, dice.randf_range(-0.2, 0.2), plan[0], card)
				card += 1
	surface.index()
	var material := ShaderMaterial.new()
	material.shader = LOOK
	material.set_shader_parameter("fields", FIELDS)
	material.set_shader_parameter("tall_m", plan[1])
	material.set_shader_parameter("reach_m", plan[5])
	material.set_shader_parameter("pit_map", pits)
	surface.set_material(material)
	var mesh := surface.commit()
	if crop == "crop_potatoes":
		for part: Dictionary in parts:
			_soil(part.mesh, mesh)
	return [{"mesh": mesh, "transform": Transform3D.IDENTITY}]


static func _card(surface: SurfaceTool, at: Vector2, turn: float, wide: float, tall: float, lean: float, column: int, number: int) -> void:
	var along := Vector3(cos(turn), 0.0, sin(turn)) * wide
	var up := Vector3(-sin(turn) * lean, 1.0, cos(turn) * lean) * tall
	surface.set_normal(Vector3.UP)
	surface.set_uv2(Vector2(column, number))
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
		surface.set_uv(corner)
		surface.add_vertex(Vector3(at.x, -0.03, at.y) + along * (corner.x - 0.5) + up * corner.y)


## Redliny poznaje się po barwie: ziemia jest czerwieńsza niż liście
static func _soil(from: Mesh, into: ArrayMesh) -> void:
	for index in from.get_surface_count():
		var data := MeshDataTool.new()
		if data.create_from_surface(from, index) != OK:
			continue
		var ground := SurfaceTool.new()
		ground.begin(Mesh.PRIMITIVE_TRIANGLES)
		var found := false
		for face in data.get_face_count():
			var colour := data.get_vertex_color(data.get_face_vertex(face, 0))
			if colour.r <= colour.g * 1.05:
				continue
			found = true
			for corner in 3:
				var vertex := data.get_face_vertex(face, corner)
				ground.set_color(data.get_vertex_color(vertex))
				ground.set_normal(data.get_vertex_normal(vertex))
				ground.add_vertex(data.get_vertex(vertex))
		if found:
			ground.set_material(from.surface_get_material(index))
			ground.commit(into)
