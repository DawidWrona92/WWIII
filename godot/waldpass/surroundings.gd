extends Node3D
## Visual continuation beyond the AW-17 rectangle. All geometry here is render-only.

const INNER_REACH := 940.0
const FRINGE_STEPS := [0.0, 4.0, 12.0, 24.0, 43.0, 68.0, 100.0, 144.0, 195.0,
	252.0, 315.0, 392.0, 480.0, 578.0, 687.0, 808.0, INNER_REACH]
const TREELINE_M := 1550.0
var terrain: RefCounted
const WAYS := 16                                   # terrain.gdshader draws that many, SEGMENTS each
const SEGMENTS := 12
## What goes on beyond the map (scenery() of the forge): ways {kind, width, points [x, z] from the edge outwards}, farms [x, z, yaw, asset],
## relief {floorM, mountains, hills}: the height the land settles at, and how much of the peaks and of the rolling ground it has.
var ways: Array
var farm_groups: Array
var relief: Dictionary
var _edge_y := PackedFloat32Array()                # the ground (or the water) where each way leaves the map
var _bounds: Array[Rect2] = []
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
	ways = layout.ways
	farm_groups = layout.farms
	relief = layout.relief
	assert(ways.size() <= WAYS)
	for way: Dictionary in ways:
		var first: Array = way.points[0]
		var box := Rect2(first[0], first[1], 0, 0)
		var y: float = terrain.height_at(first[0], first[1])
		for point: Array in way.points:
			assert(way.points.size() <= SEGMENTS + 1)
			box = box.expand(Vector2(point[0], point[1]))
		_edge_y.append(way.get("surfaceY", y))
		_bounds.append(box.grow(360.0))
	half = Vector2(field.width, field.length) * 0.5
	reach_m = camera_far + camera_offset
	_read_rim()
	var material: ShaderMaterial
	if base_material is ShaderMaterial:
		material = base_material as ShaderMaterial
		_draw_ways(material)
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
		+ 28.0 * sin(p.x / 145.0 - p.y / 211.0) + 32.0 * sin(p.x / 760.0 - p.y / 580.0)) * float(relief.hills)
	var alpine := _alpine(p)
	var blend := smoothstep(95.0, 1330.0, radial)
	var height := lerpf(foreland, alpine, blend)
	# Every way keeps a level strip of its own; where two run side by side the ground lies between them.
	if radial < 1740.0:
		var even := smoothstep(0.0, 95.0, radial)
		var total := 0.0
		var level := 0.0
		var most := 0.0
		var bed := 0.0
		for i in ways.size():
			if not _bounds[i].has_point(p):
				continue
			var half_width: float = ways[i].width * 0.5
			var gap := _distance(p, ways[i].points) - half_width
			var near := 1.0 - smoothstep(32.0, 358.0, gap)
			total += near
			level += near * (_edge_y[i] - radial * 0.020 * float(relief.mountains) + 9.5 * float(relief.hills) * sin(radial / 525.0))
			most = maxf(most, near)
			if ways[i].kind == "stream":
				bed = maxf(bed, 1.0 - smoothstep(1.0, 15.0, gap))
		if total > 0.0:
			height = lerpf(height, level / total, even * most * (1.0 - smoothstep(1170.0, 1740.0, radial)))
		height -= bed * even * 1.15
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


func _alpine(p: Vector2) -> float:
	var a := p - half
	var ripple := 40.0 * sin(a.x / 582.0 + 0.57 * sin(a.y / 635.0)) * cos(a.y / 306.0)
	ripple += 30.0 * sin(-a.x / 282.0 + a.y / 443.0) + 18.0 * sin(a.x / 92.0 + a.y / 131.0)
	var hills: float = relief.hills
	var mountains: float = relief.mountains
	var floor_y: float = relief.floorM + hills * (ripple + 85.0 * sin(a.x / 1880.0 - a.y / 2010.0))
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
	return floor_y + mountains * (north * (380.0 + sharp) + rear + south * (320.0 + sharp * 0.65))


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


func _draw_ways(material: ShaderMaterial) -> void:
	var segments := PackedVector4Array()
	var boxes := PackedVector4Array()
	var kinds := PackedVector2Array()              # half the width; 0 road, 1 stream, 2 rail
	segments.resize(WAYS * SEGMENTS)
	boxes.resize(WAYS)
	kinds.resize(WAYS)
	for i in ways.size():
		var points: Array = ways[i].points
		for k in range(1, points.size()):
			segments[i * SEGMENTS + k - 1] = Vector4(points[k-1][0], points[k-1][1], points[k][0], points[k][1])
		var box := _bounds[i].grow(-345.0)
		boxes[i] = Vector4(box.position.x, box.position.y, box.end.x, box.end.y)
		kinds[i] = Vector2(ways[i].width * 0.5, ["road", "stream", "rail"].find(ways[i].kind))
	material.set_shader_parameter("outer_segments", segments)
	material.set_shader_parameter("outer_boxes", boxes)
	material.set_shader_parameter("outer_kinds", kinds)
	material.set_shader_parameter("outer_count", ways.size())


## The wood beyond the edge (forge.gen.terrain_vegetation, `beyond_m`) on this ground: rows as in the bake's props
## [asset, x, y, z, yaw, scale], without what would stand on a way, in a stream, a farm or on rock.
func wood(rows: Array) -> Array:
	var out: Array = []
	for row: Array in rows:
		var p := Vector2(row[1], row[3])
		if ways.any(func(way: Dictionary) -> bool: return _distance(p, way.points) < way.width * 0.5 + 4.5):
			continue
		if farm_groups.any(func(farm: Array) -> bool: return p.distance_to(Vector2(farm[0], farm[1])) < 40):
			continue
		var y := elevation(p)
		if y > TREELINE_M or absf(elevation(p + Vector2(4, 0)) - y) > 4.4:
			continue
		out.append([row[0], p.x, y - 0.1, p.y, row[4], row[5]])
	tree_count = out.size()
	return out


## Where the farms beyond the edge stand: [asset, place on the ground]; sunk to the lowest corner of `size` metres.
func farms(size := 9.0) -> Array:
	var out: Array = []
	for farm: Array in farm_groups:
		var turn := Basis(Vector3.UP, deg_to_rad(farm[2]))
		var low := INF
		for corner: Vector3 in [Vector3(-1, 0, -1), Vector3(1, 0, -1), Vector3(1, 0, 1), Vector3(-1, 0, 1)]:
			var p := turn * corner * size * 0.5
			low = minf(low, elevation(Vector2(farm[0] + p.x, farm[1] + p.z)))
		out.append([farm[3], Transform3D(turn, Vector3(farm[0], low, farm[1]))])
	return out
