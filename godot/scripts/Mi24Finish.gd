extends RefCounted

static var paint: ShaderMaterial


static func apply(model: Node3D, id: String) -> void:
	if id != "su_mi24":
		return
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	if not hull:
		return
	for i in hull.mesh.get_surface_count():
		var base := hull.mesh.surface_get_material(i)
		if not base or base.resource_name != "alpen_mi24_skin" or hull.get_surface_override_material(i):
			continue
		if not paint:
			paint = ShaderMaterial.new()
			paint.shader = preload("res://godot/scripts/mi24_wear.gdshader")
			paint.set_shader_parameter("wear", preload("res://godot/materials/mi24_wear.png"))
		hull.set_surface_override_material(i, paint)
