extends MultiMeshInstance3D
## Dynamic camera-following 3D grass ring (1 draw call): circular patch of grass tufts
## snapped to world grid cells around the camera. Placement, terrain height, road/water/cliff masking,
## distance fade and wind sway run entirely in grass.gdshader on the GPU.

const SHADER := preload("res://godot/waldpass/grass.gdshader")
const FADE_FROM_M := 160.0
const HIDE_AT_M := 320.0
const CELL_M := 1.85
const GRID_SIDE := 112
const RADIUS_M := GRID_SIDE * CELL_M * 0.5
const FILL_RADIUS_M := 48.0
const FILL_CELL_OFFSET := Vector2(0.5, 0.5)
const FILL_FADE_FROM_M := 42.0
const FILL_HIDE_AT_M := 140.0

var _zoom_scale := 1.0
var _fill_scale := 1.0
var _base_instance_count := 0
var _detail := -1
var shader_material: ShaderMaterial
var terrain_ref: RefCounted
var last_snap := Vector2(INF, INF)


func setup(terrain: RefCounted, land_use: Texture2D, hydrology: Texture2D, crops: Texture2D) -> void:
	terrain_ref = terrain
	name = "DynamicGrassRing"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 240.0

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
	shader_material.set_shader_parameter("crops", crops)
	shader_material.set_shader_parameter("extent", Vector2(terrain.width, terrain.length))

	shader_material.set_shader_parameter("cell_m", CELL_M)
	shader_material.set_shader_parameter("radius_m", RADIUS_M)
	shader_material.set_shader_parameter("fill_radius_m", FILL_RADIUS_M)
	multimesh = _build_patch()
	material_override = shader_material


func _ready() -> void:
	var settings := get_node("/root/GameShell").graphics as Node
	settings.changed.connect(_sync_detail)
	_sync_detail()


func _sync_detail() -> void:
	var distance_scale: float = get_node("/root/GameShell").graphics.values.view_distance
	var detail := 0 if distance_scale <= 0.5 else (1 if distance_scale < 1.0 else 2)
	if multimesh.mesh == null or detail != _detail:
		_detail = detail
		multimesh.mesh = _build_tuft_mesh(detail)
		_sync_instance_count()


func _sync_instance_count() -> void:
	# Keep the original patch at low quality and when the extra tufts have faded.
	var fill_visible := _detail > 0 and _fill_scale > 0.0
	multimesh.visible_instance_count = multimesh.instance_count if fill_visible else _base_instance_count


static func _patch_offsets(radius_m: float, shift: Vector2 = Vector2.ZERO) -> PackedVector3Array:
	var offsets := PackedVector3Array()
	var half := (GRID_SIDE - 1) * 0.5
	for gx in GRID_SIDE:
		for gz in GRID_SIDE:
			var offset := Vector3((gx - half + shift.x) * CELL_M, 0.0, (gz - half + shift.y) * CELL_M)
			if offset.length_squared() <= radius_m * radius_m:
				offsets.append(offset)
	return offsets


func _build_patch() -> MultiMesh:
	var base := _patch_offsets(RADIUS_M)
	var fill := _patch_offsets(FILL_RADIUS_M, FILL_CELL_OFFSET)
	_base_instance_count = base.size()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.instance_count = base.size() + fill.size()
	for i in base.size():
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, base[i]))
		mm.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, 0.0))
	for i in fill.size():
		var index := base.size() + i
		mm.set_instance_transform(index, Transform3D(Basis.IDENTITY, fill[i]))
		mm.set_instance_custom_data(index, Color(FILL_CELL_OFFSET.x, FILL_CELL_OFFSET.y, 1.0, 0.0))
	return mm


func update_center(world_pos: Vector3, camera_distance: float) -> void:
	if shader_material == null or terrain_ref == null:
		return
	# Keep opaque blades and shrink them before dropping the entire draw.
	var scale_factor := 1.0 - smoothstep(FADE_FROM_M, HIDE_AT_M, camera_distance)
	if scale_factor != _zoom_scale:
		_zoom_scale = scale_factor
		shader_material.set_shader_parameter("zoom_scale", scale_factor)
	var fill_factor := 1.0 - smoothstep(FILL_FADE_FROM_M, FILL_HIDE_AT_M, camera_distance)
	if fill_factor != _fill_scale:
		var fill_visibility_changed := (fill_factor > 0.0) != (_fill_scale > 0.0)
		_fill_scale = fill_factor
		shader_material.set_shader_parameter("fill_scale", fill_factor)
		if fill_visibility_changed:
			_sync_instance_count()
	visible = camera_distance < HIDE_AT_M
	if not visible:
		return
	var snapped := Vector2(floor(world_pos.x / CELL_M) * CELL_M, floor(world_pos.z / CELL_M) * CELL_M)
	if snapped != last_snap:
		last_snap = snapped
		global_position = Vector3(snapped.x, terrain_ref.height_at(snapped.x, snapped.y), snapped.y)
		shader_material.set_shader_parameter("center_xz", snapped)


## Forge-style grass clump (inspired by forge.gen.vegetation.build_tuft):
## Keep the same roots and tips on medium, dropping the intermediate bend.
static func _build_tuft_mesh(detail: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 198505
	var blade_count := 5 if detail == 0 else 7
	for i in blade_count:
		var ang := (TAU * float(i) / float(blade_count)) + rng.randf_range(-0.32, 0.32)
		var radial := rng.randf_range(0.06, 0.34)
		var spread_ang := ang + rng.randf_range(-0.5, 0.5)
		var ca := cos(ang)
		var sa := sin(ang)
		var dir := Vector3(-sa, 0.0, ca)
		var out_dir := Vector3(cos(spread_ang), 0.0, sin(spread_ang))
		var base := Vector3(out_dir.x * radial, -0.05, out_dir.z * radial)
		var w := rng.randf_range(0.065, 0.105)
		var h := rng.randf_range(0.28, 0.54)
		var lean := out_dir * (h * rng.randf_range(0.20, 0.46))
		var bl := base - dir * w
		var br := base + dir * w
		var ml := base - dir * (w * 0.58) + Vector3.UP * (h * 0.56) + lean * 0.32
		var mr := base + dir * (w * 0.58) + Vector3.UP * (h * 0.56) + lean * 0.32
		var tip := base + Vector3.UP * h + lean
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(bl)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(br)
		if detail < 2:
			st.set_uv(Vector2(0.5, 1.0)); st.add_vertex(tip)
			continue
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(br)
		st.set_uv(Vector2(1.0, 0.56)); st.add_vertex(mr)
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.56)); st.add_vertex(mr)
		st.set_uv(Vector2(0.5, 1.0)); st.add_vertex(tip)
	st.index()
	return st.commit()
