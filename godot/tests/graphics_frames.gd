extends SceneTree
## Fixed Waldpass cameras for comparisons between revisions. Run from the project root.
const SHOTS := {
	"village": [Vector2(937, 758), 420.0, -0.41, 0.83, 5.0],
	"forest": [Vector2(1086, 934), 62.0, -0.55, 0.44, 1.5],
	"squad": [Vector2(1214, 783), 15.0, -0.42, 0.36, 0.95],
}

# The same sweep can be played continuously or sampled at the LOD boundaries.
const DISTANCES := [32, 60, 90, 120, 160, 200, 240, 280, 300, 319, 320, 321, 360, 420]


func _zoom_shots(play: bool) -> Dictionary:
	var shots := {}
	var distances := range(32, 421, 2) if play else DISTANCES
	for distance in distances:
		var t := smoothstep(32.0, 420.0, float(distance))
		var point := Vector2(960, 800).lerp(SHOTS.village[0], t)
		shots["zoom_%03d" % distance] = [point, float(distance), -0.41, lerpf(0.39, 0.83, t), lerpf(1.5, 5.0, t)]
	return shots


## The first house of a kind, seen a little from the side of its front.
func _house_shot(world: Node3D, kit: String, distance: float, pitch: float) -> Array:
	var house: Dictionary = world.manifest.buildings.filter(func(b): return b.kit == kit)[0]
	return [Vector2(house.at[0], house.at[2]), distance, deg_to_rad(house.yaw) + 0.45, pitch, 3.9]


## The ground just north of a cottage: the sun stands in the south.
func _shade(world: Node3D) -> Vector2:
	var house: Dictionary = world.manifest.buildings.filter(func(b): return b.kit == "cottage")[0]
	return Vector2(house.at[0], house.at[2] - house.depth / 2.0 - 3.0)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var index := args.find("--frames")
	if index < 0 or index + 1 >= args.size():
		printerr("Expected --frames OUTPUT_DIRECTORY")
		quit(2)
		return
	var output := args[index + 1]
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		quit(2)
		return
	var scene := load("res://godot/scenes/Poligon.tscn").instantiate() as Node3D
	root.add_child(scene)
	var world: Node3D = scene.map
	world.set_process(false)
	# Isolate one group on the test range and settle the truck on the same meadow.
	for unit in scene.units:
		unit.node.visible = unit.id in ["us_rifle", "us_m35"]
		if unit.id == "us_m35":
			scene._seat_rigid(unit.node, Vector2(1218, 782))
	for layer in scene.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	for label in scene.find_children("*", "Label3D", true, false):
		label.visible = false
	for player in scene.find_children("*", "AnimationPlayer", true, false):
		player.pause()
	var report := {}
	if root.get_node("GameShell").graphics.show_stats:
		root.get_node("GameShell").graphics.stats_layer.visible = false
	var play := args.has("--zoom-play")
	var zoom := args.has("--zoom") or play
	var shots := _zoom_shots(play) if zoom else SHOTS
	if args.has("--meadow"):
		shots = {
			"field": [Vector2(1240, 760), 22.0, -0.25, 0.53, 0.6],
			"overhead": [Vector2(1240, 760), 185.0, -0.25, 1.15, 1.5],
			"forest": SHOTS.forest,
		}
	if args.has("--shoulder"):
		var route: Dictionary = world.manifest.routes.filter(func(r): return r.surface == "road")[1]
		var turn: Array = route.points[route.points.size() / 2]
		var bend := Vector2(turn[0], turn[2])
		shots = {
			"bend": [bend, 14.0, -0.75, 0.39, 0.4],
			"bend_above": [bend, 74.0, -0.75, 1.10, 0.8],
			"forest": SHOTS.forest,
		}
	if args.has("--houses"):
		shots = {
			"cottage": _house_shot(world, "cottage", 19.0, 0.34),
			"farm": _house_shot(world, "farm", 24.0, 0.38),
			"roofs": _house_shot(world, "cottage", 42.0, 0.85),
		}
	if args.has("--lighting"):
		# Place the group in the shadow behind a cottage.
		var shade := _shade(world)
		for unit in scene.units:
			if unit.id == "us_rifle":
				unit.node.position = Vector3(shade.x, world.terrain.height_at(shade.x, shade.y), shade.y)
				for member: Node3D in unit.node.member_nodes:
					scene._seat_soldier(member)
		shots = {
			"shade": [shade, 8.5, 0.21, 0.23, 1.0],
			"cottage": _house_shot(world, "cottage", 19.0, 0.34),
			"forest": SHOTS.forest,
		}
	var truck: Node3D
	if args.has("--truck"):
		for unit in scene.units:
			unit.node.visible = unit.id == "us_m35"
			if unit.node.visible:
				truck = unit.node
		if not truck:
			printerr("Missing truck on test range")
			quit(3)
			return
		var surfaces := 0
		for part: MeshInstance3D in truck.find_children("*", "MeshInstance3D", true, false):
			surfaces += part.mesh.get_surface_count()
		print("Truck surfaces: ", surfaces)
		shots = {
			"truck_sun": [Vector2(1218, 782), 8.6, -0.85, 0.30, 1.4],
			"truck_shade": [_shade(world), 8.6, -0.85, 0.30, 1.4],
			"truck_rts": [Vector2(1218, 782), 29.0, -0.85, 0.74, 1.4],
		}
	if args.has("--bmd"):
		for unit in scene.units:
			unit.node.visible = unit.id == "su_bmd1"
			if unit.node.visible:
				truck = unit.node
		if not truck:
			printerr("Missing su_bmd1 on test range")
			quit(3)
			return
		var bmd_surfaces := 0
		for part: MeshInstance3D in truck.find_children("*", "MeshInstance3D", true, false):
			bmd_surfaces += part.mesh.get_surface_count()
		print("BMD-1 surfaces: ", bmd_surfaces)
		shots = {
			"bmd_sun": [Vector2(1218, 782), 7.6, -0.85, 0.34, 1.0],
			"bmd_shade": [_shade(world), 7.6, -0.85, 0.34, 1.0],
			"bmd_rts": [Vector2(1218, 782), 29.0, -0.85, 0.74, 1.0],
			"bmd_rear": [Vector2(1218, 782), 7.4, 2.35, 0.36, 1.0],
		}
	var shadows := args.has("--shadow-test")
	if shadows:
		if zoom or DisplayServer.get_name() == "headless":
			printerr("Shadow test requires a display and fixed cameras")
			quit(2)
			return
		shots = {
			"forest": SHOTS.forest,
			"transition": [SHOTS.forest[0], 82.5, -0.55, 0.48, 1.5],
			"middle": [SHOTS.forest[0], 100.0, -0.55, 0.52, 1.5],
			"ridge": [SHOTS.forest[0], 145.0, -0.55, 0.60, 1.5],
		}
	var metrics := {}
	for key in shots:
		var shot: Array = shots[key]
		var point: Vector2 = shot[0]
		if truck:
			scene._seat_rigid(truck, point)
		world.focus = Vector3(point.x, world.terrain.height_at(point.x, point.y) + shot[4], point.y)
		world.distance = shot[1]
		world.heading = shot[2]
		world.pitch = shot[3]
		world._update_camera()
		var camera: Camera3D = world.camera
		var anchors := []
		for delta in [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN]:
			var p: Vector2 = point + delta * shot[1] * 0.15
			var ground := Vector3(p.x, world.terrain.height_at(p.x, p.y), p.y)
			var pixel := camera.unproject_position(ground)
			if not root.get_visible_rect().has_point(pixel) or camera.is_position_behind(ground):
				printerr("Anchor outside frame ", key)
				quit(3)
				return
			anchors.append([pixel.x, pixel.y])
		report[key] = {"eye": camera.position, "focus": world.focus, "fov": camera.fov, "anchors_px": anchors}
		if DisplayServer.get_name() != "headless":
			if args.has("--without-grass"):
				world.grass_field.visible = false
			if shadows:
				var sun := world.sun as DirectionalLight3D
				for frame in 2:
					await RenderingServer.frame_post_draw
				if not sun.shadow_enabled:
					quit(6)
					return
				var preset_range := sun.directional_shadow_max_distance
				report[key]["preset_range"] = preset_range
				for variant in ["preset", "220", "190", "160", "0"]:
					var reach := preset_range if variant == "preset" else float(variant)
					var tag := "%s_%s" % [key, variant]
					sun.shadow_enabled = reach > 0
					if sun.shadow_enabled:
						sun.directional_shadow_max_distance = reach
					for frame in 2:
						await RenderingServer.frame_post_draw
					metrics[tag] = {
						"primitives": root.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
					}
					print(tag, " ", metrics[tag])
					if root.get_texture().get_image().save_png(output.path_join(tag + ".png")) != OK:
						quit(4)
						return
				sun.shadow_enabled = true
				sun.directional_shadow_max_distance = preset_range
				continue
			if play:
				await RenderingServer.frame_post_draw
				continue
			for frame in (2 if zoom else 4):
				await RenderingServer.frame_post_draw
			if zoom:
				metrics[key] = {
					"grass": world.grass_field.visible,
					"calls": root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
					"primitives": root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
				}
			var image := root.get_texture().get_image()
			if image.save_png(output.path_join(key + ".png")) != OK:
				quit(4)
				return
	if not metrics.is_empty():
		var stats := FileAccess.open(output.path_join("render.json"), FileAccess.WRITE)
		if not stats:
			quit(5)
			return
		stats.store_line(JSON.stringify(metrics, "\t"))
		stats.close()
	var file := FileAccess.open(output.path_join("cameras.json"), FileAccess.WRITE)
	if not file:
		quit(5)
		return
	file.store_line(JSON.stringify(report, "\t"))
	file.close()
	print("Waldpass frames: ", report.keys())
	quit()
