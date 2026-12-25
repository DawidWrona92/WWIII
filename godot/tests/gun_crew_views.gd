extends SceneTree
## Obsługa działa w kolejnych sekundach ładowania, na płaskim terenie:
## GUN=us_art WHEN="0.2,2,6" CAM="x,y,z" OUT=katalog [SPEED=4] [LOST=1,3] [MARCH=1]
const Unit := preload("res://godot/scripts/match/UnitView.gd")


class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float:
		return 0.0
	func normal_at(_x: float, _z: float) -> Vector3:
		return Vector3.UP


func _initialize() -> void:
	run.call_deferred()


func _env(key: String, other: String) -> String:
	return OS.get_environment(key) if OS.has_environment(key) else other


func run() -> void:
	var gun := _env("GUN", "us_art")
	var out := _env("OUT", "user://")
	root.size = Vector2i(1100, 700)
	var world := Node3D.new()
	root.add_child(world)
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color(0.72, 0.78, 0.84)
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.environment.ambient_light_color = Color(0.8, 0.84, 0.9)
	sky.environment.ambient_light_energy = 0.6
	world.add_child(sky)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-46, 150, 0)
	sun.shadow_enabled = true
	sun.light_energy = 1.4
	world.add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(90, 90)
	floor_mesh.mesh = plane
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(0.40, 0.42, 0.32)
	floor_mesh.material_override = soil
	world.add_child(floor_mesh)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.current = true
	camera.fov = 38
	var from := _env("CAM", "-5.5,2.6,-6.0").split_floats(",")
	camera.position = Vector3(from[0], from[1], from[2])
	camera.look_at(Vector3(0, 0.8, -1.4))
	var cycle := 10.0 if gun == "vdv_zu" else 20.0
	var view := Unit.new()
	world.add_child(view)
	view.setup({"id": "u:1", "type": gun, "kind": "towed", "side": "US", "name": gun, "cooldownTotal": cycle, "cooldownUntil": 0.0},
		{"id": gun, "glb": "assets/out/vehicles/%s.glb" % gun, "assetCategory": "vehicle"}, Flat.new())
	var speed := float(_env("SPEED", "1"))
	view.set_game_speed(speed)
	for extra: Node in view.find_children("*", "Sprite3D", true, false) + view.find_children("*", "Label3D", true, false):
		extra.visible = false
	var target := Vector3(300, 0, 900) if gun != "vdv_zu" else Vector3(120, 160, 400)
	var clock := 0.0
	var fired_at := -1.0
	var shots := 0
	var from_shot := int(_env("SHOT", "2"))
	var wanted := Array(_env("WHEN", "0.2,2,6,9.5,11,15,19").split(","))
	var march := OS.has_environment("MARCH")
	root.disable_3d = true
	while not wanted.is_empty():
		view.sim_second = floorf(clock)
		if march:
			view.pose_moving(Vector3(0, 0, 0), Vector3(0, 0, 1), 1.0, false)
		else:
			view.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), [])
			view.set_combat_target(target)
			view.set_game_speed(speed if shots >= from_shot else 6.0)
			if clock >= 2.0 + shots * cycle:
				view.sim_second = 2.0 + shots * cycle
				view.unit.cooldownUntil = view.sim_second + cycle
				view.shoot(0, target)
				fired_at = clock
				shots += 1
				if shots == 1 and OS.has_environment("LOST"):
					for lost in OS.get_environment("LOST").split(","):
						view.fell(int(lost), "death")
		await process_frame
		if OS.has_environment("TRACE") and Engine.get_process_frames() % 20 == 0:
			printerr("klatka %d zegar %.1f %d ms" % [Engine.get_process_frames(), clock, Time.get_ticks_msec()])
		clock += view.game_speed / 30.0
		var since := clock - fired_at if not march else clock
		if (shots >= from_shot or march) and since >= float(wanted[0]):
			printerr("%.1f s po strzale, %d ms" % [since, Time.get_ticks_msec()])
			root.disable_3d = false
			var hold := view.game_speed as float
			view.set_game_speed(0.0)
			for i in 3:
				await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s_%s.png" % [out, gun, wanted.pop_front()])
			view.set_game_speed(hold)
			root.disable_3d = true
	root.disable_3d = false
	print("koniec")
	quit()
