extends SceneTree
## Fixed Waldpass cameras for comparisons between revisions. Run from the project root.
const SHOTS := {
	"village": [Vector2(985, 645), 420.0, -0.41, 0.83, 5.0],
	"forest": [Vector2(1212, 588), 62.0, -0.55, 0.44, 1.5],
	"squad": [Vector2(1454, 824), 15.0, -0.42, 0.36, 0.95],
}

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
			scene._seat_rigid(unit.node, Vector2(1458, 823))
	for layer in scene.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	for label in scene.find_children("*", "Label3D", true, false):
		label.visible = false
	for player in scene.find_children("*", "AnimationPlayer", true, false):
		player.pause()
	var report := {}
	if root.get_node("GameShell").graphics.show_stats:
		root.get_node("GameShell").graphics.stats_layer.visible = false
	for key in SHOTS:
		var shot: Array = SHOTS[key]
		var point: Vector2 = shot[0]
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
			for frame in 4:
				await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			if image.save_png(output.path_join(key + ".png")) != OK:
				quit(4)
				return
	var file := FileAccess.open(output.path_join("cameras.json"), FileAccess.WRITE)
	if not file:
		quit(5)
		return
	file.store_line(JSON.stringify(report, "\t"))
	file.close()
	print("Waldpass frames: ", report.keys())
	quit()
