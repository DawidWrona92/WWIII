extends SceneTree
## Mi-8T z Kuźni Replik: szyby, brak uzbrojenia, radziecki kamuflaż i opuszczana rampa wersji sanitarnej.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")
const Ramp := preload("res://godot/scripts/LoadingRamp.gd")


func _transport_only(model: Node) -> bool:
	for part in ["chin_turret", "chin_gun", "gun_barrels", "rocket_l", "rocket_r", "muzzle_flash"]:
		if model.find_child(part, true, false):
			return false
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if not player or not player.has_animation("takeoff") or not player.has_animation("landing"):
		return false
	for clip in player.get_animation_list():
		if clip.begins_with("fire_") or clip == "turret_track":
			return false
	return true


func _painted(mesh: MeshInstance3D) -> bool:
	for i in mesh.mesh.get_surface_count():
		var material := mesh.get_surface_override_material(i) as ShaderMaterial
		if material and mesh.mesh.surface_get_material(i).resource_name == "paint" and float(material.get_shader_parameter("merdc")) == 2.0:
			return true
	return false


func _glazing(hull: MeshInstance3D) -> Dictionary:
	var out := {}
	for i in hull.mesh.get_surface_count():
		if hull.mesh.surface_get_material(i).resource_name != "glass":
			continue
		for v: Vector3 in hull.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			if v.z > 7.0:
				out["nos dół" if v.y < 1.6 else "nos góra"] = true
			elif v.z < 5.3:
				out["%d/%.1f" % [int(signf(v.x)), roundf(v.z / 0.4) * 0.4]] = true
	return out


func _ramp(model: Node3D) -> bool:
	var ramp := model.find_child("medical_ramp", true, false) as MeshInstance3D
	if ramp == null or not _painted(ramp):
		return false
	ramp.rotation.x = Ramp.SPECS.su_mi8_med.open
	var ground := INF
	var rear := INF
	for v: Vector3 in ramp.mesh.get_faces():
		var p := ramp.transform * v
		ground = minf(ground, p.y)
		rear = minf(rear, p.z)
	print("rampa: najniżej ", ground, " koniec ", rear)
	return ground > -0.12 and ground < 0.16 and rear < -2.4


func _initialize() -> void:
	var ok := true
	for id in ["su_mi8", "su_mi8_med"]:
		var model := (load("res://assets/out/air/" + id + ".glb") as PackedScene).instantiate() as Node3D
		Finish.apply(model, id)
		var hull := model.find_child("hull", true, false) as MeshInstance3D
		var glass := _glazing(hull)
		var triangles := 0
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			triangles += part.mesh.get_faces().size() / 3
		var valid := _painted(hull) and _transport_only(model) and glass.has("nos dół") and glass.has("nos góra") and glass.size() >= 14
		valid = valid and absf(hull.get_aabb().position.y) < 0.02 and triangles < 46000
		if id == "su_mi8_med":
			valid = valid and _ramp(model)
		print(id, " szyby ", glass.size(), " trójkąty ", triangles, " spód ", hull.get_aabb().position.y, " ok=", valid)
		ok = ok and valid
		model.free()
	quit(0 if ok else 1)
