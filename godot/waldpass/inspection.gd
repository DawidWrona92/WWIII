extends CharacterBody3D
## Ground-height review camera. The capsule only controls the inspector.

const EYE_M := 1.68
const HALF_HEIGHT := 0.9
const SPEED := 4.1
var active := false
var camera: Camera3D
var terrain: RefCounted
var yaw := 0.0
var tilt := -0.07


func _ready() -> void:
	collision_layer = 0
	collision_mask = 3
	floor_snap_length = 0.5
	floor_max_angle = deg_to_rad(43)
	var shape := CapsuleShape3D.new()
	shape.height = HALF_HEIGHT * 2.0
	shape.radius = 0.28
	var collider := CollisionShape3D.new()
	collider.shape = shape
	add_child(collider)
	set_physics_process(false)


func enter(view: Camera3D, landscape: RefCounted, start: Vector2, bearing: float, floor_height := NAN) -> void:
	camera = view
	terrain = landscape
	yaw = bearing
	tilt = -0.07
	if is_nan(floor_height):
		floor_height = terrain.height_at(start.x, start.y)
	position = Vector3(start.x, floor_height + HALF_HEIGHT + 0.1, start.y)
	velocity = Vector3.ZERO
	active = true
	camera.fov = 69
	camera.near = 0.10
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	set_physics_process(true)
	_update_view()


func leave() -> void:
	active = false
	camera.fov = 49
	camera.near = 0.45
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	set_physics_process(false)


func turn(mouse: InputEventMouseMotion) -> void:
	yaw -= mouse.relative.x * 0.0026
	tilt = clampf(tilt - mouse.relative.y * 0.0026, -1.35, 1.35)
	_update_view()


func _physics_process(delta: float) -> void:
	var direction := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	direction += Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var walk := Vector3(direction.x, 0, direction.y).limit_length().rotated(Vector3.UP, yaw) * SPEED
	velocity.x = walk.x
	velocity.z = walk.z
	velocity.y -= 9.81 * delta
	move_and_slide()
	position.x = clampf(position.x, 1, terrain.width - 1)
	position.z = clampf(position.z, 1, terrain.length - 1)
	_update_view()


func _update_view() -> void:
	camera.global_position = global_position + Vector3.UP * (EYE_M - HALF_HEIGHT)
	camera.rotation = Vector3(tilt, yaw, 0)


static func capture_tour(scene: Node3D, output: String, focus_only: bool, selection: String) -> void:
	if DisplayServer.get_name() == "headless":
		push_error("A display is required for the inspection tour")
		scene.get_tree().quit(2)
		return
	DirAccess.make_dir_recursive_absolute(output)
	var checkpoints: Array = []
	scene.camera.fov = 66
	scene.camera.near = 0.12
	for i in scene.manifest.buildings.size():
		if focus_only and i not in [0, 1, 11, 25]:
			continue
		var b: Dictionary = scene.manifest.buildings[i]
		var points: Array = b.access.points
		var from: Array = points[mini(points.size() - 1, 4)]
		var door: Array = b.access.door
		checkpoints.append({"file": "posesja-%02d" % (i + 1), "name": b.name, "x": from[0], "z": from[2],
			"target": Vector3(door[0], door[1] + 1.68, door[2]), "through": points.size()})
	if not focus_only:
		var lanes: Array = scene.manifest.get("propertyLanes", [])
		for i in lanes.size():
			var lane: Dictionary = lanes[i]
			var from: Array = lane.points[0]
			var next: Array = lane.points[mini(lane.points.size() - 1, 2)]
			checkpoints.append({"file": "ulica-%02d" % (i + 1), "name": lane.name, "x": from[0], "z": from[1],
				"target": Vector3(next[0], scene.terrain.height_at(next[0], next[1]) + EYE_M, next[1])})
		for sign: Array in scene.manifest.props:
			if sign[0] != "road_town":
				continue
			var target := Vector3(sign[1], sign[2] + 1.65, sign[3])
			var heading := deg_to_rad(float(sign[4]))
			var front := Vector3(sin(heading), 0, cos(heading))
			var approach := target + front * 22 + front.cross(Vector3.UP) * 5.5
			checkpoints.append({"file": "wjazd", "name": "Wjazd do Waldpass", "x": approach.x, "z": approach.z,
				"target": target - front * 8 + front.cross(Vector3.UP) * 2.5})
			break

		for group: Dictionary in scene.manifest.get("dressing", {}).values():
			for spot: Array in group.get("cases", []):
				checkpoints.append({"file": spot[0], "name": spot[1], "x": spot[2], "z": spot[3],
					"target": Vector3(spot[4], scene.terrain.height_at(spot[4], spot[5]) + EYE_M * 0.72, spot[5])})

		for spot: Array in scene.manifest.get("tactical", {}).get("views", []):
			# An optional seventh value lifts the camera for an RTS-height reading of the scene.
			var lift: float = spot[6] if spot.size() > 6 else EYE_M
			var aim_lift: float = 0.0 if spot.size() > 6 else EYE_M * 0.67
			checkpoints.append({"file": spot[0], "name": spot[1], "x": spot[2], "z": spot[3], "lift": lift,
				"target": Vector3(spot[4], scene.terrain.height_at(spot[4], spot[5]) + aim_lift, spot[5])})

	for spot in [
		["plac", "Plac przy kościele", 1011, 654, 1017, 621],
		["las", "Wnętrze lasu", 870, 1196, 840, 1200],
		["grzbiet", "Przejście na grani", 997, 196, 860, 411],
		["wschod", "Dojazd do magazynu", 1467, 956, 1504, 918]
	]:
		checkpoints.append({"file": spot[0], "name": spot[1], "x": spot[2], "z": spot[3],
			"target": Vector3(spot[4], scene.terrain.height_at(spot[4], spot[5]) + EYE_M, spot[5])})
	var report: Array = []
	var filters := selection.split(",", false)
	for filter in filters:
		if not checkpoints.any(func(item): return item.file == filter):
			push_error("Unknown inspection view: " + filter)
			scene.get_tree().quit(2)
			return
	for checkpoint: Dictionary in checkpoints:
		if not filters.is_empty() and not filters.has(checkpoint.file):
			continue
		var y: float = scene.terrain.height_at(checkpoint.x, checkpoint.z)
		var eye := Vector3(checkpoint.x, y + checkpoint.get("lift", EYE_M), checkpoint.z)
		scene.camera.global_position = eye
		var aim: Vector3 = checkpoint.target
		if eye.distance_to(aim) < 0.25:
			aim += Vector3.FORWARD
		scene.camera.look_at(aim, Vector3.UP)
		await RenderingServer.frame_post_draw
		var started := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		var elapsed := (Time.get_ticks_usec() - started) / 1000.0
		var image := scene.get_viewport().get_texture().get_image()
		if image == null or image.is_empty() or image.save_png(output.path_join(checkpoint.file + ".png")) != OK:
			push_error("Could not save " + checkpoint.file)
			scene.get_tree().quit(1)
			return
		report.append({"view": checkpoint.file, "name": checkpoint.name, "groundX": checkpoint.x,
			"groundZ": checkpoint.z, "eyeHeightM": EYE_M, "frameMs": elapsed,
			"primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)})
	var file := FileAccess.open(output.path_join("tour.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "\t"))
	scene.get_tree().quit()
