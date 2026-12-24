extends Node3D
## Efekty pola walki niezależne od gry: błysk wylotowy, smugacz, pocisk rakietowy, trafienie, wybuch, dym i kurz.
## Gra podaje miejsca i siłę; wszystko rysują trzy wspólne systemy cząstek, więc liczba walczących nie mnoży węzłów.
## Wymaga renderera Forward+ lub Mobile (GPUParticles3D.emit_particle).

const MOTION := preload("res://godot/combat_fx/particle.gdshader")
const PUFF := preload("res://godot/combat_fx/puff.gdshader")
const GLOW := preload("res://godot/combat_fx/glow.gdshader")
const SMOKE := 0
const DUST := 1
const DEBRIS := 2
const STREAK := 3
const SCREEN := 4
const WISP := 5
const EMIT := GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM
const LIFETIME_S := 60.0          # górna granica; cząstka kończy życie wcześniej, sama
const SCARS := 48
const LAMPS := 6
const EARTH := Color(0.42, 0.33, 0.23)
const SOOT := Color(0.17, 0.165, 0.16)

var density := 1.0                # liczba kłębów względem ustawień wysokich
var speed := 1.0                  # tempo efektów; 0 wstrzymuje
var height_at: Callable           # (x, z) -> wysokość gruntu
var clock := 0.0
var wind := Vector3(1.5, 0.0, 0.7):      # metry na sekundę; tylko obraz
	set(value):
		wind = value
		for system: GPUParticles3D in [puffs, glows, clods]:
			if system != null:
				system.process_material.set_shader_parameter("wind", value)
var puffs: GPUParticles3D
var glows: GPUParticles3D
var clods: GPUParticles3D
var pending: Array = []           # [czas, Callable]
var missiles: Array = []
var scars: Array[Decal] = []
var lamps: Array[OmniLight3D] = []
var _next_scar := 0
var _next_lamp := 0
var _awake := 0.0
static var _billow: ImageTexture
static var _scar: ImageTexture


func setup(ground: Callable, sun: DirectionalLight3D = null, reach := AABB(Vector3(-6000, -500, -6000), Vector3(14000, 5000, 14000))) -> void:
	height_at = ground
	var smoke := ShaderMaterial.new()
	smoke.shader = PUFF
	smoke.render_priority = 1          # nad wodą i innymi przezroczystymi częściami mapy
	smoke.set_shader_parameter("billow", _billow_texture())
	if sun != null:
		smoke.set_shader_parameter("sun_direction", sun.global_basis.z.normalized())
		smoke.set_shader_parameter("sun_colour", sun.light_color)
	var glow := ShaderMaterial.new()
	glow.shader = GLOW
	glow.render_priority = 2
	var clod := StandardMaterial3D.new()
	clod.vertex_color_use_as_albedo = true
	clod.roughness = 1.0
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var square := QuadMesh.new()
	square.size = Vector2(1, 1)
	var lump := SphereMesh.new()       # pięciokątna gruda, nie klin
	lump.radial_segments = 5
	lump.rings = 2
	lump.height = 0.8
	puffs = _system(4096, quad, smoke, reach)
	glows = _system(2048, square, glow, reach)
	clods = _system(1024, lump, clod, reach)
	glows.sorting_offset = 40.0
	for index in LAMPS:
		var lamp := OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.72, 0.40)
		lamp.visible = false
		add_child(lamp)
		lamps.append(lamp)


func _system(amount: int, mesh: Mesh, material: Material, reach: AABB) -> GPUParticles3D:
	var system := GPUParticles3D.new()
	var motion := ShaderMaterial.new()
	motion.shader = MOTION
	motion.set_shader_parameter("wind", wind)
	system.process_material = motion
	system.amount = amount
	system.lifetime = LIFETIME_S
	system.emitting = false
	system.local_coords = false
	system.fixed_fps = 0
	system.interpolate = false
	system.visibility_aabb = reach
	system.draw_order = GPUParticles3D.DRAW_ORDER_VIEW_DEPTH
	system.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh.surface_set_material(0, material)
	system.draw_pass_1 = mesh
	add_child(system)
	return system


func _process(delta: float) -> void:
	var dt := delta * speed
	for system: GPUParticles3D in [puffs, glows, clods]:
		system.speed_scale = speed
	if dt <= 0.0:
		return
	clock += dt
	_awake -= dt
	if _awake <= 0.0:
		# Silnik usypia system bez nowych cząstek po czasie życia liczonym od pierwszej; ta niewidoczna go podtrzymuje
		_awake = 5.0
		for system: GPUParticles3D in [puffs, glows, clods]:
			_emit(system, Vector3.ZERO, Vector3.ZERO, Color(0, 0, 0, 0), 0.001, 1.0, 0.01, DUST)
	var due: Array = pending.filter(func(item): return item[0] <= clock)
	pending = pending.filter(func(item): return item[0] > clock)
	for item: Array in due:
		item[1].call()
	_fly(dt)
	for lamp in lamps:
		if lamp.visible:
			lamp.light_energy -= lamp.get_meta("fade", 40.0) * dt
			lamp.visible = lamp.light_energy > 0.0


func later(seconds: float, action: Callable) -> void:
	pending.append([clock + seconds, action])


func _emit(system: GPUParticles3D, at: Vector3, velocity: Vector3, colour: Color, size: float, growth: float, life: float, kind: int, heat := 0.0) -> void:
	system.emit_particle(Transform3D(Basis.IDENTITY, at), velocity, colour, Color(size, growth, life, kind + clampf(heat, 0.0, 0.98)), EMIT)


## Jeden kłąb: rozmiar to promień na początku, growth ile razy urośnie
func puff(at: Vector3, velocity: Vector3, colour: Color, size: float, growth: float, life: float, kind := SMOKE, heat := 0.0) -> void:
	_emit(puffs, at, velocity, colour.srgb_to_linear(), size, growth, life, kind, heat)


func _count(wanted: float) -> int:
	return maxi(1, roundi(wanted * density))


static func _scatter(spread: float) -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).limit_length(1.0) * spread


func lamp(at: Vector3, energy: float, reach: float, seconds: float) -> void:
	var light := lamps[_next_lamp]
	_next_lamp = (_next_lamp + 1) % LAMPS
	light.global_position = at
	light.light_energy = energy
	light.omni_range = reach
	light.set_meta("fade", energy / maxf(seconds, 0.01))
	light.visible = true


# --- strzał ----------------------------------------------------------------------------------------------------------

## Błysk i dym z lufy. power: 1 karabin, 2 działko, 4 armata, 6 haubica
func muzzle(at: Vector3, direction: Vector3, power: float) -> void:
	_emit(glows, at, direction * 2.0, Color(1.0, 0.62, 0.24, 1.0), 0.28 + 0.22 * power, 1.3, 0.05 + 0.015 * power, SMOKE)
	if power < 2.0:
		if randf() < 0.35:
			puff(at + direction * 0.3, direction * 1.5, Color(0.85, 0.83, 0.80, 0.22), 0.15, 5.0, 0.8)
		return
	for index in _count(power * 1.6):
		var forward := direction * randf_range(1.0, 3.2) * power + _scatter(power * 0.5)
		puff(at + direction * randf() * power * 0.3, forward, Color(0.80, 0.78, 0.75, 0.42), 0.16 * power, 4.5, randf_range(0.9, 1.7) + power * 0.15)
	if power >= 3.5:
		puff(at + direction * 0.5, direction * 6.0, Color(0.5, 0.45, 0.4, 0.9), 0.20 * power, 2.4, 0.30, SMOKE, 0.95)
		lamp(at, 2.0 * power, 5.0 * power, 0.12)
		ring(ground(at), power * 0.55, 0.30)


## Smugacz: seria pocisków od lufy do celu
func tracer(from: Vector3, to: Vector3, colour: Color, rounds: int, every_s: float, width := 0.05, mps := 620.0) -> void:
	for index in rounds:
		later(index * every_s, func() -> void:
			var goal := to + _scatter(0.7 + from.distance_to(to) * 0.006)
			var way := goal - from
			var life := clampf(way.length() / mps, 0.06, 1.6)
			glows.emit_particle(Transform3D(Basis.IDENTITY, from), way / life, colour, Color(width, minf(way.length() * 0.35, 22.0), life, STREAK), EMIT))


## Pocisk rakietowy ze smugą dymu; on_hit dostaje miejsce upadku
func missile(from: Vector3, to: Vector3, mps: float, trail: float, arc: float, on_hit: Callable) -> void:
	missiles.append({"from": from, "to": to, "t": 0.0, "time": maxf(from.distance_to(to) / mps, 0.15), "trail": trail, "arc": arc, "last": from, "hit": on_hit})


func _fly(dt: float) -> void:
	var flying: Array = []
	for shot: Dictionary in missiles:
		shot.t += dt / shot.time
		var t := minf(shot.t, 1.0)
		var at: Vector3 = shot.from.lerp(shot.to, t) + Vector3.UP * shot.arc * 4.0 * t * (1.0 - t)
		var way: Vector3 = at - shot.last
		if shot.trail > 0.0 and way.length() > 0.01:
			var steps := clampi(roundi(way.length() / (1.2 / density)), 1, 30)
			for index in steps:
				puff(shot.last + way * (index + randf()) / steps, _scatter(0.35), Color(0.92, 0.91, 0.89, 0.58), 0.50 * shot.trail, 4.2, randf_range(1.6, 2.6), DUST)
			_emit(glows, at, way / dt, Color(1.0, 0.70, 0.35, 1.0), 0.55 * shot.trail, 1.0, 0.07, DUST)
		elif way.length() > 0.01:
			_emit(glows, at, Vector3.ZERO, Color(0.9, 0.5, 0.2, 0.5), 0.22, 1.0, 0.06, DUST)
		shot.last = at
		if shot.t >= 1.0:
			shot.hit.call(shot.to)
		else:
			flying.append(shot)
	missiles = flying


## Gazy za wyrzutnią
func backblast(at: Vector3, direction: Vector3, power: float) -> void:
	for index in _count(5.0 * power):
		puff(at - direction * randf() * 1.5, -direction * randf_range(3.0, 9.0) * power + _scatter(1.2), Color(0.80, 0.75, 0.68, 0.45), 0.30 * power, 4.0, randf_range(1.2, 2.2), DUST)
	_emit(glows, at - direction * 0.6, -direction * 3.0, Color(1.0, 0.6, 0.25, 1.0), 0.8 * power, 1.4, 0.10, SMOKE)


# --- cel -------------------------------------------------------------------------------------------------------------

func ground(at: Vector3) -> Vector3:
	return Vector3(at.x, height_at.call(at.x, at.z), at.z) if height_at.is_valid() else at


## Kule bijące w ziemię
func spurts(at: Vector3, count: int, spread: float, earth := EARTH) -> void:
	for index in _count(count):
		later(randf() * 0.5, func() -> void:
			var spot := ground(at + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).limit_length(1.0) * spread)
			for part in 2:
				puff(spot + Vector3.UP * 0.1, Vector3(randf_range(-0.5, 0.5), randf_range(1.8, 4.2), randf_range(-0.5, 0.5)), Color(earth, 0.55), 0.13, 5.0, randf_range(0.5, 1.0), DUST))


## Pocisk w pancerz: iskry i strzęp dymu
func sparks(at: Vector3, power: float) -> void:
	_emit(glows, at, Vector3.ZERO, Color(1.0, 0.75, 0.40, 1.0), 0.6 * power, 1.4, 0.09, SMOKE)
	for index in _count(9.0 * power):
		var way := (_scatter(1.0) + Vector3.UP * 0.4) * randf_range(6.0, 16.0)
		glows.emit_particle(Transform3D(Basis.IDENTITY, at), way, Color(1.0, 0.58, 0.20, 0.9), Color(0.025, 0.55, randf_range(0.12, 0.38), STREAK), EMIT)
	for index in _count(3.0 * power):
		puff(at + _scatter(0.4), Vector3.UP * 1.2 + _scatter(1.0), Color(0.42, 0.41, 0.40, 0.55), 0.35 * power, 3.2, randf_range(1.0, 1.9))


## Wybuch. power to z grubsza promień kuli ognia w metrach: granat 0.8, moździerz 1.6, haubica 3, pojazd 4
func explosion(at: Vector3, power: float, earth := EARTH, airborne := false, fuel := 0.0) -> void:
	_emit(glows, at + Vector3.UP * power * 0.4, Vector3.ZERO, Color(1.0, 0.72, 0.38, 1.0), 2.6 * power, 1.3, 0.12, SMOKE)
	if power > 0.6:
		lamp(at + Vector3.UP * (1.0 + power), 5.0 + 3.0 * power, 7.0 + 7.0 * power, 0.25 + 0.05 * power)
	# Kula ognia, która stygnie w dym
	for index in _count(5.0 + 3.0 * power):
		puff(at + _scatter(0.4 * power) + Vector3.UP * 0.4 * power, _scatter(2.6 * power) + Vector3.UP * (1.6 + 1.7 * fuel) * power,
			Color(SOOT.lerp(earth, 0.30 * (1.0 - fuel)), 0.92), randf_range(0.42, 0.72) * power, 2.7, randf_range(0.9, 1.7) * (0.8 + 0.12 * power) * (1.0 + 0.6 * fuel), SMOKE, 0.95 if index % 3 or fuel > 0.0 else 0.35)
	for index in _count(6.0 + 3.0 * power):
		glows.emit_particle(Transform3D(Basis.IDENTITY, at), (_scatter(1.0) + Vector3.UP * 0.5) * randf_range(9.0, 24.0) * sqrt(power),
			Color(1.0, 0.55, 0.20, 0.8), Color(0.04, 0.9 * sqrt(power), randf_range(0.12, 0.35), STREAK), EMIT)
	# Dym, który zostaje
	for index in _count(4.0 + 2.5 * power):
		puff(at + _scatter(0.7 * power) + Vector3.UP * 0.7 * power, _scatter(1.0 * power) + Vector3.UP * randf_range(1.0, 2.4) * sqrt(power),
			Color(Color(0.40, 0.38, 0.36).lerp(earth, 0.45 * (1.0 - fuel)), 0.62), randf_range(0.55, 0.9) * power, 3.0, randf_range(3.0, 5.5) * (0.7 + 0.15 * power), DUST if index % 2 else SMOKE)
	if airborne:
		return
	# Ziemia wyrzucona w górę i pierścień kurzu przy gruncie
	for index in _count(7.0 + 5.0 * power):
		var out := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).limit_length(1.0)
		puff(at + out * 0.4 * power, (out * 0.45 + Vector3.UP) * randf_range(4.0, 11.0) * sqrt(power), Color(earth * randf_range(0.65, 1.0), 0.85), 0.24 * power, 2.8, randf_range(0.8, 1.7) * (0.8 + 0.1 * power), DUST)
	for index in _count(8.0 + 7.0 * power):
		_emit(clods, at + Vector3.UP * 0.2, (_scatter(1.0) + Vector3.UP * 1.1) * randf_range(4.0, 12.0) * sqrt(power), Color(earth * 0.55, 1.0), randf_range(0.06, 0.17) * sqrt(power), 1.0, randf_range(0.9, 1.7), DEBRIS)
	if power > 0.6:
		ring(at, power, 0.55, earth)
		scar(at, power * 1.9)


## Kurz rozchodzący się po ziemi
func ring(at: Vector3, power: float, alpha: float, earth := EARTH) -> void:
	var count := _count(9.0 + 4.0 * power)
	for index in count:
		var way := Vector3.RIGHT.rotated(Vector3.UP, TAU * (index + randf()) / count)
		puff(at + way * power * 0.5 + Vector3.UP * 0.25 * power, way * randf_range(4.0, 7.0) * sqrt(power) + Vector3.UP * 0.4, Color(earth.lightened(0.18), alpha), 0.38 * power, 2.9, randf_range(1.4, 2.6), DUST)


## Osmalony ślad na ziemi; najstarsze ustępują nowym
func scar(at: Vector3, radius: float) -> void:
	var decal: Decal
	if scars.size() < SCARS:
		decal = Decal.new()
		decal.texture_albedo = _scar_texture()
		decal.upper_fade = 0.6
		decal.lower_fade = 0.6
		decal.distance_fade_enabled = true
		decal.distance_fade_begin = 650.0
		decal.distance_fade_length = 150.0
		add_child(decal)
		scars.append(decal)
	else:
		decal = scars[_next_scar]
		_next_scar = (_next_scar + 1) % SCARS
	decal.size = Vector3(radius * 2.0, 5.0, radius * 2.0)
	decal.global_position = at
	decal.rotation.y = randf() * TAU


static func _billow_texture() -> ImageTexture:
	if _billow == null:
		var noise := FastNoiseLite.new()
		noise.seed = 1985
		noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		noise.frequency = 0.016
		noise.fractal_type = FastNoiseLite.FRACTAL_FBM
		noise.fractal_octaves = 4
		noise.fractal_gain = 0.52
		var image := noise.get_seamless_image(256, 256)
		image.convert(Image.FORMAT_L8)
		image.generate_mipmaps()
		_billow = ImageTexture.create_from_image(image)
	return _billow


static func _scar_texture() -> ImageTexture:
	if _scar == null:
		var noise := FastNoiseLite.new()
		noise.frequency = 0.035
		noise.fractal_octaves = 3
		var image := Image.create(128, 128, true, Image.FORMAT_RGBA8)
		for y in 128:
			for x in 128:
				var p := Vector2(x - 63.5, y - 63.5) / 64.0
				var edge := p.length() + noise.get_noise_2d(x, y) * 0.45 + 0.10 * sin(atan2(p.y, p.x) * 11.0) * p.length()
				var burnt := 1.0 - smoothstep(0.15, 0.92, edge)
				image.set_pixel(x, y, Color(0.055, 0.044, 0.035, burnt * 0.86))
		image.generate_mipmaps()
		_scar = ImageTexture.create_from_image(image)
	return _scar
