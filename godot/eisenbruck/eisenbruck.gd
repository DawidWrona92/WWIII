extends Node3D
## Eisenbrück 1985 3D scene (WARNO / World in Conflict detail pass):
## - CC0 PBR terrain shader (asphalt, gravel, meadow, rock + normal maps + wet riverbanks)
## - Alpine river water shader with Fresnel sky reflection
## - Surrounding alpine valley mountain ring on the horizon
## - Multi-cluster late-September autumn trees (MultiMesh with per-instance foliage colours)
## - Full urban dressing (1980s cars, street lamps, property hedges/walls, containers, base fortifications).

const BAKED_DIR := "res://baked"
const MAT_DIR := "res://../waldpass/materials"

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
var dressing_count: int = 0
var tactical_veg_count: int = 0
var tactical_cover_count: int = 0

@onready var cam: Camera3D = $Camera3D
var move_speed: float = 140.0


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var t0 := Time.get_ticks_msec()
	_load_world_data()
	_build_terrain()
	_build_distant_mountains()
	_build_water()
	_load_glb_library()
	_spawn_bridges()
	_spawn_buildings()
	_spawn_trees()
	_spawn_dressing()
	if not args.has("--no-tactical"):
		_spawn_tactical()
	var load_ms := Time.get_ticks_msec() - t0
	print("Eisenbruck loaded in %d ms: %d chunks, %d buildings, %d bridges, %d trees, %d dressing, %d tac_veg, %d tac_cover, %d GLB kits" % [
		load_ms, terrain_chunks, building_count, bridge_count, tree_count, dressing_count, tactical_veg_count, tactical_cover_count, glb_templates.size()
	])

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


func _load_tex(abs_path: String) -> ImageTexture:
	if not FileAccess.file_exists(abs_path):
		return null
	var img := Image.load_from_file(abs_path)
	if img == null:
		return null
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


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

	var mat := ShaderMaterial.new()
	mat.shader = load("res://eb_terrain.gdshader")
	var baked_abs := ProjectSettings.globalize_path(BAKED_DIR)
	var mat_abs := ProjectSettings.globalize_path(MAT_DIR)
	mat.set_shader_parameter("extent", Vector2(width_m, height_m))
	mat.set_shader_parameter("ground_albedo", _load_tex(baked_abs.path_join("ground_albedo.png")))
	mat.set_shader_parameter("terrain_splat", _load_tex(baked_abs.path_join("terrain_splat.png")))
	mat.set_shader_parameter("tex_meadow", _load_tex(mat_abs.path_join("meadow-color.jpg")))
	mat.set_shader_parameter("norm_meadow", _load_tex(mat_abs.path_join("meadow-normal.jpg")))
	mat.set_shader_parameter("tex_asphalt", _load_tex(mat_abs.path_join("asphalt-color.jpg")))
	mat.set_shader_parameter("norm_asphalt", _load_tex(mat_abs.path_join("asphalt-normal.jpg")))
	mat.set_shader_parameter("tex_gravel", _load_tex(mat_abs.path_join("gravel-color.jpg")))
	mat.set_shader_parameter("norm_gravel", _load_tex(mat_abs.path_join("gravel-normal.jpg")))
	mat.set_shader_parameter("tex_rock", _load_tex(mat_abs.path_join("rock-color.jpg")))
	mat.set_shader_parameter("norm_rock", _load_tex(mat_abs.path_join("rock-normal.jpg")))

	var chunk_cells := 55
	for rz in range(0, rows - 1, chunk_cells):
		var z_end := mini(rz + chunk_cells, rows - 1)
		for cx in range(0, cols - 1, chunk_cells):
			var x_end := mini(cx + chunk_cells, cols - 1)
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for iz in range(rz, z_end):
				for ix in range(cx, x_end):
					var x0 := ix * cell; var x1 := (ix + 1) * cell
					var z0 := iz * cell; var z1 := (iz + 1) * cell
					var y00 := heights[iz * cols + ix]
					var y10 := heights[iz * cols + ix + 1]
					var y01 := heights[(iz + 1) * cols + ix]
					var y11 := heights[(iz + 1) * cols + ix + 1]
					var u0 := x0 / width_m; var u1 := x1 / width_m
					var v0 := z0 / height_m; var v1 := z1 / height_m

					st.set_uv(Vector2(u0, v0)); st.add_vertex(Vector3(x0, y00, z0))
					st.set_uv(Vector2(u1, v0)); st.add_vertex(Vector3(x1, y10, z0))
					st.set_uv(Vector2(u1, v1)); st.add_vertex(Vector3(x1, y11, z1))
					st.set_uv(Vector2(u0, v0)); st.add_vertex(Vector3(x0, y00, z0))
					st.set_uv(Vector2(u1, v1)); st.add_vertex(Vector3(x1, y11, z1))
					st.set_uv(Vector2(u0, v1)); st.add_vertex(Vector3(x0, y01, z1))
			st.generate_normals()
			st.generate_tangents()
			var mi := MeshInstance3D.new()
			mi.mesh = st.commit()
			mi.material_override = mat
			root.add_child(mi)
			terrain_chunks += 1


func _build_distant_mountains() -> void:
	## Sculpted alpine foothills surrounding the playable 2200x1500m valley so the horizon feels real.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cx := width_m * 0.5
	var cz := height_m * 0.5
	var n_ang := 72
	var radii := [1250.0, 1750.0, 2450.0, 3400.0, 4400.0]

	var ring_pts: Array = []
	for r_i in range(radii.size()):
		var rad: float = radii[r_i]
		var ring: Array = []
		for a_i in range(n_ang):
			var ang := float(a_i) / float(n_ang) * TAU
			var px := cx + cos(ang) * rad * 1.18
			var pz := cz + sin(ang) * rad * 0.88
			var ridge := (sin(ang * 3.0 + 0.5) * 0.5 + 0.5) * 95.0 \
				+ (sin(ang * 7.0 - 1.2) * 0.5 + 0.5) * 55.0 \
				+ (cos(ang * 13.0 + r_i * 0.9) * 0.5 + 0.5) * 28.0
			# Keep river corridor lower on north & south exits
			var river_cut := 1.0 - 0.65 * exp(-pow((px - 1130.0) / 380.0, 2.0))
			var t := float(r_i) / float(radii.size() - 1)
			var py := 304.0 + (26.0 * t + ridge * pow(t, 1.35)) * river_cut
			if r_i == 0:
				py = 296.0  # tuck inner skirt cleanly below the playable edge
			var col := Color(0.20, 0.27, 0.16).lerp(Color(0.32, 0.36, 0.34), clampf((py - 340.0) / 140.0, 0.0, 1.0))
			ring.append([Vector3(px, py, pz), col])
		ring_pts.append(ring)

	for r_i in range(radii.size() - 1):
		var r0: Array = ring_pts[r_i]
		var r1: Array = ring_pts[r_i + 1]
		for a_i in range(n_ang):
			var an := (a_i + 1) % n_ang
			var p00: Array = r0[a_i]; var p10: Array = r0[an]
			var p01: Array = r1[a_i]; var p11: Array = r1[an]
			st.set_color(p00[1]); st.add_vertex(p00[0])
			st.set_color(p10[1]); st.add_vertex(p10[0])
			st.set_color(p11[1]); st.add_vertex(p11[0])
			st.set_color(p00[1]); st.add_vertex(p00[0])
			st.set_color(p11[1]); st.add_vertex(p11[0])
			st.set_color(p01[1]); st.add_vertex(p01[0])
	st.generate_normals()

	var mmat := StandardMaterial3D.new()
	mmat.vertex_color_use_as_albedo = true
	mmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mmat.roughness = 0.96
	var mi := MeshInstance3D.new()
	mi.name = "AlpineHorizon"
	mi.mesh = st.commit()
	mi.material_override = mmat
	add_child(mi)


func _build_water() -> void:
	var river: Dictionary = world["river"]
	var poly: Array = river["polyline"]
	var hw := float(river["halfWidthM"]) + 4.0
	var wl := float(river["waterLevelM"])
	var slope := float(river["slopePerM"])

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(poly.size() - 1):
		var a: Array = poly[i]; var b: Array = poly[i + 1]
		var ax := float(a[0]); var az := float(a[1]); var ay := wl + slope * (az - 750.0)
		var bx := float(b[0]); var bz := float(b[1]); var by := wl + slope * (bz - 750.0)
		st.add_vertex(Vector3(ax - hw, ay, az))
		st.add_vertex(Vector3(ax + hw, ay, az))
		st.add_vertex(Vector3(bx + hw, by, bz))
		st.add_vertex(Vector3(ax - hw, ay, az))
		st.add_vertex(Vector3(bx + hw, by, bz))
		st.add_vertex(Vector3(bx - hw, by, bz))
	st.generate_normals()

	var wmat := ShaderMaterial.new()
	wmat.shader = load("res://eb_water.gdshader")

	var mi := MeshInstance3D.new()
	mi.name = "RiverEisen"
	mi.mesh = st.commit()
	mi.material_override = wmat
	add_child(mi)

	var pond: Array = world["zones"]["park_pond"]
	var px := float(pond[0]); var pz := float(pond[1])
	var prx := float(pond[2]); var prz := float(pond[3])
	var py := height_at(px, pz) + 0.20
	var cyl := CylinderMesh.new()
	cyl.top_radius = 1.0; cyl.bottom_radius = 1.0; cyl.height = 0.25; cyl.radial_segments = 28
	var pmi := MeshInstance3D.new()
	pmi.name = "StadtparkPond"
	pmi.mesh = cyl
	pmi.material_override = wmat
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
		var bx := float(b["x"]); var bz := float(b["z"])
		var by := float(b.get("y", height_at(bx, bz)))
		var bh := float(b["h"])
		var bw := float(b["radius"]) * 2.0 if b.has("radius") else float(b["w"])
		var bd := float(b["radius"]) * 2.0 if b.has("radius") else float(b["d"])
		inst.position = Vector3(bx, by, bz)
		inst.rotation = Vector3(0.0, -float(b.get("angle", 0.0)), 0.0)
		inst.scale = Vector3(bw / float(base[0]), bh / float(base[1]), bd / float(base[2]))
		root.add_child(inst)
		building_count += 1


func _make_mm(mesh: Mesh, transforms: Array, colors: Array = []) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = not colors.is_empty()
	mm.instance_count = transforms.size()
	mm.mesh = mesh
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
		if mm.use_colors:
			mm.set_instance_color(i, colors[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	return mmi


func _spawn_trees() -> void:
	## Multi-cluster late-September autumn trees (3 foliage clusters per broadleaf, 2 tiers per conifer)
	## rendered via MultiMeshInstance3D with per-instance autumn foliage variation!
	var root := Node3D.new()
	root.name = "Trees"
	add_child(root)
	var list: Array = world["trees"]
	if list.is_empty():
		return

	var trunk_mesh := CylinderMesh.new()
	trunk_mesh.top_radius = 0.20; trunk_mesh.bottom_radius = 0.36; trunk_mesh.height = 4.6; trunk_mesh.radial_segments = 6
	var trunk_mat := StandardMaterial3D.new()
	trunk_mat.albedo_color = Color(0.24, 0.17, 0.12); trunk_mat.roughness = 0.96
	trunk_mesh.material = trunk_mat

	var leaf_mesh := SphereMesh.new()
	leaf_mesh.radius = 2.4; leaf_mesh.height = 4.2; leaf_mesh.radial_segments = 7; leaf_mesh.rings = 4
	var leaf_mat := StandardMaterial3D.new()
	leaf_mat.vertex_color_use_as_albedo = true
	leaf_mat.roughness = 0.94
	leaf_mesh.material = leaf_mat

	var pine_mesh := CylinderMesh.new()
	pine_mesh.top_radius = 0.08; pine_mesh.bottom_radius = 2.4; pine_mesh.height = 6.2; pine_mesh.radial_segments = 7
	var pine_mat := StandardMaterial3D.new()
	pine_mat.vertex_color_use_as_albedo = true
	pine_mat.roughness = 0.93
	pine_mesh.material = pine_mat

	# Late-September Austrian foliage palette (deep forest green, olive, golden ochre, warm autumn rust)
	var autumn_palette := [
		Color(0.18, 0.31, 0.14),
		Color(0.24, 0.35, 0.15),
		Color(0.32, 0.37, 0.16),
		Color(0.46, 0.38, 0.15),
		Color(0.48, 0.28, 0.14),
	]
	var pine_palette := [Color(0.11, 0.22, 0.13), Color(0.14, 0.25, 0.15), Color(0.10, 0.19, 0.12)]

	var trunk_xfs: Array = []
	var leaf_xfs: Array = []; var leaf_cols: Array = []
	var pine_xfs: Array = []; var pine_cols: Array = []

	for i in range(list.size()):
		var t: Array = list[i]
		var tx := float(t[0]); var ty := float(t[1]); var tz := float(t[2])
		var sc := float(t[3]) / 3.8
		var yaw := fmod(tx * 0.13 + tz * 0.07, TAU)
		trunk_xfs.append(Transform3D(Basis.IDENTITY.scaled(Vector3(sc, sc, sc)), Vector3(tx, ty + 2.0 * sc, tz)))

		if String(t[4]) == "tree_conifer":
			var pcol: Color = pine_palette[i % pine_palette.size()]
			for tier in [[4.6, 1.05], [7.4, 0.72]]:
				var b := Basis(Vector3.UP, yaw).scaled(Vector3(sc * tier[1], sc * tier[1], sc * tier[1]))
				pine_xfs.append(Transform3D(b, Vector3(tx, ty + float(tier[0]) * sc, tz)))
				pine_cols.append(pcol)
		else:
			var col: Color = autumn_palette[(i * 7 + int(tx)) % autumn_palette.size()]
			# 3 offset foliage lobes per broadleaf tree so it reads as an organic canopy, not a ball!
			var lobes := [[0.0, 5.6, 0.0, 1.12], [1.35, 4.7, 0.85, 0.86], [-1.25, 4.9, -0.95, 0.90]]
			for l in lobes:
				var ox: float = (l[0] * cos(yaw) - l[2] * sin(yaw)) * sc
				var oz: float = (l[0] * sin(yaw) + l[2] * cos(yaw)) * sc
				var ls: float = sc * float(l[3])
				var b := Basis(Vector3.UP, yaw).scaled(Vector3(ls * 1.08, ls * 0.88, ls * 0.95))
				leaf_xfs.append(Transform3D(b, Vector3(tx + ox, ty + float(l[1]) * sc, tz + oz)))
				leaf_cols.append(col)

	root.add_child(_make_mm(trunk_mesh, trunk_xfs))
	if not leaf_xfs.is_empty():
		root.add_child(_make_mm(leaf_mesh, leaf_xfs, leaf_cols))
	if not pine_xfs.is_empty():
		root.add_child(_make_mm(pine_mesh, pine_xfs, pine_cols))
	tree_count = list.size()


func _spawn_dressing() -> void:
	## Urban props & RTS cover via MultiMesh: street lamps, 1980s cars, hedges/walls, containers, military bases.
	var d: Dictionary = world.get("dressing", {})
	if d.is_empty():
		return
	var root := Node3D.new()
	root.name = "UrbanDressing"
	add_child(root)

	# 1. Street lamps (pole + arm)
	var lamps: Array = d.get("lamps", [])
	if not lamps.is_empty():
		var pole := CylinderMesh.new()
		pole.top_radius = 0.09; pole.bottom_radius = 0.14; pole.height = 7.4; pole.radial_segments = 5
		var pmat := StandardMaterial3D.new(); pmat.albedo_color = Color(0.24, 0.26, 0.28); pmat.roughness = 0.7
		pole.material = pmat
		var head := BoxMesh.new(); head.size = Vector3(1.6, 0.25, 0.4)
		var hmat := StandardMaterial3D.new(); hmat.albedo_color = Color(0.82, 0.80, 0.72); hmat.roughness = 0.5
		head.material = hmat
		var pxfs: Array = []; var hxfs: Array = []
		for l in lamps:
			var pos := Vector3(float(l[0]), float(l[1]), float(l[2]))
			var yw := -float(l[3])
			pxfs.append(Transform3D(Basis.IDENTITY, pos + Vector3(0, 3.6, 0)))
			hxfs.append(Transform3D(Basis(Vector3.UP, yw), pos + Vector3(-cos(yw) * 0.7, 7.25, sin(yw) * 0.7)))
		root.add_child(_make_mm(pole, pxfs))
		root.add_child(_make_mm(head, hxfs))
		dressing_count += lamps.size()

	# 2. 1980s civilian parked cars (body + cabin in authentic 1980s muted colours)
	var cars: Array = d.get("cars", [])
	if not cars.is_empty():
		var car_palette := [
			Color(0.68, 0.65, 0.56), Color(0.16, 0.24, 0.36), Color(0.46, 0.17, 0.16),
			Color(0.24, 0.34, 0.24), Color(0.76, 0.76, 0.74), Color(0.38, 0.40, 0.42),
		]
		var body := BoxMesh.new(); body.size = Vector3(4.2, 0.85, 1.75)
		var bmat := StandardMaterial3D.new(); bmat.vertex_color_use_as_albedo = true; bmat.roughness = 0.42; bmat.metallic = 0.22
		body.material = bmat
		var cab := BoxMesh.new(); cab.size = Vector3(2.2, 0.62, 1.52)
		var cmat := StandardMaterial3D.new(); cmat.albedo_color = Color(0.16, 0.20, 0.24); cmat.roughness = 0.25
		cab.material = cmat
		var bxfs: Array = []; var bcols: Array = []; var cxfs: Array = []
		for c in cars:
			var pos := Vector3(float(c[0]), float(c[1]), float(c[2]))
			var bas := Basis(Vector3.UP, -float(c[3]))
			bxfs.append(Transform3D(bas, pos + Vector3(0, 0.52, 0)))
			bcols.append(car_palette[int(c[4]) % car_palette.size()])
			cxfs.append(Transform3D(bas, pos + Vector3(0, 1.22, 0)))
		root.add_child(_make_mm(body, bxfs, bcols))
		root.add_child(_make_mm(cab, cxfs))
		dressing_count += cars.size()

	# 3. Property hedges & stone garden walls
	var hedges: Array = d.get("hedges", [])
	if not hedges.is_empty():
		var hmesh := BoxMesh.new(); hmesh.size = Vector3(1.0, 1.45, 0.95)
		var hmat := StandardMaterial3D.new(); hmat.albedo_color = Color(0.19, 0.30, 0.14); hmat.roughness = 0.95
		hmesh.material = hmat
		var wmesh := BoxMesh.new(); wmesh.size = Vector3(1.0, 1.55, 0.42)
		var wmat := StandardMaterial3D.new(); wmat.albedo_color = Color(0.50, 0.48, 0.44); wmat.roughness = 0.92
		wmesh.material = wmat
		var hxfs: Array = []; var wxfs: Array = []
		for h in hedges:
			var pos := Vector3(float(h[0]), float(h[1]) + 0.65, float(h[2]))
			var bas := Basis(Vector3.UP, -float(h[3])).scaled(Vector3(float(h[4]), 1.0, 1.0))
			if int(h[5]) == 1:
				wxfs.append(Transform3D(bas, pos))
			else:
				hxfs.append(Transform3D(bas, pos))
		if not hxfs.is_empty(): root.add_child(_make_mm(hmesh, hxfs))
		if not wxfs.is_empty(): root.add_child(_make_mm(wmesh, wxfs))
		dressing_count += hedges.size()

	# 4. Industrial shipping containers (Railyard, Eisenwerk, Altes Werk)
	var conts: Array = d.get("containers", [])
	if not conts.is_empty():
		var cpal := [Color(0.54, 0.24, 0.18), Color(0.18, 0.28, 0.42), Color(0.58, 0.46, 0.22), Color(0.22, 0.36, 0.24), Color(0.42, 0.44, 0.46)]
		var cmesh := BoxMesh.new(); cmesh.size = Vector3(6.2, 2.6, 2.5)
		var cmat := StandardMaterial3D.new(); cmat.vertex_color_use_as_albedo = true; cmat.roughness = 0.78; cmat.metallic = 0.25
		cmesh.material = cmat
		var xfs: Array = []; var cols: Array = []
		for c in conts:
			xfs.append(Transform3D(Basis(Vector3.UP, -float(c[3])), Vector3(float(c[0]), float(c[1]) + 1.3, float(c[2]))))
			cols.append(cpal[int(c[4]) % cpal.size()])
		root.add_child(_make_mm(cmesh, xfs, cols))
		dressing_count += conts.size()

	# 5. Military field tents & barricades at US:HOME, VDV:HOME & bridges
	var tents: Array = d.get("tents", [])
	if not tents.is_empty():
		var tmesh := BoxMesh.new(); tmesh.size = Vector3(9.0, 3.2, 5.5)
		var tmat := StandardMaterial3D.new(); tmat.vertex_color_use_as_albedo = true; tmat.roughness = 0.94
		tmesh.material = tmat
		var xfs: Array = []; var cols: Array = []
		for t in tents:
			xfs.append(Transform3D(Basis(Vector3.UP, -float(t[3])), Vector3(float(t[0]), float(t[1]) + 1.6, float(t[2]))))
			cols.append(Color(0.26, 0.30, 0.20) if int(t[4]) == 0 else Color(0.40, 0.37, 0.26))
		root.add_child(_make_mm(tmesh, xfs, cols))
		dressing_count += tents.size()

	var bars: Array = d.get("barricades", [])
	if not bars.is_empty():
		var bmesh := BoxMesh.new(); bmesh.size = Vector3(6.5, 1.25, 1.1)
		var bmat := StandardMaterial3D.new(); bmat.albedo_color = Color(0.56, 0.52, 0.42); bmat.roughness = 0.95
		bmesh.material = bmat
		var xfs: Array = []
		for b in bars:
			xfs.append(Transform3D(Basis(Vector3.UP, -float(b[3])), Vector3(float(b[0]), float(b[1]) + 0.6, float(b[2]))))
		root.add_child(_make_mm(bmesh, xfs))
		dressing_count += bars.size()

	# 5. Authentic 1985 Austrian GLB civilian vehicles & street furniture props (reused from Waldpass + urban kits)
	for list_key in ["glb_vehicles", "glb_props"]:
		var items: Array = d.get(list_key, [])
		if items.is_empty():
			continue
		var grp := Node3D.new()
		grp.name = "CivilianVehicles" if list_key == "glb_vehicles" else "StreetFurniture"
		root.add_child(grp)
		for it in items:
			var key := String(it[4])
			if not glb_templates.has(key):
				continue
			var inst: Node3D = glb_templates[key]["node"].duplicate()
			inst.position = Vector3(float(it[0]), float(it[1]), float(it[2]))
			inst.rotation = Vector3(0.0, float(it[3]), 0.0)
			grp.add_child(inst)
			dressing_count += 1


func _first_mesh(node: Node) -> Mesh:
	if node is MeshInstance3D and node.mesh != null:
		return node.mesh
	for c in node.get_children():
		var m := _first_mesh(c)
		if m != null:
			return m
	return null


func _spawn_tactical() -> void:
	## Prompt 4 Iteration I: 3D volumetric concealment vegetation (MultiMesh with distance culling)
	## and natural urban/industrial physical cover clusters.
	var tac: Dictionary = world.get("tactical", {})
	if tac.is_empty():
		return
	var root := Node3D.new()
	root.name = "TacticalLayer"
	add_child(root)

	var veg_ranges := {
		"tac_grass_tall": 280.0,
		"tac_fern_colony": 280.0,
		"tac_reed_tall": 420.0,
		"tac_bramble": 460.0,
		"tac_sapling": 620.0,
	}
	var veg_dict: Dictionary = tac.get("vegetation", {})
	for vkey in veg_dict.keys():
		var list: Array = veg_dict[vkey]
		if list.is_empty() or not glb_templates.has(vkey):
			continue
		var mesh := _first_mesh(glb_templates[vkey]["node"])
		if mesh == null:
			continue
		var xfs: Array = []
		for it in list:
			var sc := float(it[4])
			var bas := Basis(Vector3.UP, float(it[3])).scaled(Vector3(sc, sc, sc))
			xfs.append(Transform3D(bas, Vector3(float(it[0]), float(it[1]), float(it[2]))))
		var mmi := _make_mm(mesh, xfs)
		mmi.name = "Veg_" + String(vkey)
		mmi.visibility_range_end = float(veg_ranges.get(vkey, 400.0))
		root.add_child(mmi)
		tactical_veg_count += list.size()

	var cover_grp := Node3D.new()
	cover_grp.name = "TacticalCover"
	root.add_child(cover_grp)
	for cp in tac.get("coverProps", []):
		var key := String(cp[4])
		if not glb_templates.has(key):
			continue
		var inst: Node3D = glb_templates[key]["node"].duplicate()
		inst.position = Vector3(float(cp[0]), float(cp[1]), float(cp[2]))
		inst.rotation = Vector3(0.0, float(cp[3]), 0.0)
		cover_grp.add_child(inst)
		tactical_cover_count += 1


func _write_audit(path: String, load_ms: int) -> void:
	var data := {
		"map": "eisenbruck",
		"dimensionsM": [width_m, height_m],
		"terrainChunks": terrain_chunks,
		"buildings": building_count,
		"bridges": bridge_count,
		"trees": tree_count,
		"dressing": dressing_count,
		"tacticalVeg": tactical_veg_count,
		"tacticalCover": tactical_cover_count,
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
		["01_overview_west",         Vector3(240, 560, 1280),  Vector3(1140, 305, 740)],
		["02_overview_east",         Vector3(2040, 560, 1260), Vector3(1140, 305, 740)],
		["03_old_town_bridge",       Vector3(1060, 445, 1020), Vector3(1110, 310, 745)],
		["04_railyard_factory",      Vector3(1360, 435, 1380), Vector3(1720, 315, 1180)],
		["05_villas_watertower",     Vector3(260, 425, 1260),  Vector3(520, 325, 960)],
		["06_stadtpark_blocks",      Vector3(1320, 455, 860),  Vector3(1670, 318, 470)],
		["07_street_old_town",       Vector3(978, 312, 748),   Vector3(915, 320, 728)],
		["08_street_bridge",         Vector3(1118, 311, 796),  Vector3(1185, 306, 746)],
		["09_street_marktplatz",     Vector3(968, 311, 758),   Vector3(928, 308, 732)],
		["10_street_bahnhof_bus",    Vector3(914, 311, 916),   Vector3(876, 307, 898)],
		["11_tactical_riverbank",    Vector3(1195, 345, 515),  Vector3(1140, 304, 340)],
		["12_tactical_railyard",     Vector3(1410, 338, 1045), Vector3(1535, 314, 1145)],
	]
	for v in views:
		cam.look_at_from_position(v[1], v[2], Vector3.UP)
		for _i in range(2):
			await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		var fp := out_dir.path_join(String(v[0]) + ".png")
		img.save_png(fp)
		print("Captured: ", fp)


func _exit_tree() -> void:
	for k in glb_templates.keys():
		var n: Node = glb_templates[k]["node"]
		if is_instance_valid(n):
			n.free()
	glb_templates.clear()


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
