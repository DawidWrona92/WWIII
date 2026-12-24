extends Node3D
## Łączy zdarzenia symulacji z efektami CombatFx: broń, trafienia, dymy, pożary wraków, kurz pojazdów i śmigłowców.
## Tylko obraz; o walce decyduje MatchEngine.

const COMBAT_FX := preload("res://godot/combat_fx/combat_fx.gd")
const TRACER := {"US": Color(1.0, 0.30, 0.12), "VDV": Color(0.35, 1.0, 0.30)}      # jak w 1985: czerwone NATO, zielone ZSRR
const ATGM := ["us_dragon", "us_tow", "vdv_fagot"]
const GUNSHIPS := ["us_ah1s", "su_mi24"]
const SEEN_M := 1600.0
const DUST_M := 900.0
const FLAMES_S := 150.0
const SMOULDER_S := 420.0
## Barwa wyrzuconej ziemi i skłonność do kurzu
const SURFACES := {
	"grass": [Color(0.38, 0.30, 0.20), 0.16], "forest_floor": [Color(0.31, 0.25, 0.18), 0.22], "rock": [Color(0.56, 0.54, 0.50), 0.55],
	"gravel": [Color(0.62, 0.57, 0.48), 0.85], "asphalt": [Color(0.50, 0.49, 0.46), 0.10], "wet_meadow": [Color(0.28, 0.23, 0.15), 0.0],
	"mud": [Color(0.30, 0.23, 0.16), 0.05], "shallow_water": [Color(0.62, 0.67, 0.70), 0.0], "deeper_water": [Color(0.62, 0.67, 0.70), 0.0],
	"cultivated_ground": [Color(0.48, 0.38, 0.27), 0.75], "dirt_track": [Color(0.60, 0.50, 0.37), 1.0],
}

const SHELL_S := 1.2               # od wystrzału do upadku, pocisk leci poza kadrem

var fx := COMBAT_FX.new()
var map: Node3D
var screens: Dictionary = {}       # klucz chmury -> [chmura, zaległe kłęby]
var fires: Array = []              # {"view", "born", "falling", "debt"}
var sim_second := 0.0
var trails: Dictionary = {}        # id jednostki -> [ostatnie miejsce, zaległość]


func setup(world: Node3D) -> void:
	map = world
	add_child(fx)
	fx.setup(map.terrain.height_at, map.sun if "sun" in map else null)
	var graphics := get_node_or_null("/root/Graphics")      # testy uruchamiane z -s nie mają autoloadów
	if graphics != null:
		graphics.changed.connect(_match_quality.bind(graphics))
		_match_quality(graphics)


func _match_quality(graphics: Node) -> void:
	fx.density = clampf(float(graphics.values.view_distance), 0.5, 1.2)


## Przyspieszona gra przyspiesza efekty słabiej, żeby przy 16x nadal było je widać
func set_speed(game_speed: float) -> void:
	fx.speed = sqrt(maxf(game_speed, 0.0))


func soil(at: Vector3) -> Array:
	var query: Variant = map.get("environment_query")
	var here: Dictionary = query.ground_at(at.x, at.z) if query != null else {}
	var kind: Array = SURFACES.get(here.get("surface", "grass"), SURFACES.grass)
	return [kind[0], kind[1] * (1.0 - clampf(float(here.get("wetness", 0.0)) * 1.4, 0.0, 1.0))]


## Broń, z której padł strzał: symulacja jej nie nazywa, ale zdradza ją typ jednostki i czas przeładowania
static func weapon(shooter: Dictionary, target: Dictionary) -> String:
	var type := String(shooter.get("type", ""))
	var heavy := float(shooter.get("cooldownTotal", 0.0)) >= 15.0
	if type.ends_with("_mortar"):
		return "mortar"
	if type in ["us_art", "vdv_d30"]:
		return "howitzer"
	if type in ["us_aa", "vdv_aa"]:
		return "sam"
	if heavy:
		if type in ATGM:
			return "atgm"
		if type in GUNSHIPS:
			return "atgm" if target.get("kind") == "vehicle" else "rockets"
		if type.begins_with("su_bmd"):
			return "gun"
		return "grenade" if type == "us_rifle" else "rocket"
	if type in GUNSHIPS or type == "vdv_zu":
		return "autocannon"
	return "mg" if type.ends_with("_mg") or type.begins_with("su_b") else ("sniper" if type.ends_with("_sniper") else "rifle")


static func is_heavy(name_: String) -> bool:
	return name_ in ["atgm", "rockets", "gun", "rocket", "grenade", "sam", "howitzer", "mortar"]


## Jedna salwa: `muzzles` to wyloty luf pokazane na modelach, `struck` mówi, czy symulacja zaliczyła trafienie
func fire(name_: String, side: String, muzzles: Array, to: Vector3, struck: bool, target: Dictionary, fall := Vector3.INF) -> void:
	if muzzles.is_empty() or not (_seen(muzzles[0], SEEN_M) or _seen(to, SEEN_M)):
		return
	var flying: bool = target.get("kind") == "air" and target.get("phase") == "flying"
	var armoured: bool = target.get("kind") in ["vehicle", "air"]
	var goal := to
	if not struck:
		goal += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized() * randf_range(4.0, 11.0)
	if not flying and not (struck and armoured):
		goal = fx.ground(goal)
	var tint: Color = TRACER.get(side, TRACER.US)
	match name_:
		"rifle", "sniper", "mg", "autocannon":
			var rounds: int = {"rifle": 3, "sniper": 1, "mg": 8, "autocannon": 10}[name_]
			var pace := 0.07 if name_ != "rifle" else 0.12
			var power: float = {"rifle": 0.7, "sniper": 0.9, "mg": 1.1, "autocannon": 2.0}[name_]
			for from: Vector3 in muzzles:
				var direction: Vector3 = (to - from).normalized()
				for index in mini(rounds, 5):
					fx.later(index * pace * rounds / 5.0, fx.muzzle.bind(from, direction, power))
				fx.tracer(from, goal + Vector3.UP * 0.4, tint, rounds, pace, 0.05 if power < 2.0 else 0.10)
			var arrive: float = muzzles[0].distance_to(goal) / 620.0
			if flying:
				if struck:
					fx.later(arrive, fx.sparks.bind(goal, 0.8))
			elif struck and armoured:
				fx.later(arrive, fx.sparks.bind(goal, 0.5 * power))
			elif name_ == "autocannon":
				var earth: Color = soil(goal)[0]
				for index in 5:
					fx.later(arrive + index * 0.13, func() -> void:
						fx.explosion(fx.ground(goal + COMBAT_FX._scatter(4.0)), 0.35, earth))
			else:
				fx.later(arrive, fx.spurts.bind(goal, rounds + 2, 2.6, soil(goal)[0]))
		"rockets":
			for index in 6:
				fx.later(index * 0.14, func() -> void:
					var spot: Vector3 = fx.ground(goal + COMBAT_FX._scatter(12.0))
					_launch(muzzles[0] + COMBAT_FX._scatter(0.8), spot, 330.0, 0.7, 0.0, 1.2, false))
		"atgm":
			_backblast(muzzles[0], goal, 1.0)
			_launch(muzzles[0], goal, 230.0, 0.9, 1.5, 1.6, false)
		"rocket":
			_backblast(muzzles[0], goal, 0.8)
			_launch(muzzles[0], goal, 210.0, 0.55, 1.2, 1.2, false)
		"sam":
			_backblast(muzzles[0], goal, 0.9)
			_launch(muzzles[0], goal if struck else goal + Vector3.UP * 60.0 + (goal - muzzles[0]) * 0.35, 380.0, 0.8, 0.0, 1.2, true)
		"grenade":
			fx.muzzle(muzzles[0], (goal - muzzles[0]).normalized(), 1.4)
			_launch(muzzles[0], goal, 90.0, 0.0, muzzles[0].distance_to(goal) * 0.10, 0.8, false)
		"gun":
			fx.muzzle(muzzles[0], (goal - muzzles[0]).normalized(), 3.6)
			_launch(muzzles[0], goal, 420.0, 0.0, 0.8, 1.3, false)
		"mortar", "howitzer":
			var big := name_ == "howitzer"
			var up: Vector3 = (goal - muzzles[0]).normalized()
			fx.muzzle(muzzles[0], (up + Vector3.UP * (0.6 if big else 4.0)).normalized(), 6.0 if big else 2.4)
			# Pocisk idzie wysokim łukiem poza kadrem; widać dopiero upadek
			for index in 1 if big else 3:
				fx.later(SHELL_S + index * 0.35 + randf() * 0.2, func() -> void:
					var spot: Vector3 = fx.ground(fall if fall != Vector3.INF else goal + COMBAT_FX._scatter(2.0 if index == 0 else 9.0))
					fx.explosion(spot, 3.0 if big else 1.7, soil(spot)[0]))


func _backblast(from: Vector3, to: Vector3, power: float) -> void:
	fx.backblast(from, (to - from).normalized(), power)


func _launch(from: Vector3, to: Vector3, mps: float, trail: float, arc: float, power: float, airborne: bool) -> void:
	fx.missile(from, to, mps, trail, arc, func(at: Vector3) -> void:
		fx.explosion(at, power, soil(at)[0], airborne or at.y > fx.ground(at).y + 8.0))


## Pojazd stracony: wybuch paliwa i amunicji, potem pożar
func wrecked(view: Node3D) -> void:
	var at := view.global_position + Vector3.UP * 1.2
	var falling := view.global_position.y > fx.ground(at).y + 6.0
	fires.append({"view": view, "born": fx.clock, "falling": falling, "debt": 0.0})
	if _seen(at, SEEN_M):
		fx.explosion(at, 2.6 if falling else 4.0, soil(at)[0], falling, 1.0)
		if not falling:
			for index in 3:
				fx.later(0.5 + index * randf_range(0.4, 0.9), func() -> void:
					fx.explosion(at + COMBAT_FX._scatter(1.0), randf_range(0.9, 1.6), COMBAT_FX.SOOT, true, 1.0))


## Zasłony dymne z symulacji: kłęby wypełniają dokładnie promień chmury a gdy chmura wygasa, rozwiewają się w kilka sekund
func sync_screens(clouds: Array, second := 0.0) -> void:
	sim_second = second
	var live := {}
	for cloud: Dictionary in clouds:
		var key := "%d|%d|%d" % [int(cloud.x), int(cloud.y), int(cloud.get("expiresAt", 0))]
		live[key] = true
		if not screens.has(key):
			screens[key] = [cloud, 0.0]
			for index in _screen_puffs(cloud):
				_screen_puff(cloud, true)
	for key: String in screens.keys():
		if not live.has(key):
			screens.erase(key)


func _screen_puffs(cloud: Dictionary) -> int:
	return roundi(clampf(float(cloud.get("radiusM", 100.0)) * 1.0, 40.0, 110.0) * fx.density)


const SCREEN_LIFE_S := 8.0
const DISPERSE_S := 3.0

func _screen_puff(cloud: Dictionary, fresh: bool) -> void:
	var radius := float(cloud.get("radiusM", 100.0))
	var offset := Vector2.RIGHT.rotated(randf() * TAU) * sqrt(randf()) * radius * 0.80
	var size := radius * randf_range(0.20, 0.30)
	var at := fx.ground(Vector3(float(cloud.x) + offset.x, 0.0, float(cloud.y) + offset.y))
	# Kłąb nie przeżywa chmury o więcej niż chwilę: obraz nie udaje zasłony, której symulacja już nie liczy
	var left := (float(cloud.get("expiresAt", 1.0e9)) - sim_second) / maxf(fx.speed, 0.5) + DISPERSE_S
	var life := minf(SCREEN_LIFE_S * randf_range(0.6, 1.0), maxf(left, 1.0))
	var shade := randf_range(0.74, 0.86)
	fx.puff(at + Vector3.UP * size * randf_range(0.35, 0.9), Vector3(offset.x, 0.0, offset.y).normalized() * 0.5, Color(shade + 0.06, shade + 0.06, shade + 0.03, 0.72),
		size * (0.35 if fresh else 0.70), 3.6 if fresh else 1.75, life, COMBAT_FX.SCREEN)
	if not fresh and randf() < 0.45:
		# Strzęp z krawędzi od zawietrznej
		var lee := fx.wind.normalized().rotated(Vector3.UP, randf_range(-1.1, 1.1)) * radius * randf_range(0.70, 0.95)
		var edge: Vector3 = fx.ground(Vector3(float(cloud.x) + lee.x, 0.0, float(cloud.y) + lee.z))
		fx.puff(edge + Vector3.UP * size * randf_range(0.4, 1.1), fx.wind * 0.6, Color(shade + 0.06, shade + 0.06, shade + 0.03, 0.26),
			size * randf_range(0.45, 0.75), 2.4, randf_range(7.0, 11.0), COMBAT_FX.WISP)


func tick(delta: float, units: Dictionary) -> void:
	var dt := delta * fx.speed
	if dt <= 0.0:
		return
	for key: String in screens:
		var screen: Array = screens[key]
		screen[1] = minf(screen[1] + dt * _screen_puffs(screen[0]) / (SCREEN_LIFE_S * 0.75), 12.0)
		while screen[1] >= 1.0:
			screen[1] -= 1.0
			_screen_puff(screen[0], false)
	_burn(dt)
	for id: String in trails.keys():
		if not units.has(id):
			trails.erase(id)
	for id: String in units:
		_trail(id, units[id], delta, dt)


func _burn(dt: float) -> void:
	fires = fires.filter(func(fire_): return is_instance_valid(fire_.view) and fx.clock - fire_.born < SMOULDER_S)
	for fire_: Dictionary in fires:
		var at: Vector3 = fire_.view.global_position + Vector3.UP * 1.1
		if fire_.falling and at.y < fx.ground(at).y + 1.8:
			fire_.falling = false
			fx.explosion(fx.ground(at), 4.0, soil(at)[0], false, 1.0)
		if not _seen(at, SEEN_M):
			continue
		var ablaze: bool = fx.clock - fire_.born < FLAMES_S
		fire_.debt = minf(fire_.debt + dt * (9.0 if ablaze else 2.0) * fx.density, 6.0)
		while fire_.debt >= 1.0:
			fire_.debt -= 1.0
			if ablaze and randf() < 0.55:
				fx.puff(at + COMBAT_FX._scatter(1.5) - Vector3.UP * 0.2, Vector3.UP * randf_range(1.4, 3.0), Color(COMBAT_FX.SOOT, 0.9), randf_range(0.65, 1.15), 1.6, randf_range(0.8, 1.4), COMBAT_FX.SMOKE, 0.95)
			else:
				fx.puff(at + COMBAT_FX._scatter(0.8) + Vector3.UP * 0.8, Vector3.UP * randf_range(2.5, 4.5), Color(Color(0.24, 0.235, 0.23) if ablaze else Color(0.44, 0.43, 0.42), 0.78 if ablaze else 0.34),
					randf_range(0.8, 1.2), 5.5, randf_range(6.5, 10.0))


## Kurz za pojazdem, podmuch wirnika i dym z uszkodzonego
func _trail(id: String, entry: Dictionary, delta: float, dt: float) -> void:
	var view: Node3D = entry.view
	if view.squad != null:
		return
	var at: Vector3 = view.global_position
	var last: Array = trails.get_or_add(id, [at, 0.0, 0.0])
	var way: Vector3 = at - last[0]
	last[0] = at
	if not _seen(at, DUST_M):
		return
	if view.damaged:
		last[2] += dt * 4.0 * fx.density
		while last[2] >= 1.0:
			last[2] -= 1.0
			fx.puff(at + Vector3.UP * 1.6 + COMBAT_FX._scatter(0.4), Vector3.UP * 2.2, Color(0.36, 0.35, 0.34, 0.48), 0.5, 4.5, randf_range(3.0, 5.0))
	if entry.data.get("kind") == "air":
		var ground_at: Vector3 = fx.ground(at)
		if view.rotor_rpm > 0.6 and at.y - ground_at.y < 16.0:
			var here := soil(at)
			last[1] = minf(last[1] + dt * 34.0 * fx.density * view.rotor_rpm, 8.0)
			while last[1] >= 1.0:
				last[1] -= 1.0
				var out := Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU)
				fx.puff(ground_at + out * randf_range(4.0, 8.0) + Vector3.UP * 0.4, out * randf_range(9.0, 15.0) + Vector3.UP * 0.6,
					Color(here[0].lightened(0.2), 0.10 + 0.34 * here[1]), 0.8, 3.6, randf_range(1.2, 2.2), COMBAT_FX.DUST)
		return
	way.y = 0.0
	var metres := way.length()
	if metres < 0.01 or metres > 60.0:
		return
	var mps := metres / maxf(delta, 0.001) / maxf(fx.speed * fx.speed, 0.1)
	var ground_here := soil(at)
	if mps < 1.5 or ground_here[1] < 0.04:
		return
	last[1] = minf(last[1] + metres / 1.5 * fx.density, 5.0)
	var ahead: Vector3 = way / metres
	var side: Vector3 = ahead.cross(Vector3.UP)
	var strength := clampf(mps / 11.0, 0.35, 1.0) * float(ground_here[1])
	while last[1] >= 1.0:
		last[1] -= 1.0
		var wheel: float = view.footprint.x * 0.38 * (1.0 if randf() < 0.5 else -1.0)
		var spot: Vector3 = at - ahead * (view.footprint.y * 0.42 + randf() * metres) + side * wheel
		fx.puff(fx.ground(spot) + Vector3.UP * 0.35, ahead * mps * 0.18 + Vector3.UP * randf_range(0.6, 1.5) + side * wheel * 0.4,
			Color(ground_here[0].lightened(0.22), 0.12 + 0.46 * strength), 0.45, 3.0 + 2.2 * strength, randf_range(1.4, 2.2) + 1.8 * strength, COMBAT_FX.DUST)


func _seen(at: Vector3, reach: float) -> bool:
	var camera := get_viewport().get_camera_3d()
	return camera != null and camera.global_position.distance_to(at) < reach
