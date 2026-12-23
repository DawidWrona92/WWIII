extends SceneTree
## Exercise the same preset changes, mesh and world snapping as Waldpass, without a GPU.
const Grass := preload("res://godot/waldpass/grass_field.gd")
const Terrain := preload("res://godot/waldpass/terrain_mesh.gd")

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var land := Terrain.new({"columns": 2, "rows": 2, "cell": 4.0},
		PackedFloat32Array([0.0, 1.0, 2.0, 4.0]))
	var field := Grass.new()
	field.setup(land, null, null, null)
	root.add_child(field)
	var patch := field.multimesh
	var settings: Node = root.get_node("GameShell").graphics
	var failed := false
	for preset in [0, 1, 2, 3, 1]:
		settings.set_preset(preset, false)
		var count := patch.mesh.get_faces().size() / 3
		var total := patch.instance_count * count
		print("preset ", preset, ": ", patch.instance_count, " tufts, ", total, " triangles")
		if count != Grass.CARDS[mini(preset, 2)] * 2 or field.multimesh != patch:
			failed = true
		var drawn := patch.visible_instance_count
		if drawn != (field._base_instance_count if preset == 0 else patch.instance_count) or total > 420000:
			failed = true
	var positions := {}
	# Headless Godot does not retain MultiMesh transforms. Check the actual input buffer.
	var offsets := Grass._patch_offsets(Grass.RADIUS_M)
	if offsets.size() != field._base_instance_count:
		failed = true
	for p in offsets:
		positions[Vector2i(roundi(p.x / Grass.CELL_M - 0.5), roundi(p.z / Grass.CELL_M - 0.5))] = true
		if p.length() > Grass.RADIUS_M:
			failed = true
	for x in range(-56, 56):
		for z in range(-56, 56):
			if Vector2(x + 0.5, z + 0.5).length() * Grass.CELL_M <= 102.0 and not positions.has(Vector2i(x, z)):
				failed = true
	field.update_center(Vector3(2, 0, 2), 15)
	var snapped := field.position
	field.update_center(Vector3(3, 0, 3), 15)
	if not field.visible or field.position != snapped or not is_equal_approx(snapped.y, land.height_at(snapped.x, snapped.z)):
		failed = true
	# Check both directions without changing the snapped centre. At high zoom
	# even a stationary camera must stop drawing the patch and restore it on return.
	var previous := 1.0
	for distance in range(160, 322):
		field.update_center(Vector3.ZERO, distance)
		var factor: float = field._zoom_scale
		if field.visible != (distance < 320) or factor < 0.0 or factor > previous or previous - factor > 0.01:
			push_error("Grass discontinuity at %d m" % distance)
			failed = true
		previous = factor
	for distance in [420, 320, 319, 240, 160, 32]:
		field.update_center(Vector3.ZERO, distance)
		var factor: float = field.shader_material.get_shader_parameter("zoom_scale")
		if not is_equal_approx(factor, 1.0 - smoothstep(160.0, 320.0, distance)) or field.visible != (distance < 320):
			push_error("Grass not restored at %d m" % distance)
			failed = true
	field.queue_free()
	quit(1 if failed else 0)
