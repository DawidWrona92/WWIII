extends RefCounted
## Murek z polnych kamieni układanych na sucho: nieregularne głazy w warstwach, szerszy u dołu, w zadanym obrysie.

const COURSE_M := 0.25
const STONE_M := Vector2(0.28, 0.72)
const BURIED_M := 0.25                  # tyle muru siedzi w ziemi, żeby na nierównym gruncie nie było szpar
const SIDES := 6


## `box`: obrys odcinka, mur biegnie wzdłuż X. UV2.x to ciemność kamienia, czyta ją boulder.gdshader.
static func build(box: AABB, seed_value: int) -> ArrayMesh:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_value
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var middle := box.get_center()
	var first := 0
	var courses := maxi(2, roundi((box.end.y + BURIED_M) / COURSE_M))
	var tall := (box.end.y + BURIED_M) / courses
	for course in courses:
		var up := (course + 0.5) / courses
		var deep := box.size.z * lerpf(1.0, 0.70, up)
		var x := box.position.x - dice.randf_range(0.0, 0.10)
		while x < box.end.x - 0.06:
			var wide := minf(dice.randf_range(STONE_M.x, STONE_M.y), box.end.x + 0.06 - x)
			var high := tall * dice.randf_range(1.12, 1.36)
			var level := (course + 0.5) * tall - BURIED_M
			if course == courses - 1:                             # wierzch jest nierówny
				high = 2.0 * (box.end.y * dice.randf_range(0.90, 1.04) - level)
			var at := Vector3(x + wide * 0.5, level, middle.z + dice.randf_range(-0.025, 0.025))
			_stone(surface, first, at, Vector3(wide * 1.14, high, deep * dice.randf_range(0.90, 1.10)), dice.randf_range(0.0, 0.42), dice)
			first += SIDES * 4
			x += wide
	# Rdzeń: w szparach między kamieniami widać ciemne wnętrze, nie trawę za murem
	var core := box.size * Vector3(0.5, 0.86, 0.34)
	surface.set_uv2(Vector2(0.66, 0))
	for turn in 4:
		var out := Vector3.BACK.rotated(Vector3.UP, turn * PI * 0.5)
		var across := Vector3.UP.cross(out) * core
		surface.set_normal(out)
		for corner: Vector2 in [Vector2(-1, 0), Vector2(1, 1), Vector2(1, 0), Vector2(-1, 0), Vector2(-1, 1), Vector2(1, 1)]:
			surface.add_vertex(Vector3(middle.x, 0.0, middle.z) + across * corner.x + out * Vector3(core.x, 0.0, core.z) + Vector3.UP * (corner.y * core.y - 0.1 * (1.0 - corner.y)))
			surface.add_index(first)
			first += 1
	return surface.commit()


## Kamień na wskroś muru: wielokąt od czoła, z obu stron ścięty na brzegach
static func _stone(surface: SurfaceTool, first: int, at: Vector3, size: Vector3, dark: float, dice: RandomNumberGenerator) -> void:
	var outline: Array[Vector2] = []
	var start := dice.randf() * TAU
	for side in SIDES:
		var around := start + TAU * (side + dice.randf_range(-0.25, 0.25)) / SIDES
		var way := Vector2(cos(around), sin(around))
		way /= maxf(maxf(absf(way.x), absf(way.y)), 0.72)          # bliżej prostokąta niż koła, żeby kamienie do siebie przylegały
		outline.append(way * Vector2(size.x, size.y) * 0.5 * dice.randf_range(0.92, 1.04))
	surface.set_uv2(Vector2(dark, 0))
	for ring: Array in [[-0.5, 0.70], [-0.34, 1.0], [0.34, 1.0], [0.5, 0.70]]:
		for point in outline:
			surface.set_normal(Vector3(point.x / size.x, point.y / size.y, ring[0] * 1.6).normalized())
			surface.add_vertex(at + Vector3(point.x * ring[1], point.y * ring[1], ring[0] * size.z))
	for ring in 3:
		for side in SIDES:
			var a := first + ring * SIDES + side
			var b := first + ring * SIDES + (side + 1) % SIDES
			for index in [a, b + SIDES, b, a, a + SIDES, b + SIDES]:
				surface.add_index(index)
	for side in range(1, SIDES - 1):
		for index in [first, first + side, first + side + 1, first + SIDES * 3, first + SIDES * 3 + side + 1, first + SIDES * 3 + side]:
			surface.add_index(index)
