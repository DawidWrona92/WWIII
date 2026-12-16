extends SceneTree
## Check the common finish and separate mission equipment in the imported models.


const Finish := preload("res://godot/scripts/BlackhawkFinish.gd")


func _check_finish(model: Node3D, id: String) -> bool:
	Finish.apply(model, id)
	var expected := 0
	var seen := {}
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(i)
			var active := part.get_surface_override_material(i)
			var target := part.name in ["hull", "cabin_door_l", "cabin_door_r"]
			if not target or base.resource_name not in ["alpen_uh60_charcoal", "tyre"]:
				if active != null:
					return false
				continue
			var mat := active as ShaderMaterial
			if not mat or mat.shader != Finish.PAINT or mat.get_shader_parameter("wear") != Finish.MASK:
				return false
			if mat.get_shader_parameter("pivot") != part.position:
				return false
			if mat.get_shader_parameter("rubber") != (base.resource_name == "tyre"):
				return false
			if mat.get_shader_parameter("command_variant") != (id == "us_uh60_c2"):
				return false
			if mat.get_shader_parameter("medical") != (id == "us_uh60_med"):
				return false
			if mat.get_shader_parameter("sliding_door") != String(part.name).begins_with("cabin_door_"):
				return false
			seen[mat] = true
			expected += 1
	return expected == 4 and seen.size() == expected


func _check_kit(model: Node3D, id: String) -> bool:
	var kit := model.find_child("variant_kit", true, false) as MeshInstance3D
	var rotor := model.find_child("rotor_main", true, false) as MeshInstance3D
	var clips := model.find_children("*", "AnimationPlayer", true, false)
	if not kit or not rotor or clips.is_empty() or model.find_child("chin_gun", true, false):
		return false
	var player := clips[0] as AnimationPlayer
	for clip in player.get_animation_list():
		if clip.begins_with("fire_") or clip == "turret_track":
			return false
	if not player.has_animation("fly_forward") or not player.has_animation("landing"):
		return false
	var bounds := kit.get_aabb()
	var rotor_bottom := rotor.position.y + rotor.get_aabb().position.y
	if bounds.end.y >= rotor_bottom - .15:
		return false
	if id == "us_uh60_med":
		var hoists := {}
		var load_platforms := {}
		for surface in kit.mesh.get_surface_count():
			for v: Vector3 in kit.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				if absf(v.x) > 1.56 and v.y > 2.58 and absf(v.z-1.745) < .20:
					hoists[int(signf(v.x))] = true
				if absf(v.x-.444) < .32 and absf(v.z-.51) < 1.0:
					if absf(v.y-1.51) < .055:
						load_platforms[0] = true
					elif absf(v.y-2.035) < .055:
						load_platforms[1] = true
		return hoists.size() == 2 and load_platforms.size() == 2
	return bounds.end.z > 7.0 and bounds.position.z < -3.0


func _initialize() -> void:
	var ok := true
	for id in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
		var model := (load("res://assets/out/air/" + id + ".glb") as PackedScene).instantiate()
		var surfaces := 0
		var triangles := 0
		var wheel_meshes := 0
		var windows := 0
		var paint := false
		var glazing := {}
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if part.name.begins_with("wheel_"):
				wheel_meshes += 1
			surfaces += part.mesh.get_surface_count()
			triangles += part.mesh.get_faces().size() / 3
			for i in part.mesh.get_surface_count():
				var material := part.mesh.surface_get_material(i) as StandardMaterial3D
				if material and material.resource_name == "alpen_uh60_charcoal":
					paint = material.roughness > 0.75
				if material and material.resource_name == "alpen_uh60_window":
					if material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
						windows += 1
						# Ignore sliding panes, which are local to the door nodes.
						for v: Vector3 in part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
							if v.z < 3.55:
								continue
							var side := "L" if v.x > 0 else "R"
							if v.y > 2.71:
								glazing["roof" + side] = true
							elif v.y < 1.65:
								glazing["chin" + side] = true
							elif absf(v.x) > 1.05:
								glazing["side" + side] = true
							elif absf(v.x) < 0.29:
								glazing["centre"] = true
							elif v.z > 5.2:
								glazing["front" + side] = true
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var valid := player != null and player.has_animation("fly_forward") and player.has_animation("landing")
		valid = valid and _check_finish(model, id)
		if id == "us_uh60":
			valid = valid and paint and glazing.size() == 9
			valid = valid and windows == 3 and wheel_meshes == 0 and surfaces <= 24 and triangles <= 9950
		elif id == "us_uh60_c2":
			valid = valid and paint and glazing.size() == 9
			valid = valid and windows == 3 and wheel_meshes == 0 and surfaces <= 28 and triangles <= 10200
			valid = valid and _check_kit(model, id)
		else:
			valid = valid and paint and glazing.size() == 9
			valid = valid and windows == 3 and wheel_meshes == 0 and surfaces <= 34 and triangles <= 12000
			valid = valid and _check_kit(model, id)
		print(id, " surfaces=", surfaces, " triangles=", triangles, " windows=", windows,
				" cockpit zones=", glazing.size(), " extra wheels=", wheel_meshes, " ok=", valid)
		ok = ok and valid
		model.free()
	for id in ["us_uh60_c2", "us_uh60_med"]:
		for lod in [1, 2]:
			var variant: Node3D = load("res://assets/out/lod/%s_lod%d.glb" % [id, lod]).instantiate()
			var valid := _check_kit(variant, id)
			print(id, " LOD", lod, " kit=", valid)
			ok = ok and valid
			variant.free()
	quit(0 if ok else 1)
