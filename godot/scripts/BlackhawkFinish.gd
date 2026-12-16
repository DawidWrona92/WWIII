extends RefCounted
## Reuse the painted materials across instances of each variant.
const MASK := preload("res://godot/materials/uh60_wear.png")
const PAINT := preload("res://godot/scripts/uh60_wear.gdshader")
static var materials := {}


static func apply(model: Node3D, id: String) -> void:
	if id not in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
		return
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if part.name not in ["hull", "cabin_door_l", "cabin_door_r"]:
			continue
		for i in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(i) as StandardMaterial3D
			if not base or base.resource_name not in ["alpen_uh60_charcoal", "tyre"] or part.get_surface_override_material(i):
				continue
			var key := id + "/" + String(part.name) + "/" + base.resource_name
			if not materials.has(key):
				var paint := ShaderMaterial.new()
				paint.shader = PAINT
				paint.set_shader_parameter("wear", MASK)
				paint.set_shader_parameter("pivot", part.position)
				paint.set_shader_parameter("command_variant", id == "us_uh60_c2")
				paint.set_shader_parameter("medical", id == "us_uh60_med")
				paint.set_shader_parameter("sliding_door", String(part.name).begins_with("cabin_door_"))
				paint.set_shader_parameter("rubber", base.resource_name == "tyre")
				materials[key] = paint
			part.set_surface_override_material(i, materials[key])
