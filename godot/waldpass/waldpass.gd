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
const CRAG := preload("res://godot/landscape_look/crag.gd")
const DRYWALL := preload("res://godot/landscape_look/drywall.gd")
const CROWNS := preload("res://godot/landscape_look/crowns.gd")
const WILDS := preload("res://godot/waldpass/wilds.gd")
const PITS := preload("res://godot/war_wear/pits.gd")
const RUIN := preload("res://godot/war_wear/ruin.gd")
const CLOD := preload("res://godot/war_wear/clod.gd")
const PAVING := preload("res://godot/war_wear/paving.gdshader")
const FIELD_ROWS := preload("res://godot/landscape_look/field_rows.gd")
const GRASS_FIELD := preload("res://godot/waldpass/grass_field.gd")
const PROP_FIELD := preload("res://godot/waldpass/prop_field.gd")
const LOOK := preload("res://godot/landscape_look/landscape_look.gd")
const AIR := preload("res://godot/air_life/air_life.gd")
const STREAM_M_S := 1.6               # how fast the streams seem to run
const WAR := preload("res://godot/war_wear/war_wear.gd")
const WAR_M := Vector2(80.0, 205.0)       # the shelled village: full harm within the first, none beyond the second
const FAR_ATLAS_PX := Vector2i(720, 480)         # every far tree's atlas at one size: the layers of one texture
const BROADLEAVES := ["tree6", "tree7"]
const TREE_LOD_M := 48.0
const TREE_MID_M := 320.0
const CROPS_M := 300.0             # the plants of a field; farther the ground is painted with them
const VEHICLE_LOD_M := 165.0
const REPLICAS := "res://godot/waldpass/replicas/"      # models of Kuźnia Replik: they stand in for the bake's models of the same file name
const TRIM_M := 340.0
const PLAIN_M := 170.0              # props without a far model of their own: beyond this a plainer mesh without a shadow
const HORIZON_M := 420.0            # and beyond this one plainer still
const PLAIN_ERROR_M := 0.09         # what the plainer mesh may be off, under a pixel at that distance
const PROP_COLLISIONS := {
	"hatchback": Vector3(1.7, 1.4, 3.9), "fence": Vector3(4.0, 0.9, 0.18),
	"logs": Vector3(2.56, 1.1, 4.4), "pallets": Vector3(1.2, 0.5, 0.8),
	"barrels": Vector3(1.05, 0.9, 1.2), "fountain": Vector3(1.8, 0.5, 1.8),
	"lightpole": Vector3(0.3, 5.9, 0.3), "stonewall": Vector3(4.0, 1.0, 0.52),      # a kneeling man's chest is at 1.0, his rifle above 1.05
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
var air: Node3D                          # dust, mist and smoke (air_life.gd), none headless
var ruined: Array[Vector2] = []         # where something stood that the shells have destroyed
var _standing: Dictionary = {}          # square of STAND_M -> [[asset, its place]], for the shells to come
var _shapes: Dictionary = {}            # place -> collision shape
var _far_layer: RefCounted
const STAND_M := 8.0
var _thrown: Array[Vector2] = []
var pits: RefCounted                     # craters as real hollows (war_wear/pits.gd), none headless
var _wet: Image
var war: Node3D                          # marks of the shelling (war_wear.gd), none headless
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
var prop_field: Node3D
var _models: Dictionary                    # file -> its scene, kept while the buildings go up
var _far_trees: Dictionary                 # tree -> {part, rows}
var _variants: Dictionary = {}
var _variant_files: Dictionary = {}
var _prop_layers: Dictionary               # asset -> [[its layer in prop_field, the part it draws]]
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
		push_error("Invalid bake in " + bake_dir)
		get_tree().quit(2)
		return
	manifest = parsed
	var heights := FileAccess.get_file_as_bytes(bake_dir + "/heights.f32").to_float32_array()
	if heights.size() != int(manifest.rows) * int(manifest.columns):
		push_error("Heightfield size differs from manifest in " + bake_dir)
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
	if not args.has("--neutral") and not args.has("--no-war") and manifest.scene.get("shelled", true) and DisplayServer.get_name() != "headless":
		_plan_war()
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
	if not args.has("--neutral") and not args.has("--no-air") and DisplayServer.get_name() != "headless":
		_build_air()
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
	print(manifest.scene.title, " loaded ", JSON.stringify(counters))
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
	# Diffuse skylight keeps walls and ground readable in shadow at gameplay exposure.
	env.ambient_light_sky_contribution = 0.78 if neutral else 0.36
	env.ambient_light_color = Color("#c8daea")
	env.ambient_light_energy = 0.65 if neutral else 1.08
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.05 if neutral else 1.0
	env.ssao_enabled = not neutral
	env.ssao_radius = 1.6
	env.ssao_intensity = 1.12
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
	sun.light_energy = 1.35 if neutral else 1.27
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.directional_shadow_max_distance = 320.0
	sun.directional_shadow_fade_start = 0.85
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	if not neutral:
		LOOK.light(env, sun)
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


## The parcels: r how bare the soil lies, g and b the cosine and sine of twice the angle of the rows, a how tall the grass stands. A map without any has no picture.
func _crops(picture := "/crops.png") -> Texture2D:
	return _texture(bake_dir + picture) if FileAccess.file_exists(bake_dir + picture) else null


## The village was shelled and left in a hurry: marks for the eye only, away from what stands on the map.
func _plan_war() -> void:
	war = WAR.new()
	war.name = "WarWear"
	add_child(war)
	var footprints: Array = []
	for building: Dictionary in manifest.buildings:
		var ring := PackedVector2Array()
		for corner: Array in building.footprint:
			ring.append(Vector2(corner[0], corner[1]))
		footprints.append(ring)
	var zone := _village(footprints)
	var taken: Dictionary = {}               # what stands, in cells of 4 m
	for row: Array in manifest.props:
		var key := String(row[0])
		if not key.begins_with("crop_") and not key.begins_with("grass") and key != "tuft":
			var id := Vector2i(floori(row[1] / 4.0), floori(row[3] / 4.0))
			if not taken.has(id):
				taken[id] = PackedVector2Array()
			taken[id].append(Vector2(row[1], row[3]))
	_wet = Image.load_from_file(bake_dir + "/hydrology.png")
	var free := func(at: Vector2, margin: float) -> bool:
		if at.x < 2.0 or at.y < 2.0 or at.x > terrain.width - 2.0 or at.y > terrain.length - 2.0 or _is_wet(at):
			return false
		for x in range(floori((at.x - margin) / 4.0), floori((at.x + margin) / 4.0) + 1):
			for z in range(floori((at.y - margin) / 4.0), floori((at.y + margin) / 4.0) + 1):
				for thing: Vector2 in taken.get(Vector2i(x, z), PackedVector2Array()):
					if thing.distance_to(at) < margin:
						return false
		return true
	var roads: Array = []
	for route: Dictionary in manifest.routes:
		if route.surface == "road":
			var line := PackedVector2Array()
			for point: Array in route.points:
				if Vector2(point[0], point[-1]).distance_to(Vector2(zone.x, zone.y)) < zone.w:
					line.append(Vector2(point[0], point[-1]))
			if line.size() > 1:
				roads.append(line)
	war.setup(zone, footprints, terrain.height_at, free, roads)
	war.ground_map()
	for hole: Vector3 in war.craters:
		terrain.dig(Vector2(hole.x, hole.y), hole.z)


func _is_wet(at: Vector2) -> bool:
	return _wet != null and _wet.get_pixel(clampi(int(at.x), 0, _wet.get_width() - 1), clampi(int(at.y), 0, _wet.get_height() - 1)).r > 0.35


## A big shell of the match has fallen here: a hollow in the ground that soldiers stand in and vehicles drive through.
func crater(at: Vector2, radius: float) -> void:
	if at.x < radius * 2.0 or at.y < radius * 2.0 or at.x > terrain.width - radius * 2.0 or at.y > terrain.length - radius * 2.0 or _is_wet(at):
		return
	terrain.dig(at, radius)
	if pits == null:
		return
	pits.open([Vector3(at.x, at.y, radius)])
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(Vector2i(at))
	CLOD.sweep(get_tree(), at, radius)
	add_child(CLOD.around(at, radius, terrain.height_at, dice))
	_ruin(at, radius)


## What stood where the shell fell: plants are gone, posts and trees fall over, cars are thrown aside, fences and walls are torn up.
func _ruin(at: Vector2, radius: float) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(Vector2i(at)) + 1
	var level: float = terrain.height_at(at.x, at.y)
	var reach := Vector2.ONE * (radius * 1.5 + 4.0)
	var from := Vector2i(((at - reach) / STAND_M).floor())
	var to := Vector2i(((at + reach) / STAND_M).floor())
	for x in range(from.x, to.x + 1):
		for z in range(from.y, to.y + 1):
			var here: Array = _standing.get(Vector2i(x, z), [])
			for index in range(here.size() - 1, -1, -1):
				var key: String = here[index][0]
				var stood: Transform3D = here[index][1]
				var spot := Vector2(stood.origin.x, stood.origin.z)
				var away := spot.distance_to(at)
				var half := _footprint(key, stood.basis.y.length())
				var fate := RUIN.fate(key)
				if fate == "stays" or FIELD_ROWS.kind(key) != "":        # field_rows.gdshader cuts its rows itself
					continue
				if fate == "torn":
					var side := Vector2(stood.basis.x.x, stood.basis.x.z).normalized()
					var off := at - spot
					var past := Vector2(maxf(absf(off.dot(side)) - half.x, 0.0), maxf(absf(off.dot(side.orthogonal())) - half.y, 0.0))
					if past.length() > radius * 1.12:
						continue
				elif away > radius * 1.3 + (minf(half.x, half.y) if fate == "thrown" else 0.4):
					continue
				here.remove_at(index)
				ruined.append(spot)
				for pair: Array in _prop_layers[key]:
					prop_field.take(pair[0], stood * pair[1].transform)
				if _far_trees.has(key):
					prop_field.take(_far_layer, stood)
				if _shapes.has(spot):
					_shapes[spot].queue_free()
					_shapes.erase(spot)
				if fate != "gone":
					_lay(key, fate, stood, at, level, radius, dice)


## No wall, tree or other car within `size` of here.
func _is_free(at: Vector2, size: float) -> bool:
	if _thrown.any(func(other: Vector2) -> bool: return other.distance_to(at) < size * 2.0):
		return false
	var ball := SphereShape3D.new()
	ball.radius = size
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = 2                              # buildings and obstacles, not the ground
	query.transform.origin = Vector3(at.x, terrain.height_at(at.x, at.y) + 0.8, at.y)
	return get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _lay(key: String, fate: String, stood: Transform3D, at: Vector2, level: float, radius: float, dice: RandomNumberGenerator) -> void:
	var now := stood
	if fate == "falls":
		now = RUIN.fallen(stood, at, radius, terrain.height_at, dice)
	elif fate == "thrown":
		var out := (Vector2(stood.origin.x, stood.origin.z) - at).normalized()
		out = out if out.length() > 0.5 else Vector2.RIGHT
		var size := _footprint(key, stood.basis.y.length()).length()
		var land := at + out * (radius * 1.45 + size * 0.8)
		for turn: float in [0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 2.4, -2.4, PI]:
			var free := at + out.rotated(turn) * (radius * 1.45 + size * 0.8)
			if _is_free(free, size):
				land = free
				break
		_thrown.append(land)
		var seat := _ground_fit(key, Vector3(land.x, 0.0, land.y), rad_to_deg(stood.basis.get_euler().y) + dice.randf_range(-50.0, 50.0), 1.0)
		now = Transform3D((Basis(Vector3(out.y, 0.0, -out.x), dice.randf_range(0.10, 0.30)) * seat.basis).scaled_local(stood.basis.get_scale()), seat.origin + Vector3.UP * 0.25)
	for part: Dictionary in assets[key].near:
		var piece := MeshInstance3D.new()
		if fate == "torn":
			piece.mesh = RUIN.tear(part.mesh, stood * part.transform, at, level, radius, terrain.height_at, dice)
			piece.position = Vector3(at.x, level, at.y)
		else:
			piece.mesh = part.mesh
			piece.transform = now * part.transform
		piece.visibility_range_end = 700.0
		add_child(piece)


## The middle of the closest settlement: the houses round the one with the most neighbours.
func _village(footprints: Array) -> Vector4:
	var best := Vector2.ZERO
	var most := 0
	for ring: PackedVector2Array in footprints:
		var sum := Vector2.ZERO
		var count := 0
		for other: PackedVector2Array in footprints:
			if other[0].distance_to(ring[0]) < WAR_M.y * 0.6:
				sum += other[0]
				count += 1
		if count > most:
			most = count
			best = sum / count
	return Vector4(best.x, best.y, WAR_M.x, WAR_M.y)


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
	mat.set_shader_parameter("crops", _crops())
	mat.set_shader_parameter("canopy", _crops("/canopy.png"))
	mat.set_shader_parameter("canopy_m", CROPS_M)
	for name in ["meadow", "forest", "rock", "asphalt", "gravel", "earth"]:
		mat.set_shader_parameter(name, _texture("res://godot/waldpass/materials/" + name + "-color.jpg"))
	for name in ["meadow", "rock", "asphalt", "gravel"]:
		mat.set_shader_parameter(name + "_normal", _texture("res://godot/waldpass/materials/" + name + "-normal.jpg"))
	for name in ["meadow", "asphalt"]:
		mat.set_shader_parameter(name + "_roughness", _texture("res://godot/waldpass/materials/" + name + "-roughness.jpg"))
	if war != null:
		war.apply(mat)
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
			grass_field.setup(terrain, ground_material.get_shader_parameter("land_use"), ground_material.get_shader_parameter("hydrology"),
				ground_material.get_shader_parameter("crops"))
			if war != null:
				war.apply(grass_field.shader_material)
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
	if ground_material != null:
		pits = PITS.new(terrain, step, chunks)
		if war != null:
			pits.open(war.craters)
		ground_material.set_shader_parameter("pit_map", pits.texture)
		if grass_field != null:
			grass_field.shader_material.set_shader_parameter("pit_map", pits.texture)


func _show_survey(on: bool) -> void:
	for material: ShaderMaterial in [ground_material, carriageway_material]:
		if material != null:
			material.set_shader_parameter("survey", on)


## The roads, tracks, paths and verges: a sheet of their own on the ground, in the ground's material, so that their edge is drawn at
## the resolution of the screen and not of the ground's map. Per point: place, metres from the centre line, half the width, kind (bake.py).
func _build_carriageways() -> void:
	var record: Dictionary = manifest.get("carriageways", {})
	if record.is_empty() or DisplayServer.get_name() == "headless":
		return
	var raw := FileAccess.get_file_as_bytes(bake_dir + "/" + String(record.file)).to_float32_array()
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(0, raw.size(), 6):
		var normal: Vector3 = terrain.normal_at(raw[i], raw[i + 2])
		surface.set_normal(normal)
		surface.set_tangent(Plane(Vector3(normal.y, -normal.x, 0).normalized(), -1.0))
		surface.set_uv(Vector2(raw[i + 3], raw[i + 4]))
		surface.set_uv2(Vector2(raw[i + 5], 0))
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
		# A stream comes as two triangles a stretch (left, right, next left; right, next right, next left): the way of its water from that.
		var passed := 0.0
		for i in range(0, feature.mesh.size(), 6):
			var corners: Array = feature.mesh.slice(i, i + 6).map(_as_vector)
			var way := Vector3.ZERO
			if feature.kind == "stream" and corners.size() == 6:
				way = (corners[2] + corners[4] - corners[0] - corners[1]) * 0.5
			var length := Vector2(way.x, way.z).length()
			var fall := maxf(0.0, -way.y) / maxf(length, 0.01)
			for corner in corners.size():
				if length > 0.0:
					surface.set_color(Color(way.x / length * 0.5 + 0.5, way.z / length * 0.5 + 0.5, 0.0))
					surface.set_uv(Vector2(float(corner in [1, 3, 4]), passed + (length if corner in [2, 4, 5] else 0.0)))
					surface.set_uv2(Vector2(STREAM_M_S, fall))
				surface.set_normal(Vector3.UP)
				surface.add_vertex(corners[corner])
			passed += length
		var water := MeshInstance3D.new()
		water.name = feature.name
		water.mesh = surface.commit()
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(water)


func _import_asset(file: String) -> Node3D:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var source := REPLICAS + file if FileAccess.file_exists(REPLICAS + file) else bake_dir + "/models/" + file
	var error := document.append_from_file(ProjectSettings.globalize_path(source), state)
	if error != OK:
		push_error("Cannot import " + file + ": " + error_string(error))
		return null
	_compress(state)
	return document.generate_scene(state)


## A town of two hundred different houses is gigabytes of plain pixels: opaque pictures go to the graphics card compressed (an eighth of that).
## A build without the encoder (an exported game) keeps them as they are.
func _compress(state: GLTFState) -> void:
	var made := {}
	for material: Material in state.get_materials():
		if not material is BaseMaterial3D or material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or material.albedo_texture == null:
			continue
		var plain: Texture2D = material.albedo_texture
		if not made.has(plain):
			var image := plain.get_image()
			image.convert(Image.FORMAT_RGB8)
			image.generate_mipmaps()
			made[plain] = ImageTexture.create_from_image(image) if image.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_SRGB) == OK else plain
		material.albedo_texture = made[plain]


## A model that stands in several places is read from its file once: 99 buildings are 28 models. Meshes and textures are shared.
func _import_once(file: String) -> Node3D:
	if not _models.has(file):
		_models[file] = _import_asset(file)
	return _models[file].duplicate() if _models[file] != null else null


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
			var source: BaseMaterial3D = node.mesh.surface_get_material(0)
			var image := source.albedo_texture.get_image()
			if image.is_compressed():
				image.decompress()
			image.convert(Image.FORMAT_RGBA8)
			image.clear_mipmaps()
			image.resize(FAR_ATLAS_PX.x, FAR_ATLAS_PX.y, Image.INTERPOLATE_LANCZOS)
			image.generate_mipmaps()
			var elevations := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])
			for i in info.elevations_deg.size():
				elevations[i] = info.elevations_deg[i]
			var box: AABB = node.mesh.get_aabb()
			part["impostor"] = {"image": image, "directions": int(info.directions), "rows": info.elevations_deg.size(), "elevations": elevations,
				"card": Rect2(box.position.x, box.position.y, box.size.x, box.size.y)}
		result.append(part)
	for child in node.get_children():
		if child is Node3D:
			_mesh_parts(child, local, result)


func _combine_parts(raw_parts: Array) -> Array:
	var combined := []
	var by_mat: Dictionary = {}
	var order: Array = []
	for part: Dictionary in raw_parts:
		if part.has("impostor"):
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
		if part.mesh == null or part.is_queued_for_deletion() or part.material_override != null:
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


## Gutters, window bars, flower boxes and the like from Kuźnia Replik (assets/recipes/replicas/props/village.py): one mesh an asset, gone from afar.
func _add_trim(node: Node3D, asset: String) -> void:
	var file := asset + "__wystroj.glb"
	if not FileAccess.file_exists(REPLICAS + file):
		return
	var trim := _import_once(file)
	for part: MeshInstance3D in trim.find_children("*", "MeshInstance3D", true, false):
		_fix_vertex_colors(part.mesh)
		part.visibility_range_end = TRIM_M
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(trim)


func _build_props(neutral: bool) -> bool:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#c4c5bd")
	mat.roughness = 0.89
	var finishes: RefCounted
	if not neutral and DisplayServer.get_name() != "headless":
		finishes = FACADE_MATERIALS.new()
		finishes.war = war
	var building_root := Node3D.new()
	building_root.name = "Settlement"
	add_child(building_root)
	for building: Dictionary in manifest.buildings:
		if not manifest.assets.has(building.asset):
			push_error("Cannot find building asset " + building.asset)
			return false
		var node := _import_once(manifest.assets[building.asset].filename)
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
			var state: Dictionary = node.get_meta("war", {"harm": 0.0})
			if merged:
				finishes.weather_merged(merged, building.get("finishWear", {"age": 0.35, "moisture": 0.25}), state)
				if war != null and state.harm > 0.0:
					var door: Variant = building.get("access", {}).get("door")
					war.litter(node.transform, Vector2(building.width, building.depth) * 0.5, state.hits, state, Vector2(door[0], door[2]) if door != null else null)
		if finishes != null:
			_add_trim(node, building.asset)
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
	if war != null:
		war.scatter()
	if is_instance_valid(surroundings) and not _build_farms_beyond(building_root):
		return false
	for file: String in _models:
		_models[file].free()
	_models.clear()

	var prop_root := Node3D.new()
	prop_root.name = "Props"
	add_child(prop_root)
	prop_field = PROP_FIELD.new()
	prop_field.name = "PropField"
	prop_root.add_child(prop_field)
	if not _plant(manifest.props):
		return false
	if is_instance_valid(surroundings) and not _plant(surroundings.wood(manifest.scene.surroundings.wood)):
		return false
	if DisplayServer.get_name() != "headless" and environment_query.index != null and not _plant(WILDS.rows(manifest.props, manifest.buildings, terrain, environment_query)):
		return false
	_build_far_trees()
	prop_field.build()
	counters.multiMeshes = prop_field.batch_count()
	counters.instances = manifest.props.size()

	# What stops units and shots stands in zones, one body each.
	var zones: Dictionary = {}
	for row: Array in manifest.props:
		var id := Vector2i(floori(row[1] / 180.0), floori(row[3] / 180.0))
		if not zones.has(id):
			zones[id] = []
		zones[id].append(row)
	for id: Vector2i in zones:
		var node := Node3D.new()
		node.name = "Zone_%d_%d" % [id.x, id.y]
		prop_root.add_child(node)
		var obstacles := StaticBody3D.new()
		obstacles.name = "Obstacles"
		obstacles.collision_layer = 2
		node.add_child(obstacles)
		for row: Array in zones[id]:
			var key: String = row[0]
			var shapes := obstacles.get_child_count()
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
				obstruction.size *= row[5]
				var shape_node := _add_shape(obstacles, obstruction,
					origin + Vector3.UP * obstruction.size.y * 0.45, row[4], key)
				if _follows_slope(key):
					var seat := _ground_fit(key, origin, row[4], row[5])
					shape_node.basis = seat.basis
					shape_node.position = seat.origin + seat.basis.y * obstruction.size.y * 0.45
			if obstacles.get_child_count() > shapes:
				_shapes[Vector2(row[1], row[3])] = obstacles.get_child(shapes)
	if war != null and pits != null:
		for hole: Vector3 in war.craters:
			_ruin(Vector2(hole.x, hole.y), hole.z)
	return true


## The farms beyond the edge: the map's own buildings, seen only.
func _build_farms_beyond(root: Node3D) -> bool:
	var meshes: Dictionary = {}
	for farm: Array in surroundings.farms():
		if not meshes.has(farm[0]):
			var model := _import_once(manifest.assets[farm[0]].filename)
			if model == null:
				return false
			var raw := []
			_mesh_parts(model, Transform3D.IDENTITY, raw)
			meshes[farm[0]] = _combine_parts(raw)[0].mesh
			model.free()
		var house := MeshInstance3D.new()
		house.name = "FarmBeyond"
		house.mesh = meshes[farm[0]]
		house.transform = farm[1]
		house.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(house)
	return true


## Rows [asset, x, y, z, yaw, scale] into the layers of their assets.
func _plant(rows: Array) -> bool:
	for row: Array in rows:
		var key := _variant(row)
		if not _prop_layers.has(key) and not _add_layers(key):
			return false
		var placement := _placement(row)
		if pits != null:
			var square := Vector2i(floori(placement.origin.x / STAND_M), floori(placement.origin.z / STAND_M))
			if not _standing.has(square):
				_standing[square] = []
			_standing[square].append([key, placement])
		var tint := LOOK.tree_tint(row[1], row[3]) if key.begins_with("tree") else Color.WHITE
		for pair: Array in _prop_layers[key]:
			prop_field.put(pair[0], placement * pair[1].transform, tint)
		if _far_trees.has(key):
			_far_trees[key].rows.append([placement, tint])
	return true


## A vehicle comes in several colours, `<asset>__2.glb` and on; the place decides which, so a row of cars is not a row of clones.
func _variant(row: Array) -> String:
	var key: String = row[0]
	if not key.begins_with("vehicle__") and key != "timber_trailer":
		return key
	if not _variants.has(key):
		_variants[key] = [key]
		while FileAccess.file_exists("%s%s__%d.glb" % [REPLICAS, key, _variants[key].size() + 1]):
			_variants[key].append("%s__%d" % [key, _variants[key].size() + 1])
	var place := roundi(row[1] / 3.0) * 3 + roundi(row[3] / 3.0) * 5
	var chosen: String = _variants[key][posmod(place, _variants[key].size())]
	if chosen != key:
		_variant_files[chosen] = {"filename": chosen + ".glb", "lod": chosen + "-far.glb"}
	return chosen


## The layers of an asset: a level of detail each.
func _add_layers(key: String) -> bool:
	if not assets.has(key) and not _prepare_batch(key):
		return false
	var found: Array = []
	var near := VEHICLE_LOD_M if key.begins_with("vehicle__") else TREE_LOD_M
	var far := _far_distance(key)
	var is_tree := key.begins_with("tree")
	var levels: Array = [[assets[key].near, 0.0, far]]
	if not assets[key].mid.is_empty() and not assets[key].lod.is_empty():
		levels = [[assets[key].near, 0.0, near], [assets[key].mid, near, TREE_MID_M], [assets[key].lod, TREE_MID_M, far]]
	elif not assets[key].lod.is_empty():
		levels = [[assets[key].near, 0.0, near], [assets[key].lod, near, far]]
	for level: Array in levels:
		for part: Dictionary in level[0]:
			if part.has("impostor"):
				_far_trees[key] = {"part": part, "rows": []}
				continue
			var shadows: bool = level[1] <= 0.0 and not _no_shadow_prop(key)
			if shadows and CROWNS.is_bush(key):                       # a hedge of full meshes cost 10 million shadow triangles
				var low: AABB = part.mesh.get_aabb()
				low.size.y *= 0.6                                 # below the leaves, or the bush would stand in its own shadow
				var dome: RefCounted = prop_field.add_layer(LOOK.shadow_body(low, true, true), 0.0, PLAIN_M, true)
				dome.only_shadow = true
				found.append([dome, part])
				shadows = false
			var whole: bool = part.mesh.get_aabb().get_longest_axis_size() > PROP_FIELD.CELL_M      # wider than a cell: never switched
			if CROWNS.is_bush(key):
				found.append([prop_field.add_layer(part.mesh, 0.0, level[2], false), part])
			elif not whole and level[1] <= 0.0 and (level[2] <= 0.0 or level[2] > PLAIN_M * 1.3):
				found.append([prop_field.add_layer(part.mesh, 0.0, PLAIN_M, shadows, is_tree), part])
				found.append([prop_field.add_layer(PROP_FIELD.plain(part.mesh, PLAIN_ERROR_M), PLAIN_M, HORIZON_M if level[2] <= 0.0 else level[2], false, is_tree), part])
				if level[2] <= 0.0:
					found.append([prop_field.add_layer(PROP_FIELD.plain(part.mesh, PLAIN_ERROR_M * 2.5), HORIZON_M, 0.0, false, is_tree), part])
			else:
				found.append([prop_field.add_layer(part.mesh, level[1], level[2], shadows, is_tree), part])
				if is_tree and level[1] > 0.0:
					var body: RefCounted = prop_field.add_layer(LOOK.shadow_body(part.mesh.get_aabb(), key in BROADLEAVES), level[1], level[2], true)
					body.only_shadow = true
					found.append([body, part])
	_prop_layers[key] = found
	return true


## All far trees of all species in one layer: a card each, its picture a layer of one texture.
func _build_far_trees() -> void:
	if _far_trees.is_empty():
		return
	var images: Array[Image] = []
	for key: String in _far_trees:
		images.append(_far_trees[key].part.impostor.image)
	var atlas := Texture2DArray.new()
	atlas.create_from_images(images)
	var info: Dictionary = _far_trees.values()[0].part.impostor
	var material := ShaderMaterial.new()
	material.shader = IMPOSTOR
	material.set_shader_parameter("atlas", atlas)
	material.set_shader_parameter("directions", info.directions)
	material.set_shader_parameter("rows", info.rows)
	material.set_shader_parameter("elevations", info.elevations)
	var card := SurfaceTool.new()
	card.begin(Mesh.PRIMITIVE_TRIANGLES)
	for corner: Vector2 in [Vector2(-0.5, 0), Vector2(-0.5, 1), Vector2(0.5, 1), Vector2(-0.5, 0), Vector2(0.5, 1), Vector2(0.5, 0)]:
		card.set_uv(Vector2((corner.x + 0.5) / info.directions, (1.0 - corner.y) / info.rows))
		card.set_normal(Vector3.BACK)
		card.add_vertex(Vector3(corner.x, corner.y, 0))
	_far_layer = prop_field.add_layer(card.commit(), TREE_MID_M, 0.0, false, true, material, true)
	var index := 0
	for key: String in _far_trees:
		var size: Rect2 = _far_trees[key].part.impostor.card
		for row: Array in _far_trees[key].rows:
			prop_field.put(_far_layer, row[0], row[1], Color(index, size.size.x, size.position.y, size.size.y))
		index += 1


## Dust along the earth ways and the ploughed fields, mist over the water, smoke over what the shells set on fire.
func _build_air() -> void:
	air = AIR.new()
	air.name = "AirLife"
	add_child(air)
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	for route: Dictionary in manifest.routes:
		if route.surface == "mountain_trail":
			continue
		var passed := 0.0
		for index in range(1, route.points.size()):
			var here := _as_vector(route.points[index])
			passed += here.distance_to(_as_vector(route.points[index - 1]))
			var paved: bool = route.surface == "road"
			if paved and (war == null or war.harm_at(Vector2(here.x, here.z)) < 0.4):
				continue
			if passed > (11.0 if paved else 6.0):
				passed = 0.0
				air.dust(here, Color(0.60, 0.55, 0.47) if paved else Color(0.62, 0.50, 0.36))
	for row: Array in manifest.props:
		if String(row[0]).begins_with("crop_plough") and dice.randf() < 0.10:
			air.dust(Vector3(row[1], row[2], row[3]), Color(0.50, 0.38, 0.28), 4.2)
	for body: Dictionary in manifest.get("water", []):
		if body.kind == "pool":
			var low := _as_vector(body.mesh[0])
			var high := low
			for point: Array in body.mesh:
				low = low.min(_as_vector(point))
				high = high.max(_as_vector(point))
			for index in int((high.x - low.x) * (high.z - low.z) / 480.0):
				var over := Vector3(dice.randf_range(low.x, high.x), low.y, dice.randf_range(low.z, high.z))
				if terrain.height_at(over.x, over.z) < over.y:
					air.mist(over)
			continue
		var last := Vector3.INF
		for point: Array in body.mesh:
			var here := _as_vector(point)
			if here.distance_to(last) > 26.0:
				last = here
				air.mist(here, 34.0, 0.10)
	if war != null:
		for ruin: Vector3 in war.embers.slice(0, 3):
			air.smoke(ruin)
	air.build()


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
	if CROWNS.is_thicket(key):
		return 540.0
	if key.begins_with("crop_"):
		return CROPS_M                                 # farther the ground is painted with them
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


## Paving at the brightness of the ground it lies in (terrain.gdshader darkens the asphalt and gravel alike).
func _tone_streets(parts: Array) -> void:
	for part: Dictionary in parts:
		for s in part.mesh.get_surface_count():
			var mat: Material = part.mesh.surface_get_material(s)
			if mat is StandardMaterial3D and mat.albedo_texture != null:
				mat.albedo_color = Color(0.6, 0.6, 0.6)
				if pits != null:
					var laid := ShaderMaterial.new()
					laid.shader = PAVING
					laid.set_shader_parameter("paving", mat.albedo_texture)
					laid.set_shader_parameter("tint", mat.albedo_color)
					laid.set_shader_parameter("rough", mat.roughness)
					laid.set_shader_parameter("pit_map", pits.texture)
					if mat.normal_enabled:
						laid.set_shader_parameter("relief", mat.normal_texture)
						laid.set_shader_parameter("relief_depth", mat.normal_scale)
					part.mesh.surface_set_material(s, laid)


func _prepare_batch(key: String) -> bool:
	if CROWNS.is_thicket(key):
		assets[key] = {"near": CROWNS.thicket(7.4, hash(key)), "mid": [], "lod": []}
		return true
	if not manifest.assets.has(key) and not _variant_files.has(key):
		push_error("Unknown Waldpass asset " + key)
		return false
	var record: Dictionary = _variant_files[key] if _variant_files.has(key) else manifest.assets[key]
	var parts := {"near": [], "mid": [], "lod": []}
	var file_keys := {"near": "filename", "mid": "mid", "lod": "lod"}
	for type: String in parts:
		if key.begins_with("tree") and type == "mid":         # built from the near model, so the change of level hardly shows
			continue
		var file: String = record.get(file_keys[type], "")
		if file.is_empty():
			continue
		var model := _import_asset(file)
		if model == null:
			return false
		var raw := []
		_mesh_parts(model, Transform3D.IDENTITY, raw)
		parts[type] = _combine_parts(raw)
		if key.begins_with("tree") and type == "near":
			parts.mid = CROWNS.tree(parts.near, key in BROADLEAVES, true)
			parts.near = CROWNS.tree(parts.near, key in BROADLEAVES, false)
		if key == "streets":
			_tone_streets(parts[type])
		if ground_material != null and (key in ["outcrop", "stonewall"] or key.begins_with("scree")):
			if key == "outcrop":                                  # the forge's stack of discs is wider at the top
				var box: AABB = parts[type][0].transform * parts[type][0].mesh.get_aabb() if not parts[type].is_empty() else AABB()
				parts[type] = [{"mesh": CRAG.build(box, 121), "transform": Transform3D.IDENTITY}] if box.has_volume() else []
			elif key == "stonewall":                              # and its wall a row of eggs
				var size: Vector3 = PROP_COLLISIONS.stonewall
				parts[type] = [{"mesh": DRYWALL.build(AABB(Vector3(-size.x * 0.5, 0.0, -size.z * 0.5), size), 77), "transform": Transform3D.IDENTITY}]
			LOOK.boulders(parts[type], ground_material.get_shader_parameter("rock"), ground_material.get_shader_parameter("rock_normal"), 0.03 if key == "stonewall" else 0.12)
		else:
			LOOK.tone_plants(key, parts[type])
		if CROWNS.is_bush(key):
			parts[type] = CROWNS.bush(key)
		elif FIELD_ROWS.kind(key) != "":
			parts[type] = FIELD_ROWS.planted(key, parts[type], type == "lod", pits.texture if pits != null else null)
		model.free()
		counters.models += 1
	assets[key] = parts
	return true


func _placement(row: Array) -> Transform3D:
	var origin := Vector3(row[1], row[2], row[3])
	var basis := Basis(Vector3.UP, deg_to_rad(row[4]))
	if _follows_slope(row[0]):
		var seat := _ground_fit(row[0], origin, row[4], row[5])
		basis = seat.basis
		origin = seat.origin
	if row[0] == "ladder":
		basis = basis * Basis(Vector3.RIGHT, -deg_to_rad(71.3))
		origin += Vector3.UP * 0.14
	return Transform3D(basis.scaled(Vector3.ONE * row[5]), origin)


static func _no_shadow_prop(key: String) -> bool:
	return key.begins_with("understory") or key.begins_with("scree") or key.begins_with("fence") or key.begins_with("crop_") or key in [
		"mesh_fence", "picket_fence", "tuft", "cutstump", "branch_pile", "woodpile", "pallets", "barrels", "guardrail", "trough",
	]


func _follows_slope(key: String) -> bool:
	return key.begins_with("vehicle__") or key.begins_with("crop_") or key in [
		"logs", "ladder", "fallenwood", "timber_trailer", "hatchback",
		"concrete_kerb", "stonewall", "fence", "fence_broken", "mesh_fence", "picket_fence", "farm_gate", "pallets", "woodpile",
	]


func _footprint(key: String, scale_by: float) -> Vector2:
	var size := PROP_COLLISIONS.get(key, Vector3.ZERO) as Vector3
	if size.is_zero_approx() and local_collision_boxes.has(key):
		size = _as_vector(local_collision_boxes[key])
	if size.is_zero_approx():
		return Vector2(1.0, 1.0) * scale_by
	return Vector2(maxf(size.x, 0.2), maxf(size.z, 0.2)) * 0.5 * scale_by


## Seats a prop on the plane through the terrain under the four corners of its footprint,
## so wheels, wall ends and log butts touch the ground instead of following one point's normal.
func _ground_fit(key: String, origin: Vector3, yaw: float, scale_by: float) -> Transform3D:
	var half := _footprint(key, scale_by)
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
	var seat := Transform3D(Basis(up.cross(forward), up, forward), Vector3(origin.x, mean, origin.z))
	# On twisted or broken ground some corner hangs over the plane: the piece goes down until none hangs more than 8 cm.
	seat.origin.y -= maxf(0.0, _hang(seat, half) - 0.08)
	return seat


func _hang(seat: Transform3D, half: Vector2) -> float:
	var worst := 0.0
	for su in [-1, 1]:
		for sv in [-1, 1]:
			var corner := seat * Vector3(su * half.x, 0, sv * half.y)
			worst = maxf(worst, corner.y - terrain.height_at(corner.x, corner.z))
	return worst


## Largest gap between a seated footprint corner and the terrain below it (metres).
func seat_clearance(key: String, origin: Vector3, yaw: float, scale_by: float) -> float:
	return _hang(_ground_fit(key, origin, yaw, scale_by), _footprint(key, scale_by))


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
	LOOK.follow(landscape_environment, distance)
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
