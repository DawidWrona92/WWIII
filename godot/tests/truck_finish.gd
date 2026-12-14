extends SceneTree
## Verify the imported cargo truck and ensure its two variants keep their own surfaces.
const Finish := preload("res://godot/scripts/TruckFinish.gd")


func _initialize() -> void:
	for id in ["us_m35", "us_m35_service", "us_m35_c2"]:
		var model := (load("res://assets/out/vehicles/" + id + ".glb") as PackedScene).instantiate() as Node3D
		Finish.apply(model, id)
		var count := 0
		var roles := {}
		var shaders := {}
		var triangles := 0
		var dusty := {}
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			triangles += part.mesh.get_faces().size() / 3
			for i in part.mesh.get_surface_count():
				count += 1
				var base := part.mesh.surface_get_material(i) as StandardMaterial3D
				if base and base.resource_name.begins_with("alpen_m35_"):
					roles[base.resource_name.trim_prefix("alpen_m35_")] = base.roughness
				if part.get_active_material(i) is ShaderMaterial:
					var active := part.get_active_material(i) as ShaderMaterial
					shaders[active] = true
					if active.shader == Finish.GRIME and active.get_shader_parameter("grime") == Finish.MASK:
						dusty[base.resource_name] = true
		var valid := roles.is_empty() and shaders.is_empty()
		if id == "us_m35":
			var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
			valid = count == 32 and triangles == 9384 and shaders.size() == 6 and player != null and player.has_animation("drive")
			valid = valid and dusty.has_all(["alpen_m35_paint", "alpen_mud_splash", "alpen_m35_mudflap"])
			valid = valid and Finish.MASK.get_size() == Vector2(512, 128) and Finish.MASK.get_image().has_mipmaps()
			valid = valid and roles.has_all(["paint", "window", "tyre", "mudflap", "canvas"])
			valid = valid and roles.window < roles.paint and roles.paint < roles.tyre and roles.tyre < roles.canvas
		print(id, " surfaces=", count, " triangles=", triangles, " shared finishes=", shaders.size(), " ", roles)
		model.free()
		if not valid:
			quit(1)
			return
	quit(0)
