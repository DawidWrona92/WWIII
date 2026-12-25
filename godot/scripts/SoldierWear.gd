extends RefCounted
## Kurz, błoto i spłowienie mundurów (`soldier_wear.gdshader`). Materiał jest jeden na model, stopień zabrudzenia osobny dla każdego człowieka.
const SHADER := preload("res://godot/scripts/soldier_wear.gdshader")
static var shared := {}


static func apply(man: Node3D, number := -1) -> void:
	for part: MeshInstance3D in man.find_children("*", "MeshInstance3D", true, false):
		if part.skin == null or part.mesh == null or part.mesh.get_surface_count() == 0:   # magazynek w dłoni nie ma skóry i zostaje czysty
			continue
		var base := part.mesh.surface_get_material(0) as StandardMaterial3D
		if base == null or base.resource_name != "soldier" or part.get_surface_override_material(0) != null:
			continue
		if not shared.has(base):
			var mat := ShaderMaterial.new()
			mat.shader = SHADER
			mat.set_shader_parameter("color_map", base.albedo_texture)
			mat.set_shader_parameter("normal_map", base.normal_texture)
			mat.set_shader_parameter("orm_map", base.roughness_texture)
			shared[base] = mat
		part.set_surface_override_material(0, shared[base])
		part.set_instance_shader_parameter("wear", randf() if number < 0 else fposmod(0.37 + number * 0.618, 1.0))
