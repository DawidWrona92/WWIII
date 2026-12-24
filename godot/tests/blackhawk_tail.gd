extends SceneTree
## Exercise the same inclined rotor as the transport in Match.
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failures += 1


# In rotor coordinates each blade sweeps a disk about X. Reject any fixed
# triangle whose bounds touch that disk, allowing for the blade root plates.
func _clearance(hull: MeshInstance3D, rotor: MeshInstance3D) -> bool:
	var local := rotor.global_transform.affine_inverse() * hull.global_transform
	var radius := 0.0
	for v in rotor.mesh.get_faces():
		radius = maxf(radius, Vector2(v.y, v.z).length())
		if Vector2(v.y, v.z).length() > .19 and (v.x < -.16 or v.x > .12):
			return false
	var faces := hull.mesh.get_faces()
	for i in range(0, faces.size(), 3):
		var bounds := AABB(local * faces[i], Vector3.ZERO)
		bounds = bounds.expand(local * faces[i+1]).expand(local * faces[i+2])
		if bounds.position.x > .12 or bounds.end.x < -.16:
			continue
		var nearest := Vector3.ZERO.clamp(bounds.position, bounds.end)
		if Vector2(nearest.y, nearest.z).length() > radius:
			continue
		# The bounds of a large sloping triangle are too coarse: sample its surface.
		for a in 13:
			for b in 13 - a:
				var p: Vector3 = local * (faces[i] + (faces[i+1] - faces[i]) * a / 12.0 + (faces[i+2] - faces[i]) * b / 12.0)
				if p.x > -.16 and p.x < .12 and Vector2(p.y, p.z).length() <= radius:
					print("hit ", local.affine_inverse() * p)
					return false
	return radius > 1.6


func _run() -> void:
	var view := preload("res://godot/scripts/match/UnitView.gd").new()
	root.add_child(view)
	view.set_process(false)
	view.setup({"id":"test", "type":"us_uh60", "side":"US", "phase":"flying", "kind":"air"},
		{"id":"us_uh60", "glb":"assets/out/air/us_uh60.glb", "assetCategory":"air"}, null)
	var rotor := view.rotor_tail
	var initial := rotor.transform
	var axis := initial.basis.x.normalized()
	_check(axis.y < -0.3 and initial.origin.x < 0, "Incorrect tail rotor side or cant")
	var hull := view.model.find_child("hull", true, false) as MeshInstance3D
	if not hull:
		push_error("Missing hull mesh")
		quit(1)
		return
	_check(_clearance(hull, rotor), "Obstructed blade sweep")
	var contact := [INF, INF, INF]
	for p in hull.mesh.get_faces():
		if p.z < -6.0 and p.z > -6.7:
			contact[2] = minf(contact[2], p.y)
		elif p.z > 2.3 and p.z < 2.7:
			var side := 0 if p.x < 0 else 1
			contact[side] = minf(contact[side], p.y)
	for height in contact:
		_check(absf(height) < .003, "Wheel off ground")
	var deviation := 0.0
	for i in 72:
		view._process(TAU / (72 * 48.0))
		deviation = maxf(deviation, axis.distance_to(rotor.basis.x))
		if i == 17:
			_check(initial.basis.y.dot(rotor.basis.y) < .01, "Rotor stalled")
	_check(deviation < .0001, "Tail rotor wobbles")
	_check(initial.origin == rotor.position, "Hub drift")
	_check(initial.basis.y.distance_to(rotor.basis.y) < .0001, "Incomplete revolution")
	view.set_game_speed(0)
	var paused := rotor.transform
	view._process(.5)
	_check(rotor.transform == paused, "Rotor moved on pause")
	print("Wheel heights ", contact, " axis deviation ", deviation, " failures ", failures)
	view.queue_free()
	quit(int(failures > 0))
