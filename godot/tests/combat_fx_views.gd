extends SceneTree
## Kadry efektów walki na Waldpass: ten sam grunt i światło co w meczu, bez symulacji.
## godot --path . --fixed-fps 15 -s godot/tests/combat_fx_views.gd -- --graphics wysokie --frames KATALOG [--views blast,wreck]
const DT := 1.0 / 15.0
## [odległość kamery, pochylenie, sekundy do zdjęć]
const VIEWS := {
	"blast": [60.0, 0.45, [0.1, 0.4, 1.2, 3.0]],
	"fight": [120.0, 0.50, [0.5, 1.3]],
	"wreck": [70.0, 0.42, [0.33, 7.0]],
	"screen": [200.0, 0.55, [6.0, 16.0]],
	"dust": [55.0, 0.40, [2.5]],
	"far": [420.0, 0.62, [6.0]],
}
const SPOT := Vector2(1790, 780)
var world: Node3D
var battle: Node3D


func _initialize() -> void:
	_run.call_deferred()


func _at(x: float, z: float, lift := 0.0) -> Vector3:
	return Vector3(SPOT.x + x, world.terrain.height_at(SPOT.x + x, SPOT.y + z) + lift, SPOT.y + z)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var output := args[args.find("--frames") + 1]
	DirAccess.make_dir_recursive_absolute(output)
	var at := args.find("--views")
	var chosen := args[at + 1].split(",") if at >= 0 else PackedStringArray(VIEWS.keys())
	world = load("res://godot/waldpass/waldpass.tscn").instantiate()
	root.add_child(world)
	world.set_process(false)
	world.overlay.visible = false
	for layer in world.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	for key in chosen:
		battle = (load("res://godot/scripts/match/BattleFx.gd") as GDScript).new()
		root.add_child(battle)
		battle.setup(world)
		seed(1985)
		var view: Array = VIEWS[key]
		world.focus = _at(0, 0, 2.0)
		world.distance = view[0]
		world.pitch = view[1]
		world.heading = 0.35
		world._update_camera()
		world.visible = false
		for frame in 4:
			await process_frame
		_stage(key)
		var clock := 0.0
		for shot: float in view[2]:
			while clock < shot:
				clock += DT
				if key == "dust":
					_drive(clock)
				battle.tick(DT, {})
				await process_frame
			world.visible = true       # klatki pośrednie bez terenu, żeby programowy render nadążał
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			print(key, " ", shot, " calls ", root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
			root.get_texture().get_image().save_png(output.path_join("%s-%04.1f.png" % [key, shot]))
			world.visible = false
		battle.queue_free()
		await process_frame
	quit()


func _wreck(x: float, z: float) -> void:
	var model := (load("res://assets/out/vehicles/su_bmd1.glb") as PackedScene).instantiate() as Node3D
	battle.add_child(model)
	model.global_position = _at(x, z)
	battle.wrecked(model)


func _drive(clock: float) -> void:
	for lane in 2:
		var spot := _at(-14.0 + clock * 11.0, -4.0 + lane * 9.0)
		for wheel in [-1.2, 1.2]:
			battle.fx.puff(spot + Vector3(-3.0, 0.35, wheel), Vector3(2.0, 1.0, wheel * 0.3), Color(battle.SURFACES["dirt_track"][0].lightened(0.22), 0.5 if lane else 0.2), 0.45, 5.0, 3.5, battle.COMBAT_FX.DUST)


func _stage(key: String) -> void:
	match key:
		"blast":
			battle.fx.explosion(_at(-14, 0), 0.8)
			battle.fx.explosion(_at(-2, 0), 1.7)
			battle.fx.explosion(_at(14, 0), 3.0)
		"fight", "far":
			for side in 2:
				for man in 4:
					var from := _at(-45.0 + man * 4.0, 18.0 - side * 30.0 + man * 2.0, 1.2)
					battle.fire("mg" if man == 0 else "rifle", "US" if side else "VDV", [from], _at(45, 6.0 - side * 22.0, 1.0), false, {})
			battle.fire("atgm", "US", [_at(-50, 4, 1.4)], _at(52, 4, 1.4), true, {"kind": "vehicle"})
			battle.fire("gun", "VDV", [_at(48, -12, 2.0)], _at(-30, -16, 0.0), false, {})
			battle.fire("autocannon", "VDV", [_at(50, 14, 2.0)], _at(-38, 12, 0.0), false, {})
			battle.fire("mortar", "US", [_at(-60, 24, 1.0)], _at(30, -20, 0.0), false, {})
			if key == "far":
				_wreck(60, -40)
				_wreck(95, 10)
				battle.sync_screens([{"x": SPOT.x - 90, "y": SPOT.y - 60, "radiusM": 60}])
		"wreck":
			_wreck(0, 0)
		"screen":
			battle.sync_screens([{"x": SPOT.x + 10, "y": SPOT.y - 20, "radiusM": 60}, {"x": SPOT.x - 45, "y": SPOT.y + 25, "radiusM": 35}])
