extends Node3D
## Standalone visual scene. The simulation remains authoritative for rules and orders.

const TERRAIN_MESH := preload("res://godot/waldpass/terrain_mesh.gd")
const ROUTES := preload("res://godot/waldpass/route_network.gd")
const MAT := preload("res://godot/waldpass/terrain.gdshader")
const FACADE_MATERIALS := preload("res://godot/waldpass/facade_materials.gd")
const SURROUNDINGS := preload("res://godot/waldpass/surroundings.gd")
const CAMERA_FAR_M := 7800.0
const CAMERA_MAX_DISTANCE_M := 4350.0
const OBSERVATION := preload("res://godot/waldpass/observation.gd")
const INSPECTION := preload("res://godot/waldpass/inspection.gd")
const ENVIRONMENT_QUERY := preload("res://godot/waldpass/environment_query.gd")
const WATER := preload("res://godot/waldpass/water.gdshader")
const IMPOSTOR := preload("res://godot/waldpass/tree_impostor.gdshader")
const GRASS_FIELD := preload("res://godot/waldpass/grass_field.gd")
const TREE_LOD_M := 105.0
const TREE_MID_M := 320.0
const VEHICLE_LOD_M := 165.0
const PROP_COLLISIONS := {
	"hatchback": Vector3(1.7, 1.4, 3.9), "fence": Vector3(4.0, 0.9, 0.18),
	"logs": Vector3(2.56, 1.1, 4.4), "pallets": Vector3(1.2, 0.5, 0.8),
	"barrels": Vector3(1.05, 0.9, 1.2), "fountain": Vector3(1.8, 0.5, 1.8),
	"lightpole": Vector3(0.3, 5.9, 0.3), "stonewall": Vector3(4.0, 0.72, 0.52),
	"street_lamp": Vector3(0.34, 7.3, 0.34), "crossing_sign": Vector3(0.1, 2.9, 0.1),
	"bin": Vector3(0.6, 0.75, 0.6), "bollard": Vector3(0.12, 0.9, 0.12), "bench": Vector3(1.9, 0.5, 0.5),
	"cutstump": Vector3(0.50, 0.38, 0.50),
	"road_post": Vector3(0.12, 0.95, 0.14), "road_warning": Vector3(0.085, 2.4, 0.085),
	"road_town": Vector3(0.085, 2.4, 0.085)
}

## Directory written by the map's bake: world.json, heights, masks and models.
@export_dir var bake_dir := "res://godot/waldpass/baked"

var manifest: Dictionary
var local_collision_boxes: Dictionary
var tactical_readout: Label
var surroundings: Node3D
var boundary_hint: Label
var terrain: RefCounted
var environment_query: RefCounted
var ground_material: ShaderMaterial
var carriageway_material: ShaderMaterial
var survey_enabled := false
var route_network: RefCounted
var camera: Camera3D
var inspector: CharacterBody3D
var observation: Node3D
var observation_index := -1
var landscape_environment: Environment
var sun: DirectionalLight3D
var overlay: Node3D
var overlay_labels: Dictionary
var assets: Dictionary
var chunks: Dictionary
var focus := Vector3(1000, 780, 650)
var distance := 770.0
var heading := 0.21
var pitch := 0.92
var drag_rotate := false
var drag_pan := false
var current_mode := "conquer"
var view_name: Label
var counters := {"terrainChunks": 0, "buildingBodies": 0, "obstacleShapes": 0,
	"instances": 0, "multiMeshes": 0, "models": 0, "loadMs": 0}


func _ready() -> void:
	var started := Time.get_ticks_msec()
	if not FileAccess.file_exists(bake_dir + "/world.json"):
		push_error("Missing map bake in %s. Run the map's source/bake.py." % bake_dir)
		get_tree().quit(2)
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(bake_dir + "/world.json"))
	if not parsed is Dictionary or parsed.get("schema") != 1:
		push_error("Invalid Waldpass bake")
		get_tree().quit(2)
		return
	manifest = parsed
	var heights := FileAccess.get_file_as_bytes(bake_dir + "/heights.f32").to_float32_array()
	if heights.size() != int(manifest.rows) * int(manifest.columns):
		push_error("Waldpass heightfield size differs from manifest")
		get_tree().quit(2)
		return

	var args := OS.get_cmdline_user_args()
	if not args.has("--no-tactical"):
		manifest.props.append_array(manifest.tactical.props)
		local_collision_boxes = manifest.tactical.collisionBoxes
	terrain = TERRAIN_MESH.new(manifest, heights)
	environment_query = ENVIRONMENT_QUERY.new(manifest, terrain, bake_dir + "/")
	survey_enabled = args.has("--survey")
	route_network = ROUTES.new(manifest)
	_build_lighting(args.has("--neutral"))
	_build_ground(args.has("--neutral"))
	if not args.has("--no-surroundings"):
		surroundings = SURROUNDINGS.new()
		surroundings.name = "VisibleCountryside"
		add_child(surroundings)
		surroundings.build(terrain, ground_material, CAMERA_FAR_M, CAMERA_MAX_DISTANCE_M, manifest.scene.surroundings)
	if not args.has("--neutral") and DisplayServer.get_name() != "headless":
		_build_water()
		_build_carriageways()
	if not _build_props(args.has("--neutral")):
		get_tree().quit(2)
		return
	_build_decks()
	observation = OBSERVATION.new()
	observation.name = "ObservationStructures"
	add_child(observation)
	observation.build(terrain, manifest.get("lookouts", []))
	_build_markers()
	_build_camera()
	if not args.has("--capture") and not args.has("--tour"):
		_build_controls()
		set_mode("conquer")
	overlay.visible = not args.has("--capture") and not args.has("--tour")
	counters.loadMs = Time.get_ticks_msec() - started
	print("Waldpass loaded ", JSON.stringify(counters))
	if args.has("--audit"):
		await preload("res://godot/waldpass/tests/scene_audit.gd").run(self, _argument(args, "--audit"))
	elif args.has("--tour"):
		await INSPECTION.capture_tour(self, _argument(args, "--tour"), _argument(args, "--tour-views"))
	elif args.has("--capture"):
		await _capture_all(_argument(args, "--capture"), _argument(args, "--views"))


func _argument(args: PackedStringArray, key: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else ""


func _build_lighting(neutral: bool) -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("#3a5d82")
	sky_material.sky_horizon_color = Color("#bcccd4")
	sky_material.ground_horizon_color = Color("#aeb9b5")
	sky_material.ground_bottom_color = Color("#545c56")
	sky_material.sun_angle_max = 18.0
	sky.sky_material = sky_material
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	# Keep neutral review frames stable. In play, fill shaded walls with more diffuse light.
	env.ambient_light_sky_contribution = 0.78 if neutral else 0.36
	env.ambient_light_color = Color("#c8daea")
	env.ambient_light_energy = 0.65 if neutral else 0.90
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.05 if neutral else 1.0
	env.ssao_enabled = not neutral
	env.ssao_radius = 1.6
	env.ssao_intensity = 1.35
	env.ssao_power = 1.5
	env.ssao_horizon = 0.06
	env.ssr_enabled = not neutral
	env.ssr_max_steps = 32
	env.ssr_fade_in = 0.15
	env.ssr_fade_out = 2.0
	env.ssr_depth_tolerance = 0.2
	env.glow_enabled = not neutral
	env.glow_intensity = 0.25
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 1.15
	env.adjustment_enabled = not neutral
	env.adjustment_contrast = 0.955
	env.adjustment_saturation = 1.02
	env.fog_enabled = not neutral
	env.fog_light_color = Color("#bbc9cf")
	env.fog_density = 0.00014
	env.fog_sky_affect = 0.48
	world.environment = env
	landscape_environment = env
	add_child(world)

	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -126, 0)
	sun.light_color = Color("#fff2e2")
	sun.light_energy = 1.35
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.directional_shadow_max_distance = 320.0
	sun.directional_shadow_fade_start = 0.85
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	add_child(sun)
	if is_inside_tree():
		var graphics := get_node_or_null("/root/GameShell/Graphics")
		if graphics:
			graphics.changed.connect(_update_shadow_range)
			# Graphics applies the initial preset deferred when the light enters the tree.
			_update_shadow_range.call_deferred()


func _update_shadow_range() -> void:
	# Only the medium shadow setting uses two cascades. Keep both centred on
	# the forest edge in close views and restore the full range before pulling back.
	if sun and sun.shadow_enabled and sun.directional_shadow_mode == DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS:
		sun.directional_shadow_max_distance = lerpf(160.0, 220.0, smoothstep(65.0, 100.0, distance))


func _texture(path: String) -> ImageTexture:
	var image := Image.load_from_file(path)
	if image == null or image.is_empty():
		push_error("Missing texture: " + path)
		return null
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _ground_material(neutral: bool) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = MAT
	mat.set_shader_parameter("neutral", neutral)
	if FileAccess.file_exists(bake_dir + "/maps/surfaces.png"):
		mat.set_shader_parameter("surface_colors", _texture(bake_dir + "/maps/surfaces.png"))
		mat.set_shader_parameter("survey", survey_enabled)
	mat.set_shader_parameter("extent", Vector2(terrain.width, terrain.length))
	mat.set_shader_parameter("land_use", _texture(bake_dir + "/terrain-mask.png"))
	if FileAccess.file_exists(bake_dir + "/hydrology.png"):
		mat.set_shader_parameter("hydrology", _texture(bake_dir + "/hydrology.png"))
	for name in ["meadow", "forest", "rock", "asphalt", "gravel", "earth"]:
		mat.set_shader_parameter(name, _texture("res://godot/waldpass/materials/" + name + "-color.jpg"))
	for name in ["meadow", "rock", "asphalt", "gravel"]:
		mat.set_shader_parameter(name + "_normal", _texture("res://godot/waldpass/materials/" + name + "-normal.jpg"))
	for name in ["meadow", "asphalt"]:
		mat.set_shader_parameter(name + "_roughness", _texture("res://godot/waldpass/materials/" + name + "-roughness.jpg"))
	return mat


var grass_field: MultiMeshInstance3D


func _build_ground(neutral: bool) -> void:
	var ground := Node3D.new()
	ground.name = "Terrain"
	add_child(ground)
	if DisplayServer.get_name() != "headless":
		ground_material = _ground_material(neutral)
		if not neutral:
			grass_field = GRASS_FIELD.new()
			grass_field.setup(terrain, ground_material.get_shader_parameter("land_use"), ground_material.get_shader_parameter("hydrology"))
			add_child(grass_field)
	var step := int(manifest.chunkCells)
	for z in range(0, terrain.rows - 1, step):
		for x in range(0, terrain.columns - 1, step):
			var id := Vector2i(x / step, z / step)
			var chunk := Node3D.new()
			chunk.name = "Tile_%d_%d" % [id.x, id.y]
			chunks[id] = chunk
			ground.add_child(chunk)
			var instance := MeshInstance3D.new()
			instance.mesh = terrain.chunk(x, z, mini(x + step, terrain.columns - 1), mini(z + step, terrain.rows - 1))
			instance.material_override = ground_material
			chunk.add_child(instance)
			instance.create_trimesh_collision()
			counters.terrainChunks += 1


func _show_survey(on: bool) -> void:
	for material: ShaderMaterial in [ground_material, carriageway_material]:
		if material != null:
			material.set_shader_parameter("survey", on)


## The asphalt roads: a sheet of their own on the ground, in the ground's material, so their edge is a line and not a texel.
func _build_carriageways() -> void:
	var record: Dictionary = manifest.get("carriageways", {})
	if record.is_empty() or DisplayServer.get_name() == "headless":
		return
	var raw := FileAccess.get_file_as_bytes(bake_dir + "/" + String(record.file)).to_float32_array()
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(0, raw.size(), 3):
		var normal: Vector3 = terrain.normal_at(raw[i], raw[i + 2])
		surface.set_normal(normal)
		surface.set_tangent(Plane(Vector3(normal.y, -normal.x, 0).normalized(), -1.0))
		surface.add_vertex(Vector3(raw[i], raw[i + 1], raw[i + 2]))
	surface.index()
	carriageway_material = ground_material.duplicate()
	carriageway_material.set_shader_parameter("carriageway", true)
	var sheet := MeshInstance3D.new()
	sheet.name = "Carriageways"
	sheet.mesh = surface.commit()
	sheet.material_override = carriageway_material
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)


func _build_water() -> void:
	var features: Array = manifest.get("water", [])
	if features.is_empty():
		return
	var root := Node3D.new()
	root.name = "Watercourses"
	add_child(root)
	var material := ShaderMaterial.new()
	material.shader = WATER
	material.set_shader_parameter("extent", Vector2(terrain.width, terrain.length))
	material.set_shader_parameter("hydrology", _texture(bake_dir + "/hydrology.png"))
	for feature: Dictionary in features:
		var surface := SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		surface.set_material(material)
		for point: Array in feature.mesh:
			surface.set_normal(Vector3.UP)
			surface.add_vertex(_as_vector(point))
		var water := MeshInstance3D.new()
		water.name = feature.name
		water.mesh = surface.commit()
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(water)


func _import_asset(file: String) -> Node3D:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(ProjectSettings.globalize_path(bake_dir + "/models/" + file), state)
	if error != OK:
		push_error("Cannot import " + file + ": " + error_string(error))
		return null
	return document.generate_scene(state)


func _fix_vertex_colors(mesh: Mesh) -> void:
	for s in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(s)
		if arr.size() <= Mesh.ARRAY_COLOR or arr[Mesh.ARRAY_COLOR] == null:
			continue
		var mat := mesh.surface_get_material(s)
		if mat is BaseMaterial3D and mat.albedo_texture == null:
			mat.vertex_color_use_as_albedo = true


func _mesh_parts(node: Node3D, transform: Transform3D, result: Array) -> void:
	var local := transform * node.transform
	if node is MeshInstance3D and node.mesh != null:
		_fix_vertex_colors(node.mesh)
		var part := {"mesh": node.mesh, "transform": local}
		var extras: Variant = node.get_meta("extras", {})
		if extras is Dictionary and extras.has("forge_impostor"):
			var info: Dictionary = extras.forge_impostor
			var material := ShaderMaterial.new()
			material.shader = IMPOSTOR
			var source: BaseMaterial3D = node.mesh.surface_get_material(0)
			material.set_shader_parameter("atlas", source.albedo_texture)
			material.set_shader_parameter("directions", int(info.directions))
			var elevations := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])
			for i in info.elevations_deg.size():
				elevations[i] = info.elevations_deg[i]
			material.set_shader_parameter("rows", info.elevations_deg.size())
			material.set_shader_parameter("elevations", elevations)
			part["material"] = material
		result.append(part)
	for child in node.get_children():
		if child is Node3D:
			_mesh_parts(child, local, result)


func _combine_parts(raw_parts: Array) -> Array:
	var combined := []
	var by_mat: Dictionary = {}
	var order: Array = []
	for part: Dictionary in raw_parts:
		if part.has("material"):
			combined.append(part)
			continue
		var m: Mesh = part.mesh
		var xf: Transform3D = part.transform
		for s in m.get_surface_count():
			var mat := m.surface_get_material(s)
			var key: Variant = mat.get_instance_id() if mat != null else 0
			if mat is StandardMaterial3D:
				var sm := mat as StandardMaterial3D
				if sm.albedo_texture == null and sm.normal_texture == null and sm.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
					key = "vcol|%d|%d|%d" % [sm.cull_mode, int(round(sm.roughness * 10.0)), int(round(sm.metallic * 10.0))]
			if not by_mat.has(key):
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				if mat != null:
					st.set_material(mat)
				by_mat[key] = st
				order.append(key)
			by_mat[key].append_from(m, s, xf)
	if not order.is_empty():
		var merged := ArrayMesh.new()
		for key in order:
			by_mat[key].commit(merged)
		combined.append({"mesh": merged, "transform": Transform3D.IDENTITY})
	return combined


func _merge_building_meshes(root: Node3D) -> ArrayMesh:
	var by_mat: Dictionary = {}
	var order: Array = []
	var to_free: Array[MeshInstance3D] = []
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null:
			continue
		_fix_vertex_colors(part.mesh)
		var has_custom_shader := false
		for s in part.mesh.get_surface_count():
			var ov := part.get_surface_override_material(s)
			if ov is ShaderMaterial:
				has_custom_shader = true
				break
		if has_custom_shader:
			continue
		var xf: Transform3D = root.global_transform.affine_inverse() * part.global_transform
		for s in part.mesh.get_surface_count():
			var mat := part.get_active_material(s)
			var key: int = mat.get_instance_id() if mat != null else 0
			if not by_mat.has(key):
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				if mat != null:
					st.set_material(mat)
				by_mat[key] = st
				order.append(key)
			by_mat[key].append_from(part.mesh, s, xf)
		to_free.append(part)
	if order.is_empty():
		return null
	var merged := ArrayMesh.new()
	for key in order:
		by_mat[key].commit(merged)
	var holder := MeshInstance3D.new()
	holder.name = "MergedBuilding"
	holder.mesh = merged
	root.add_child(holder)
	for part in to_free:
		part.queue_free()
	return merged


func _build_props(neutral: bool) -> bool:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#c4c5bd")
	mat.roughness = 0.89
	var finishes: RefCounted
	if not neutral and DisplayServer.get_name() != "headless":
		finishes = FACADE_MATERIALS.new()
	var building_root := Node3D.new()
	building_root.name = "Settlement"
	add_child(building_root)
	for building: Dictionary in manifest.buildings:
		if not manifest.assets.has(building.asset):
			push_error("Cannot find building asset " + building.asset)
			return false
		var node := _import_asset(manifest.assets[building.asset].filename)
		if node == null:
			return false
		node.name = building.asset
		node.position = _as_vector(building.at)
		node.rotation.y = deg_to_rad(building.yaw)
		node.set_meta("place_name", building.name)
		if neutral:
			for part in node.find_children("*", "MeshInstance3D", true, false):
				part.material_override = mat
		building_root.add_child(node)
		if finishes != null:
			finishes.dress(node, building)
		if not neutral and DisplayServer.get_name() != "headless":
			var merged := _merge_building_meshes(node)
			if merged and building.has("finishWear"):
				finishes.weather_merged(merged, building.finishWear)
		if building.has("access"):
			_add_threshold(node, building)
		var body := StaticBody3D.new()
		body.collision_layer = 2
		node.add_child(body)
		var shape := BoxShape3D.new()
		shape.size = Vector3(building.width, building.wallHeight + 0.4, building.depth)
		_add_shape(body, shape, Vector3(0, shape.size.y / 2.0 - 0.28, 0), 0.0, "building")
		counters.buildingBodies += 1
		counters.models += 1
	if neutral:
		return true

	# Spatial zones (~140 m) keep per-zone LOD switching accurate and prevent millions of distant
	# high-poly trees from staying active whenever one edge of a huge zone is near the camera.
	var zone_w := 180.0
	var zone_l := 180.0
	var max_zx := maxi(ceili(terrain.width / zone_w) - 1, 0)
	var max_zz := maxi(ceili(terrain.length / zone_l) - 1, 0)
	var prop_root := Node3D.new()
	prop_root.name = "PropZones"
	add_child(prop_root)
	var batches: Dictionary = {}
	for row: Array in manifest.props:
		var id := Vector2i(clampi(floori(row[1] / zone_w), 0, max_zx), clampi(floori(row[3] / zone_l), 0, max_zz))
		if not batches.has(id):
			batches[id] = {}
		if not batches[id].has(row[0]):
			batches[id][row[0]] = []
		batches[id][row[0]].append(row)
	for id: Vector2i in batches:
		var node := Node3D.new()
		node.name = "Zone_%d_%d" % [id.x, id.y]
		prop_root.add_child(node)
		var obstacles := StaticBody3D.new()
		obstacles.name = "Obstacles"
		obstacles.collision_layer = 2
		node.add_child(obstacles)
		for key: String in batches[id]:
			var rows: Array = batches[id][key]
			if not _add_lods(node, key, rows):
				return false
			counters.instances += rows.size()
			for row: Array in rows:
				var origin := Vector3(row[1], row[2], row[3])
				var factor := float(row[5])
				if key == "road_town" and DisplayServer.get_name() != "headless":
					var label := Label3D.new()
					label.text = manifest.scene.sign
					label.font_size = 30
					label.pixel_size = 0.0075
					label.outline_size = 0
					label.modulate = Color("#183662")
					label.shaded = true
					label.rotation.y = deg_to_rad(row[4])
					label.position = origin + Vector3(0, 2.15, 0.050).rotated(Vector3.UP, label.rotation.y)
					node.add_child(label)
				if key.begins_with("tree"):
					var trunk := CylinderShape3D.new()
					trunk.radius = 0.35 * factor
					trunk.height = 3.8 * factor
					_add_shape(obstacles, trunk, origin + Vector3.UP * trunk.height * 0.43, 0.0, "trunk")
				elif key.begins_with("scree") or key == "outcrop":
					var obstruction := BoxShape3D.new()
					var extent := Vector3(5.2, 1.5, 2.8) if key == "outcrop" else Vector3(1.2, 0.6, 0.9)
					obstruction.size = extent * factor
					_add_shape(obstacles, obstruction, origin + Vector3.UP * obstruction.size.y * 0.34, row[4], "rock")
				elif key == "wood_bridge":
					var deck := BoxShape3D.new()
					deck.size = Vector3(1.48, 0.19, 5.2)
					_add_shape(obstacles, deck, origin + Vector3.UP * 0.21, row[4], "bridge_deck")
				elif PROP_COLLISIONS.has(key) or local_collision_boxes.has(key):
					var obstruction := BoxShape3D.new()
					obstruction.size = PROP_COLLISIONS.get(key, Vector3.ZERO)
					if obstruction.size.is_zero_approx():
						obstruction.size = _as_vector(local_collision_boxes[key])
					var shape_node := _add_shape(obstacles, obstruction,
						origin + Vector3.UP * obstruction.size.y * 0.45, row[4], key)
					if _follows_slope(key):
						var seat := _ground_fit(key, origin, row[4])
						shape_node.basis = seat.basis
						shape_node.position = seat.origin + seat.basis.y * obstruction.size.y * 0.45
	return not is_instance_valid(surroundings) or _add_wood_beyond(prop_root, zone_w * 1.5)


## The rows of one asset in a zone, a batch per level of detail.
func _add_lods(node: Node3D, key: String, rows: Array) -> bool:
	if not assets.has(key):
		if not _prepare_batch(key):
			return false
	var lod_near := VEHICLE_LOD_M if key.begins_with("vehicle__") else TREE_LOD_M
	var far: float = _far_distance(key)
	var mid: Array = assets[key].mid
	var distant: Array = assets[key].lod
	var is_tree := key.begins_with("tree")
	if not mid.is_empty() and not distant.is_empty():
		_add_batch(node, assets[key].near, rows, 0, lod_near, is_tree)
		_add_batch(node, mid, rows, lod_near, TREE_MID_M, is_tree)
		_add_batch(node, distant, rows, TREE_MID_M, far, is_tree)
	elif not distant.is_empty():
		_add_batch(node, assets[key].near, rows, 0, lod_near, is_tree)
		_add_batch(node, distant, rows, lod_near, far, is_tree)
	else:
		_add_batch(node, assets[key].near, rows, 0, far, is_tree)
	return true


## The trees beyond the map's edge: the map's own models, seen only, without obstacles.
func _add_wood_beyond(root: Node3D, zone_m: float) -> bool:
	var zones: Dictionary = {}
	for row: Array in surroundings.wood(manifest.scene.surroundings.wood):
		# Farther than the middle level of detail reaches, only the far one is ever seen: fewer, larger zones.
		var far: bool = surroundings.outside_distance(Vector2(row[1], row[3])) > TREE_MID_M
		var size := zone_m * (3.0 if far else 1.0)
		var id := [floori(row[1] / size), floori(row[3] / size), row[0], far]
		if not zones.has(id):
			zones[id] = []
		zones[id].append(row)
	var node := Node3D.new()
	node.name = "WoodBeyond"
	root.add_child(node)
	for id: Array in zones:
		if not assets.has(id[2]) and not _prepare_batch(id[2]):
			return false
		if id[3] and not assets[id[2]].lod.is_empty():
			_add_batch(node, assets[id[2]].lod, zones[id], 0, 0, true)
		elif not _add_lods(node, id[2], zones[id]):
			return false
	return true


## The decks of the bridges carry who walks on them (layer 1, as the ground).
func _build_decks() -> void:
	var body := StaticBody3D.new()
	body.name = "BridgeDecks"
	add_child(body)
	for deck: Dictionary in manifest.decks:
		var a := _as_vector(deck.a)
		var b := _as_vector(deck.b)
		var shape := BoxShape3D.new()
		shape.size = Vector3(deck.widthM, 0.3, a.distance_to(b))
		var node := _add_shape(body, shape, Vector3.ZERO, 0.0, "bridge_deck")
		node.transform = Transform3D(Basis.looking_at(b - a), (a + b) / 2.0)
		node.position -= node.basis.y * 0.15


func _add_threshold(node: Node3D, building: Dictionary) -> void:
	var access: Dictionary = building.access
	if building.kit == "shelter":
		return
	var edge := float(building.depth) / 2.0
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#79786c") if access.kind == "vehicle" else Color("#9c9b8c")
	stone.roughness = 0.90
	for index in 3:
		var step_z := edge + 0.18 + index * 0.34
		var point := node.to_global(Vector3(0, 0, step_z))
		var grade: float = terrain.height_at(point.x, point.z)
		var upper: float = access.thresholdY - index * 0.105
		if upper < grade + 0.022:
			continue
		var size := Vector3(access.widthM, upper - grade + 0.20, 0.36)
		var block := BoxMesh.new()
		block.size = size
		var step := MeshInstance3D.new()
		step.mesh = block
		step.material_override = stone
		step.position = Vector3(0, upper - node.position.y - size.y / 2, step_z)
		node.add_child(step)
		var body := StaticBody3D.new()
		step.add_child(body)
		var shape := BoxShape3D.new()
		shape.size = size
		_add_shape(body, shape, Vector3.ZERO)


func _far_distance(key: String) -> float:
	if manifest.get("tactical", {}).get("visualConcealment", {}).has(key):
		return 540.0 if key in ["bramble", "sapling"] else 310.0
	if key.begins_with("vehicle__"):
		return 1050.0
	if not PROP_COLLISIONS.has(key) and local_collision_boxes.has(key):
		return 440.0
	if key == "tuft":
		return 135.0
	if key.begins_with("understory"):
		return 560.0
	if key.begins_with("scree"):
		return 740.0
	return 0.0


func _tune_tree_materials(parts: Array, is_mid: bool, key: String) -> void:
	for part: Dictionary in parts:
		if part.has("material"):
			continue
		var mesh: Mesh = part.mesh
		if mesh == null:
			continue
		for s in mesh.get_surface_count():
			var mat := mesh.surface_get_material(s)
			if mat is StandardMaterial3D:
				mat.backlight_enabled = true
				mat.roughness = maxf(mat.roughness, 0.88)
				mat.vertex_color_use_as_albedo = true
				if key in ["tree6", "tree7"]:
					# Summer and autumn linden, calibrated against the far atlas in tree_views.gd.
					var summer := key == "tree6"
					mat.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
					if is_mid:
						mat.albedo_color = Color(0.84, 0.84, 0.84) if summer else Color(0.92, 0.92, 0.92)
					else:
						mat.albedo_color = Color(2.07, 2.07, 1.98) if summer else Color(1.76, 1.76, 1.68)
					mat.backlight = Color(0.48, 0.50, 0.24)
				elif is_mid:
					# painted-rts cards bake with exposure 1.24; attenuate to match 3D foliage luminance.
					mat.albedo_color = Color(0.66, 0.70, 0.64)
					mat.backlight = Color(0.18, 0.22, 0.11)
				else:
					mat.albedo_color = Color(1.42, 1.44, 1.36)
					mat.backlight = Color(0.45, 0.54, 0.26)


## Paving at the brightness of the ground it lies in (terrain.gdshader darkens the asphalt and gravel alike).
func _tone_streets(parts: Array) -> void:
	for part: Dictionary in parts:
		for s in part.mesh.get_surface_count():
			var mat: Material = part.mesh.surface_get_material(s)
			if mat is StandardMaterial3D and mat.albedo_texture != null:
				mat.albedo_color = Color(0.6, 0.6, 0.6)


func _prepare_batch(key: String) -> bool:
	if not manifest.assets.has(key):
		push_error("Unknown Waldpass asset " + key)
		return false
	var record: Dictionary = manifest.assets[key]
	var parts := {"near": [], "mid": [], "lod": []}
	var file_keys := {"near": "filename", "mid": "mid", "lod": "lod"}
	for type: String in parts:
		var file: String = record.get(file_keys[type], "")
		if file.is_empty():
			continue
		var model := _import_asset(file)
		if model == null:
			return false
		var raw := []
		_mesh_parts(model, Transform3D.IDENTITY, raw)
		parts[type] = _combine_parts(raw)
		if key.begins_with("tree") and type != "lod":
			_tune_tree_materials(parts[type], type == "mid", key)
		if key == "streets":
			_tone_streets(parts[type])
		model.free()
		counters.models += 1
	assets[key] = parts
	return true


static func _tree_tint(x: float, z: float) -> Color:
	var h := fmod(absf(sin(x * 12.9898 + z * 78.233) * 43758.5453), 1.0)
	var h2 := fmod(absf(sin(x * 39.346 + z * 11.135) * 24634.6345), 1.0)
	var luma := lerpf(0.90, 1.08, h)
	var warmth := lerpf(-0.04, 0.04, h2)
	return Color(luma + warmth, luma + 0.01, luma - warmth, 1.0)


func _add_batch(node: Node3D, parts: Array, rows: Array, begin: float, end: float, tint_trees := false) -> void:
	for part: Dictionary in parts:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_colors = tint_trees
		multi.mesh = part.mesh
		multi.instance_count = rows.size()
		for i in rows.size():
			var row: Array = rows[i]
			var origin := Vector3(row[1], row[2], row[3])
			var basis := Basis(Vector3.UP, deg_to_rad(row[4]))
			if _follows_slope(row[0]):
				var seat := _ground_fit(row[0], origin, row[4])
				basis = seat.basis
				origin = seat.origin
			if row[0] == "ladder":
				basis = basis * Basis(Vector3.RIGHT, -deg_to_rad(71.3))
				origin += Vector3.UP * 0.14
			basis = basis.scaled(Vector3.ONE * row[5])
			var placement := Transform3D(basis, origin)
			multi.set_instance_transform(i, placement * part.transform)
			if tint_trees:
				multi.set_instance_color(i, _tree_tint(row[1], row[3]))
		var batch := MultiMeshInstance3D.new()
		batch.multimesh = multi
		if part.has("material"):
			batch.material_override = part.material
			batch.extra_cull_margin = 24.0
		batch.visibility_range_begin = begin
		batch.visibility_range_end = end
		batch.visibility_range_begin_margin = 20.0 if begin > 0 else 0.0
		batch.visibility_range_end_margin = 20.0 if end > 0 else 0.0
		if begin > 0 or end > 0:
			batch.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		if begin > 0 or (not rows.is_empty() and _no_shadow_prop(rows[0][0])):
			batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(batch)
		counters.multiMeshes += 1


static func _no_shadow_prop(key: String) -> bool:
	return key.begins_with("understory") or key.begins_with("scree") or key.begins_with("fence") or key in [
		"tuft", "cutstump", "branch_pile", "woodpile", "pallets", "barrels", "guardrail", "trough",
	]


func _follows_slope(key: String) -> bool:
	return key.begins_with("vehicle__") or key in [
		"logs", "ladder", "fallenwood", "timber_trailer", "hatchback",
		"concrete_kerb", "stonewall", "fence", "fence_broken", "pallets", "woodpile",
	]


func _footprint(key: String) -> Vector2:
	var size := PROP_COLLISIONS.get(key, Vector3.ZERO) as Vector3
	if size.is_zero_approx() and local_collision_boxes.has(key):
		size = _as_vector(local_collision_boxes[key])
	if size.is_zero_approx():
		return Vector2(1.0, 1.0)
	return Vector2(maxf(size.x, 0.2), maxf(size.z, 0.2)) * 0.5


## Seats a prop on the plane through the terrain under the four corners of its footprint,
## so wheels, wall ends and log butts touch the ground instead of following one point's normal.
func _ground_fit(key: String, origin: Vector3, yaw: float) -> Transform3D:
	var half := _footprint(key)
	var turn := Basis(Vector3.UP, deg_to_rad(yaw))
	var h := {}
	for su in [-1, 1]:
		for sv in [-1, 1]:
			var corner: Vector3 = origin + turn * Vector3(su * half.x, 0, sv * half.y)
			h[Vector2i(su, sv)] = terrain.height_at(corner.x, corner.z)
	var along_x: float = ((h[Vector2i(1, -1)] + h[Vector2i(1, 1)]) - (h[Vector2i(-1, -1)] + h[Vector2i(-1, 1)])) / (4.0 * half.x)
	var along_z: float = ((h[Vector2i(-1, 1)] + h[Vector2i(1, 1)]) - (h[Vector2i(-1, -1)] + h[Vector2i(1, -1)])) / (4.0 * half.y)
	var up := (turn * Vector3(-along_x, 1.0, -along_z)).normalized()
	var forward := (turn * Vector3.BACK).slide(up).normalized()
	var mean: float = (h[Vector2i(-1, -1)] + h[Vector2i(1, -1)] + h[Vector2i(-1, 1)] + h[Vector2i(1, 1)]) / 4.0
	return Transform3D(Basis(up.cross(forward), up, forward), Vector3(origin.x, mean, origin.z))


## Largest gap between a seated footprint corner and the terrain below it (metres).
func seat_clearance(key: String, origin: Vector3, yaw: float) -> float:
	var seat := _ground_fit(key, origin, yaw)
	var half := _footprint(key)
	var worst := 0.0
	for su in [-1, 1]:
		for sv in [-1, 1]:
			var corner := seat * Vector3(su * half.x, 0, sv * half.y)
			worst = maxf(worst, corner.y - terrain.height_at(corner.x, corner.z))
	return worst


func _add_shape(body: StaticBody3D, shape: Shape3D, position_m: Vector3, yaw := 0.0, category := "obstacle") -> CollisionShape3D:
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.set_meta("environment_class", category)
	collision.position = position_m
	collision.rotation.y = deg_to_rad(yaw)
	body.add_child(collision)
	counters.obstacleShapes += 1
	return collision


func _as_vector(point: Array) -> Vector3:
	return Vector3(point[0], point[1], point[2])


func _build_markers() -> void:
	overlay = Node3D.new()
	overlay.name = "Gameplay"
	add_child(overlay)
	for site: Dictionary in manifest.map.sites:
		var node := Marker3D.new()
		node.name = site.id.replace(":", "_")
		node.position = Vector3(site.x, site.elevationM, site.y)
		node.set_meta("contract", site.duplicate(true))
		overlay.add_child(node)
		var label := Label3D.new()
		label.position.y = 12.0
		label.font_size = 34
		label.pixel_size = 0.19
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.modulate = Color("#fff0cf")
		label.outline_size = 10
		# Names are for the map from afar: close to the camera they fade out, like the unit symbols.
		label.visibility_range_begin = 230.0
		label.visibility_range_begin_margin = 90.0
		label.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		node.add_child(label)
		overlay_labels[site.id] = label


func set_mode(mode: String) -> void:
	current_mode = mode
	for site: Dictionary in manifest.map.sites:
		var label: Label3D = overlay_labels[site.id]
		var details := ""
		if mode == "conquer" and site.has("sector"):
			details = "  ·  +%d VP" % site.sector.vpRate
		if mode == "extraction" and site.has("extractionObjectiveId"):
			details = "  ·  " + site.extractionObjectiveId
		label.text = site.id.trim_prefix("wp-").replace("-", " ").capitalize() + details
		label.visible = not details.is_empty() or site.role == "home"


func _build_camera() -> void:
	camera = Camera3D.new()
	camera.fov = 49.0
	camera.near = 0.45
	camera.far = CAMERA_FAR_M
	add_child(camera)
	inspector = INSPECTION.new()
	add_child(inspector)
	_update_camera()


func _build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var margin := MarginContainer.new()
	margin.position = Vector2(24, 21)
	layer.add_child(margin)
	var stack := VBoxContainer.new()
	margin.add_child(stack)
	view_name = Label.new()
	view_name.text = manifest.scene.title
	view_name.add_theme_font_size_override("font_size", 22)
	view_name.add_theme_color_override("font_shadow_color", Color("#232b27"))
	view_name.add_theme_constant_override("shadow_offset_x", 1)
	view_name.add_theme_constant_override("shadow_offset_y", 2)
	stack.add_child(view_name)
	var hints := Label.new()
	hints.text = "WASD: ruch    PPM: obrót    Rolka: zoom    M: tryb    O: sektory    G: podłoże    F: spacer    T: wieże    1–5: widoki"
	hints.add_theme_color_override("font_shadow_color", Color("#232b27"))
	hints.add_theme_constant_override("shadow_offset_y", 2)
	stack.add_child(hints)
	boundary_hint = Label.new()
	boundary_hint.text = "Granica obszaru działań"
	boundary_hint.modulate = Color("#eed6a6")
	boundary_hint.add_theme_color_override("font_shadow_color", Color("#232b27"))
	boundary_hint.add_theme_constant_override("shadow_offset_y", 2)
	boundary_hint.hide()
	stack.add_child(boundary_hint)
	tactical_readout = Label.new()
	tactical_readout.add_theme_color_override("font_shadow_color", Color("#232b27"))
	tactical_readout.add_theme_constant_override("shadow_offset_y", 2)
	stack.add_child(tactical_readout)


func _process(delta: float) -> void:
	if camera == null or view_name == null:
		return
	var current: Vector3 = inspector.position if inspector.active else focus
	var boundary := minf(minf(current.x, terrain.width - current.x), minf(current.z, terrain.length - current.z))
	boundary_hint.visible = boundary < 78.0
	tactical_readout.visible = inspector.active and survey_enabled
	if tactical_readout.visible:
		var ground: Dictionary = environment_query.ground_at(current.x, current.z)
		var sample_point := Vector3(current.x, ground.get("heightM", current.y) + 1.0, current.z)
		var screened: bool = not environment_query.vegetation_at(sample_point).is_empty()
		var probe: Dictionary = environment_query.obstruction(get_world_3d().direct_space_state,
			camera.global_position, camera.global_position - camera.global_basis.z * 36.0)
		var protection: String = probe.get("cover", "none")
		var description := {"physical":"osłona fizyczna","partial":"osłona częściowa","none":"brak osłony"}
		tactical_readout.text = "%s   ·   %s   ·   %s" % [ground.get("surface", ""),
			"ukrycie roślinne" if screened else "otwarta przestrzeń", description[protection]]
	if inspector.active:
		return
	var movement := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	movement += Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	if not movement.is_zero_approx():
		_pan(movement.normalized() * delta * distance * 0.75)


func _unhandled_input(event: InputEvent) -> void:
	if camera == null or view_name == null:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_G:
			survey_enabled = not survey_enabled
			_show_survey(survey_enabled and not inspector.active)
			return
		if event.physical_keycode == KEY_T and not observation.points.is_empty():
			observation_index = (observation_index + 1) % observation.points.size()
			var marker: Marker3D = observation.points[observation_index]
			var p := marker.global_position
			var target: Vector2 = marker.get_meta("target")
			var facing := atan2(p.x - target.x, p.z - target.y)
			inspector.enter(camera, terrain, Vector2(p.x, p.z), facing, p.y - 1.68)
			_show_survey(false)
			return
		if event.physical_keycode == KEY_F or (inspector.active and event.physical_keycode == KEY_ESCAPE):
			if inspector.active:
				focus = Vector3(inspector.position.x, 0, inspector.position.z)
				focus.y = terrain.height_at(focus.x, focus.z)
				inspector.leave()
				_show_survey(survey_enabled)
				_update_camera()
			else:
				var entry: Vector3 = focus
				var ray := PhysicsRayQueryParameters3D.create(entry + Vector3.UP * 30, entry - Vector3.UP * 30, 2)
				if not get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
					var open: Array = manifest.scene.entry
					entry = Vector3(open[0], terrain.height_at(open[0], open[1]), open[1])
				inspector.enter(camera, terrain, Vector2(entry.x, entry.z), heading)
				_show_survey(false)
			return
	if inspector.active:
		if event is InputEventMouseMotion:
			inspector.turn(event)
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			drag_rotate = event.pressed
		elif event.button_index == MOUSE_BUTTON_MIDDLE:
			drag_pan = event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(distance * 0.85, 24.0)
			_update_camera()
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(distance / 0.85, CAMERA_MAX_DISTANCE_M)
			_update_camera()
	elif event is InputEventMouseMotion:
		if drag_rotate:
			heading -= event.relative.x * 0.004
			pitch = clampf(pitch + event.relative.y * 0.004, 0.12, 1.52)
			_update_camera()
		elif drag_pan:
			_pan(-event.relative * distance * 0.0014)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_M:
			set_mode("extraction" if current_mode == "conquer" else "conquer")
		elif event.physical_keycode == KEY_O:
			overlay.visible = not overlay.visible
		elif event.physical_keycode >= KEY_1 and event.physical_keycode <= KEY_5:
			_preset(event.physical_keycode - KEY_1)


func _pan(move: Vector2) -> void:
	focus += Vector3(move.x, 0, move.y).rotated(Vector3.UP, heading)
	focus.x = clampf(focus.x, 0, terrain.width)
	focus.z = clampf(focus.z, 0, terrain.length)
	focus.y = terrain.height_at(focus.x, focus.z)
	_update_camera()


func _update_camera() -> void:
	_update_shadow_range()
	var offset := Vector3(0, sin(pitch), cos(pitch)).rotated(Vector3.UP, heading)
	camera.position = focus + offset * distance
	landscape_environment.fog_density = lerpf(0.00014, 0.000045, smoothstep(1200.0, 3000.0, distance))
	var camera_ground: float = terrain.height_at(camera.position.x, camera.position.z)
	if is_instance_valid(surroundings):
		camera_ground = surroundings.elevation(Vector2(camera.position.x, camera.position.z))
	camera.position.y = maxf(camera.position.y, camera_ground + 2.6)
	camera.look_at(focus, Vector3.UP)
	if is_instance_valid(grass_field):
		grass_field.update_center(focus, distance)


func _preset(index: int) -> void:
	var view: Array = manifest.scene.views.values()[index]
	if view.is_empty():
		return
	focus = Vector3(view[0], terrain.height_at(view[0], view[1]) + 5.0, view[1])
	distance = minf(view[2], CAMERA_MAX_DISTANCE_M)
	heading = view[3]
	pitch = view[4]
	_update_camera()


func _capture_all(output: String, selection: String) -> void:
	if output.is_empty() or DisplayServer.get_name() == "headless":
		push_error("Capture requires a destination and a display")
		get_tree().quit(2)
		return
	DirAccess.make_dir_recursive_absolute(output)
	var reports: Array = []
	var views: Array = manifest.scene.views.keys()
	var filters := selection.split(",", false)
	for filter in filters:
		if not views.has(filter):
			push_error("Unknown view: " + filter)
			get_tree().quit(2)
			return
	for index in views.size():
		if not filters.is_empty() and not filters.has(views[index]):
			continue
		if views[index] == "watchpoint" and not observation.points.is_empty():
			var eye: Marker3D = observation.points[0]
			var target: Vector2 = eye.get_meta("target")
			camera.global_position = eye.global_position
			camera.look_at(Vector3(target.x, terrain.height_at(target.x, target.y), target.y), Vector3.UP)
		else:
			_preset(index)
		for frame in 3:
			await RenderingServer.frame_post_draw
		var started := Time.get_ticks_usec()
		var frame_count := 6
		for frame in frame_count:
			await RenderingServer.frame_post_draw
		var ms := (Time.get_ticks_usec() - started) / (1000.0 * frame_count)
		var report := {"view": views[index], "meanFrameMs": ms,
			"drawCalls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			"primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)}
		reports.append(report)
		var image := get_viewport().get_texture().get_image()
		if image == null or image.is_empty() or image.save_png(output.path_join(views[index] + ".png")) != OK:
			push_error("Capture failed for " + views[index])
			get_tree().quit(1)
			return
	var report_file := FileAccess.open(output.path_join("performance.json"), FileAccess.WRITE)
	report_file.store_string(JSON.stringify({"resolution": str(get_viewport().size), "world": counters,
		"adapter": RenderingServer.get_video_adapter_name(), "views": reports}, "\t"))
	get_tree().quit()
