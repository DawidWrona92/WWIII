extends RefCounted
## Physical furnishings use the existing prop pipeline. Surface details and wires are visual.

const SURFACE_SHADER := preload("res://godot/waldpass/dressing_surface.gdshader")
const GROUPS := ["civil", "incidents", "forest"]
const SURFACES := {
	"walk": [Color("#77756d"), 0.065], "asphalt": [Color("#454440"), 0.019],
	"kerb": [Color("#aaa593"), 0.125], "kerb_lower": [Color("#9a9485"), 0.044],
	"centre": [Color("#cfad51"), 0.035], "paint": [Color("#b9b6a4"), 0.034], "stripe": [Color("#c6c1ae"), 0.042],
	"drain": [Color("#3a3831"), 0.044], "cover": [Color("#514d44"), 0.039],
	"repair": [Color("#333332"), 0.025], "mud": [Color("#624b37"), 0.037],
	"skid": [Color("#282621"), 0.053], "rut": [Color("#625240"), 0.032],
	"gravel": [Color("#766b55"), 0.024], "ember": [Color("#352a23"), 0.052],
	"glass": [Color("#839493"), 0.057], "water": [Color("#4c6867"), 0.067],
	"ditch": [Color("#605e48"), 0.024],
}
const SIGN_STYLES := {
	"bus_shelter": [2.02, 0.748, 0.0040, Color("#f0e2b9")],
	"civil_stop": [2.14, 0.052, 0.0105, Color("#34583d")],
	"civil_direction": [2.14, 0.038, 0.0039, Color("#34332b")],
	"civil_street": [2.14, 0.038, 0.0032, Color("#f5edd6")],
	"civil_speed": [2.14, 0.050, 0.0095, Color("#2a2823")],
	"crossing_sign": [2.14, 0.042, 0.0100, Color("#e6e5d7")],
	"phone_box": [2.35, 0.524, 0.0038, Color("#383128")],
	"post_box": [1.32, 0.189, 0.0037, Color("#463324")],
	"civil_board": [2.14, 0.040, 0.0034, Color("#ebdec0")],
	"kiosk": [2.07, 0.965, 0.0047, Color("#ecdcba")],
	"trail_board": [1.99, 0.06, 0.0037, Color("#f0e2b9")],
	"letterbox": [1.11, 0.082, 0.0036, Color("#ece3c9")],
}

static func select(manifest: Dictionary, through: int) -> Array:
	var result := []
	for i in mini(through, GROUPS.size()):
		var group: Dictionary = manifest.get("dressing", {}).get(GROUPS[i], {})
		if not group.is_empty():
			result.append(group)
	return result


static func props(base: Array, selected: Array) -> Array:
	if selected.is_empty():
		return base
	var result := base
	for group: Dictionary in selected:
		var remove := {}
		for row: Array in group.remove:
			remove[Vector2(row[1], row[2])] = row[0]
		var kept := []
		for row: Array in result:
			if remove.get(Vector2(row[1], row[3])) != row[0]:
				kept.append(row)
		kept.append_array(group.props)
		result = kept
	return result


static func build(root: Node3D, terrain: RefCounted, selected: Array) -> void:
	var layer := Node3D.new()
	layer.name = "EnvironmentalDressing"
	root.add_child(layer)
	var strips := {}
	for group: Dictionary in selected:
		for sign: Array in group.signs:
			_label(layer, sign)
		for row: Array in group.surfaces:
			if not strips.has(row[0]):
				strips[row[0]] = {"vertices": PackedVector3Array(), "uv": PackedVector2Array()}
			_ribbon(strips[row[0]], row, terrain)
		if not group.utility.is_empty():
			_wires(layer, terrain, group.utility)
	for style: String in strips:
		var mesh := ArrayMesh.new()
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = strips[style].vertices
		arrays[Mesh.ARRAY_TEX_UV] = strips[style].uv
		var normals := PackedVector3Array()
		normals.resize(strips[style].vertices.size())
		normals.fill(Vector3.UP)
		arrays[Mesh.ARRAY_NORMAL] = normals
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var object := MeshInstance3D.new()
		object.mesh = mesh
		object.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var hard: bool = style in ["stripe", "paint", "centre", "cover", "drain", "kerb", "kerb_lower"]
		var sandstone: bool = style in ["walk", "kerb", "kerb_lower", "gravel"]
		var soft: bool = style in ["gravel", "rut", "mud", "ditch", "skid", "ember"]
		var texture_name := "gravel" if sandstone else "earth" if soft else "asphalt"
		var material := ShaderMaterial.new()
		material.shader = SURFACE_SHADER
		material.set_shader_parameter("finish", root.ground_material.get_shader_parameter(texture_name))
		material.set_shader_parameter("tint", SURFACES[style][0])
		material.set_shader_parameter("opacity", 0.85 if soft else 1.0)
		material.set_shader_parameter("texture_weight", 0.19 if hard else 0.89)
		material.set_shader_parameter("edge_softness", 0.035 if hard else 0.35)
		material.set_shader_parameter("stipple", not hard)
		object.material_override = material
		layer.add_child(object)


static func _ribbon(buffers: Dictionary, record: Array, terrain: RefCounted) -> void:
	var vertices: PackedVector3Array = buffers.vertices
	var uv: PackedVector2Array = buffers.uv
	var path: Array = record[2]
	var half := float(record[1]) * 0.5
	var offset: float = SURFACES[record[0]][1]
	for i in range(1, path.size()):
		var a := Vector2(path[i - 1][0], path[i - 1][1])
		var b := Vector2(path[i][0], path[i][1])
		var d := b - a
		if d.is_zero_approx():
			continue
		var normal := d.normalized().orthogonal() * half
		var steps := maxi(1, ceili(d.length() / 0.65))
		var across := maxi(1, ceili(half * 2.0 / 0.8))
		for j in steps:
			var start := a + d * (float(j) / steps)
			var finish := a + d * (float(j + 1) / steps)
			for k in across:
				var left := normal * (2.0 * k / across - 1.0)
				var right := normal * (2.0 * (k + 1) / across - 1.0)
				var corners := [start + left, start + right, finish + left, finish + right]
				for index in [0, 1, 2, 1, 3, 2]:
					var p: Vector2 = corners[index]
					vertices.append(Vector3(p.x, terrain.height_at(p.x, p.y) + offset, p.y))
					uv.append(Vector2(float(k + index % 2) / across, float(j) / steps))
	buffers.vertices = vertices
	buffers.uv = uv


static func _label(layer: Node3D, row: Array) -> void:
	var style: Array = SIGN_STYLES.get(row[0], [1.99, 0.078, 0.0035, Color("#e9dcbf")])
	var label := Label3D.new()
	label.text = row[5]
	label.font_size = 30
	label.pixel_size = style[2]
	label.outline_size = 0
	label.modulate = style[3]
	label.shaded = true
	label.double_sided = false
	label.visibility_range_end = 210.0
	label.rotation.y = deg_to_rad(row[4])
	label.position = Vector3(row[1], row[2] + style[0], row[3]) + Vector3(0, 0, style[1]).rotated(Vector3.UP, label.rotation.y)
	layer.add_child(label)


static func _wires(layer: Node3D, terrain: RefCounted, poles: Array) -> void:
	var builder := SurfaceTool.new()
	builder.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(1, poles.size()):
		var a := Vector3(poles[i-1][0], 0, poles[i-1][1])
		var b := Vector3(poles[i][0], 0, poles[i][1])
		a.y = terrain.height_at(a.x, a.z) + 7.24
		b.y = terrain.height_at(b.x, b.z) + 7.24
		for across in [-0.51, 0, 0.51]:
			var previous: Vector3 = a + Vector3.RIGHT * across
			for step in range(1, 13):
				var t := float(step) / 12
				var next := a.lerp(b, t) + Vector3(across, -1.02 * 4 * t * (1-t), 0)
				for edge in [Vector3.UP * 0.018, Vector3.FORWARD * 0.018]:
					for vertex in [previous-edge, previous+edge, next-edge, previous+edge, next+edge, next-edge]:
						builder.add_vertex(vertex)
				previous = next
	builder.generate_normals()
	var wires := MeshInstance3D.new()
	wires.mesh = builder.commit()
	wires.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#35352e")
	material.roughness = 0.91
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	wires.material_override = material
	layer.add_child(wires)
