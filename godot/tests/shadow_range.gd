extends SceneTree
## Exercise real preset changes without loading the complete valley.
class LightingOnly extends "res://godot/waldpass/waldpass.gd":
	func _ready() -> void:
		set_process(false)
		distance = 62.0
		_build_lighting(false)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var graphics := root.get_node("GameShell/Graphics")
	graphics.set_preset(1, false)
	var world := LightingOnly.new()
	root.add_child(world)
	await process_frame
	await process_frame
	var sun := world.sun
	var passed := is_equal_approx(sun.directional_shadow_max_distance, 160.0)
	for preset in [0, 2, 3, 1]:
		graphics.set_preset(preset, false)
		passed = passed and sun.shadow_enabled == (preset != 0)
		if preset != 0:
			var expected := 160.0 if preset == 1 else 320.0
			passed = passed and is_equal_approx(sun.directional_shadow_max_distance, expected)
	var previous := 160.0
	for metres in range(24, 221):
		world.distance = metres
		world._update_shadow_range()
		var reach := sun.directional_shadow_max_distance
		passed = passed and reach >= previous and reach - previous < 2.6 and reach <= 220.0
		if metres >= 100:
			passed = passed and is_equal_approx(reach, 220.0)
		previous = reach
	passed = passed and is_equal_approx(previous, 220.0)
	print("Shadow range: ", "PASS" if passed else "FAIL")
	quit(0 if passed else 1)
