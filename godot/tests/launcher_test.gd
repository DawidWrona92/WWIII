extends "res://godot/tests/soldier_life_test.gd"
## Ciężki strzał drużyny oddaje człowiek z granatnikiem, resztę karabiny; po jego śmierci broń bierze kolega.
## godot --headless --path . --fixed-fps 30 --script godot/tests/launcher_test.gd

const CASES := {"vdv_rifle": "rpg16", "us_dragon": "m47_dragon", "us_aa": "fim92_stinger", "vdv_aa": "strela3_9k34", "us_rifle": "m16a1_m203"}


func _run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(0, 4, 12)
	for type: String in CASES:
		await _launcher(type, CASES[type])
	print("launcher_test: %s" % ("OK" if failed == 0 and checked == 15 else "%d błędów, %d z 15 sprawdzeń" % [failed, checked]))
	quit(0 if failed == 0 and checked == 15 else 1)


func _weapon(view: Node3D, i: int) -> String:
	return String(view.squad.member_nodes[i].get_meta("weapon", ""))


func _launcher(type: String, weapon: String) -> void:
	var view := _squad(type)
	await _wait(view, 2.0)
	var man: int = view._launcher()
	_check(type + ": ktoś niesie " + weapon, man >= 0 and _weapon(view, man) == weapon)
	if man < 0:
		return
	view.member_busy.clear()
	var muzzles: Array = view.shoot(3, Vector3(0, 0, 200), true)
	var near: float = muzzles[0].distance_to(view.squad.member_nodes[man].global_position)
	_check(type + ": rakieta wylatuje od niego", muzzles.size() == 1 and near < 1.6 and view.member_busy.keys() == [man])
	if weapon == "m16a1_m203":
		return
	view.member_busy.clear()
	view.shoot(3, Vector3(0, 0, 200))
	_check(type + ": zwykłą salwę strzelają karabiny", not view.member_busy.is_empty() and not view.member_busy.has(man))
	if type == "vdv_rifle":
		view.fell(man, "death")
		await _wait(view, 1.0)
		var next: int = view._launcher()
		_check(type + ": broń bierze kolega", next >= 0 and next != man and _weapon(view, next) == weapon)
	view.queue_free()
