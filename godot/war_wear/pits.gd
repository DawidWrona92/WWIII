extends RefCounted
## Leje jako prawdziwe zagłębienia. Siatka terenu ma za duże oczka na lej, więc oczka pod lejem znikają z kafla,
## a ich miejsce zajmuje gęsta łata z tym samym materiałem. Wysokość dla żołnierzy i pojazdów daje `terrain.dig`.

const FINE := 12                        # tyle podziałów ma bok jednego oczka
const REACH := 1.7                      # jak PIT_REACH w terrain_mesh.gd

var texture: ImageTexture               # 1 px na metr: gdzie lej zdjął trawę, uprawy i jezdnię
var _terrain: RefCounted
var _step: int
var _image: Image
var _tiles: Dictionary                  # kafel -> Node3D, którego pierwszym dzieckiem jest siatka terenu
var _arrays: Dictionary = {}            # kafel -> tablice jego siatki bez zakrytych oczek
var _cells: Dictionary = {}             # kafel -> {oczko: true}


func _init(terrain: RefCounted, chunk_cells: int, tiles: Dictionary) -> void:
	_terrain = terrain
	_step = chunk_cells
	_tiles = tiles
	_image = Image.create(roundi(terrain.width) + 1, roundi(terrain.length) + 1, false, Image.FORMAT_R8)
	texture = ImageTexture.create_from_image(_image)


## Każdy lej to Vector3(x, z, promień); teren musi je już znać (`terrain.dig`)
func open(craters: Array) -> void:
	var changed: Dictionary = {}
	for crater: Vector3 in craters:
		_stamp(crater)
		var reach := crater.z * REACH
		for z in range(maxi(0, floori((crater.y - reach) / _terrain.cell)), mini(_terrain.rows - 2, floori((crater.y + reach) / _terrain.cell)) + 1):
			for x in range(maxi(0, floori((crater.x - reach) / _terrain.cell)), mini(_terrain.columns - 2, floori((crater.x + reach) / _terrain.cell)) + 1):
				var tile := Vector2i(x / _step, z / _step)
				if not changed.has(tile):
					changed[tile] = true
				if not _cells.has(tile):
					_cells[tile] = {}
				_cells[tile][Vector2i(x, z)] = _patch(x, z)
	texture.update(_image)
	for tile: Vector2i in changed:
		_rebuild(tile)


func _stamp(crater: Vector3) -> void:
	var reach := crater.z * REACH
	for y in range(maxi(0, floori(crater.y - reach)), mini(_image.get_height() - 1, ceili(crater.y + reach)) + 1):
		for x in range(maxi(0, floori(crater.x - reach)), mini(_image.get_width() - 1, ceili(crater.x + reach)) + 1):
			var share := 1.0 - smoothstep(1.0, 1.8, _terrain.pit_far(crater, x, y))
			_image.set_pixel(x, y, Color(maxf(_image.get_pixel(x, y).r, share), 0.0, 0.0))


func _patch(cx: int, cz: int) -> Array:
	var side := FINE + 3                # o jeden punkt szerzej z każdej strony, na normalne
	var gap: float = _terrain.cell / FINE
	var from := Vector2(cx, cz) * float(_terrain.cell)
	var dents := PackedFloat32Array()
	dents.resize(side * side)
	for z in side:
		for x in side:
			dents[z * side + x] = _terrain.pit_at(from.x + (x - 1) * gap, from.y + (z - 1) * gap)
	var corners: Array[Vector3] = []
	for corner: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
		var n: Vector3 = _terrain._grid_normal(cx + corner.x, cz + corner.y)
		corners.append(n / n.y)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var marks := PackedVector2Array()   # ziemia leja w terrain.gdshader: odległość od środka, 1 to brzeg misy
	var kinds := PackedVector2Array()
	for z in FINE + 1:
		for x in FINE + 1:
			var at := (z + 1) * side + x + 1
			var here := from + Vector2(x, z) * gap
			marks.append(Vector2(_terrain.pit_near(here.x, here.y), 0.0))
			kinds.append(Vector2(9.0, 0.0))
			points.append(Vector3(here.x, _terrain.plain_at(here.x, here.y) + dents[at], here.y))
			var u := float(x) / FINE
			var normal := corners[0].lerp(corners[1], u).lerp(corners[2].lerp(corners[3], u), float(z) / FINE)
			normal = Vector3(normal.x - (dents[at + 1] - dents[at - 1]) / (2.0 * gap), 1.0, normal.z - (dents[at + side] - dents[at - side]) / (2.0 * gap)).normalized()
			normals.append(normal)
			var tangent := Vector3(normal.y, -normal.x, 0.0).normalized()
			tangents.append_array(PackedFloat32Array([tangent.x, tangent.y, 0.0, -1.0]))
	return [points, normals, tangents, marks, kinds]


func _rebuild(tile: Vector2i) -> void:
	var ground: MeshInstance3D = _tiles[tile].get_child(0)
	if not _arrays.has(tile):
		_arrays[tile] = ground.mesh.surface_get_arrays(0)
	var arrays: Array = _arrays[tile]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var wide := mini(_step, _terrain.columns - 1 - tile.x * _step)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var faces := PackedInt32Array()
	var marks := PackedVector2Array()
	var kinds := PackedVector2Array()
	for cell: Vector2i in _cells[tile]:
		var first := ((cell.y - tile.y * _step) * wide + cell.x - tile.x * _step) * 6
		for i in 6:
			indices[first + i] = 0      # trójkąt bez pola, czyli dziura
		var base := points.size()
		points.append_array(_cells[tile][cell][0])
		normals.append_array(_cells[tile][cell][1])
		tangents.append_array(_cells[tile][cell][2])
		marks.append_array(_cells[tile][cell][3])
		kinds.append_array(_cells[tile][cell][4])
		for z in FINE:
			for x in FINE:
				var a := base + z * (FINE + 1) + x
				faces.append_array(PackedInt32Array([a, a + 1, a + FINE + 1, a + 1, a + FINE + 2, a + FINE + 1]))
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	ground.mesh = mesh
	var patch: MeshInstance3D = _tiles[tile].get_node_or_null("Pits")
	if patch == null:
		patch = MeshInstance3D.new()
		patch.name = "Pits"
		patch.material_override = ground.material_override
		_tiles[tile].add_child(patch)
	var made := []
	made.resize(Mesh.ARRAY_MAX)
	made[Mesh.ARRAY_VERTEX] = points
	made[Mesh.ARRAY_NORMAL] = normals
	made[Mesh.ARRAY_TANGENT] = tangents
	made[Mesh.ARRAY_TEX_UV] = marks
	made[Mesh.ARRAY_TEX_UV2] = kinds
	made[Mesh.ARRAY_INDEX] = faces
	var dense := ArrayMesh.new()
	dense.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, made)
	patch.mesh = dense
