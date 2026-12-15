extends RefCounted
## Optional Soviet Army motif from the reference photo. Unit attribution unverified.
const MARK := preload("res://godot/materials/uaz_sa.svg")


static func apply(model: Node3D, id: String) -> void:
	if id != "su_uaz" or not OS.get_cmdline_user_args().has("--uaz-sa"):
		return
	var door := model.find_child("door_front_l", true, false) as Node3D
	if not door or door.has_node("DoorMark"):
		return
	var paint := StandardMaterial3D.new()
	paint.albedo_texture = MARK
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	paint.roughness = 0.83
	var quad := QuadMesh.new()
	quad.size = Vector2(0.255, 0.255)
	quad.material = paint
	var mark := MeshInstance3D.new()
	mark.name = "DoorMark"
	mark.mesh = quad
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.rotation.y = PI / 2
	mark.position = door.transform.affine_inverse() * Vector3(0.893, 0.833, 0.105)
	door.add_child(mark)
