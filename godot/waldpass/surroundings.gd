extends Node3D
## Visual continuation beyond the AW-17 rectangle. All geometry here is render-only.

const INNER_REACH := 940.0
const FRINGE_STEPS := [0.0, 4.0, 12.0, 24.0, 43.0, 68.0, 100.0, 144.0, 195.0,
	252.0, 315.0, 392.0, 480.0, 578.0, 687.0, 808.0, INNER_REACH]
const TREELINE_M := 1550.0
var terrain: RefCounted
## Ways that go on beyond the map: polylines [x, z] from its edge outwards, and farms [x, z, yaw].
var west_road: Array
var east_road: Array
var west_stream: Array
var east_stream: Array
var farm_groups: Array
var half: Vector2
var reach_m: float
var maximum_seam_error := 0.0
## Heights round the edge of the map, one per terrain cell, and the same averaged over ever longer stretches (doubling).
var _rim: Array[PackedFloat32Array] = []
var vertex_count := 0
var render_tiles := 0
var tree_count := 0


func build(field: RefCounted, base_material: Material, camera_far: float, camera_offset: float, layout: Dictionary) -> void:
	terrain = field
	west_road = layout.west_road
	east_road = layout.east_road
	west_stream = layout.west_stream
	east_stream = layout.east_stream
	farm_groups = layout.farm_groups
	half = Vector2(field.width, field.length) * 0.5
	reach_m = camera_far + camera_offset
	_read_rim()
	var material: ShaderMaterial
	if base_material is ShaderMaterial:
		material = base_material as ShaderMaterial
		var ways := _segments()
		material.set_shader_parameter("outer_segments", ways)
		var limits := Vector2(INF, -INF)
		for way in ways:
			if way != Vector4.ZERO:
				limits = Vector2(minf(limits.x, minf(way.y, way.w)), maxf(limits.y, maxf(way.y, way.w)))
		material.set_shader_parameter("outer_ways", limits + Vector2(-10.0, 10.0))
		material.set_shader_parameter("surroundings_enabled", true)
	var near_steps := PackedFloat32Array(FRINGE_STEPS)
	var far_steps := PackedFloat32Array([INNER_REACH])
	var radius := INNER_REACH
	while radius < reach_m:
		radius = minf(reach_m, radius * 1.24 + 70.0)
		far_steps.append(radius)
	for side in 4:
		var cells := int((terrain.columns if side % 2 == 0 else terrain.rows) - 1)
		# Two kilometres of perimeter per tile would disable useful frustum culling.
		for start in range(0, cells, 100):
			var stop := mini(cells, start + 100)
			_tile(side, start, stop, cells, 1, near_steps, material)
			_tile(side, start, stop, cells, 1, far_steps, material)
	if material != null:
		var mask: Texture2D = material.get_shader_parameter("land_use")
		_groves(mask.get_image())
		_farms()


func outside_distance(p: Vector2) -> float:
	var outside := (p - half).abs() - half
	return maxf(maxf(outside.x, outside.y), 0.0)


func elevation(p: Vector2) -> float:
	if outside_distance(p) <= 0.0:
		return terrain.height_at(p.x, p.y)
	var radial := outside_distance(p)
	var dir := (p - half) / (half + Vector2.ONE * radial)
	var edge := half + dir * half
	var inwards := (edge - half).normalized() * 12.0
	var y: float = terrain.height_at(edge.x, edge.y)
	var inside: float = terrain.height_at(edge.x - inwards.x, edge.y - inwards.y)
	var tangency := clampf((y - inside) / 12.0, -0.62, 0.62)
	var foreland := _rim_height(edge, radial) + tangency * radial * exp(-radial / 20.0)
	foreland += smoothstep(25.0, 355.0, radial) * (57.0 * sin(p.x / 550.0 + p.y / 460.0)
		+ 28.0 * sin(p.x / 145.0 - p.y / 211.0) + 32.0 * sin(p.x / 760.0 - p.y / 580.0))
	var alpine := _alpine(p)
	var blend := smoothstep(95.0, 1330.0, radial)
	var height := lerpf(foreland, alpine, blend)
	# Split the saddle into two valleys with a graded road and adjacent stream floodplain.
	if radial < 1620.0:
		var west := p.x < half.x
		var river_path: Array = west_stream if west else east_stream
		var road_path: Array = west_road if west else east_road
		var river := _distance(p, river_path)
		var highway := _distance(p, road_path)
		var road_edge := 0.0 if west else float(terrain.width)
		var valley_y: float = terrain.height_at(road_edge, _edge_crossing(road_path)) - radial * 0.020 + 9.5 * sin(radial / 525.0)
		var even := smoothstep(0.0, 95.0, radial)
		var channel := minf(river, highway)
		var floodplain := (1.0 - smoothstep(34.0, 360.0, channel)) * (1.0 - smoothstep(1170.0, 1740.0, radial))
		height = lerpf(height, valley_y, even * floodplain)
		height -= (1.0 - smoothstep(2.4, 17.0, river)) * even * 1.15
	return height


func _rim_length() -> float:
	return 2.0 * (terrain.width + terrain.length)


## Distance along the edge of the map, clockwise from its north-west corner.
func _along_rim(edge: Vector2) -> float:
	if edge.y <= 0.01:
		return edge.x
	if edge.x >= terrain.width - 0.01:
		return terrain.width + edge.y
	if edge.y >= terrain.length - 0.01:
		return 2.0 * terrain.width + terrain.length - edge.x
	return _rim_length() - edge.y


func _read_rim() -> void:
	var count := int(round(_rim_length() / terrain.cell))
	var row := PackedFloat32Array()
	var corners := [Vector2.ZERO, Vector2(terrain.width, 0), Vector2(terrain.width, terrain.length), Vector2(0, terrain.length)]
	var side := 0
	var passed := 0.0
	for i in count:
		var s: float = i * terrain.cell
		while s - passed >= corners[side].distance_to(corners[(side + 1) % 4]) - 0.001:
			passed += corners[side].distance_to(corners[(side + 1) % 4])
			side += 1
		var p: Vector2 = corners[side].move_toward(corners[(side + 1) % 4], s - passed)
		row.append(terrain.height_at(p.x, p.y))
	_rim = [row]
	for level in range(1, 10):
		var step := 1 << (level - 1)
		var wider := PackedFloat32Array()
		for i in count:
			wider.append(0.25 * _rim[-1][(i - step + count) % count] + 0.5 * _rim[-1][i] + 0.25 * _rim[-1][(i + step) % count])
		_rim.append(wider)


## The edge's height as the ground beyond it continues it: exact at the edge, its gullies and ribs dissolving with distance.
func _rim_height(edge: Vector2, radial: float) -> float:
	var at: float = _along_rim(edge) / terrain.cell
	var level := clampf(log(1.0 + radial / 4.0) / log(2.0), 0.0, _rim.size() - 1.001)
	var count := _rim[0].size()
	var i := int(at) % count
	var j := (i + 1) % count
	var low := lerpf(_rim[int(level)][i], _rim[int(level)][j], fposmod(at, 1.0))
	var high := lerpf(_rim[int(level) + 1][i], _rim[int(level) + 1][j], fposmod(at, 1.0))
	return lerpf(low, high, fposmod(level, 1.0))


## Where a way leaves the map: its last point on the map's edge or inside it.
func _edge_crossing(path: Array) -> float:
	var z: float = path[0][1]
	for point: Array in path:
		if point[0] < 0.0 or point[0] > terrain.width:
			break
		z = point[1]
	return z


func _alpine(p: Vector2) -> float:
	var a := p - half
	var ripple := 40.0 * sin(a.x / 582.0 + 0.57 * sin(a.y / 635.0)) * cos(a.y / 306.0)
	ripple += 30.0 * sin(-a.x / 282.0 + a.y / 443.0) + 18.0 * sin(a.x / 92.0 + a.y / 131.0)
	var floor_y := 615.0 + ripple + 85.0 * sin(a.x / 1880.0 - a.y / 2010.0)
	# Sharp ridged limestone crests (1 - |sin|) instead of smooth rounded dunes.
	var r1 := 1.0 - absf(sin(a.x / 680.0 + 0.42 * sin(a.y / 490.0)))
	var r2 := 1.0 - absf(sin(a.x / 290.0 - a.y / 370.0))
	var r3 := 1.0 - absf(sin(a.x / 145.0 + a.y / 210.0))
	var sharp := pow(r1, 1.9) * 560.0 + pow(r2, 2.2) * 230.0 + pow(r3, 2.0) * 95.0
	var belt := Vector2(a.x, a.y + 2850.0 - 420.0 * sin(a.x / 1470.0))
	var north := exp(-pow(belt.y / (880.0 + 190.0 * cos(a.x / 2400.0)), 2))
	var rear := 390.0 * exp(-pow((a.y + 4950.0 + 640.0 * cos(a.x / 1960.0)) / 1520.0, 2))
	var south_axis := a.y - 2550.0 - 620.0 * sin(a.x / 1330.0 + 0.50)
	var south := exp(-pow(south_axis / (1160.0 + 195.0 * sin(a.x / 2150.0)), 2))
	return floor_y + north * (380.0 + sharp) + rear + south * (320.0 + sharp * 0.65)


func _distance(p: Vector2, path: Array) -> float:
	var best := INF
	for i in range(1, path.size()):
		var a := Vector2(path[i-1][0], path[i-1][1])
		var b := Vector2(path[i][0], path[i][1])
		var d := b - a
		var t := clampf((p - a).dot(d) / d.length_squared(), 0.0, 1.0)
		best = minf(best, p.distance_squared_to(a + d * t))
	return sqrt(best)


func _on_ring(side: int, t: float, radius: float) -> Vector2:
	var s := t * 2.0 - 1.0
	var edge: Vector2 = [Vector2(s,-1), Vector2(1,s), Vector2(-s,1), Vector2(-1,-s)][side]
	return half + edge * (half + Vector2.ONE * radius)


func _vertex(p: Vector2) -> Vector3:
	return Vector3(p.x, elevation(p), p.y)


func _tile(side: int, start: int, stop: int, cells: int, step: int, rings: PackedFloat32Array,
		material: Material) -> void:
	var columns := PackedInt32Array()
	for col in range(start, stop, step):
		columns.append(col)
	columns.append(stop)
	var width := columns.size()
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	var indices := PackedInt32Array()
	for j in rings.size():
		var radial := rings[j]
		for i in width:
			var p := _on_ring(side, float(columns[i]) / cells, radial)
			var v := _vertex(p)
			vertices.append(v)

			if radial == 0.0:
				maximum_seam_error = maxf(maximum_seam_error, absf(v.y - terrain.height_at(p.x, p.y)))
			if i + 1 < width and j + 1 < rings.size():
				var a := j * width + i
				indices.append_array(PackedInt32Array([a,a+width,a+1,a+1,a+width,a+width+1]))
	for j in rings.size():
		for i in width:
			var a := j * width + i
			var across := vertices[j * width + mini(i + 1, width - 1)] - vertices[j * width + maxi(i - 1, 0)]
			var outwards := vertices[mini(j + 1, rings.size() - 1) * width + i] - vertices[maxi(j - 1, 0) * width + i]
			var normal := outwards.cross(across).normalized()
			var p := vertices[a]
			if rings[j] == 0.0:
				var d: float = terrain.cell
				var dx: float = terrain.height_at(p.x+d,p.z) - terrain.height_at(p.x-d,p.z)
				var dz: float = terrain.height_at(p.x,p.z+d) - terrain.height_at(p.x,p.z-d)
				normal = Vector3(-dx, 2.0*d, -dz).normalized()
			elif rings[j] == INNER_REACH or i == 0 or i == width - 1:
				# Use the same world-space stencil on both sides of each tile seam.
				var d: float = maxf(terrain.cell, rings[j] * 0.021)
				var centre := Vector2(p.x,p.z)
				var dx := elevation(centre+Vector2(d,0)) - elevation(centre-Vector2(d,0))
				var dz := elevation(centre+Vector2(0,d)) - elevation(centre-Vector2(0,d))
				normal = Vector3(-dx, 2.0*d, -dz).normalized()
			normal = normal if normal.y > 0 else -normal
			normals.append(normal)
			var tangent := Vector3.RIGHT.slide(normal).normalized()
			if tangent.is_zero_approx():
				tangent = Vector3.FORWARD.slide(normal).normalized()
			tangents.append_array(PackedFloat32Array([tangent.x,tangent.y,tangent.z,-1.0]))

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
	vertex_count += vertices.size()
	render_tiles += 1


func _segments() -> PackedVector4Array:
	var result := PackedVector4Array()
	for path: Array in [west_road, east_road, west_stream, east_stream]:
		for i in range(1, path.size()):
			var a: Array = path[i-1]
			var b: Array = path[i]
			result.append(Vector4(a[0],a[1],b[0],b[1]))
		# Each path occupies a fixed range in the shader. Skip padding segments.
		while result.size() % 16 != 0:
			result.append(Vector4.ZERO)
	return result


func _groves(mask: Image) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 198509
	var trees: Array[Transform3D] = []
	var colors := PackedColorArray()
	for z in range(-820, int(terrain.length) + 821, 8):
		for x in range(-820, int(terrain.width) + 821, 8):
			var p := Vector2(x + rng.randf_range(-3.6,3.6), z + rng.randf_range(-3.6,3.6))
			var radial := outside_distance(p)
			if radial <= 4 or radial > 800:
				continue
			var sample := Vector2i(clampf(p.x,0,terrain.width), clampf(p.y,0,terrain.length))
			var inherited := mask.get_pixel(sample.x, sample.y).a
			var standalone := clampf(0.27 + 0.30 * sin(p.x / 157.0 + p.y / 107.0)
				+ 0.18 * cos(p.x / 67.0 - p.y / 272.0), 0, 0.85)
			var density := lerpf(inherited, standalone, smoothstep(12.0,250.0,radial))
			density *= 1.0 - smoothstep(440.0, 800.0, radial + 68.0 * sin(p.x/170.0+p.y/265.0))
			# A wood that reaches the edge goes on beyond it as thick as inside, and thins out with distance.
			if rng.randf() > density * lerpf(1.0, 0.25, smoothstep(40.0, 260.0, radial)):
				continue
			if _distance(p, west_road) < 14 or _distance(p, east_road) < 14:
				continue
			if _distance(p, west_stream) < 12 or _distance(p, east_stream) < 12:
				continue
			var near_farm := false
			for farm: Array in farm_groups:
				near_farm = near_farm or p.distance_to(Vector2(farm[0], farm[1])) < 64
			if near_farm:
				continue
			var y := elevation(p)
			if y > TREELINE_M or absf(elevation(p+Vector2(4,0))-y) > 3.2:
				continue
			var h := rng.randf_range(0.94,1.83)
			var base := Basis(Vector3.UP, rng.randf_range(0,TAU)).scaled(Vector3(h, h, h))
			trees.append(Transform3D(base, Vector3(p.x,y-0.64,p.y)))
			colors.append(Color("#485845").lerp(Color("#7d8460"),rng.randf()))
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = _spruce()
	multi.instance_count = trees.size()
	for i in trees.size():
		multi.set_instance_transform(i, trees[i])
		multi.set_instance_color(i, colors[i])
	var foliage := MultiMeshInstance3D.new()
	foliage.multimesh = multi
	foliage.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(foliage)
	tree_count = trees.size()


func _spruce() -> ArrayMesh:
	var builder := SurfaceTool.new()
	builder.begin(Mesh.PRIMITIVE_TRIANGLES)
	for tier in 3:
		var base := 1.2 + tier * 2.31
		var radius := 2.42 - tier * 0.55
		for i in 7:
			var a := TAU * i / 7.0
			var b := TAU * (i+1) / 7.0
			builder.add_vertex(Vector3(cos(a)*radius,base,sin(a)*radius))
			builder.add_vertex(Vector3(0,base+5.0,0))
			builder.add_vertex(Vector3(cos(b)*radius,base,sin(b)*radius))
	builder.generate_normals()
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#515d44")
	material.roughness = 1.0
	material.vertex_color_use_as_albedo = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	builder.set_material(material)
	return builder.commit()


func _farms() -> void:
	for i in farm_groups.size():
		var record: Array = farm_groups[i]
		var p := Vector2(record[0], record[1])
		var root := Node3D.new()
		root.rotation.y = deg_to_rad(record[2])
		root.position = Vector3(p.x,elevation(p),p.y)
		add_child(root)
		var w := 8.7 + float(i % 3) * 2.2
		var h := 4.0 + float(i % 2) * 1.6
		var depth := 7.8 + float(i % 3) * 1.05
		_box(root,Vector3(w,h+1.6,depth),Vector3(0,h*0.5-0.8,0),Color("#aaa591"))
		for side in [-1,1]:
			var slope := _box(root,Vector3(w*.58,.17,depth+1.2),Vector3(side*w*.25,h+w*.13,0),Color("#654b3f"))
			slope.rotation.z = deg_to_rad(side*-27.0)
		_box(root,Vector3(.58,2.1,.60),Vector3(w*.16,h+1.5,depth*.24),Color("#a19d92"))
		for j in [-1,0,1]:
			_box(root,Vector3(.87,1.04,.035),Vector3(j*w*.26,h*.55,depth*.505),Color("#3a4039"))


func _box(root: Node3D, size: Vector3, at: Vector3, color: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.92
	var item := MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = material
	item.position = at
	item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(item)
	return item
