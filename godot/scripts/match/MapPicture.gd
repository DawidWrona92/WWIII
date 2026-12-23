extends RefCounted
## Podkład minimapy liczony z danych mapy (rzeźba, rodzaj gruntu, drzewa), więc zmienia się razem z wypiekiem.

const CONTOUR_M := 50.0
const TREES_FULL := 0.30           # tyle drzew na oczko siatki, średnio w okolicy, to zwarty las
const GROUND := {
	"grass": Color("#4f8286"), "wet_meadow": Color("#477c80"), "cultivated_ground": Color("#659492"),
	"forest_floor": Color("#437174"), "rock": Color("#8a9fa1"), "gravel": Color("#8fb0b2"), "asphalt": Color("#a5c0c2"),
	"dirt_track": Color("#7ea3a3"), "mud": Color("#5b8587"), "shallow_water": Color("#1c4a66"), "deeper_water": Color("#163f5a"),
}
const FOREST := Color("#1f4c50")


## Średnia z okolicy 7 × 7 oczek: drobne nierówności zboczy i pojedyncze drzewa szumiałyby w tej skali
static func _smooth(values: PackedFloat32Array, columns: int, rows: int) -> PackedFloat32Array:
	var result := values.duplicate()
	for step: int in [1, columns]:
		var source := result.duplicate()
		for at in range(3 * step, columns * rows - 3 * step):
			result[at] = (source[at - 3 * step] + source[at - 2 * step] + source[at - step] + source[at] + source[at + step] + source[at + 2 * step] + source[at + 3 * step]) / 7.0
	return result


## Obraz o oczkach siatki wysokości: `columns` × `rows`
static func build(manifest: Dictionary, terrain: RefCounted, surface: Image) -> Image:
	var columns: int = terrain.columns
	var rows: int = terrain.rows
	var cell: float = terrain.cell
	var heights := _smooth(terrain.values, columns, rows)
	var trees := PackedFloat32Array()
	trees.resize(columns * rows)
	for row: Array in manifest.get("props", []):
		if not String(row[0]).begins_with("tree"):
			continue
		var column := int(row[1] / cell)
		var line := int(row[3] / cell)
		if column < 1 or line < 1 or column >= columns - 1 or line >= rows - 1:
			continue
		trees[line * columns + column] += 1.0
	trees = _smooth(trees, columns, rows)
	var colours: Array[Color] = []
	for entry: Dictionary in manifest.get("surfaceCatalog", []):
		colours.append(GROUND.get(entry.id, GROUND.grass))
	var kinds := PackedByteArray()
	if surface != null and not surface.is_empty() and not colours.is_empty():
		var small := surface.duplicate() as Image
		small.convert(Image.FORMAT_L8)
		small.resize(columns, rows, Image.INTERPOLATE_NEAREST)
		kinds = small.get_data()
	var bytes := PackedByteArray()
	bytes.resize(columns * rows * 3)
	for line in rows:
		for column in columns:
			var at := line * columns + column
			var colour: Color = colours[kinds[at]] if not kinds.is_empty() else GROUND.grass
			colour = colour.lerp(FOREST, smoothstep(0.15, 1.0, trees[at] / TREES_FULL) * 0.9)
			var here := heights[at]
			var east := heights[at + 1] if column < columns - 1 else here
			var south := heights[at + columns] if line < rows - 1 else here
			# Światło z północnego zachodu i warstwice
			var light := clampf(1.0 + ((east - here) + (south - here)) / cell * 0.30, 0.66, 1.3)
			var level := floorf(here / CONTOUR_M)
			if level != floorf(east / CONTOUR_M) or level != floorf(south / CONTOUR_M):
				light *= 1.09
			bytes[at * 3] = clampi(int(colour.r * light * 255.0), 0, 255)
			bytes[at * 3 + 1] = clampi(int(colour.g * light * 255.0), 0, 255)
			bytes[at * 3 + 2] = clampi(int(colour.b * light * 255.0), 0, 255)
	return Image.create_from_data(columns, rows, false, Image.FORMAT_RGB8, bytes)
