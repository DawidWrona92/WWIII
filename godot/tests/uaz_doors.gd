extends SceneTree
## Inspect the imported geometry at both front door openings, without a display.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failures += 1


func _blocked(model: Node3D, sign_x: int, y: float, z: float) -> bool:
	# Probe the door thickness only, stopping before the seats.
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if part.name == "DoorMark":
			continue
		var local := part.global_transform.affine_inverse()
		var start := local * Vector3(sign_x * 1.05, y, z)
		var end := local * Vector3(sign_x * 0.695, y, z)
		var faces := part.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			if Geometry3D.segment_intersects_triangle(start, end, faces[i], faces[i + 1], faces[i + 2]) != null:
				return true
	return false


func _run() -> void:
	var model := (load("res://assets/out/vehicles/su_uaz.glb") as PackedScene).instantiate() as Node3D
	root.add_child(model)
	Finish.apply(model, "su_uaz")
	Finish.apply(model, "su_uaz")
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	_check(player != null and player.has_animation("drive"), "Missing drive animation")
	var marked := OS.get_cmdline_user_args().has("--uaz-sa")
	var mark := model.find_child("DoorMark", true, false) as MeshInstance3D
	_check((mark != null) == marked, "Unexpected marking state")
	for side in ["l", "r"]:
		var door := model.find_child("door_front_" + side, true, false) as MeshInstance3D
		if not door:
			_check(false, "Missing door " + side)
			continue
		var pane := false
		var wear := false
		for i in door.mesh.get_surface_count():
			var paint := door.get_active_material(i) as ShaderMaterial
			if paint and paint.shader == Finish.SHADER:
				wear = door.get_instance_shader_parameter("pivot") == door.position
			var base := door.get_active_material(i) as StandardMaterial3D
			if base and base.resource_name == "glass":
				pane = base.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
		_check(wear, "Missing local finish " + side)
		_check(pane, "Missing transparent pane " + side)
		var sign_x := 1 if side == "l" else -1
		var pivot := door.global_position
		var start := mark.global_position if mark else Vector3.ZERO
		for angle in [0, 45, 62]:
			door.rotation_degrees.y = -sign_x * angle
			_check(door.global_position.is_equal_approx(pivot), "Hinge drift " + side)
			if mark and side == "l":
				_check(mark.get_parent() == door, "Detached marking")
				_check(mark.global_position.is_equal_approx(pivot + (start - pivot).rotated(
					Vector3.UP, deg_to_rad(-float(angle)))), "Wrong marking rotation")
			for y in [0.75, 1.02, 1.43]:
				# Below the waist the rear edge of the door runs forward, over the sill.
				for z in ([0.02] if y < 0.9 else [-0.10, 0.02]):
					_check(_blocked(model, sign_x, y, z) == (angle == 0),
						"Door %s, angle %s, y %s, z %s" % [side, angle, y, z])
		door.rotation.y = 0
	model.queue_free()
	print("UAZ doors: marked=", marked, " failures=", failures)
	quit(1 if failures else 0)
