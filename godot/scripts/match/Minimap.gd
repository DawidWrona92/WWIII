extends Control
## Minimapa: podkład z danych mapy, drogi, zabudowa, sektory, znane jednostki i pole widzenia kamery.
## Lewy przycisk przenosi kamerę, prawy wydaje zaznaczonym rozkaz ruchu.

signal looked(point: Vector2)
signal ordered(point: Vector2, queued: bool)

const PICTURE := preload("res://godot/scripts/match/MapPicture.gd")
const STYLE := preload("res://godot/scripts/match/UiStyle.gd")
const REFRESH_S := 0.1
const ALARM_S := 4.0
const ROAD := {"road": Color("#e8f4f2"), "dirt": Color("#b9d2cf"), "mountain_trail": Color("#8fb3b1")}
const FREE := Color("#dfe8ea")

var world: Node3D
var extent := Vector2(1000, 1000)
var picture: Texture2D
var base: Control
var units: Array = []              # {at, side, kind, chosen}
var sectors: Array = []            # {at, owner, contested}
var alarms: Array = []             # {at, left}
var waited := 0.0


func setup(map: Node3D) -> void:
	world = map
	extent = Vector2(map.terrain.width, map.terrain.length)
	var query: RefCounted = map.environment_query
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var drawn: Image = PICTURE.build(map.manifest, map.terrain, query.index if query != null else null)
	drawn.generate_mipmaps()
	picture = ImageTexture.create_from_image(drawn)
	custom_minimum_size = Vector2(320, roundf(320.0 * extent.y / extent.x))
	clip_contents = true
	mouse_default_cursor_shape = Control.CURSOR_CROSS
	base = Control.new()
	base.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	base.mouse_filter = Control.MOUSE_FILTER_IGNORE
	base.show_behind_parent = true
	base.draw.connect(_draw_base)
	add_child(base)


func to_picture(point: Vector2) -> Vector2:
	return point / extent * size


func to_world(point: Vector2) -> Vector2:
	return (point / size * extent).clamp(Vector2.ZERO, extent)


func show_state(shown_units: Array, shown_sectors: Array) -> void:
	units = shown_units
	sectors = shown_sectors


## Miejsce, w którym coś się stało: gasnący pierścień
func alarm(point: Vector2) -> void:
	for known: Dictionary in alarms:
		if known.at.distance_to(point) < 80.0:
			return
	alarms.append({"at": point, "left": ALARM_S})


func _process(delta: float) -> void:
	for known: Dictionary in alarms:
		known.left -= delta
	alarms = alarms.filter(func(known): return known.left > 0.0)
	waited += delta
	if waited >= REFRESH_S:
		waited = 0.0
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			looked.emit(to_world(event.position))
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			ordered.emit(to_world(event.position), event.shift_pressed)
		accept_event()
	elif event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		looked.emit(to_world(event.position))
		accept_event()


func _draw_base() -> void:
	base.draw_texture_rect(picture, Rect2(Vector2.ZERO, size), false)
	for route: Dictionary in world.manifest.get("routes", []):
		var line := PackedVector2Array()
		for i in range(0, route.points.size(), 4):
			line.append(to_picture(Vector2(route.points[i][0], route.points[i][2])))
		if line.size() > 1:
			base.draw_polyline(line, ROAD.get(route.surface, ROAD.dirt), 1.6 if route.surface == "road" else 1.0, true)
	for building: Dictionary in world.manifest.get("buildings", []):
		var walls := PackedVector2Array()
		for corner: Array in building.footprint:
			walls.append(to_picture(Vector2(corner[0], corner[1])))
		base.draw_colored_polygon(walls, Color("#0b2a33"))


func _draw() -> void:
	for sector: Dictionary in sectors:
		var at := to_picture(sector.at)
		var tint: Color = STYLE.SIDE.get(sector.owner, FREE)
		draw_circle(at, 7.0, Color(tint, 0.35), true, -1.0, true)
		draw_arc(at, 7.0, 0.0, TAU, 24, STYLE.ACCENT if sector.contested else tint.lightened(0.35), 1.6, true)
	for unit: Dictionary in units:
		var at := to_picture(unit.at)
		var half := 3.6 if unit.chosen else 2.8
		var tint: Color = STYLE.SIDE.get(unit.side, FREE).lightened(0.12)
		draw_rect(Rect2(at - Vector2.ONE * (half + 1.0), Vector2.ONE * (half + 1.0) * 2.0), Color.WHITE if unit.chosen else Color(0.02, 0.06, 0.08))
		if unit.kind == "air":
			draw_colored_polygon(PackedVector2Array([at + Vector2(0, -half), at + Vector2(half, half), at + Vector2(-half, half)]), tint)
		else:
			draw_rect(Rect2(at - Vector2.ONE * half, Vector2.ONE * half * 2.0), tint)
	for known: Dictionary in alarms:
		var age: float = 1.0 - known.left / ALARM_S
		draw_arc(to_picture(known.at), 4.0 + fposmod(age * 3.0, 1.0) * 12.0, 0.0, TAU, 24, Color(STYLE.ACCENT, 1.0 - age), 1.6, true)
	_draw_camera()


## Obrys terenu, który widać na ekranie
func _draw_camera() -> void:
	var camera: Camera3D = world.camera
	if camera == null:
		return
	var screen := get_viewport_rect().size
	var level: float = world.focus.y
	var reach: float = maxf(world.distance * 3.0, 300.0)
	var outline := PackedVector2Array()
	for corner: Vector2 in [Vector2.ZERO, Vector2(screen.x, 0), screen, Vector2(0, screen.y)]:
		var from := camera.project_ray_origin(corner)
		var ray := camera.project_ray_normal(corner)
		var flat := Vector2(ray.x, ray.z)
		var away := reach
		if ray.y < -0.001:
			away = minf(reach, (from.y - level) / -ray.y * flat.length())
		var point := Vector2(from.x, from.z) + flat.normalized() * away
		outline.append(to_picture(point))
	outline.append(outline[0])
	draw_polyline(outline, Color(1, 1, 1, 0.9), 1.2, true)
