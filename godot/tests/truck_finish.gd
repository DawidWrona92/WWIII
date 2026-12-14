extends SceneTree
## Verify the imported cargo truck and ensure its two variants keep their own surfaces.
const Finish := preload("res://godot/scripts/TruckFinish.gd")


func _initialize() -> void:
	for id in ["us_m35", "us_m35_service", "us_m35_c2"]:
		var model := (load("res://assets/out/vehicles/" + id + ".glb") as PackedScene).instantiate() as Node3D
		Finish.apply(model)
		var count := 0
		var roles := {}
		var shaders := {}
		var triangles := 0
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			triangles += part.mesh.get_faces().size() / 3
			for i in part.mesh.get_surface_count():
				count += 1
				var base := part.mesh.surface_get_material(i) as StandardMaterial3D
				if base and base.resource_name.begins_with("alpen_m35_"):
					roles[base.resource_name.trim_prefix("alpen_m35_")] = base.roughness
				if part.get_active_material(i) is ShaderMaterial:
					shaders[part.get_active_material(i)] = true
		var valid := roles.is_empty() and shaders.is_empty()
		if id == "us_m35":
			var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
			valid = count == 32 and shaders.size() == 3 and player != null and player.has_animation("drive")
			valid = valid and roles.has_all(["paint", "window", "tyre", "mudflap", "canvas"])
			valid = valid and roles.window < roles.paint and roles.paint < roles.tyre and roles.tyre < roles.canvas
		print(id, " surfaces=", count, " triangles=", triangles, " shared finishes=", shaders.size(), " ", roles)
		model.free()
		if not valid:
			quit(1)
			return
	quit(0)
