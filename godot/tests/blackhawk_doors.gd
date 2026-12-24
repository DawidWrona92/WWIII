extends SceneTree
## Inspect the imported geometry at both cabin door openings, without a display.
const Door := preload("res://godot/scripts/match/CabinDoor.gd")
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
		var local := part.global_transform.affine_inverse() * model.global_transform
		var start := local * Vector3(sign_x * 1.5, y, z)
		var end := local * Vector3(sign_x * 0.90, y, z)
		var faces := part.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			if Geometry3D.segment_intersects_triangle(start, end, faces[i], faces[i + 1], faces[i + 2]) != null:
				return true
	return false


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var id := "us_uh60_c2" if args.has("--c2") else "us_uh60"
	if args.has("--med"):
		id = "us_uh60_med"
	var view := preload("res://godot/scripts/match/UnitView.gd").new()
	root.add_child(view)
	view.set_process(false)
	view.setup({"id":"test", "type":id, "side":"US", "phase":"stationary", "kind":"air"},
		{"id":id, "glb":"assets/out/air/" + id + ".glb", "assetCategory":"air"}, null)
	var right := view.model.find_child("cabin_door_r", true, false) as Node3D
	var left := view.cabin_door
	if not right or not left:
		push_error("Missing cabin door")
		quit(1)
		return
	var rest := right.position
	for side in [-1, 1]:
		for y in [1.43, 2.1]:
			_check(_blocked(view.model, side, y, 0.62), "Gap in closed door")
	view.game_speed = 1.0
	view.set_boarding_status("BOARDING")
	view._process(Door.SECONDS / 2)
	_check(is_equal_approx(left.progress, 0.5), "Unexpected boarding speed")
	var halfway := left.leaf.position
	view.game_speed = 0.0
	view._process(1.0)
	_check(left.leaf.position == halfway, "Moved during pause")
	view.game_speed = 1.0
	view.set_boarding_status("")
	view._process(Door.SECONDS)
	_check(left.leaf.position == left.closed, "Failed to close on cancellation")
	view.set_boarding_status("BOARDING")
	view._process(Door.SECONDS)
	_check(right.position == rest, "Opposite door moved")
	Door.new(right).seek(1)
	for side in [-1, 1]:
		for y in [1.43, 2.1]:
			for z in [0.62, 1.34, 2.1]:
				_check(not _blocked(view.model, side, y, z), "Obstructed opening")
	view.set_boarding_status("")
	view._process(Door.SECONDS / 2)
	_check(left.leaf.position.is_equal_approx(halfway), "Return path mismatch")
	view._process(Door.SECONDS)
	_check(left.leaf.position == left.closed, "Failed to close after boarding")
	view.queue_free()
	print(id, " door failures: ", failures)
	quit(int(failures > 0))
