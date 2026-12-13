extends MultiMeshInstance3D
## Dynamic camera-following 3D grass ring (1 draw call): 80x80 grid of lightweight crossed grass tufts
## snapped to world grid cells around the camera. Placement, terrain height, road/water/cliff masking,
## distance fade and wind sway run entirely in grass.gdshader on the GPU.

const SHADER := preload("res://godot/waldpass/grass.gdshader")
const GRID_SIDE := 112
const CELL_M := 1.85

var shader_material: ShaderMaterial
var terrain_ref: RefCounted
var last_snap := Vector2(INF, INF)


func setup(terrain: RefCounted, land_use: Texture2D, hydrology: Texture2D) -> void:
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
	visible = camera_distance < 320.0
	if not visible:
		return
	var snapped := Vector2(floor(world_pos.x / CELL_M) * CELL_M, floor(world_pos.z / CELL_M) * CELL_M)
	if snapped != last_snap:
		last_snap = snapped
		global_position = Vector3(snapped.x, terrain_ref.height_at(snapped.x, snapped.y), snapped.y)
		shader_material.set_shader_parameter("center_xz", snapped)


## Forge-style 7-blade natural grass clump (inspired by mpx.gen.vegetation.build_tuft):
## varied blade heights, organic radial spread, azimuth, and outward arch (21 tris per tuft).
static func _build_tuft_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 198505
	var blade_count := 7
	for i in blade_count:
		var ang := (TAU * float(i) / float(blade_count)) + rng.randf_range(-0.32, 0.32)
		var radial := rng.randf_range(0.06, 0.34)
		var spread_ang := ang + rng.randf_range(-0.5, 0.5)
		var ca := cos(ang)
		var sa := sin(ang)
		var dir := Vector3(ca, 0.0, sa)
		var out_dir := Vector3(cos(spread_ang), 0.0, sin(spread_ang))
		var base := Vector3(out_dir.x * radial, -0.05, out_dir.z * radial)
		var w := rng.randf_range(0.085, 0.135)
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
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(br)
		st.set_uv(Vector2(1.0, 0.56)); st.add_vertex(mr)
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(0.0, 0.56)); st.add_vertex(ml)
		st.set_uv(Vector2(1.0, 0.56)); st.add_vertex(mr)
		st.set_uv(Vector2(0.5, 1.0)); st.add_vertex(tip)
	return st.commit()
