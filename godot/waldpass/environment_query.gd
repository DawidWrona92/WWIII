extends RefCounted
## Queries over the scene's baked appearance and static geometry.
## The WWIII simulation remains authoritative for movement, combat and visibility.

const BIN_M := 12.0
const CANOPY := {
	"understory0": Vector2(1.25, 0.85),
	"understory1": Vector2(1.6, 1.23),
	"tuft": Vector2(0.52, 0.44)
}

var terrain: RefCounted
var index: Image
var hydrology: Image
var catalog: Array
var concealment_cells: Dictionary
var canopy: Dictionary
var cover_classes: Dictionary


func _init(world: Dictionary, land: RefCounted, root_path: String) -> void:
	terrain = land
	canopy = CANOPY.duplicate()
	for key: String in world.get("tactical", {}).get("visualConcealment", {}):
		var size: Array = world.tactical.visualConcealment[key]
		canopy[key] = Vector2(size[0], size[1])
	cover_classes = world.get("tactical", {}).get("coverClasses", {})
	catalog = world.get("surfaceCatalog", [])
	if not catalog.is_empty():
		index = Image.load_from_file(root_path + "surface-index.png")
		hydrology = Image.load_from_file(root_path + "hydrology.png")
	for row: Array in world.props + world.get("tactical", {}).get("props", []):
		if not canopy.has(row[0]):
			continue
		var cell := _cell(row[1], row[3])
		if not concealment_cells.has(cell):
			concealment_cells[cell] = []
		concealment_cells[cell].append(row)


func _cell(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / BIN_M), floori(z / BIN_M))


func ground_at(x: float, z: float) -> Dictionary:
	if index == null or index.is_empty() or x < 0.0 or z < 0.0 or x > terrain.width or z > terrain.length:
		return {}
	var col := roundi(x / terrain.width * (index.get_width() - 1))
	var row := roundi(z / terrain.length * (index.get_height() - 1))
	var kind: String = catalog[roundi(index.get_pixel(col, row).r * 255.0)].id
	var moisture := hydrology.get_pixel(
		roundi(x / terrain.width * (hydrology.get_width() - 1)),
		roundi(z / terrain.length * (hydrology.get_height() - 1)))
	var grade := Vector2(terrain.height_at(x + 1.0, z) - terrain.height_at(x - 1.0, z),
		terrain.height_at(x, z + 1.0) - terrain.height_at(x, z - 1.0)).length() / 2.0
	return {
		"surface": kind, "heightM": terrain.height_at(x, z), "grade": grade,
		"wetness": moisture.r, "waterDepthSampleM": moisture.g * 1.2
	}


func vegetation_at(point: Vector3) -> Array:
	var result := []
	var cell := _cell(point.x, point.z)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			for row: Array in concealment_cells.get(cell + Vector2i(dx, dz), []):
				var estimate: Vector2 = canopy[row[0]] * float(row[5])
				var horizontal := Vector2(point.x - row[1], point.z - row[3])
				if horizontal.length_squared() <= estimate.x * estimate.x and point.y >= row[2] and point.y <= row[2] + estimate.y:
					result.append(row[0])
	return result


func obstruction(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3) -> Dictionary:
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 3))
	if hit.is_empty():
		return {}
	var body: StaticBody3D = hit.collider
	if body.collision_layer == 1:
		return {"class": "terrain", "point": hit.position}
	var owner_id := body.shape_find_owner(hit.shape)
	var shape: Object = body.shape_owner_get_owner(owner_id)
	var kind: String = shape.get_meta("environment_class", "obstacle")
	var cover: String = cover_classes.get(kind, "partial" if kind.begins_with("vehicle__") else "none")
	return {"class": kind, "cover": cover, "point": hit.position}
