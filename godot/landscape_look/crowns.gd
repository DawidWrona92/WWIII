extends RefCounted
## Drzewa, krzewy, zarośla i młodniki z gałązek narysowanych w twigs.png.
## Drzewo zachowuje pień, konary, obrys i barwy z Kuźni; bryły liści zastępują płaty z gałązkami.

const LOOK := preload("res://godot/landscape_look/twigs.gdshader")
const TWIGS := preload("res://godot/landscape_look/twigs.png")
enum { BROAD, SPARSE, BOUGH, CURTAIN, BRAMBLE, SHOOTS, YOUNG_SPRUCE, SHRUB }

const CONIFER_TONE := Vector3(1.60, 0.95, 0.78)
const BROADLEAF_TONE := Vector3(1.00, 0.84, 0.80)
const MASS_M := 1.2                     # większe bryły liści to rdzeń korony, mniejsze to jej brzeg
const LIMB_FACES := 21                  # konar Kuźni ma co najmniej tyle ścian, gałąź mniej

const GREEN := Color(0.105, 0.150, 0.040)
const OLIVE := Color(0.150, 0.150, 0.045)
const SPRUCE := Color(0.034, 0.070, 0.028)

## krzew z Kuźni: [pole atlasu, promień, wysokość, płaty pionowe, kopuły, barwa]; wymiary jak w modelu
const BUSHES := {
	"bramble": [BRAMBLE, 1.30, 1.50, 9, 7, Color(0.080, 0.105, 0.030)],
	"sapling": [SHOOTS, 0.95, 2.48, 6, 6, OLIVE],
	"understory0": [SHRUB, 0.72, 1.08, 5, 4, GREEN],
	"understory1": [SHRUB, 0.90, 1.55, 6, 5, OLIVE],
}

class Card:
	var surface := SurfaceTool.new()
	func _init() -> void:
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)

	## Czworokąt od `at` (środek dolnej krawędzi). `light`: jasność u dołu i u góry.
	func add(cell: int, at: Vector3, across: Vector3, up: Vector3, normal: Vector3, colour: Color, light: Vector2, from := 0.0, to := 1.0) -> void:
		surface.set_uv2(Vector2(cell, 0))
		surface.set_normal(normal.normalized())
		for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			surface.set_color(Color(colour, lerpf(light.x, light.y, corner.y)))
			surface.set_uv(Vector2(lerpf(from, to, corner.x), corner.y))
			surface.add_vertex(at + across * (corner.x - 0.5) + up * corner.y)


static func is_bush(key: String) -> bool:
	return BUSHES.has(key) or is_stand(key)


## Kępy, których Kuźnia nie ma: `thicket0`…`2`, `young_spruce`, `young_broadleaf`
static func is_stand(key: String) -> bool:
	return key.begins_with("thicket") or key.begins_with("young_")


static func stand(key: String) -> Array:
	if key.begins_with("thicket"):
		return thicket(7.4, hash(key))
	return young_stand(key == "young_spruce", 8.4, hash(key))


## `parts`: model drzewa z bliska, z Kuźni. `far`: mniej większych płatów, z drewna sam pień i konary.
static func tree(parts: Array, broadleaf: bool, far: bool) -> Array:
	var wood := SurfaceTool.new()
	wood.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bark: Material
	var leaves: Array[Dictionary] = []
	var branches: Array[Dictionary] = []
	for part: Dictionary in parts:
		for index in part.mesh.get_surface_count():
			for piece: Dictionary in _pieces(part.mesh.surface_get_arrays(index), part.transform):
				# Kora jest brązowa: więcej czerwieni niż zieleni, a niebieskiego więcej niż w jesiennym liściu
				if piece.colour.g > piece.colour.r or piece.colour.b < piece.colour.r * 0.30:
					leaves.append(piece)
					continue
				bark = part.mesh.surface_get_material(index)
				var limb: bool = piece.points.size() >= LIMB_FACES * 3
				if not limb:
					branches.append(piece)
				if limb or not far:
					for i in piece.points.size():
						wood.set_color(piece.colour)
						wood.set_normal(piece.normals[i])
						wood.add_vertex(piece.points[i])
	var dice := RandomNumberGenerator.new()
	dice.seed = leaves.size() * 31 + branches.size()
	var cards := Card.new()
	if broadleaf:
		_broad_crown(cards, leaves, far, dice)
	else:
		_spruce_crown(cards, leaves, branches, far, dice)
	wood.index()
	if bark is StandardMaterial3D:
		bark.vertex_color_use_as_albedo = true
		bark.roughness = maxf(bark.roughness, 0.88)
	wood.set_material(bark)
	return [_finished(cards, wood.commit(), BROADLEAF_TONE if broadleaf else CONIFER_TONE, 14.0, 0.34)]


static func _broad_crown(cards: Card, leaves: Array[Dictionary], far: bool, dice: RandomNumberGenerator) -> void:
	var box: AABB = leaves[0].box
	for piece in leaves:
		box = box.merge(piece.box)
	var middle := box.get_center()
	var edge := 0
	for piece in leaves:
		var at: Vector3 = piece.box.get_center()
		var out := (at - middle) / (box.size * 0.5)
		var light := clampf(0.42 + 0.50 * out.length() + 0.22 * out.y, 0.34, 1.12)
		var normal := out.normalized() + Vector3.UP * 0.55
		var size: float = piece.box.get_longest_axis_size()
		if size > MASS_M:
			for turn in (2 if far else 3):
				_facing(cards, BROAD, at, _any(dice) + normal * 0.5, size * dice.randf_range(1.15, 1.40), normal, piece.colour, light * dice.randf_range(0.78, 0.98), dice)
		else:
			edge += 1
			if not far or edge % 3 == 0:
				_facing(cards, SPARSE if dice.randf() < 0.6 else BROAD, at, _any(dice) * 0.9 + normal, (2.0 if far else 1.35) * dice.randf_range(0.8, 1.2), normal, piece.colour, light * dice.randf_range(0.9, 1.12), dice)


static func _spruce_crown(cards: Card, leaves: Array[Dictionary], branches: Array[Dictionary], far: bool, dice: RandomNumberGenerator) -> void:
	var low := INF
	var high := -INF
	for piece in branches:
		low = minf(low, piece.box.position.y)
		high = maxf(high, piece.box.end.y)
	var usual := Color(0, 0, 0)
	for piece in leaves:
		usual += piece.colour / leaves.size()
	for index in branches.size():
		var base: Vector3 = branches[index].points[0]
		var tip := base
		for point: Vector3 in branches[index].points:
			if Vector2(point.x, point.z).length() < Vector2(base.x, base.z).length():
				base = point
			if Vector2(point.x, point.z).length() > Vector2(tip.x, tip.z).length():
				tip = point
		var reach := (tip - base) * dice.randf_range(1.05, 1.28)
		reach.y += reach.length() * dice.randf_range(-0.16, 0.12)
		var up := inverse_lerp(low, high, base.y)
		for twin in (1 if far else 2):                                                    # między gałęziami Kuźni jeszcze jedna, krótsza
			var along := reach.rotated(Vector3.UP, twin * dice.randf_range(0.6, 1.1)) * (1.0 if twin == 0 else dice.randf_range(0.72, 0.92))
			var from := base + Vector3.UP * twin * dice.randf_range(0.08, 0.22)
			var colour: Color = usual.lerp(leaves[dice.randi() % leaves.size()].colour, 0.35)
			var light := Vector2(0.38, 1.05) * lerpf(0.80, 1.12, up) * dice.randf_range(0.85, 1.12)
			var out := Vector3(along.x, 0.0, along.z).normalized()
			var side := out.cross(Vector3.UP) * (along.length() * 0.80 + 0.45) * (1.5 if far else 1.0)
			var normal := out + Vector3.UP * 0.75
			var hang := Vector3.DOWN * (along.length() * 0.42 + 0.20) * (1.5 if far else 1.0)
			if twin == 0:
				cards.add(CURTAIN, from + hang * 0.36, hang, along, normal, colour, light * 0.85)
			if far:
				cards.add(BOUGH, from, side, along, normal, colour, light)
				continue
			var fold := Vector3.UP * along.length() * 0.10                 # gałąź jest dachem: boki niżej niż środek
			cards.add(BOUGH, from - side * 0.25 - fold * 0.5, side * 0.5 + fold, along, normal - side.normalized() * 0.4, colour, light, 0.0, 0.5)
			cards.add(BOUGH, from + side * 0.25 - fold * 0.5, side * 0.5 - fold, along, normal + side.normalized() * 0.4, colour, light, 0.5, 1.0)
	var top := Vector3(0, high, 0)
	for turn in 3:
		var across := Vector3.RIGHT.rotated(Vector3.UP, turn * PI / 3.0) * 1.1
		cards.add(YOUNG_SPRUCE, top - Vector3.UP * 1.5, across, Vector3.UP * 2.1, Vector3.UP, usual, Vector2(0.9, 1.15))


## Krzew o wymiarach modelu z Kuźni
static func bush(key: String) -> Array:
	var plan: Array = BUSHES[key]
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(key)
	var cards := Card.new()
	_shrub(cards, plan[0], Vector3.ZERO, plan[1], plan[2], plan[3], plan[4], plan[5], dice)
	return [_finished(cards, ArrayMesh.new(), Vector3.ONE, plan[2], 0.09)]


## Gęste zarośla: krzewy, jeżyny i pędy zrośnięte w jedną kępę o średnicy `wide` metrów
static func thicket(wide: float, seed_value: int) -> Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_value
	var cards := Card.new()
	for index in 15:
		var away := sqrt((index + 0.3) / 15.0) * wide * 0.42 * dice.randf_range(0.8, 1.15)
		var at := Vector3.RIGHT.rotated(Vector3.UP, index * 2.4 + dice.randf() * 0.6) * away
		var tall := lerpf(3.0, 1.2, index / 14.0) * dice.randf_range(0.75, 1.25)       # w środku najwyższe
		var cell: int = [SHRUB, SHOOTS, SHOOTS, BRAMBLE][index % 4]
		var colour: Color = [GREEN, OLIVE, Color(0.120, 0.170, 0.045), Color(0.080, 0.105, 0.030)][index % 4]
		_shrub(cards, cell, at, dice.randf_range(0.85, 1.30), tall, 4, 3, colour, dice)
	return [_finished(cards, ArrayMesh.new(), Vector3.ONE, 3.0, 0.12)]


## Młodnik: posadzone w rzędach młode drzewka, kwadrat o boku `wide` metrów
static func young_stand(spruce: bool, wide: float, seed_value: int) -> Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_value
	var cards := Card.new()
	var rows := roundi(wide / 1.7)
	for row in rows:
		for index in rows:
			if dice.randf() < 0.08:                                                  # wypady
				continue
			var at := Vector3(index + 0.5 + dice.randf_range(-0.15, 0.15), 0, row + 0.5 + dice.randf_range(-0.10, 0.10)) * wide / rows - Vector3(wide, 0, wide) * 0.5
			var tall := dice.randf_range(2.2, 4.2)
			var turn := dice.randf() * PI
			var shade := dice.randf_range(0.85, 1.20)
			var leafy := GREEN.lerp(OLIVE, dice.randf())
			for blade in 3:
				var out := Vector3.RIGHT.rotated(Vector3.UP, turn + blade * PI / 3.0)
				var across := out * (tall * 0.62 if spruce else 2.1)
				cards.add(YOUNG_SPRUCE if spruce else SHOOTS, at - Vector3.UP * 0.1, across, Vector3.UP * tall, Vector3.UP + out * 0.2, SPRUCE if spruce else leafy, Vector2(0.45, 1.10) * shade)
			if spruce:                                                              # z góry widać okółki, nie krawędzie płatów
				for ring in 2:
					_facing(cards, BOUGH, at + Vector3.UP * tall * (0.35 + ring * 0.28), Vector3.UP, tall * (0.52 - ring * 0.18), Vector3.UP, SPRUCE, (0.75 + ring * 0.25) * shade, dice)
			else:
				for cap in 2:
					_facing(cards, BROAD, at + _any(dice) * 0.4 + Vector3.UP * tall * (0.50 + cap * 0.27), Vector3.UP + _any(dice) * 0.5, 1.8 - cap * 0.5, Vector3.UP, leafy, (0.80 + cap * 0.30) * shade, dice)
	return [_finished(cards, ArrayMesh.new(), CONIFER_TONE if spruce else Vector3.ONE, 4.0, 0.14)]


static func _shrub(cards: Card, cell: int, at: Vector3, radius: float, tall: float, blades: int, caps: int, colour: Color, dice: RandomNumberGenerator) -> void:
	for blade in blades:
		var out := Vector3.RIGHT.rotated(Vector3.UP, TAU * blade / blades + dice.randf_range(-0.3, 0.3))
		var across := out.cross(Vector3.UP).rotated(Vector3.UP, dice.randf_range(-0.4, 0.4)) * radius * dice.randf_range(1.25, 1.60)
		var up := (Vector3.UP + out * dice.randf_range(0.05, 0.28)) * tall * dice.randf_range(0.80, 1.0)
		cards.add(cell, at + out * radius * 0.34 - Vector3.UP * 0.05, across, up, out * 0.7 + Vector3.UP, colour, Vector2(0.40, 1.05) * dice.randf_range(0.85, 1.15))
	for cap in caps:                                                                 # kopuła: krzew ogląda się głównie z góry
		var out := Vector3.RIGHT.rotated(Vector3.UP, cap * 2.4)
		var away := sqrt((cap + 0.2) / caps) * 0.62
		_facing(cards, BROAD, at + out * radius * away + Vector3.UP * tall * (0.84 - away * away * 0.75), Vector3.UP + out * away * 1.3, radius * dice.randf_range(0.95, 1.25), out * away + Vector3.UP, colour, dice.randf_range(0.80, 1.15), dice)


## Płat o środku `at` zwrócony w stronę `facing`
static func _facing(cards: Card, cell: int, at: Vector3, facing: Vector3, size: float, normal: Vector3, colour: Color, light: float, dice: RandomNumberGenerator) -> void:
	var axis := facing.normalized()
	var across := axis.cross(Vector3.FORWARD if absf(axis.z) < 0.8 else Vector3.RIGHT).normalized().rotated(axis, dice.randf() * TAU)
	var up := axis.cross(across)
	cards.add(cell, at - up * size * 0.5, across * size, up * size, normal, colour, Vector2(light, light))


static func _any(dice: RandomNumberGenerator) -> Vector3:
	return Vector3(dice.randf_range(-1, 1), dice.randf_range(-0.6, 1), dice.randf_range(-1, 1))


static func _finished(cards: Card, into: ArrayMesh, tone: Vector3, tall_m: float, reach_m: float) -> Dictionary:
	var material := ShaderMaterial.new()
	material.shader = LOOK
	material.set_shader_parameter("twigs", TWIGS)
	material.set_shader_parameter("tone", tone)
	material.set_shader_parameter("tall_m", tall_m)
	material.set_shader_parameter("reach_m", reach_m)
	cards.surface.index()
	cards.surface.set_material(material)
	return {"mesh": cards.surface.commit(into), "transform": Transform3D.IDENTITY}


## Rozłączne kawałki siatki: {points, normals (po trójkątach), box, colour}
static func _pieces(arrays: Array, turn: Transform3D) -> Array[Dictionary]:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
	var parent := PackedInt32Array()
	parent.resize(points.size())
	var first := {}
	for i in points.size():
		parent[i] = first.get_or_add(points[i], i)
	for i in range(0, indices.size(), 3):
		var a := _root(parent, indices[i])
		parent[_root(parent, indices[i + 1])] = a
		parent[_root(parent, indices[i + 2])] = a
	var found := {}
	for i in indices:
		var root := _root(parent, i)
		var at := turn * points[i]
		if not found.has(root):
			found[root] = {"points": PackedVector3Array(), "normals": PackedVector3Array(), "box": AABB(at, Vector3.ZERO), "colour": colours[i]}
		found[root].points.append(at)
		found[root].normals.append((turn.basis * normals[i]).normalized())
		found[root].box = found[root].box.expand(at)
	var result: Array[Dictionary] = []
	result.assign(found.values())
	return result


static func _root(parent: PackedInt32Array, i: int) -> int:
	while parent[i] != i:
		i = parent[i]
	return i
