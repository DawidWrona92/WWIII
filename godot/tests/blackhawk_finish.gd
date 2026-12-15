extends SceneTree
## Verify the imported transport and isolate the two variants sharing its source recipe.


func _initialize() -> void:
	var ok := true
	for id in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
		var model := (load("res://assets/out/air/" + id + ".glb") as PackedScene).instantiate()
		var surfaces := 0
		var triangles := 0
		var wheel_meshes := 0
		var windows := 0
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if part.name.begins_with("wheel_"):
				wheel_meshes += 1
			surfaces += part.mesh.get_surface_count()
			triangles += part.mesh.get_faces().size() / 3
			for i in part.mesh.get_surface_count():
				var material := part.mesh.surface_get_material(i) as StandardMaterial3D
				if material and material.resource_name == "alpen_uh60_window":
					if material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
						windows += 1
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var valid := player != null and player.has_animation("fly_forward") and player.has_animation("landing")
		if id == "us_uh60":
			valid = valid and windows == 1 and wheel_meshes == 0 and surfaces <= 24 and triangles <= 9380
		else:
			valid = valid and windows == 0 and wheel_meshes == 4
		print(id, " surfaces=", surfaces, " triangles=", triangles, " windows=", windows,
				" extra wheels=", wheel_meshes, " ok=", valid)
		ok = ok and valid
		model.free()
	quit(0 if ok else 1)
