extends SceneTree
## Obsługa działa zdąży z ładowaniem przed strzałem przy każdym tempie gry: nabój jest przy zamku, gdy ma być dosłany,
## a w chwili strzału zamek jest zamknięty, skrzynki założone i nikt nie trzyma amunicji.
## Uruchamiać ze stałym tempem klatek: --headless --fixed-fps 30 -s res://godot/tests/gun_crew_timing.gd
const Unit := preload("res://godot/scripts/match/UnitView.gd")


class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float:
		return 0.0


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var failed := 0
	for gun: String in ["us_art", "vdv_d30", "vdv_zu"]:
		for speed: float in [1.0, 4.0, 16.0]:
			failed += await _check(gun, speed)
	print("OBSŁUGA DZIAŁ: ", "OK" if failed == 0 else "%d BŁĘDÓW" % failed)
	quit(1 if failed else 0)


func _check(gun: String, speed: float) -> int:
	var cycle := 10.0 if gun == "vdv_zu" else 20.0
	var view := Unit.new()
	root.add_child(view)
	view.setup({"id": "u:1", "type": gun, "kind": "towed", "side": "US", "name": gun, "cooldownTotal": cycle, "cooldownUntil": 0.0},
		{"id": gun, "glb": "assets/out/vehicles/%s.glb" % gun, "assetCategory": "vehicle"}, Flat.new())
	view.set_game_speed(speed)
	var crew: GunCrew = view.crew
	var target := Vector3(300, 0, 900) if gun != "vdv_zu" else Vector3(120, 160, 400)
	var clock := 0.0
	var shots := 0
	var wrong: Array[String] = []
	var near := INF
	while shots < 4:
		view.sim_second = floorf(clock)
		view.pose_halted(Vector3.ZERO, Vector3(0, 0, 1), [])
		view.set_combat_target(target)
		if clock >= 2.0 + shots * cycle:
			if shots > 0:
				if crew.breech != null and absf(crew.breech.position.y) > 0.001:
					wrong.append("zamek otwarty przy strzale")
				for side: String in ["l", "r"]:
					if crew.boxes[side] != null and not crew.boxes[side].visible:
						wrong.append("brak skrzynki przy strzale")
				if crew.things.round.visible or (crew.things.has("charge") and crew.things.charge.visible):
					wrong.append("amunicja w rękach przy strzale")
				if near > 0.35:
					wrong.append("nabój nie doszedł do zamka: %.2f m" % near)
			near = INF
			view.sim_second = 2.0 + shots * cycle
			view.unit.cooldownUntil = view.sim_second + cycle
			view.shoot(0, target)
			shots += 1
		await process_frame
		clock += speed / 30.0
		for item: String in ["round", "charge"]:
			if crew.things.has(item) and crew.things[item].visible:
				var goal: Vector3 = crew._cradle(crew.kit.bore) if crew.kit.has("bore") else (crew.boxes["l" if item == "round" else "r"] as Node3D).get_parent().global_transform * Vector3(0.57 if item == "round" else -0.57, 0.015, -0.02)
				near = minf(near, crew.things[item].global_position.distance_to(goal))
	print("  %s ×%d: %s" % [gun, int(speed), "OK" if wrong.is_empty() else ", ".join(wrong)])
	view.queue_free()
	return wrong.size()
