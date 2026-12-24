extends RefCounted
## Co zostaje z rzeczy stojących w miejscu wybuchu. Płot albo mur zostaje rozerwany na własne deski i kamienie, które lądują wokół leja.

const SMALL_M := 1.3                    # dłuższe części pękają, krótsze wylatują w całości
const PLANTS := ["crop_", "grass", "tuft", "bramble", "sapling", "fern", "reed", "understory", "thicket", "gardenbed"]
const TALL := ["tree", "street_lamp", "crossing_sign", "road_post", "bollard", "washline"]
const HEAVY := ["vehicle__", "hay_stack", "timber_trailer", "rainbarrel", "bin", "trough"]
const LASTING := ["bridge", "wood_bridge", "streets", "scree", "outcrop", "fountain", "road_town"]


static func fate(key: String) -> String:
	for kind: Array in [[LASTING, "stays"], [PLANTS, "gone"], [TALL, "falls"], [HEAVY, "thrown"]]:
		for start: String in kind[0]:
			if key.begins_with(start):
				return kind[1]
	return "torn"


## Przewrócone na zewnątrz leja; korzeń albo podstawa zostaje najbliżej wału
static func fallen(stood: Transform3D, at: Vector2, radius: float, height: Callable, dice: RandomNumberGenerator) -> Transform3D:
	var away := Vector2(stood.origin.x, stood.origin.z) - at
	var out := away.normalized() if away.length() > 0.05 else Vector2.from_angle(dice.randf() * TAU)
	var foot := at + out * maxf(away.length(), radius * 1.05)
	var tip := foot + out * 2.0
	var rise := atan2(height.call(tip.x, tip.y) - height.call(foot.x, foot.y), 2.0)
	var axis := Vector3(out.y, 0.0, -out.x)
	return Transform3D(Basis(axis, PI * 0.5 - rise - dice.randf_range(0.02, 0.10)) * stood.basis, Vector3(foot.x, height.call(foot.x, foot.y) + 0.10, foot.y))


## Siatka w układzie leja (początek w `at` na wysokości `level`): to, co stoi dalej, zostaje; reszta leży wokół
static func tear(mesh: Mesh, stood: Transform3D, at: Vector2, level: float, radius: float, height: Callable, dice: RandomNumberGenerator) -> ArrayMesh:
	var result := ArrayMesh.new()
	var origin := Vector3(at.x, level, at.y)
	var along := Vector3(stood.basis.x.x, 0.0, stood.basis.x.z).normalized()
	var turned := stood.basis.orthonormalized()
	for index in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(index)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var order := PackedInt32Array() if arrays[Mesh.ARRAY_INDEX] == null else arrays[Mesh.ARRAY_INDEX] as PackedInt32Array
		if order.is_empty():
			order = PackedInt32Array(range(points.size()))
		var corners: Array = []
		corners.resize(points.size())
		for i in points.size():
			corners[i] = [stood * points[i] - origin, turned * normals[i],
				arrays[Mesh.ARRAY_TEX_UV][i] if arrays[Mesh.ARRAY_TEX_UV] != null else Vector2.ZERO,
				arrays[Mesh.ARRAY_TEX_UV2][i] if arrays[Mesh.ARRAY_TEX_UV2] != null else Vector2.ZERO,
				arrays[Mesh.ARRAY_COLOR][i] if arrays[Mesh.ARRAY_COLOR] != null else Color.WHITE]
		var kept: Array = []
		for part: Array in _parts(points, order):
			var box := AABB(corners[part[0]][0], Vector3.ZERO)
			for i: int in part:
				box = box.expand(corners[i][0])
			var middle := box.get_center()
			var faces: Array = []
			for i in range(0, part.size(), 3):
				faces.append([corners[part[i]], corners[part[i + 1]], corners[part[i + 2]]])
			if box.get_longest_axis_size() < SMALL_M:
				if Vector2(middle.x, middle.z).length() > radius * dice.randf_range(1.12, 1.30):
					kept.append_array(faces)
				elif dice.randf() < 0.75:
					kept.append_array(_flung(faces, origin, radius, height, dice))
				continue
			var share := middle.dot(along)
			var gap := (Vector3(middle.x, 0.0, middle.z) - along * share).length()
			var edge := radius * 1.15
			if gap > edge:
				kept.append_array(faces)
				continue
			var half := sqrt(edge * edge - gap * gap)
			var from := -half - dice.randf_range(0.0, 0.35)
			var to := half + dice.randf_range(0.0, 0.35)
			kept.append_array(_cut(faces, along, from))
			kept.append_array(_cut(faces, -along, -to))
			var inner := _cut(_cut(faces, along, to), -along, -from)
			var broken := lerpf(from, to, dice.randf_range(0.3, 0.7))
			if corners[part[0]][3].x > 0.6:         # ciemny rdzeń murku z drywall.gd to nie deska
				continue
			for piece: Array in [_cut(inner, along, broken), _cut(inner, -along, -broken)]:
				if dice.randf() < 0.8:
					kept.append_array(_flung(piece, origin, radius, height, dice))
		if kept.is_empty():
			continue
		var surface := SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		for face: Array in kept:
			for corner: Array in face:
				surface.set_normal(corner[1])
				surface.set_uv(corner[2])
				surface.set_uv2(corner[3])
				surface.set_color(corner[4])
				surface.add_vertex(corner[0])
		surface.index()
		if arrays[Mesh.ARRAY_TEX_UV] != null:
			surface.generate_tangents()
		surface.set_material(mesh.surface_get_material(index))
		surface.commit(result)
	return result


## Części siatki, które się nie stykają: deska, słupek, kamień
static func _parts(points: PackedVector3Array, order: PackedInt32Array) -> Array:
	var same: Dictionary = {}
	var root := PackedInt32Array()
	root.resize(points.size())
	for i in points.size():
		var key := Vector3i((points[i] * 500.0).round())
		root[i] = same.get_or_add(key, i)
	for i in range(0, order.size(), 3):
		var a := _top(root, order[i])
		for corner: int in [order[i + 1], order[i + 2]]:
			root[_top(root, corner)] = a
	var found: Dictionary = {}
	for i in range(0, order.size(), 3):
		var key := _top(root, order[i])
		if not found.has(key):
			found[key] = []
		found[key].append_array([order[i], order[i + 1], order[i + 2]])
	return found.values()


static func _top(root: PackedInt32Array, i: int) -> int:
	while root[i] != i:
		i = root[i]
	return i


## Zostaje to, co wzdłuż `way` leży przed `limit`
static func _cut(faces: Array, way: Vector3, limit: float) -> Array:
	var kept: Array = []
	for face: Array in faces:
		var shape: Array = []
		for i in 3:
			var a: Array = face[i]
			var b: Array = face[(i + 1) % 3]
			var here: float = limit - (a[0] as Vector3).dot(way)
			var there: float = limit - (b[0] as Vector3).dot(way)
			if here >= 0.0:
				shape.append(a)
			if (here >= 0.0) != (there >= 0.0):
				var t := here / (here - there)
				shape.append([a[0].lerp(b[0], t), a[1].lerp(b[1], t), a[2].lerp(b[2], t), a[3].lerp(b[3], t), a[4].lerp(b[4], t)])
		for i in range(2, shape.size()):
			kept.append([shape[0], shape[i - 1], shape[i]])
	return kept


static func _flung(faces: Array, origin: Vector3, radius: float, height: Callable, dice: RandomNumberGenerator) -> Array:
	if faces.is_empty():
		return []
	var box := AABB(faces[0][0][0], Vector3.ZERO)
	for face: Array in faces:
		for corner: Array in face:
			box = box.expand(corner[0])
	var middle := box.get_center()
	var way := Vector2(middle.x, middle.z).angle() + dice.randf_range(-0.9, 0.9)
	var land := Vector2.from_angle(way) * radius * (1.25 + 1.5 * pow(dice.randf(), 1.6))
	var tip := middle                      # najdalszy punkt wyznacza długość kawałka; ma leżeć, nie sterczeć
	for face: Array in faces:
		for corner: Array in face:
			if middle.distance_squared_to(corner[0]) > middle.distance_squared_to(tip):
				tip = corner[0]
	var long := (tip - middle).normalized()
	var flat := Vector3.RIGHT if absf(long.y) > 0.99 else Vector3(long.x, 0.0, long.z).normalized()
	var lie := Basis(Quaternion(long, flat)) if long.length() > 0.5 else Basis.IDENTITY
	var spin := Basis(Vector3.UP, dice.randf() * TAU) * Basis(Vector3.RIGHT, dice.randf_range(-0.10, 0.10)) * lie
	var under := 0.0
	for face: Array in faces:
		for corner: Array in face:
			under = minf(under, (spin * (corner[0] - middle)).y)
	var down := Vector3(land.x, height.call(origin.x + land.x, origin.z + land.y) - origin.y - under - 0.03, land.y)
	var moved: Array = []
	for face: Array in faces:
		moved.append(face.map(func(c: Array) -> Array: return [spin * (c[0] - middle) + down, spin * c[1], c[2], c[3], c[4]]))
	return moved
