extends RefCounted

const PAINT := preload("res://godot/scripts/cobra_wear.gdshader")
const WEAR := preload("res://godot/materials/cobra_wear.png")
static var materials: Dictionary = {}


static func apply(model: Node3D, id: String) -> void:
	if id != "us_ah1s":
		return
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	if not hull:
		return
	for surface in hull.mesh.get_surface_count():
		var base := hull.mesh.surface_get_material(surface)
		if not base or base.resource_name not in ["alpen_cobra_olive", "alpen_cobra_skid"]:
			continue
		var key := base.resource_name
		if not materials.has(key):
			var paint := ShaderMaterial.new()
			paint.shader = PAINT
			paint.set_shader_parameter("wear", WEAR)
			paint.set_shader_parameter("skid", key == "alpen_cobra_skid")
			materials[key] = paint
		hull.set_surface_override_material(surface, materials[key])
