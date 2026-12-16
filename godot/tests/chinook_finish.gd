extends SceneTree

const Finish := preload("res://godot/scripts/ChinookFinish.gd")
const Unit := preload("res://godot/scripts/match/UnitView.gd")
const FULL := "assets/out/air/us_ch47c.glb"


func _initialize() -> void:
	run.call_deferred()


func _blocked(model: Node3D, x: float, y: float) -> bool:
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var local := mesh.global_transform.affine_inverse() * model.global_transform
		var start := local * Vector3(x, y, -8.25)
		var end := local * Vector3(x, y, -4.95)
		var faces := mesh.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			if Geometry3D.segment_intersects_triangle(start, end, faces[i], faces[i+1], faces[i+2]) != null:
				return true
	return false


func _check_mesh(model: Node3D, path: String) -> bool:
	var ramp := model.find_child("cargo_ramp", true, false) as MeshInstance3D
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if not ramp or not hull or not player:
		push_error("Missing hull, ramp or animations in " + path)
		return false
	Finish.apply(model, "us_ch47c")
	var painted := false
	var glazed := false
	for i in hull.mesh.get_surface_count():
		painted = painted or hull.get_surface_override_material(i) is ShaderMaterial
		glazed = glazed or hull.mesh.surface_get_material(i).resource_name == "alpen_chinook_glass"
	var triangles := 0
	var surfaces := 0
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		triangles += part.mesh.get_faces().size() / 3
		surfaces += part.mesh.get_surface_count()
	var ok := painted and glazed and not model.find_child("chin_gun", true, false)
	ok = ok and player.has_animation("fly_forward") and player.has_animation("landing") and not player.has_animation("fire_cannon")
	for x in [-.84, 0.0, .84]:
		ok = _blocked(model, x, 1.53) and ok
	ramp.rotation.x = Finish.RAMP_OPEN
	for x in [-.84, 0.0, .84]:
		ok = not _blocked(model, x, 1.53) and ok
	var lowest := INF
	for point in ramp.mesh.get_faces():
		lowest = minf(lowest, (ramp.transform * point).y)
	ok = ok and lowest > -.01 and lowest < .14
	print(path, " surfaces=", surfaces, " triangles=", triangles, " open clearance=", lowest, " OK=", ok)
	return ok


func run() -> void:
	var ok := true
	for path in [FULL, "assets/out/lod/us_ch47c_lod1.glb", "assets/out/lod/us_ch47c_lod2.glb"]:
		var model: Node3D = load("res://" + path).instantiate()
		root.add_child(model)
		ok = _check_mesh(model, path) and ok
		model.queue_free()
	var view := Unit.new()
	root.add_child(view)
	view.set_process(false)
	view.setup({"id":"test", "side":"US", "type":"us_ch47c", "phase":"stationary", "kind":"air"},
		{"id":"us_ch47c", "glb":FULL, "assetCategory":"air"}, null)
	view.set_boarding_status("BOARDING")
	view._process(.8)
	var ramp_ok := is_equal_approx(view.loading_ramp.rotation.x, Finish.RAMP_OPEN)
	view.game_speed = 0.0
	view.set_boarding_status("")
	view._process(1.0)
	ramp_ok = ramp_ok and is_equal_approx(view.loading_ramp.rotation.x, Finish.RAMP_OPEN)
	view.game_speed = 1.0
	view.unit.phase = "flying"
	view.set_boarding_status("BOARDING")
	view._process(.8)
	ramp_ok = ramp_ok and is_zero_approx(view.loading_ramp.rotation.x)
	var front := view.rotor_main.basis.x
	var rear := view.rotor_rear.basis.x
	view._process(.03)
	var front_step := front.signed_angle_to(view.rotor_main.basis.x, Vector3.UP)
	var rear_step := rear.signed_angle_to(view.rotor_rear.basis.x, Vector3.UP)
	var rotors_ok := front_step > 0.0 and is_equal_approx(front_step, -rear_step)
	print("Boarding ramp OK=", ramp_ok, ", contra-rotation OK=", rotors_ok)
	view.queue_free()
	await process_frame
	quit(0 if ok and ramp_ok and rotors_ok else 1)
