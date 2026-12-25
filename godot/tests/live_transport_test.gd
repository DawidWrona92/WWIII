extends SceneTree
## Transport w prawdziwej rozgrywce ze swobodnym ruchem: zespół wsiada do ciężarówki, jedzie i wysiada na miejscu, a nie w bazie.
## godot --headless --path . --fixed-fps 30 --script godot/tests/live_transport_test.gd -- --side US|VDV

var game: Node
var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(what: String, ok: bool) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok:
		failed += 1


func _until(seconds: float, done: Callable) -> bool:
	for frame in int(seconds * 30.0):
		await process_frame
		if done.call():
			return true
	return false


func _own(types: Array) -> String:
	for id: String in game.units:
		var unit: Dictionary = game.units[id].data
		if unit.side == game.session.side and unit.type in types and unit.phase == "stationary":
			return id
	return ""


func _run() -> void:
	game = load("res://godot/scenes/Match.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	for frame in 5:
		await process_frame
	game._set_speed(1)
	var truck := _own(["us_m35", "su_gaz"])
	var team := _own(["us_dragon", "vdv_mg"])
	_check("ciężarówka i zespół z ciężką bronią na starcie", truck != "" and team != "")
	if failed == 0:
		game._select([team])
		game._command_board(game.units[truck].data)
		_check("zespół wsiada", await _until(90.0, func(): return game.units[truck].data.get("passengers", []).has(team)))
		var start := _at(truck)
		var goal: Dictionary = {}
		for site: Dictionary in game.sites.values():
			var far := Vector2(site.x, site.y).distance_to(start)
			if far > 120.0 and (goal.is_empty() or far < Vector2(goal.x, goal.y).distance_to(start)):
				goal = site
		game._select([truck])
		game._command_unload_at(game._ground(goal.x, goal.y, 0.0))
		await _until(5.0, func(): return false)
		_check("w drodze nikt nie wysiada", game.units[truck].data.get("passengers", []).has(team) and _at(truck).distance_to(start) > 10.0)
		_check("wysiadka u celu", await _until(150.0, func(): return game.units[truck].data.get("passengers", []).is_empty()) and _at(truck).distance_to(start) > 100.0)
		await _until(8.0, func(): return false)
		var gap := _at(team).distance_to(_at(truck))
		_check("zespół stoi obok pojazdu, nie w nim (%.1f m)" % gap, gap > 6.0 and gap < 25.0)
	print("live_transport_test: %s" % ("OK" if failed == 0 else "%d FAIL" % failed))
	quit(1 if failed > 0 else 0)


func _at(id: String) -> Vector2:
	return Vector2(float(game.units[id].data.x), float(game.units[id].data.y))
