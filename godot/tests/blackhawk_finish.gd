extends SceneTree
## UH-60 z Kuźni Replik: szyby kabiny, wspólne wykończenie, klipy i wyposażenie odmian.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")


func _zones(model: Node3D) -> Dictionary:
	var glazing := {}
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	for i in hull.mesh.get_surface_count():
		var material := hull.mesh.surface_get_material(i) as StandardMaterial3D
		if material.resource_name != "glass" or material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
			continue
		for v: Vector3 in hull.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			if v.z < 3.6:
				continue
			var side := "L" if v.x > 0 else "R"
			if v.y > 2.24:
				glazing["dach" + side] = true
			elif v.y < 1.35:
				glazing["broda" + side] = true
			elif absf(v.x) > 1.05:
				glazing["bok" + side] = true
			elif absf(v.x) < 0.25:
				glazing["środek"] = true
			else:
				glazing["przód" + side] = true
	return glazing


func _kit(model: Node3D, id: String) -> bool:
	var kit := model.find_child("variant_kit", true, false) as MeshInstance3D
	if id == "us_uh60":
		return kit == null and model.find_child("gun_barrels", true, false) != null
	if kit == null or model.find_child("chin_gun", true, false) != null:
		return false
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	for clip in player.get_animation_list():
		if clip.begins_with("fire_") or clip == "turret_track":
			return false
	var box := kit.get_aabb()
	var rotor := model.find_child("rotor_main", true, false) as MeshInstance3D
	if box.end.y >= rotor.position.y + rotor.get_aabb().position.y + 0.45:
		return false
	if id == "us_uh60_c2":
		return box.position.z < -5.0                                # pręt HF na belce ogonowej
	var levels := {}                                                 # nosze po obu stronach na dwóch poziomach
	for i in kit.mesh.get_surface_count():
		if kit.mesh.surface_get_material(i).resource_name != "seat":
			continue
		for v: Vector3 in kit.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			levels["%d/%d" % [int(signf(v.x)), roundi(v.y * 2.0)]] = true
	return levels.size() == 4 and box.position.x < -1.4             # i wyciągarka po prawej


func _initialize() -> void:
	var ok := true
	for id in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
		var model := (load("res://assets/out/air/" + id + ".glb") as PackedScene).instantiate() as Node3D
		Finish.apply(model, id)
		var triangles := 0
		var painted := {}
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			triangles += part.mesh.get_faces().size() / 3
			for i in part.mesh.get_surface_count():
				var active := part.get_surface_override_material(i) as ShaderMaterial
				if active != null and active.shader == Finish.SHADER and part.mesh.surface_get_material(i).resource_name == "paint":
					painted[String(part.name)] = true
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var zones := _zones(model)
		var valid := zones.size() == 9 and painted.has_all(["hull", "cabin_door_l", "cabin_door_r"]) and triangles < 42000
		valid = valid and player.has_animation("fly_forward") and player.has_animation("landing") and _kit(model, id)
		print(id, " trójkąty=", triangles, " szyby=", zones.keys(), " wyposażenie=", _kit(model, id), " ok=", valid)
		ok = ok and valid
		model.free()
	quit(0 if ok else 1)
