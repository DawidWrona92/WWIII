extends RefCounted
## Add local shading only to the cargo truck's named Forge surfaces.
const GRIME := preload("res://godot/scripts/truck_grime.gdshader")
const MASK := preload("res://godot/materials/truck_grime.png")
const FINISH := preload("res://godot/scripts/truck_finish.gdshader")


static func apply(model: Node3D, id: String) -> void:
	if id != "us_m35":
		return
	var overrides := {}
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index) as StandardMaterial3D
			if not base:
				continue
			var dusty := base.resource_name in ["alpen_m35_paint", "alpen_mud_splash", "alpen_m35_mudflap"]
			if not dusty and base.resource_name not in ["alpen_m35_canvas", "alpen_m35_tyre", "alpen_m35_window"]:
				continue
			if not overrides.has(base):
				var material := ShaderMaterial.new()
				if dusty:
					material.shader = GRIME
					material.set_shader_parameter("grime", MASK)
					material.set_shader_parameter("metallic", base.metallic)
				else:
					material.shader = FINISH
					material.set_shader_parameter("canvas", base.resource_name == "alpen_m35_canvas")
					material.set_shader_parameter("glass", base.resource_name == "alpen_m35_window")
				material.set_shader_parameter("roughness", base.roughness)
				overrides[base] = material
			part.set_surface_override_material(index, overrides[base])
