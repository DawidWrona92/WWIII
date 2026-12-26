extends RefCounted
## Terrain and collision use the same height field, samples and triangle winding.

var values: PackedFloat32Array
var columns: int
var rows: int
var cell: float
var width: float
var length: float
## The diagonal of a cell: 1 from its +x corner to its +z corner, -1 from its first corner to the far one.
var diagonal := 1
## Bridge decks above the ground: {"a": [x, y, z], "b": [x, y, z], "widthM"}.
var decks: Array[Dictionary] = []
var deck_areas: Array[Rect2] = []
## Sidewalks: pieces [inner a, inner b, outer a (x, z), heights of inner a, inner b, outer a, outer b], found by 4 m square.
var walks: Dictionary = {}
const WALK_CELL_M := 4.0
## Shell craters [x, z, radius] by 8 m square: they deepen the ground everywhere it is asked for, the baked heights stay as they are.
var pits: Dictionary = {}
const PIT_CELL_M := 8.0
const PIT_REACH := 1.55                # of the radius: bowl and the bank of thrown earth

func _init(config: Dictionary, heights: PackedFloat32Array) -> void:
	columns = int(config.columns)
	rows = int(config.rows)
	cell = float(config.cell)
	width = (columns - 1) * cell
	length = (rows - 1) * cell
	values = heights
	diagonal = int(config.get("diagonal", 1))
	for deck: Dictionary in config.get("decks", []):
		decks.append(deck)
		var a := Vector2(deck.a[0], deck.a[2])
		var b := Vector2(deck.b[0], deck.b[2])
		var reach := Vector2.ONE * float(deck.widthM) / 2.0
		var area := Rect2(a, Vector2.ZERO).expand(b)
		deck_areas.append(Rect2(area.position - reach, area.size + reach * 2.0))
	for walk: Dictionary in config.get("walks", []):
		for i in walk.inner.size() - 1:
			var piece: Array = [walk.inner[i], walk.inner[i + 1], walk.outer[i], walk.outer[i + 1]]
			var area := Rect2(piece[0][0], piece[0][2], 0, 0)
			for p: Array in piece:
				area = area.expand(Vector2(p[0], p[2]))
			var found := PackedFloat32Array([piece[0][0], piece[0][2], piece[1][0], piece[1][2], piece[2][0], piece[2][2],
				piece[0][1], piece[1][1], piece[2][1], piece[3][1]])
			var from := Vector2i((area.position / WALK_CELL_M).floor())
			var to := Vector2i((area.end / WALK_CELL_M).floor())
			for cz in range(from.y, to.y + 1):
				for cx in range(from.x, to.x + 1):
					if not walks.has(Vector2i(cx, cz)):
						walks[Vector2i(cx, cz)] = []
					walks[Vector2i(cx, cz)].append(found)


func vertex_height(ix: int, iz: int) -> float:
	return values[clampi(iz, 0, rows - 1) * columns + clampi(ix, 0, columns - 1)]


## Height a unit stands at: a bridge deck or a sidewalk where there is one, the ground elsewhere.
func height_at(x: float, z: float) -> float:
	var point := Vector2(x, z)
	for i in decks.size():
		if not deck_areas[i].has_point(point):
			continue
		var a := Vector3(decks[i].a[0], decks[i].a[1], decks[i].a[2])
		var b := Vector3(decks[i].b[0], decks[i].b[1], decks[i].b[2])
		var along := Vector2(b.x - a.x, b.z - a.z)
		var offset := point - Vector2(a.x, a.z)
		var t := offset.dot(along) / along.length_squared()
		if t >= 0.0 and t <= 1.0 and absf(offset.cross(along)) / along.length() <= float(decks[i].widthM) / 2.0:
			return lerpf(a.y, b.y, t)
	for q: PackedFloat32Array in [] if not pits.is_empty() and pit_near(x, z) < 1.4 else walks.get(Vector2i(floori(x / WALK_CELL_M), floori(z / WALK_CELL_M)), []):
		var a := Vector2(q[0], q[1])
		var along := Vector2(q[2], q[3]) - a
		var across := Vector2(q[4], q[5]) - a
		var turn := along.cross(across)
		var t := (point - a).cross(across) / turn
		var u := along.cross(point - a) / turn
		if t >= -0.02 and t <= 1.02 and u >= 0.0 and u <= 1.0:
			return lerpf(lerpf(q[6], q[7], t), lerpf(q[8], q[9], t), u)
	return ground_at(x, z)


## The ground's normal as its mesh is lit: between the normals of the grid's points.
func normal_at(x: float, z: float) -> Vector3:
	var p := Vector2(clampf(x, 0, width), clampf(z, 0, length)) / cell
	var ix := mini(floori(p.x), columns - 2)
	var iz := mini(floori(p.y), rows - 2)
	var u := p.x - ix
	var v := p.y - iz
	return _grid_normal(ix, iz).lerp(_grid_normal(ix + 1, iz), u).lerp(
		_grid_normal(ix, iz + 1).lerp(_grid_normal(ix + 1, iz + 1), u), v).normalized()


func _grid_normal(x: int, z: int) -> Vector3:
	return Vector3(vertex_height(x - 1, z) - vertex_height(x + 1, z), 2 * cell, vertex_height(x, z - 1) - vertex_height(x, z + 1)).normalized()


func dig(at: Vector2, radius: float) -> void:
	var reach := Vector2.ONE * radius * PIT_REACH
	var from := Vector2i(((at - reach) / PIT_CELL_M).floor())
	var to := Vector2i(((at + reach) / PIT_CELL_M).floor())
	for cz in range(from.y, to.y + 1):
		for cx in range(from.x, to.x + 1):
			var key := Vector2i(cx, cz)
			if not pits.has(key):
				pits[key] = []
			pits[key].append(Vector3(at.x, at.y, radius))


## Distance from the middle of a crater, 1 at the edge of its bowl. The edge is no circle.
static func pit_far(pit: Vector3, x: float, z: float) -> float:
	var off := Vector2(x - pit.x, z - pit.y)
	var turn := off.angle() + pit.x
	return off.length() / pit.z * (1.0 + 0.055 * sin(turn * 3.0) + 0.035 * sin(turn * 5.0 + pit.y) + 0.02 * sin(turn * 9.0))


## The nearest crater's `pit_far` here; far away 9.
func pit_near(x: float, z: float) -> float:
	var near := 9.0
	for pit: Vector3 in pits.get(Vector2i(floori(x / PIT_CELL_M), floori(z / PIT_CELL_M)), []):
		near = minf(near, pit_far(pit, x, z))
	return near


## How much the craters raise or lower the ground here.
func pit_at(x: float, z: float) -> float:
	var change := 0.0
	for pit: Vector3 in pits.get(Vector2i(floori(x / PIT_CELL_M), floori(z / PIT_CELL_M)), []):
		var far := pit_far(pit, x, z)
		if far < PIT_REACH:
			change += pit.z * (0.11 * exp(-pow((far - 1.08) / 0.17, 2.0)) - 0.42 * (1.0 - smoothstep(0.25, 1.05, far))) * (1.0 - smoothstep(1.25, PIT_REACH, far))
	return change


func ground_at(x: float, z: float) -> float:
	return plain_at(x, z) if pits.is_empty() else plain_at(x, z) + pit_at(x, z)


## The baked ground, without craters.
func plain_at(x: float, z: float) -> float:
	var p := Vector2(clampf(x, 0, width), clampf(z, 0, length)) / cell
	var ix := mini(floori(p.x), columns - 2)
	var iz := mini(floori(p.y), rows - 2)
	var u := p.x - ix
	var v := p.y - iz
	var a := vertex_height(ix, iz)
	var b := vertex_height(ix + 1, iz)
	var c := vertex_height(ix, iz + 1)
	var d := vertex_height(ix + 1, iz + 1)
	if diagonal < 0:
		return a + u * (b - a) + v * (d - b) if u >= v else a + v * (c - a) + u * (d - c)
	if u + v <= 1.0:
		return a + u * (b - a) + v * (c - a)
	return d + (1.0 - u) * (c - d) + (1.0 - v) * (b - d)


func chunk(x0: int, z0: int, x1: int, z1: int) -> ArrayMesh:
	var stride := x1 - x0 + 1
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var indices := PackedInt32Array()
	for z in range(z0, z1 + 1):
		for x in range(x0, x1 + 1):
			var dh_x := (vertex_height(x + 1, z) - vertex_height(x - 1, z)) / (2 * cell)
			var dh_z := (vertex_height(x, z + 1) - vertex_height(x, z - 1)) / (2 * cell)
			vertices.append(Vector3(x * cell, vertex_height(x, z), z * cell))
			normals.append(Vector3(-dh_x, 1.0, -dh_z).normalized())
			var tangent := Vector3(1, dh_x, 0).normalized()
			tangents.append_array(PackedFloat32Array([tangent.x, tangent.y, tangent.z, -1.0]))
			if x < x1 and z < z1:
				var a := (z - z0) * stride + x - x0
				indices.append_array(PackedInt32Array([a, a + 1, a + stride, a + 1, a + stride + 1, a + stride] if diagonal > 0
					else [a, a + 1, a + stride + 1, a, a + stride + 1, a + stride]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
