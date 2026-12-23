extends RefCounted
## Skałka z kilku bloków ściętych płaszczyznami: szeroka u dołu, łamana u góry, w zadanym obrysie.

## środek i półosie bloku jako ułamki obrysu; pierwszy jest główny, ostatnie to odłamki u podnóża
const BLOCKS := [
	[Vector2(0.06, -0.04), Vector3(0.33, 1.00, 0.36)], [Vector2(-0.17, 0.08), Vector3(0.27, 0.66, 0.34)],
	[Vector2(0.27, 0.10), Vector3(0.20, 0.46, 0.27)], [Vector2(-0.36, -0.20), Vector3(0.12, 0.24, 0.17)],
	[Vector2(0.30, -0.34), Vector3(0.10, 0.17, 0.13)],
]


static func build(box: AABB, seed_value: int) -> ArrayMesh:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_value
	var sphere := _sphere(2)
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var first := 0
	var middle := box.get_center()
	for block: Array in BLOCKS:
		var half := Vector3(block[1].x * box.size.x, block[1].y * box.end.y, block[1].z * box.size.z)
		var cuts := _cuts(dice)
		var turn := Basis(Vector3.UP, dice.randf_range(-0.5, 0.5))
		for way: Vector3 in sphere[0]:
			var reach := 1.25
			for cut: Plane in cuts:
				var toward := way.dot(cut.normal)
				if toward > 0.05:
					reach = minf(reach, cut.d / toward)
			var at := turn * (way * reach) * half
			surface.add_vertex(Vector3(middle.x + block[0].x * box.size.x + at.x, maxf(at.y, -0.6), middle.z + block[0].y * box.size.z + at.z))
		for index: int in sphere[1]:
			surface.add_index(first + index)
		first += sphere[0].size()
	surface.generate_normals()
	return surface.commit()


## Ściany pochylone do środka, a wierzch z trzech skośnych płaszczyzn zamiast jednej poziomej
static func _cuts(dice: RandomNumberGenerator) -> Array[Plane]:
	var cuts: Array[Plane] = []
	var start := dice.randf_range(0.0, TAU)
	for side in 7:
		var around := start + TAU * (side + dice.randf_range(-0.28, 0.28)) / 7.0
		cuts.append(Plane(Vector3(cos(around), dice.randf_range(0.10, 0.42), sin(around)).normalized(), dice.randf_range(0.74, 0.96)))
	for side in 3:
		var around := start + TAU * (side + dice.randf_range(-0.3, 0.3)) / 3.0
		cuts.append(Plane(Vector3(cos(around) * 0.62, 1.0, sin(around) * 0.62).normalized(), dice.randf_range(0.62, 0.84)))
	return cuts


static func _sphere(times: int) -> Array:
	var g := (1.0 + sqrt(5.0)) * 0.5
	var points: Array[Vector3] = []
	for corner: Vector3 in [Vector3(-1, g, 0), Vector3(1, g, 0), Vector3(-1, -g, 0), Vector3(1, -g, 0), Vector3(0, -1, g), Vector3(0, 1, g),
			Vector3(0, -1, -g), Vector3(0, 1, -g), Vector3(g, 0, -1), Vector3(g, 0, 1), Vector3(-g, 0, -1), Vector3(-g, 0, 1)]:
		points.append(corner.normalized())
	# Kolejność wierzchołków zgodna z ruchem wskazówek, tak Godot rozpoznaje przód
	var faces := [0, 5, 11, 0, 1, 5, 0, 7, 1, 0, 10, 7, 0, 11, 10, 1, 9, 5, 5, 4, 11, 11, 2, 10, 10, 6, 7, 7, 8, 1,
		3, 4, 9, 3, 2, 4, 3, 6, 2, 3, 8, 6, 3, 9, 8, 4, 5, 9, 2, 11, 4, 6, 10, 2, 8, 7, 6, 9, 1, 8]
	for step in times:
		var halves := {}
		var finer := []
		for i in range(0, faces.size(), 3):
			var mid := []
			for k in 3:
				var a: int = faces[i + k]
				var b: int = faces[i + (k + 1) % 3]
				var edge := Vector2i(mini(a, b), maxi(a, b))
				if not halves.has(edge):
					halves[edge] = points.size()
					points.append((points[a] + points[b]).normalized())
				mid.append(halves[edge])
			finer.append_array([faces[i], mid[0], mid[2], faces[i + 1], mid[1], mid[0], faces[i + 2], mid[2], mid[1], mid[0], mid[1], mid[2]])
		faces = finer
	return [points, faces]
