extends Node3D
## Everything that stands on the map in numbers (trees, plants, stones, street furniture), drawn as a few batches that follow the
## camera instead of one per asset, zone and level of detail. A layer is one mesh between two distances from the camera; what stands
## in it is kept by ground cells, and a layer's batch is filled again from the cells in range when the camera has moved.
## A layer without a far limit is split into regions of the map, so that what the camera does not see is not drawn.

const CELL_M := 40.0
const REGION_CELLS := 18
const STEP_M := 6.0
const TURN := 0.05                      # radians the camera may turn before the layers are filled again
const SEEN_M := 42.0                    # a cell reaches this far from its middle, its trees and what the camera turns between two fillings included
const SHADOW_M := 45.0                  # what casts a shadow into the picture from beside it

class Layer:
	var mesh: Mesh
	var material: Material
	var begin: float
	var end: float
	var shadows: bool
	var only_shadow := false            # a plain body that is not drawn, only its shadow
	var tinted: bool
	var custom: bool
	var cull_margin: float
	var cells: Dictionary = {}          # cell -> floats of its instances
	var regions: Dictionary = {}        # region -> its cells
	var batches: Dictionary = {}        # region -> MultiMeshInstance3D
	var shown: Dictionary = {}          # region -> the cells in its batch

var view_distance := 1.0
var layers: Array[Layer] = []
var instances := 0
var rebuilt := 0
var _heights: Dictionary = {}           # cell -> [sum of heights, count]
var _eye := Vector3.INF
var _view := Vector3.ZERO


## A mesh drawn between `begin` and `end` metres from the camera (end 0: to the horizon).
func add_layer(mesh: Mesh, begin: float, end: float, shadows: bool, tinted := false, material: Material = null, custom := false) -> Layer:
	var layer := Layer.new()
	layer.mesh = mesh
	layer.begin = begin
	layer.end = end
	layer.shadows = shadows
	layer.tinted = tinted
	layer.material = material
	layer.custom = custom
	layer.cull_margin = 24.0 if material != null else 0.0
	layers.append(layer)
	return layer


func put(layer: Layer, at: Transform3D, tint := Color.WHITE, custom := Color.BLACK) -> void:
	var cell := Vector2i(floori(at.origin.x / CELL_M), floori(at.origin.z / CELL_M))
	if not layer.cells.has(cell):
		layer.cells[cell] = PackedFloat32Array()
		var region := Vector2i.ZERO
		if layer.end <= 0.0:
			region = Vector2i(floori(float(cell.x) / REGION_CELLS), floori(float(cell.y) / REGION_CELLS))
		if not layer.regions.has(region):
			layer.regions[region] = []
		layer.regions[region].append(cell)
		if not _heights.has(cell):
			_heights[cell] = [0.0, 0]
	_heights[cell][0] += at.origin.y
	_heights[cell][1] += 1
	var b := at.basis
	var o := at.origin
	var row := PackedFloat32Array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z])
	if layer.tinted:
		row.append_array(PackedFloat32Array([tint.r, tint.g, tint.b, tint.a]))
	if layer.custom:
		row.append_array(PackedFloat32Array([custom.r, custom.g, custom.b, custom.a]))
	layer.cells[cell].append_array(row)
	instances += 1


## The batches, once everything stands: their number no longer changes.
func build() -> void:
	for layer in layers:
		for region: Vector2i in layer.regions:
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.use_colors = layer.tinted
			multi.use_custom_data = layer.custom
			multi.mesh = layer.mesh
			var batch := MultiMeshInstance3D.new()
			batch.multimesh = multi
			batch.material_override = layer.material
			batch.extra_cull_margin = layer.cull_margin
			if layer.only_shadow:
				batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			elif not layer.shadows:
				batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(batch)
			layer.batches[region] = batch
			layer.shown[region] = []
	refresh(Vector3.INF)


func set_view_distance(scale: float) -> void:
	if not is_equal_approx(scale, view_distance):
		view_distance = scale
		_eye = Vector3.INF


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var view := -camera.global_basis.z
	if not camera.global_position.distance_to(_eye) < STEP_M or view.angle_to(_view) > TURN:
		_view = view
		refresh(camera.global_position, camera.get_frustum())


## Fills the layers for a camera at `eye` with the planes `frustum` (none: all round it); Vector3.INF: only what has no far limit.
func refresh(eye: Vector3, frustum: Array[Plane] = []) -> void:
	_eye = eye
	var near: Dictionary = {}           # reach -> {cell: distance}
	var hidden: Dictionary = {}         # cell -> metres it lies outside the picture
	for layer in layers:
		var begin := layer.begin * view_distance
		var end := layer.end * view_distance
		var reach := end if end > 0.0 else begin
		var close: Dictionary = {}
		if reach > 0.0 and eye.is_finite():
			if not near.has(reach):
				near[reach] = _cells_within(eye, reach)
			close = near[reach]
		for region: Vector2i in layer.regions:
			var cells: Array = []
			if end > 0.0:
				for cell: Vector2i in close:
					if close[cell] >= begin and layer.cells.has(cell):
						if not hidden.has(cell):
							hidden[cell] = _outside(cell, frustum)
						if hidden[cell] < SEEN_M + (SHADOW_M if layer.shadows else 0.0):
							cells.append(cell)
			else:
				for cell: Vector2i in layer.regions[region]:
					if not close.has(cell):
						cells.append(cell)
			if cells != layer.shown[region]:
				layer.shown[region] = cells
				_fill(layer, layer.batches[region].multimesh, cells)


func _outside(cell: Vector2i, frustum: Array[Plane]) -> float:
	var height: Array = _heights[cell]
	var middle := Vector3((cell.x + 0.5) * CELL_M, height[0] / height[1] + 6.0, (cell.y + 0.5) * CELL_M)
	var out := -INF
	for plane in frustum:
		out = maxf(out, plane.distance_to(middle))
	return out


func _cells_within(eye: Vector3, reach: float) -> Dictionary:
	var found: Dictionary = {}
	for x in range(floori((eye.x - reach) / CELL_M), floori((eye.x + reach) / CELL_M) + 1):
		for z in range(floori((eye.z - reach) / CELL_M), floori((eye.z + reach) / CELL_M) + 1):
			var cell := Vector2i(x, z)
			if _heights.has(cell):
				var height: Array = _heights[cell]
				var away := eye.distance_to(Vector3((x + 0.5) * CELL_M, height[0] / height[1], (z + 0.5) * CELL_M))
				if away < reach:
					found[cell] = away
	return found


func _fill(layer: Layer, multi: MultiMesh, cells: Array) -> void:
	var data := PackedFloat32Array()
	for cell: Vector2i in cells:
		data.append_array(layer.cells[cell])
	var width := 12 + (4 if layer.tinted else 0) + (4 if layer.custom else 0)
	multi.instance_count = data.size() / width
	if not data.is_empty():
		multi.buffer = data
	rebuilt += 1


## `mesh` with as few triangles as keep it within `error_m` of itself.
static func plain(mesh: Mesh, error_m: float) -> Mesh:
	var importer := ImporterMesh.new()
	for i in mesh.get_surface_count():
		importer.add_surface(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(i), [], {}, mesh.surface_get_material(i))
	importer.generate_lods(60.0, 25.0, [])
	var result := ArrayMesh.new()
	for i in importer.get_surface_count():
		var arrays := importer.get_surface_arrays(i)
		for level in importer.get_surface_lod_count(i):
			if importer.get_surface_lod_size(i, level) <= error_m:
				arrays[Mesh.ARRAY_INDEX] = importer.get_surface_lod_indices(i, level)
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		result.surface_set_material(i, importer.get_surface_material(i))
	return result


## Loose leaves cannot be simplified: one of `every` stays, as much larger as keeps the bush as full. Pieces over `stem_m` all stay.
static func thinned(mesh: Mesh, every: int, stem_m := 0.8) -> Mesh:
	var result := ArrayMesh.new()
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
		var parent := PackedInt32Array()
		parent.resize(points.size())
		var first := {}
		for i in points.size():                                      # vertices at one place are one piece
			parent[i] = first.get_or_add(points[i], i)
		for i in range(0, indices.size(), 3):
			var a := _root(parent, indices[i])
			parent[_root(parent, indices[i + 1])] = a
			parent[_root(parent, indices[i + 2])] = a
		var boxes := {}
		for i in points.size():
			var root := _root(parent, i)
			boxes[root] = boxes[root].expand(points[i]) if boxes.has(root) else AABB(points[i], Vector3.ZERO)
		var stays := {}
		var number := 0
		for root: int in boxes:
			if boxes[root].get_longest_axis_size() > stem_m:
				stays[root] = 1.0
			else:
				if number % every == 0:
					stays[root] = sqrt(float(every)) * 0.9
				number += 1
		var moved := points.duplicate()
		for i in points.size():
			var root := _root(parent, i)
			if stays.has(root):
				var middle: Vector3 = boxes[root].get_center()
				moved[i] = middle + (points[i] - middle) * stays[root]
		var kept := PackedInt32Array()
		for i in range(0, indices.size(), 3):
			if stays.has(_root(parent, indices[i])):
				kept.append_array([indices[i], indices[i + 1], indices[i + 2]])
		arrays[Mesh.ARRAY_VERTEX] = moved
		arrays[Mesh.ARRAY_INDEX] = kept
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		result.surface_set_material(s, mesh.surface_get_material(s))
	return result


static func _root(parent: PackedInt32Array, i: int) -> int:
	while parent[i] != i:
		i = parent[i]
	return i


func batch_count() -> int:
	return get_child_count()
