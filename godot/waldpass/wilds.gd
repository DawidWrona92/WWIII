extends RefCounted
## Thickets and young stands grown over what the bake planted, for the eye alone: the simulation and the bake do not know them.
## They stand only where the game already hides a squad: a thicket on a bush of the bake, a young stand in the gaps of a forest,
## which the visibility grid counts as closed canopy.

const CELL_M := 8.0
const FOREST_TRUNKS := 5                # in the cell and its neighbours; the grid calls 3 a forest (source/contract_sync.py)
const CROWDED := 3                      # bushes in a cell and its neighbours that make a thicket
const PATCH_M := 56.0                   # one planting: the same species in the same rows
const SOIL := ["grass", "forest_floor", "wet_meadow"]


## Rows [asset, x, y, z, yaw, scale]
static func rows(props: Array, buildings: Array, land: RefCounted, query: RefCounted) -> Array:
	var trunks: Dictionary = {}
	var bushes: Dictionary = {}
	var taken: Dictionary = {}
	for row: Array in props:
		var key: String = row[0]
		var cell := _cell(row[1], row[3])
		if key.begins_with("tree"):
			trunks[cell] = trunks.get(cell, 0) + 1
		elif key in ["bramble", "sapling"] or key.begins_with("understory"):
			bushes.get_or_add(cell, []).append(row)
		elif not key in ["fern_colony", "grass_tall", "tuft"]:
			taken[cell] = true
	for building: Dictionary in buildings:
		for corner: Array in building.footprint:
			for near in _around(_cell(corner[0], corner[1]), 1):
				taken[near] = true
	var found: Array = []
	var dice := RandomNumberGenerator.new()
	dice.seed = 1986
	for cell: Vector2i in bushes:
		var crowd := 0
		for near in _around(cell, 1):
			crowd += bushes.get(near, []).size()
		var row: Array = bushes[cell][0]
		if crowd >= CROWDED and not taken.has(cell) and _free(query, row[1], row[3], 1.6):
			found.append(["thicket%d" % (dice.randi() % 3), row[1], row[2], row[3], dice.randf() * 360.0, dice.randf_range(0.85, 1.25)])
	for x in ceili(land.width / CELL_M):
		for z in ceili(land.length / CELL_M):
			var cell := Vector2i(x, z)
			if trunks.has(cell) or taken.has(cell):
				continue
			var at := Vector2(x + 0.5, z + 0.5) * CELL_M
			var patch := Vector2i(floori((at.x + 14.0 * sin(at.y / 23.0)) / PATCH_M), floori((at.y + 14.0 * sin(at.x / 19.0)) / PATCH_M))
			var lot := fposmod(sin(patch.x * 12.9898 + patch.y * 78.233) * 43758.5453, 1.0)
			if lot > 0.45:
				continue
			var wood := 0
			for near in _around(cell, 1):
				wood += trunks.get(near, 0)
			if wood >= FOREST_TRUNKS and _free(query, at.x, at.y, 5.0):
				found.append(["young_spruce" if lot < 0.30 else "young_broadleaf", at.x, land.height_at(at.x, at.y), at.y, floorf(lot * 40.0) * 90.0, dice.randf_range(0.82, 1.08)])
	return found


## Neither a way, water, a field nor a steep slope within `reach` metres
static func _free(query: RefCounted, x: float, z: float, reach: float) -> bool:
	for step: Vector2 in [Vector2.ZERO, Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1), Vector2(0.7, 0.7), Vector2(-0.7, 0.7), Vector2(0.7, -0.7), Vector2(-0.7, -0.7)]:
		var ground: Dictionary = query.ground_at(x + step.x * reach, z + step.y * reach)
		if ground.is_empty() or not ground.surface in SOIL or ground.grade > 0.55 or ground.waterDepthSampleM > 0.02:
			return false
	return true


static func _cell(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / CELL_M), floori(z / CELL_M))


static func _around(cell: Vector2i, reach: int) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for x in range(-reach, reach + 1):
		for z in range(-reach, reach + 1):
			found.append(cell + Vector2i(x, z))
	return found
