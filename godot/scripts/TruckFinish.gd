extends RefCounted
## Add local shading only to the cargo truck's named Forge surfaces.
const FINISH := preload("res://godot/scripts/truck_finish.gdshader")


static func apply(model: Node3D) -> void:
	var overrides := {}
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index) as StandardMaterial3D
			if not base or base.resource_name not in ["alpen_m35_canvas", "alpen_m35_tyre", "alpen_m35_window"]:
				continue
			if not overrides.has(base):
				var material := ShaderMaterial.new()
				material.shader = FINISH
				material.set_shader_parameter("canvas", base.resource_name == "alpen_m35_canvas")
				material.set_shader_parameter("glass", base.resource_name == "alpen_m35_window")
				material.set_shader_parameter("roughness", base.roughness)
				overrides[base] = material
			part.set_surface_override_material(index, overrides[base])
