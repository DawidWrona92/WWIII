extends Node3D
## Powietrze, które się rusza: kurz z dróg w podmuchach, cienka mgła nad wodą i smugi nad pogorzeliskiem.
## Tylko obraz. Jest rzadkie z założenia, żeby nikt nie wziął go za zasłonę dymną, która działa w symulacji.

const DRIFT := preload("res://godot/air_life/drift.gdshader")
const REGION_M := 160.0
const DUST_SEEN_M := 520.0
const SMOKE_PUFFS := 30

enum Kind { DUST, SMOKE, MIST }

var material := ShaderMaterial.new()
var _rng := RandomNumberGenerator.new()
var _waiting: Dictionary = {}           # [rodzaj, kwadrat] -> [miejsce, barwa, opis]
var _batches: Array = []                # [rodzaj, węzeł]


func _init() -> void:
	_rng.seed = 1985
	material.shader = DRIFT
	var noise := FastNoiseLite.new()
	noise.seed = 9
	noise.frequency = 0.018
	noise.fractal_octaves = 4
	var picture := noise.get_seamless_image(256, 256)
	picture.generate_mipmaps()
	material.set_shader_parameter("billow", ImageTexture.create_from_image(picture))


## Sucha droga, plac albo orka
func dust(at: Vector3, colour := Color(0.62, 0.50, 0.36), size := 3.4) -> void:
	_put(Kind.DUST, at, Color(colour, 0.52), Color(_rng.randf(), _rng.randf_range(4.0, 7.5), size * _rng.randf_range(0.7, 1.4), 0.0))


func smoke(at: Vector3, alpha := 0.62) -> void:
	var life := _rng.randf_range(15.0, 19.0)
	for index in SMOKE_PUFFS:
		_put(Kind.SMOKE, at, Color(0.23, 0.22, 0.21, alpha), Color((index + _rng.randf() * 0.4) / SMOKE_PUFFS, life, 2.1, 1.0))


func mist(at: Vector3, size := 46.0, alpha := 0.20) -> void:
	_put(Kind.MIST, at, Color(0.86, 0.90, 0.95, alpha), Color(_rng.randf(), 60.0, size * _rng.randf_range(0.75, 1.3), 2.0))


func _put(kind: Kind, at: Vector3, colour: Color, about: Color) -> void:
	var key := [kind, Vector2i(floori(at.x / REGION_M), floori(at.z / REGION_M))]
	if not _waiting.has(key):
		_waiting[key] = []
	_waiting[key].append([at, colour, about])


## Raz, gdy wszystko ma już swoje miejsce
func build() -> void:
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	for key: Array in _waiting:
		var rows: Array = _waiting[key]
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.use_colors = true
		batch.use_custom_data = true
		batch.mesh = card
		batch.instance_count = rows.size()
		var middle := Vector3.ZERO
		for row: Array in rows:
			middle += row[0] / rows.size()
		var box := AABB()
		for index in rows.size():
			var place: Vector3 = rows[index][0] - middle
			batch.set_instance_transform(index, Transform3D(Basis.IDENTITY, place))
			batch.set_instance_color(index, rows[index][1])
			batch.set_instance_custom_data(index, rows[index][2])
			box = box.expand(place)
		var node := MultiMeshInstance3D.new()
		node.multimesh = batch
		node.material_override = material
		node.position = middle
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.custom_aabb = box.grow(40.0)
		add_child(node)
		_batches.append([key[0], node])
	_waiting.clear()
	set_view_distance(1.0)


## Ustawienia grafiki: na niskich zostaje tylko dym, na średnich kurz sięga bliżej
func set_view_distance(scale: float) -> void:
	for entry: Array in _batches:
		entry[1].visible = entry[0] == Kind.SMOKE or scale > 0.5
		if entry[0] == Kind.DUST:
			entry[1].visibility_range_end = DUST_SEEN_M * scale
