extends RefCounted

const PAINT := preload("res://godot/scripts/chinook_wear.gdshader")
const WEAR := preload("res://godot/materials/chinook_wear.png")
const RAMP_OPEN := deg_to_rad(-51.0)
const RAMP_REACH := 3.45

static var materials: Dictionary = {}


static func apply(model: Node3D, id: String) -> void:
	if id != "us_ch47c":
		return
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if part.name not in ["hull", "cargo_ramp"]:
			continue
		for surface in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(surface)
			if not base or base.resource_name not in ["alpen_chinook_olive", "tyre"]:
				continue
			var key := String(part.name) + "/" + base.resource_name
			if not materials.has(key):
				var paint := ShaderMaterial.new()
				paint.shader = PAINT
				paint.set_shader_parameter("wear", WEAR)
				paint.set_shader_parameter("pivot", part.position)
				paint.set_shader_parameter("rubber", base.resource_name == "tyre")
				materials[key] = paint
			part.set_surface_override_material(surface, materials[key])
