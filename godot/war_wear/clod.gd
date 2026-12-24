extends RefCounted
## Grudy wyrzuconej ziemi: dużo drobnych, mało dużych, wciśnięte w grunt, najgęściej na wale leja.

const LOOK := preload("res://godot/war_wear/clod.gdshader")
const SHOWN_M := 130.0
const LOOSE := "war_loose"             # drobiazgi na gruncie, które wymiata następny pocisk
const FINE_M := 0.10                    # mniejsze mają prostszą bryłę
static var _made: Array[ArrayMesh] = []


static func mesh(fine: bool) -> ArrayMesh:
	if _made.is_empty():
		_made = [_lump(0, 5), _lump(1, 9)]
	return _made[1 if fine else 0]


## Wszystkie grudy jednego leja
static func around(at: Vector2, radius: float, height: Callable, dice: RandomNumberGenerator) -> Node3D:
	var holder := Node3D.new()
	holder.position = Vector3(at.x, height.call(at.x, at.y), at.y)
	var rows: Array = [[], []]
	for index in int(radius * 150.0):
		var size := lerpf(0.035, 0.25, pow(dice.randf(), 5.0))
		var off := Vector2.from_angle(dice.randf() * TAU) * radius * (0.55 + 0.45 * dice.randf() if dice.randf() < 0.25 else 1.0 + absf(dice.randfn(0.0, 0.5)))
		var spin := Basis.from_euler(Vector3(dice.randf_range(-0.5, 0.5), dice.randf() * TAU, dice.randf_range(-0.5, 0.5)))
		var shape := spin.scaled_local(Vector3(dice.randf_range(0.9, 1.4), dice.randf_range(0.55, 0.85), dice.randf_range(0.8, 1.2)) * size)
		var y: float = height.call(at.x + off.x, at.y + off.y) - holder.position.y + size * 0.12
		rows[1 if size > FINE_M else 0].append([Transform3D(shape, Vector3(off.x, y, off.y)),
			Color(0.27, 0.21, 0.155).lerp(Color(0.38, 0.31, 0.235), dice.randf()).srgb_to_linear()])
	for fine in 2:
		holder.add_child(batch(mesh(fine == 1), rows[fine]))
	return holder


## Wybuch zabiera drobiazgi, które inaczej zawisłyby nad nowym lejem
static func sweep(tree: SceneTree, at: Vector2, radius: float) -> void:
	for node: MultiMeshInstance3D in tree.get_nodes_in_group(LOOSE):
		var here := node.global_position
		if Vector2(here.x, here.z).distance_to(at) > 40.0 + radius:
			continue
		var pile := node.multimesh
		for index in pile.instance_count:
			var place := pile.get_instance_transform(index)
			if Vector2(here.x + place.origin.x, here.z + place.origin.z).distance_to(at) < radius * 1.4:
				pile.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), place.origin))


static func batch(shape: Mesh, rows: Array) -> MultiMeshInstance3D:
	var pile := MultiMesh.new()
	pile.transform_format = MultiMesh.TRANSFORM_3D
	pile.use_colors = true
	pile.mesh = shape
	pile.instance_count = rows.size()
	for index in rows.size():
		pile.set_instance_transform(index, rows[index][0])
		pile.set_instance_color(index, rows[index][1])
	var node := MultiMeshInstance3D.new()
	node.multimesh = pile
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = SHOWN_M
	node.add_to_group(LOOSE)
	return node


## Dwudziestościan, raz podzielony i pognieciony; średnica około 1
static func _lump(splits: int, seed_value: int) -> ArrayMesh:
	var g := (1.0 + sqrt(5.0)) / 2.0
	var points: Array[Vector3] = []
	for a: float in [-1.0, 1.0]:
		for b: float in [-g, g]:
			points.append_array([Vector3(a, b, 0), Vector3(0, a, b), Vector3(b, 0, a)])
	var faces: Array = []
	for i in 12:
		for j in range(i + 1, 12):
			for k in range(j + 1, 12):
				if maxf(points[i].distance_to(points[j]), maxf(points[j].distance_to(points[k]), points[i].distance_to(points[k]))) < 2.1:
					faces.append([points[i], points[j], points[k]])
	for step in splits:
		var smaller: Array = []
		for f: Array in faces:
			var ab: Vector3 = (f[0] + f[1]) * 0.5
			var bc: Vector3 = (f[1] + f[2]) * 0.5
			var ca: Vector3 = (f[2] + f[0]) * 0.5
			smaller.append_array([[f[0], ab, ca], [ab, f[1], bc], [ca, bc, f[2]], [ab, bc, ca]])
		faces = smaller
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.frequency = 0.9
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(0)            # ziemia się obsypuje, ostre krawędzie ma dopiero kamień
	for f: Array in faces:
		var out: Array = f.map(func(p: Vector3) -> Vector3: return p.normalized() * 0.5 * (1.0 + 0.55 * noise.get_noise_3dv(p.normalized())))
		if (out[1] - out[0]).cross(out[2] - out[0]).dot(out[0]) > 0.0:      # przód trójkąta jest zgodny z ruchem wskazówek
			out.reverse()
		for p: Vector3 in out:
			surface.add_vertex(p)
	surface.generate_normals()
	surface.index()
	var material := ShaderMaterial.new()
	material.shader = LOOK
	surface.set_material(material)
	return surface.commit()
