extends SceneTree
## Kadry taktyczne Waldpass do porównań z ujęciami referencyjnymi: niska kamera RTS, skosy i plan strategiczny.
## godot --path . -s godot/tests/tactical_views.gd -- --graphics wysokie --frames KATALOG [--views valley,fields]
## Zapisuje PNG każdego kadru oraz render.json z liczbą wywołań rysowania i prymitywów.
const VIEWS := {                       # środek kadru, odległość, obrót, pochylenie, wysokość nad gruntem
	"valley": [Vector2(1000, 700), 620.0, 0.21, 0.42, 5.0],
	"horizon": [Vector2(938, 736), 330.0, -0.75, 0.24, 8.0],
	"fields": [Vector2(1230, 740), 260.0, -0.41, 0.55, 4.0],
	"village": [Vector2(938, 736), 420.0, -0.41, 0.83, 5.0],
	"street": [Vector2(965, 745), 95.0, -0.55, 0.52, 2.0],
	"barrage": [Vector2(998, 796), 85.0, -0.35, 0.60, 2.0],
	"struck": [Vector2(1000, 800), 38.0, -0.2, 0.45, 1.5],
	"lake": [Vector2(972, 605), 170.0, 0.5, 0.36, 3.0],
	"shore": [Vector2(937, 625), 42.0, 0.7, 0.36, 0.5],
	"stream": [Vector2(737, 700), 24.0, 0.9, 0.48, 0.5],
	"boulder": [Vector2(737, 761), 15.0, -2.3, 0.45, 1.0],
	"sward": [Vector2(905, 640), 14.0, 0.7, 0.36, 0.5],
	"track": [Vector2(1075, 690), 110.0, -0.5, 0.42, 2.0],
	"grain": [Vector2(1165, 700), 60.0, -0.5, 0.42, 2.0],
	"yard": [Vector2(1002, 730), 38.0, 0.35, 0.42, 1.5],
	"forest": [Vector2(1040, 905), 85.0, 2.2, 0.42, 3.0],
	"thicket": [Vector2(1590, 330), 34.0, 0.6, 0.62, 1.0],
	"wood": [Vector2(1540, 276), 70.0, 0.6, 0.50, 3.0],
	"wall": [Vector2(1220, 828), 12.0, 5.3, 0.42, 0.6],
	"meadow": [Vector2(1268, 765), 26.0, -0.25, 0.53, 0.6],
	"cliff": [Vector2(950, 262), 95.0, 0.25, 0.10, 14.0],
	"cliffs": [Vector2(950, 330), 420.0, 0.25, 0.30, 40.0],
	"strategic": [Vector2(1000, 650), 1500.0, 0.0, 0.80, 0.0],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var at := args.find("--frames")
	if at < 0 or at + 1 >= args.size() or DisplayServer.get_name() == "headless":
		printerr("Expected --frames OUTPUT_DIRECTORY and a display")
		quit(2)
		return
	var output := args[at + 1]
	DirAccess.make_dir_recursive_absolute(output)
	var chosen := PackedStringArray(VIEWS.keys())
	at = args.find("--views")
	if at >= 0 and at + 1 < args.size():
		chosen = args[at + 1].split(",", false)
	var world := load("res://godot/waldpass/waldpass.tscn").instantiate() as Node3D
	root.add_child(world)
	world.set_process(false)
	world.overlay.visible = false
	for layer in world.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var report := {}
	for key in chosen:
		var view: Array = VIEWS[key]
		var point: Vector2 = view[0]
		world.focus = Vector3(point.x, world.terrain.height_at(point.x, point.y) + view[4], point.y)
		world.distance = view[1]
		world.heading = view[2]
		world.pitch = view[3]
		world._update_camera()
		for frame in 4:
			await RenderingServer.frame_post_draw
		report[key] = {
			"calls": root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			"primitives": root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
			"shadow_calls": root.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
			"shadow_primitives": root.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
		}
		print(key, " ", report[key])
		if root.get_texture().get_image().save_png(output.path_join(key + ".png")) != OK:
			quit(4)
			return
	var file := FileAccess.open(output.path_join("render.json"), FileAccess.WRITE)
	file.store_line(JSON.stringify(report, "\t"))
	file.close()
	quit()
