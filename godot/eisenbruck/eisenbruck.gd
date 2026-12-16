extends Node3D
## Eisenbrück 1985 3D scene loader, RTS/street camera, headless audit, and automated render capture.

const BAKED_DIR := "res://baked"

var world: Dictionary = {}
var heights: PackedFloat32Array
var rows: int = 0
var cols: int = 0
var cell: float = 4.0
var width_m: float = 2200.0
var height_m: float = 1500.0

var glb_templates: Dictionary = {}
var building_count: int = 0
var tree_count: int = 0
var bridge_count: int = 0
var terrain_chunks: int = 0

@onready var cam: Camera3D = $Camera3D
var yaw: float = 0.0
var pitch: float = -0.68
var move_speed: float = 140.0


func _ready() -> void:
	var t0 := Time.get_ticks_msec()
	_load_world_data()
	_build_terrain()
	_build_water()
	_load_glb_library()
	_spawn_bridges()
	_spawn_buildings()
	_spawn_trees()
	var load_ms := Time.get_ticks_msec() - t0
	print("Eisenbruck loaded in %d ms: %d chunks, %d buildings, %d bridges, %d trees, %d GLB kits" % [
		load_ms, terrain_chunks, building_count, bridge_count, tree_count, glb_templates.size()
	])

	var args := OS.get_cmdline_user_args()
	if args.has("--audit"):
		_write_audit(_arg_val(args, "--audit"), load_ms)
		if not args.has("--capture"):
			get_tree().quit(0)
			return
	if args.has("--capture"):
		await _capture_views(_arg_val(args, "--capture"))
		get_tree().quit(0)
		return


func _arg_val(args: PackedStringArray, flag: String) -> String:
	var idx := args.find(flag)
	return args[idx + 1] if idx >= 0 and idx + 1 < args.size() else ""


func _load_world_data() -> void:
	var f := FileAccess.open(BAKED_DIR.path_join("world.json"), FileAccess.READ)
	assert(f != null, "Missing baked/world.json — run python3 godot/eisenbruck/source/bake.py first")
	world = JSON.parse_string(f.get_as_text())
	rows = int(world["rows"])
	cols = int(world["columns"])
	cell = float(world["cell"])
	width_m = float(world["map"]["dimensions"]["widthM"])
	height_m = float(world["map"]["dimensions"]["heightM"])

	var hf := FileAccess.open(BAKED_DIR.path_join("heights.f32"), FileAccess.READ)
	assert(hf != null, "Missing baked/heights.f32")
	heights = hf.get_buffer(hf.get_length()).to_float32_array()


func height_at(x: float, z: float) -> float:
	var fx := clampf(x / cell, 0.0, float(cols - 2))
	var fz := clampf(z / cell, 0.0, float(rows - 2))
	var ix := int(fx)
	var iz := int(fz)
	var tx := fx - float(ix)
	var tz := fz - float(iz)
	var h00 := heights[iz * cols + ix]
	var h10 := heights[iz * cols + ix + 1]
	var h01 := heights[(iz + 1) * cols + ix]
	var h11 := heights[(iz + 1) * cols + ix + 1]
	return lerpf(lerpf(h00, h10, tx), lerpf(h01, h11, tx), tz)


func _build_terrain() -> void:
	var root := Node3D.new()
	root.name = "Terrain"
	add_child(root)

	var mat := StandardMaterial3D.new()
	var img := Image.load_from_file(ProjectSettings.globalize_path(BAKED_DIR.path_join("ground_albedo.png")))
	if img != null:
		mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.92
	mat.metallic = 0.0

	var chunk_cells := 55  # 220 m chunks -> ~10x7 = 70 chunks
	for rz in range(0, rows - 1, chunk_cells):
		var z_end := mini(rz + chunk_cells, rows - 1)
		for cx in range(0, cols - 1, chunk_cells):
			var x_end := mini(cx + chunk_cells, cols - 1)
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for iz in range(rz, z_end):
				for ix in range(cx, x_end):
					var x0 := ix * cell
					var x1 := (ix + 1) * cell
					var z0 := iz * cell
					var z1 := (iz + 1) * cell
					var y00 := heights[iz * cols + ix]
					var y10 := heights[iz * cols + ix + 1]
					var y01 := heights[(iz + 1) * cols + ix]
					var y11 := heights[(iz + 1) * cols + ix + 1]
					var u0 := x0 / width_m
					var u1 := x1 / width_m
					var v0 := z0 / height_m
					var v1 := z1 / height_m

					st.set_uv(Vector2(u0, v0)); st.add_vertex(Vector3(x0, y00, z0))
					st.set_uv(Vector2(u1, v0)); st.add_vertex(Vector3(x1, y10, z0))
					st.set_uv(Vector2(u1, v1)); st.add_vertex(Vector3(x1, y11, z1))

					st.set_uv(Vector2(u0, v0)); st.add_vertex(Vector3(x0, y00, z0))
					st.set_uv(Vector2(u1, v1)); st.add_vertex(Vector3(x1, y11, z1))
					st.set_uv(Vector2(u0, v1)); st.add_vertex(Vector3(x0, y01, z1))
			st.generate_normals()
			var mesh := st.commit()
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			mi.material_override = mat
			root.add_child(mi)
			terrain_chunks += 1


func _build_water() -> void:
	var river: Dictionary = world["river"]
	var poly: Array = river["polyline"]
	var hw := float(river["halfWidthM"]) + 4.0
	var wl := float(river["waterLevelM"])
	var slope := float(river["slopePerM"])

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(poly.size() - 1):
		var a: Array = poly[i]
		var b: Array = poly[i + 1]
		var ax := float(a[0]); var az := float(a[1]); var ay := wl + slope * (az - 750.0)
		var bx := float(b[0]); var bz := float(b[1]); var by := wl + slope * (bz - 750.0)
		st.add_vertex(Vector3(ax - hw, ay, az))
		st.add_vertex(Vector3(ax + hw, ay, az))
		st.add_vertex(Vector3(bx + hw, by, bz))
		st.add_vertex(Vector3(ax - hw, ay, az))
		st.add_vertex(Vector3(bx + hw, by, bz))
		st.add_vertex(Vector3(bx - hw, by, bz))
	st.generate_normals()

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.16, 0.34, 0.48, 0.88)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.14
	mat.metallic = 0.12

	var mi := MeshInstance3D.new()
	mi.name = "RiverEisen"
	mi.mesh = st.commit()
	mi.material_override = mat
	add_child(mi)

	# Stadtpark pond
	var pond: Array = world["zones"]["park_pond"]
	var px := float(pond[0]); var pz := float(pond[1])
	var prx := float(pond[2]); var prz := float(pond[3])
	var py := height_at(px, pz) + 0.18
	var cyl := CylinderMesh.new()
	cyl.top_radius = 1.0; cyl.bottom_radius = 1.0; cyl.height = 0.25; cyl.radial_segments = 24
	var pmi := MeshInstance3D.new()
	pmi.name = "StadtparkPond"
	pmi.mesh = cyl
	pmi.material_override = mat
	pmi.position = Vector3(px, py, pz)
	pmi.scale = Vector3(prx, 1.0, prz)
	add_child(pmi)


func _load_glb_library() -> void:
	var assets: Dictionary = world.get("assets", {})
	var models_dir := ProjectSettings.globalize_path(BAKED_DIR.path_join("models"))
	for key in assets.keys():
		var path := models_dir.path_join(String(assets[key]["file"]))
		if not FileAccess.file_exists(path):
			continue
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(path, state) == OK:
			var scene_node := doc.generate_scene(state)
			if scene_node != null:
				glb_templates[key] = {"node": scene_node, "baseSize": assets[key]["baseSize"]}


func _spawn_bridges() -> void:
	var root := Node3D.new()
	root.name = "Bridges"
	add_child(root)
	for b in world["bridges"]:
		var key := "bridge_highway" if b.get("highway", false) else ("bridge_rail" if b.get("rail", false) else "bridge_city")
		if not glb_templates.has(key):
			continue
		var tpl: Dictionary = glb_templates[key]
		var inst: Node3D = tpl["node"].duplicate()
		var base: Array = tpl["baseSize"]
		var c: Array = b["center"]
		inst.position = Vector3(float(c[0]), float(b["deckY"]), float(c[1]))
		inst.scale = Vector3(float(b["lengthM"]) / float(base[0]), 1.0, float(b["widthM"]) / float(base[2]))
		root.add_child(inst)
		bridge_count += 1


func _spawn_buildings() -> void:
	var root := Node3D.new()
	root.name = "Buildings"
	add_child(root)
	for b in world["buildings"]:
		var key := String(b.get("asset", "office"))
		if not glb_templates.has(key):
			continue
		var tpl: Dictionary = glb_templates[key]
		var inst: Node3D = tpl["node"].duplicate()
		var base: Array = tpl["baseSize"]
		var bx := float(b["x"])
		var bz := float(b["z"])
		var by := float(b.get("y", height_at(bx, bz)))
		var bh := float(b["h"])
		var bw := float(b["radius"]) * 2.0 if b.has("radius") else float(b["w"])
		var bd := float(b["radius"]) * 2.0 if b.has("radius") else float(b["d"])
		inst.position = Vector3(bx, by, bz)
		inst.rotation = Vector3(0.0, -float(b.get("angle", 0.0)), 0.0)
		inst.scale = Vector3(bw / float(base[0]), bh / float(base[1]), bd / float(base[2]))
		root.add_child(inst)
		building_count += 1


func _spawn_trees() -> void:
	var root := Node3D.new()
	root.name = "Trees"
	add_child(root)
	for t in world["trees"]:
		var key := String(t[4])
		if not glb_templates.has(key):
			continue
		var tpl: Dictionary = glb_templates[key]
		var inst: Node3D = tpl["node"].duplicate()
		var tx := float(t[0]); var ty := float(t[1]); var tz := float(t[2])
		var sc := float(t[3]) / 3.8
		inst.position = Vector3(tx, ty - 0.3, tz)
		inst.rotation = Vector3(0.0, fmod(tx * 0.13 + tz * 0.07, TAU), 0.0)
		inst.scale = Vector3(sc, sc * 0.95, sc)
		root.add_child(inst)
		tree_count += 1


func _write_audit(path: String, load_ms: int) -> void:
	var data := {
		"map": "eisenbruck",
		"dimensionsM": [width_m, height_m],
		"terrainChunks": terrain_chunks,
		"buildings": building_count,
		"bridges": bridge_count,
		"trees": tree_count,
		"glbKits": glb_templates.size(),
		"reconVantages": world.get("reconVantages", []).size(),
		"loadMs": load_ms,
	}
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(data, "  "))
	print("AUDIT_OK ", JSON.stringify(data))


func _capture_views(out_dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(out_dir)
	var views := [
		["01_overview_west",      Vector3(240, 560, 1280),  Vector3(1140, 305, 740)],
		["02_overview_east",      Vector3(2040, 560, 1260), Vector3(1140, 305, 740)],
		["03_old_town_bridge",    Vector3(1060, 445, 1020), Vector3(1110, 310, 745)],
		["04_railyard_factory",   Vector3(1360, 435, 1380), Vector3(1720, 315, 1180)],
		["05_villas_watertower",  Vector3(260, 425, 1260),  Vector3(520, 325, 960)],
		["06_stadtpark_blocks",   Vector3(1320, 455, 860),  Vector3(1670, 318, 470)],
		["07_street_old_town",    Vector3(978, 312, 748),   Vector3(915, 318, 728)],
		["08_street_bridge",      Vector3(1070, 316, 790),  Vector3(1170, 308, 752)],
	]
	for v in views:
		cam.look_at_from_position(v[1], v[2], Vector3.UP)
		for _i in range(4):
			await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		var fp := out_dir.path_join(String(v[0]) + ".png")
		img.save_png(fp)
		print("Captured: ", fp)


func _process(delta: float) -> void:
	var dir := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): dir -= cam.global_transform.basis.z
	if Input.is_key_pressed(KEY_S): dir += cam.global_transform.basis.z
	if Input.is_key_pressed(KEY_A): dir -= cam.global_transform.basis.x
	if Input.is_key_pressed(KEY_D): dir += cam.global_transform.basis.x
	if Input.is_key_pressed(KEY_E): dir += Vector3.UP
	if Input.is_key_pressed(KEY_Q): dir -= Vector3.UP
	if dir.length_squared() > 0.0:
		cam.global_position += dir.normalized() * move_speed * delta
