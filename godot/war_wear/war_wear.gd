extends Node3D
## Miejscowość opuszczona w pośpiechu i ostrzelana. Tylko obraz: nic tu nie zasłania, nie blokuje i nie zmienia danych mapy.
## `setup` losuje leje i ślady gąsienic, `building` stan domu, a `scatter` rozkłada drobny gruz i porzucone rzeczy.

const CRATER := preload("res://godot/war_wear/crater.gd")
const MAP_PX := 1024
const GROUND_LAYER := 1 << 9            # leje kładą się tylko na grunt i drogi, nie na żołnierzy i pojazdy
const PATCH_M := 48.0                   # rzeczy w jednej siatce na taki kwadrat
const SHOWN_M := 300.0
const SALVO := 8                        # pocisków w salwie
const FIRE_ANGLE := 0.45                # skąd strzelano, w radianach na mapie
const STRUCK_MOST := 5                  # tyle domów dostało wprost

var zone: Vector4                       # środek x, z; promień pełnych zniszczeń; promień, za którym jest spokój
var map_texture: ImageTexture           # R goła ziemia, G pył z murów, B spalenizna
var map_rect: Rect2
var craters: Array[Vector3] = []        # x, z, promień
var embers: Array[Vector3] = []         # najwyższe trafienie każdego domu trafionego wprost, tu się jeszcze tli
var _rng := RandomNumberGenerator.new()
var _map: Image
var _homes: Array = []
var _struck: Dictionary = {}            # numer trafionego domu
var _height: Callable
var _pieces: Dictionary = {}


func setup(area: Vector4, footprints: Array, height_at: Callable, free: Callable, roads: Array, salvo_count := 5, trail_count := 2) -> void:
	zone = area
	_homes = footprints
	_height = height_at
	_rng.seed = 1985
	map_rect = Rect2(area.x - area.w, area.y - area.w, area.w * 2.0, area.w * 2.0)
	_map = Image.create(MAP_PX, MAP_PX, false, Image.FORMAT_RGB8)
	# Nawała: salwy, w każdej pociski w wydłużonym pasie wzdłuż kierunku ognia
	var line := Vector2.from_angle(FIRE_ANGLE)
	for salvo in salvo_count:
		var aim := Vector2(area.x, area.y) + Vector2.from_angle(TAU * (salvo + _rng.randf_range(0.1, 0.7)) / salvo_count) * (_rng.randf_range(0.3, 0.62) if salvo > 1 else 0.17) * area.w      # dwie pierwsze w środek
		var fallen := 0
		for shot in 60:
			var at := aim + line * _rng.randfn(0.0, 26.0) + line.orthogonal() * _rng.randfn(0.0, 11.0)
			var size := _rng.randf_range(1.5, 2.5)
			if craters.any(func(c: Vector3): return Vector2(c.x, c.y).distance_to(at) < (c.z + size) * 1.3):
				continue
			var home := _home_at(at)
			if home >= 0:
				if _struck.size() < STRUCK_MOST:
					_struck[home] = true
					fallen += 1
			elif not home_near(at, size + 0.8) and free.call(at, size * 0.8):
				craters.append(Vector3(at.x, at.y, size))
				_stain(at, size * 1.9, Color(0.9, 0.12, 0.35))
				fallen += 1
			if fallen >= SALVO:
				break
	_worn_edges(free, roads)
	var left := trail_count
	var tries := 0
	while left > 0 and tries < 400 and not roads.is_empty():
		tries += 1
		if _trail(roads[_rng.randi() % roads.size()], free):
			left -= 1


func harm_at(at: Vector2) -> float:
	return 1.0 - smoothstep(zone.z, zone.w, at.distance_to(Vector2(zone.x, zone.y)))


func _home_at(at: Vector2) -> int:
	for index in _homes.size():
		if Geometry2D.is_point_in_polygon(at, _homes[index]):
			return index
	return -1


func home_near(at: Vector2, margin: float) -> bool:
	for home: PackedVector2Array in _homes:
		if Geometry2D.is_point_in_polygon(at, home):
			return true
		for side in home.size():
			if Geometry2D.get_closest_point_to_segment(at, home[side], home[(side + 1) % home.size()]).distance_to(at) < margin:
				return true
	return false


## Koniec z krawędziami od linijki: goła ziemia przy ścianach, ścięte pobocza i wydeptane skróty między domami
func _worn_edges(free: Callable, roads: Array) -> void:
	for home: PackedVector2Array in _homes:
		if harm_at(home[0]) <= 0.0:
			continue
		for side in home.size():
			var from := home[side]
			var to := home[(side + 1) % home.size()]
			for step in int(from.distance_to(to) / 1.1):
				_stain(from.move_toward(to, step * 1.1), _rng.randf_range(0.7, 2.3), Color(_rng.randf_range(0.1, 0.75), 0.0, 0.0))
		for other: PackedVector2Array in _homes:
			var a := (home[0] + home[2]) * 0.5
			var b := (other[0] + other[2]) * 0.5
			if a.distance_to(b) > 12.0 and a.distance_to(b) < 48.0 and _rng.randf() < 0.22:
				_path(a, b, free)
	for road: PackedVector2Array in roads:
		for index in range(0, road.size() - 1, 2):
			for side: float in [-1.0, 1.0]:
				if _rng.randf() < 0.55:
					var out := (road[index + 1] - road[index]).normalized().orthogonal() * side
					_stain(road[index] + out * _rng.randf_range(4.6, 6.4), _rng.randf_range(0.8, 2.2), Color(_rng.randf_range(0.2, 0.8), 0.0, 0.0))


func _path(from: Vector2, to: Vector2, free: Callable) -> void:
	var out := (to - from).orthogonal().normalized() * _rng.randf_range(-4.0, 4.0)
	var points := PackedVector2Array()
	for step in int(from.distance_to(to) / 0.4):
		var share := step * 0.4 / from.distance_to(to)
		var at := from.lerp(to, share) + out * sin(share * PI) + Vector2(_rng.randf_range(-0.12, 0.12), _rng.randf_range(-0.12, 0.12))
		if home_near(at, 0.0):
			continue
		if not free.call(at, 1.7):
			return
		points.append(at)
	for at in points:
		_stain(at, _rng.randf_range(0.65, 1.0), Color(0.62, 0.0, 0.0))


## Ślad gąsienic: zjazd z drogi w pole łagodnym łukiem, odrzucony, gdy coś stoi na trasie
func _trail(road: PackedVector2Array, free: Callable) -> bool:
	var from := _rng.randi() % (road.size() - 1)
	var at := road[from]
	if harm_at(at) < 0.25:
		return false
	var way := (road[from + 1] - at).normalized().rotated(_rng.randf_range(0.5, 1.1) * (1.0 if _rng.randf() < 0.5 else -1.0))
	var bend := _rng.randf_range(-0.007, 0.007)
	var steps: Array = []
	for step in 260:
		at += way * 0.4
		way = way.rotated(bend)
		if step > 12 and step % 3 == 0 and (home_near(at, 2.4) or not free.call(at, 1.9)):
			break
		steps.append([at, way.orthogonal()])
	if steps.size() < 110:
		return false
	for index in steps.size():
		var fade := smoothstep(0.0, 30.0, steps.size() - index)
		for side: float in [-1.2, 1.2]:
			_stain(steps[index][0] + steps[index][1] * side, 0.62, Color(0.62 * fade, 0.0, 0.0))
	return true


func _stain(at: Vector2, size: float, amount: Color) -> void:
	var cell := map_rect.size.x / MAP_PX
	var middle := (at - map_rect.position) / cell
	var reach := size / cell
	for y in range(maxi(0, floori(middle.y - reach)), mini(MAP_PX, ceili(middle.y + reach) + 1)):
		for x in range(maxi(0, floori(middle.x - reach)), mini(MAP_PX, ceili(middle.x + reach) + 1)):
			var share := 1.0 - smoothstep(0.35, 1.0, Vector2(x + 0.5, y + 0.5).distance_to(middle) / reach)
			var old := _map.get_pixel(x, y)
			_map.set_pixel(x, y, Color(maxf(old.r, amount.r * share), maxf(old.g, amount.g * share), maxf(old.b, amount.b * share)))


## Teksturę można podać materiałom przed `scatter`; `finish_map` wpisze do niej ostatnie ślady
func ground_map() -> ImageTexture:
	map_texture = ImageTexture.create_from_image(_map)
	return map_texture


func finish_map() -> void:
	map_texture.update(_map)


func apply(material: ShaderMaterial) -> void:
	material.set_shader_parameter("war_map", map_texture)
	material.set_shader_parameter("war_rect", Vector4(map_rect.position.x, map_rect.position.y, map_rect.size.x, map_rect.size.y))
	material.set_shader_parameter("war_zone", zone)


## Stan domu, taki sam przy każdym uruchomieniu: `harm` 0..1, `glass` = część wybitych szyb, `struck` = pocisk spadł na dom,
## `blast` = najbliższy lej w układzie domu i jego promień
func building(house: Transform3D) -> Dictionary:
	var at := Vector2(house.origin.x, house.origin.z)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(Vector2i(at * 10.0))
	var calm := harm_at(at)
	var state := {"harm": 0.0, "glass": 0.0, "struck": _struck.has(_home_at(at)), "blast": Vector4.ZERO, "seed": dice.randf(), "dice": dice, "left": calm}
	if calm <= 0.0:
		return state
	var nearest := INF
	for crater in craters:
		var far := Vector2(crater.x, crater.y).distance_to(at)
		if far < nearest:
			nearest = far
			var local := house.affine_inverse() * Vector3(crater.x, house.origin.y + 0.4, crater.y)
			state.blast = Vector4(local.x, local.y, local.z, crater.z)
	var shock := 1.0 - smoothstep(9.0, 42.0, nearest)
	state.harm = clampf(calm * dice.randf_range(0.08, 0.20) + shock * 0.42 + (0.40 if state.struck else 0.0), 0.0, 1.0)
	state.glass = clampf(calm * 0.12 + shock * 0.75 + (0.5 if state.struck else 0.0), 0.0, 0.95)
	return state


## Trafienia na powierzchni siatki, losowane według pola trójkątów. `upright`: tylko ściany.
func strikes(faces: PackedVector3Array, state: Dictionary, count: int, sizes: Vector2, upright: bool) -> PackedVector4Array:
	var result := PackedVector4Array()
	var areas := PackedFloat32Array()
	var total := 0.0
	for i in range(0, faces.size(), 3):
		var across := (faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i])
		var size := across.length()
		var level := absf(across.y) / maxf(size, 0.000001)
		total += 0.0 if (upright and level > 0.2) or (not upright and level < 0.3) else size
		areas.append(total)
	for hit in count:
		var i := areas.bsearch(state.dice.randf() * total) * 3
		var u: float = state.dice.randf()
		var v: float = state.dice.randf()
		if u + v > 1.0:
			u = 1.0 - u
			v = 1.0 - v
		if total > 0.0 and i < faces.size():
			var at := faces[i] + (faces[i + 1] - faces[i]) * u + (faces[i + 2] - faces[i]) * v
			result.append(Vector4(at.x, at.y, at.z, state.dice.randf_range(sizes.x, sizes.y)))
	result.resize(4)
	return result


## Gruz pod trafieniami domu i rzeczy porzucone przy drzwiach
func litter(house: Transform3D, half: Vector2, hits: PackedVector4Array, state: Dictionary, door: Variant) -> void:
	var top := Vector4(0.0, -INF, 0.0, 0.0)
	for hit in hits:
		if hit.w > 0.0 and hit.y > top.y:
			top = hit
	if top.w > 0.0:
		embers.append(house * Vector3(top.x, top.y, top.z))
	for hit in hits:
		if hit.w <= 0.0:
			continue
		var local := Vector2(hit.x, hit.z)
		var gap := half - local.abs()
		var out := Vector2(signf(local.x), 0.0) if gap.x < gap.y else Vector2(0.0, signf(local.y))
		var foot := local.clamp(-half, half)
		foot = Vector2(half.x * out.x if out.x != 0.0 else foot.x, half.y * out.y if out.y != 0.0 else foot.y) + out * 0.55
		var place := house * Vector3(foot.x, 0.0, foot.y)
		_heap(Vector2(place.x, place.z), 0.55 + hit.w * 0.55, int(26 + 34 * hit.w))
	if door is Vector2 and state.left > 0.3:
		var way: Vector2 = (door - Vector2(house.origin.x, house.origin.z)).normalized()
		for index in _rng.randi_range(1, 3):
			_belonging(door + way * _rng.randf_range(1.0, 5.0) + way.orthogonal() * _rng.randf_range(-2.2, 2.2))
		for index in _rng.randi_range(5, 14):
			_paper(door + way * _rng.randf_range(0.5, 9.0) + way.orthogonal() * _rng.randf_range(-4.5, 4.5))


func _heap(at: Vector2, size: float, count: int) -> void:
	_stain(at, size * 2.1, Color(0.25, 0.85, 0.0))
	for index in count:
		var off := Vector2.from_angle(_rng.randf() * TAU) * absf(_rng.randfn(0.0, 0.62)) * size
		var rise := maxf(0.0, 1.0 - off.length() / size) * 0.26 * _rng.randf()
		_rubble(at + off, rise, _rng.randf_range(0.7, 1.5))


func _rubble(at: Vector2, rise: float, factor: float) -> void:
	var kind := _rng.randf()
	if kind < 0.42:
		_piece(at, rise, Vector3(0.24, 0.075, 0.12) * factor, Color(0.42, 0.20, 0.13).lightened(_rng.randf() * 0.15))
	elif kind < 0.62:
		_piece(at, rise, Vector3(0.34, 0.025, 0.22), Color(0.50, 0.27, 0.19).darkened(_rng.randf() * 0.3))
	elif kind < 0.93:
		_piece(at, rise, Vector3(_rng.randf_range(0.12, 0.42), _rng.randf_range(0.05, 0.16), _rng.randf_range(0.10, 0.30)) * factor, Color(0.62, 0.58, 0.50).darkened(_rng.randf() * 0.3))
	else:
		_piece(at, rise, Vector3(_rng.randf_range(0.8, 2.1), 0.045, 0.11), Color(0.30, 0.22, 0.15).darkened(_rng.randf() * 0.4), 0.16)


func _paper(at: Vector2) -> void:
	_piece(at, 0.01, Vector3(0.21, 0.004, 0.30), Color(0.80, 0.78, 0.70).darkened(_rng.randf() * 0.2), 0.12)


## Walizka, skrzynka, ubranie albo przewrócone krzesło
func _belonging(at: Vector2) -> void:
	if home_near(at, 0.4):
		return
	var turn := _rng.randf() * TAU
	match _rng.randi() % 4:
		0:
			var skin: Color = [Color("#5b3a22"), Color("#3a4a5c"), Color("#6b2f2a"), Color("#8a7a58")][_rng.randi() % 4]
			_piece(at, 0.0, Vector3(0.74, 0.17, 0.50), skin, 0.05, turn)
			_piece(at + Vector2(0.0, -0.50).rotated(-turn), 0.10, Vector3(0.74, 0.07, 0.50), skin.darkened(0.2), 0.5, turn)
			_cloth(at + Vector2(0.0, 0.7).rotated(-turn))
		1:
			_piece(at, 0.0, Vector3(0.52, 0.34, 0.38), Color("#8d6d47"), 0.05, turn)
			_piece(at + Vector2(0.62, 0.1).rotated(-turn), 0.0, Vector3(0.44, 0.26, 0.34), Color("#a08258"), 0.05, turn + 0.6)
		2:
			for index in 3:
				_cloth(at + Vector2(_rng.randf_range(-0.8, 0.8), _rng.randf_range(-0.8, 0.8)))
		3:
			var wood := Color("#6e4a2c")
			_piece(at, 0.20, Vector3(0.05, 0.44, 0.44), wood, 0.03, turn)
			_piece(at + Vector2(0.24, 0.0).rotated(-turn), 0.03, Vector3(0.50, 0.05, 0.42), wood, 0.03, turn)
			for leg: float in [-0.19, 0.19]:
				_piece(at + Vector2(-0.23, leg).rotated(-turn), 0.02, Vector3(0.44, 0.045, 0.045), wood, 0.03, turn)
				_piece(at + Vector2(-0.23, leg).rotated(-turn), 0.40, Vector3(0.44, 0.045, 0.045), wood, 0.03, turn)


func _cloth(at: Vector2) -> void:
	var dye: Color = [Color("#8c8f96"), Color("#7a3b38"), Color("#40546e"), Color("#b5a98c"), Color("#4d5a3e")][_rng.randi() % 5]
	for index in 3:
		_piece(at + Vector2(_rng.randf_range(-0.2, 0.2), _rng.randf_range(-0.2, 0.2)), 0.01 + 0.02 * index, Vector3(_rng.randf_range(0.3, 0.6), 0.03, _rng.randf_range(0.2, 0.4)), dye, 0.10)


func _piece(at: Vector2, rise: float, size: Vector3, colour: Color, tip := 0.45, turn := INF) -> void:
	var ground: float = _height.call(at.x, at.y)
	var facing := Basis(Vector3.UP, _rng.randf() * TAU if turn == INF else turn)
	facing = facing * Basis(Vector3.RIGHT, _rng.randf_range(-tip, tip)) * Basis(Vector3.BACK, _rng.randf_range(-tip, tip))
	var key := Vector2i((at / PATCH_M).floor())
	if not _pieces.has(key):
		_pieces[key] = []
	_pieces[key].append([Transform3D(facing.scaled_local(size), Vector3(at.x, ground + 0.035 + rise + size.y * 0.42, at.y)), colour])


## Leje i wszystkie drobne rzeczy trafiają do sceny; wołać raz, po budynkach
func scatter() -> void:
	for crater in craters:
		var at := Vector2(crater.x, crater.y)
		var mark := Decal.new()
		mark.texture_albedo = CRATER.crater(false)
		mark.texture_normal = CRATER.crater(true)
		mark.size = Vector3(crater.z * 4.0, 5.0, crater.z * 4.0)
		mark.cull_mask = GROUND_LAYER
		mark.position = Vector3(at.x, _height.call(at.x, at.y), at.y)
		mark.rotation.y = _rng.randf() * TAU
		mark.distance_fade_enabled = true
		mark.distance_fade_begin = 700.0
		mark.distance_fade_length = 150.0
		add_child(mark)
		for index in int(crater.z * 16.0):
			var off := Vector2.from_angle(_rng.randf() * TAU) * crater.z * _rng.randf_range(0.75, 2.6)
			var lump := _rng.randf_range(0.05, 0.24)
			_piece(at + off, -0.02, Vector3(lump * 1.4, lump, lump * 1.2), Color(0.25, 0.19, 0.13).darkened(_rng.randf() * 0.35))
	var box := BoxMesh.new()
	var paint := StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	paint.roughness = 0.94
	box.material = paint
	for key: Vector2i in _pieces:
		var pile := MultiMesh.new()
		pile.transform_format = MultiMesh.TRANSFORM_3D
		pile.use_colors = true
		pile.mesh = box
		pile.instance_count = _pieces[key].size()
		var middle := (Vector2(key) + Vector2(0.5, 0.5)) * PATCH_M
		var origin := Vector3(middle.x, _height.call(middle.x, middle.y), middle.y)
		for index in pile.instance_count:
			var piece: Array = _pieces[key][index]
			pile.set_instance_transform(index, piece[0].translated(-origin))
			pile.set_instance_color(index, piece[1])
		var holder := MultiMeshInstance3D.new()
		holder.multimesh = pile
		holder.position = origin
		holder.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.visibility_range_end = SHOWN_M
		add_child(holder)
	finish_map()
