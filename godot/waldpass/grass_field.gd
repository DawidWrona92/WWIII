extends MultiMeshInstance3D
## Dynamic camera-following 3D grass ring (1 draw call): 80x80 grid of lightweight crossed grass tufts
## snapped to world grid cells around the camera. Placement, terrain height, road/water/cliff masking,
## distance fade and wind sway run entirely in grass.gdshader on the GPU.

const SHADER := preload("res://godot/waldpass/grass.gdshader")
const GRID_SIDE := 76
const CELL_M := 1.65

var shader_material: ShaderMaterial
var terrain_ref: RefCounted
var last_snap := Vector2(INF, INF)


func setup(terrain: RefCounted, land_use: Texture2D, hydrology: Texture2D) -> void:
	terrain_ref = terrain
	name = "DynamicGrassRing"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 160.0

	var height_img := Image.create(terrain.columns, terrain.rows, false, Image.FORMAT_RF)
	var raw: PackedFloat32Array = terrain.values
	for r in terrain.rows:
		var row_off: int = r * terrain.columns
		for c in terrain.columns:
			height_img.set_pixel(c, r, Color(raw[row_off + c], 0.0, 0.0, 1.0))
	var height_tex := ImageTexture.create_from_image(height_img)

	shader_material = ShaderMaterial.new()
	shader_material.shader = SHADER
	shader_material.set_shader_parameter("heightmap", height_tex)
	shader_material.set_shader_parameter("land_use", land_use)
	shader_material.set_shader_parameter("hydrology", hydrology)
	shader_material.set_shader_parameter("extent", Vector2(terrain.width, terrain.length))

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _build_tuft_mesh()
	mm.instance_count = GRID_SIDE * GRID_SIDE
	var half := (GRID_SIDE - 1) * 0.5
	var idx := 0
	for gx in GRID_SIDE:
		for gz in GRID_SIDE:
			var offset := Vector3((gx - half) * CELL_M, 0.0, (gz - half) * CELL_M)
			mm.set_instance_transform(idx, Transform3D(Basis.IDENTITY, offset))
			idx += 1
	multimesh = mm
	material_override = shader_material


func update_center(world_pos: Vector3, camera_distance: float) -> void:
	if shader_material == null or terrain_ref == null:
		return
	# Hide completely when zoomed way out to strategic altitude where individual blades are sub-pixel.
	visible = camera_distance < 260.0
	if not visible:
		return
	var snapped := Vector2(floor(world_pos.x / CELL_M) * CELL_M, floor(world_pos.z / CELL_M) * CELL_M)
	if snapped != last_snap:
		last_snap = snapped
		global_position = Vector3(snapped.x, terrain_ref.height_at(snapped.x, snapped.y), snapped.y)
		shader_material.set_shader_parameter("center_xz", snapped)


## Three crossed tapered blades (6 triangles total per tuft) with UV.y = 0 at root and 1 at tip.
static func _build_tuft_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var angles := [0.0, PI / 3.0, 2.0 * PI / 3.0]
	var offsets := [Vector2(-0.14, -0.06), Vector2(0.12, -0.08), Vector2(0.02, 0.14)]
	var heights := [0.46, 0.39, 0.43]
	var widths := [0.16, 0.14, 0.15]
	for i in angles.size():
		var ca := cos(angles[i])
		var sa := sin(angles[i])
		var dir := Vector3(ca, 0.0, sa)
		var base := Vector3(offsets[i].x, -0.04, offsets[i].y)
		var w: float = widths[i]
		var h: float = heights[i]
		var lean := Vector3(-sa, 0.0, ca) * 0.09
		var bl := base - dir * w
		var br := base + dir * w
		var ml := base - dir * (w * 0.55) + Vector3.UP * (h * 0.55) + lean * 0.35
		var mr := base + dir * (w * 0.55) + Vector3.UP * (h * 0.55) + lean * 0.35
		var tip := base + Vector3.UP * h + lean
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(bl)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(br)
		st.set_uv(Vector2(0.0, 0.55)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(br)
		st.set_uv(Vector2(1.0, 0.55)); st.add_vertex(mr)
		st.set_uv(Vector2(0.0, 0.55)); st.add_vertex(ml)
		st.set_uv(Vector2(0.0, 0.55)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.55)); st.add_vertex(mr)
		st.set_uv(Vector2(0.5, 1.0)); st.add_vertex(tip)
	return st.commit()
