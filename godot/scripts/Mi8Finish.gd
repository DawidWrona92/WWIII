extends RefCounted

const SHADER := preload("res://godot/scripts/mi8_wear.gdshader")
const WEAR := preload("res://godot/materials/mi8_wear.png")
const RAMP_OPEN := deg_to_rad(-61.0)

static var materials: Dictionary = {}


static func apply(model: Node3D, id: String) -> void:
	if id not in ["su_mi8", "su_mi8_med"]:
		return
	var medical := id == "su_mi8_med"
	_apply_skin(model.find_child("hull", true, false), id, medical, Vector3.ZERO)
	if medical:
		var ramp := model.find_child("medical_ramp", true, false) as MeshInstance3D
		if ramp:
			_apply_skin(ramp, id + "/ramp", true, ramp.position)


static func _apply_skin(mesh: MeshInstance3D, key: String, medical: bool, model_offset: Vector3) -> void:
	if not mesh:
		return
	for surface in mesh.mesh.get_surface_count():
		var base := mesh.mesh.surface_get_material(surface)
		if not base or base.resource_name != "alpen_mi8_skin" or mesh.get_surface_override_material(surface):
			continue
		if not materials.has(key):
			var paint := ShaderMaterial.new()
			paint.shader = SHADER
			paint.set_shader_parameter("wear", WEAR)
			paint.set_shader_parameter("medical", medical)
			paint.set_shader_parameter("model_offset", model_offset)
			materials[key] = paint
		mesh.set_surface_override_material(surface, materials[key])
