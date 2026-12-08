extends RefCounted
## Terrain and collision use the same height field, samples and triangle winding.

var values: PackedFloat32Array
var columns: int
var rows: int
var cell: float
var width: float
var length: float

func _init(config: Dictionary, heights: PackedFloat32Array) -> void:
	columns = int(config.columns)
	rows = int(config.rows)
	cell = float(config.cell)
	width = (columns - 1) * cell
	length = (rows - 1) * cell
	values = heights


func vertex_height(ix: int, iz: int) -> float:
	return values[clampi(iz, 0, rows - 1) * columns + clampi(ix, 0, columns - 1)]


func height_at(x: float, z: float) -> float:
	var p := Vector2(clampf(x, 0, width), clampf(z, 0, length)) / cell
	var ix := mini(floori(p.x), columns - 2)
	var iz := mini(floori(p.y), rows - 2)
	var u := p.x - ix
	var v := p.y - iz
	var a := vertex_height(ix, iz)
	var b := vertex_height(ix + 1, iz)
	var c := vertex_height(ix, iz + 1)
	var d := vertex_height(ix + 1, iz + 1)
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
				indices.append_array(PackedInt32Array([a, a + 1, a + stride, a + 1, a + stride + 1, a + stride]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
