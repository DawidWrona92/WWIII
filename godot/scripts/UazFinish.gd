extends RefCounted

const WEAR := preload("res://godot/materials/uaz_wear.png")
const SHADER := preload("res://godot/scripts/uaz_wear.gdshader")
const CANVAS := "alpen_canvas_weathered"


static func apply(model: Node3D, id: String) -> void:
	if id != "su_uaz":
		return
	preload("res://godot/scripts/UazMark.gd").apply(model, id)
	var tyre: ShaderMaterial
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var wheel := part.name.begins_with("wheel_")
		if not wheel and part.name not in ["body", "door_front_l", "door_front_r"]:
			continue
		for i in part.mesh.get_surface_count():
			if part.get_surface_override_material(i):
				continue
			var base := part.mesh.surface_get_material(i) as StandardMaterial3D
			if not base:
				continue
			if wheel and base.resource_name != "tyre":
				continue
			if not wheel and base.resource_name not in ["car_paint:485236", "car_paint:363e2a", CANVAS]:
				continue
			if wheel and tyre:
				part.set_surface_override_material(i, tyre)
				continue
			var mat := ShaderMaterial.new()
			if wheel:
				tyre = mat
			mat.shader = SHADER
			mat.set_shader_parameter("wear", WEAR)
			mat.set_shader_parameter("pivot", Vector3.ZERO if wheel else part.position)
			mat.set_shader_parameter("wheel", wheel)
			mat.set_shader_parameter("canvas", base.resource_name == CANVAS)
			mat.set_shader_parameter("roughness", base.roughness)
			mat.set_shader_parameter("metallic", base.metallic)
			part.set_surface_override_material(i, mat)
