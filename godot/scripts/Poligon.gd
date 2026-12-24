extends Node3D
## Test ground (stage I1): every unit from assets/asset-catalog.json on the Waldpass terrain.
## 23 squads (godot/scenes/squads/), 18 ground vehicles and 9 helicopters, each seated on the baked heightfield.
## Arguments after `--`:
##   --poligon-audit FILE   write the seating audit (gap under feet, wheels and skids) and quit
##   --poligon-shots DIR    save the review views and quit (needs a display)
## Keys: F1–F5 camera views, F10 main menu; the Waldpass camera controls work as on the map.

const WALDPASS := preload("res://godot/waldpass/waldpass.tscn")
const CATALOG := "res://assets/asset-catalog.json"
const SQUADS := "res://godot/scenes/squads/"
## Meadow east of the pass village: free of buildings, roads and trees, slopes up to ~17°.
const ORIGIN := Vector2(1212.0, 727.0)
## Rows from the camera outwards: squads nearest, then ground vehicles, helicopters at the back.
const ROWS := {"character": [58.0, 6.0], "vehicle": [32.0, 8.0], "air": [0.0, 15.5]}
## Contact tolerance: a rigid model on a grid-triangulated slope cannot touch at every corner.
const SOLDIER_GAP_M := 0.10
const VEHICLE_GAP_M := 0.15
const SOLDIER_FOOT_M := 0.16
const CONTACT_BAND_M := 0.06
const CONTACT_CELL_M := 0.5
## Effect meshes baked into vehicle GLBs (shown only by their clips) never touch the ground.
const EFFECT_MESH := "(flash|flame|smoke|puff|dust|exhaust|tracer|spark|fire|downwash)"
const VIEWS := {
	"overview": [Vector2(1278, 759), 150.0, 0.0, 0.62],
	"us_squads": [Vector2(1245, 785), 34.0, 0.0, 0.34],
	"vdv_squads": [Vector2(1314, 785), 34.0, 0.0, 0.34],
	"vehicles": [Vector2(1280, 759), 78.0, 0.0, 0.42],
	"air": [Vector2(1274, 727), 92.0, 0.0, 0.5],
}

var map: Node3D
var units: Array[Dictionary] = []


func _ready() -> void:
	map = WALDPASS.instantiate()
	add_child(map)
	if map.terrain == null:
		push_error("Waldpass did not load")
		get_tree().quit(2)
		return
	map.overlay.visible = false
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CATALOG))
	var slots := {"character": 0, "vehicle": 0, "air": 0}
	for entry: Dictionary in catalog.entries:
		var category: String = entry.assetCategory
		var row: Array = ROWS[category]
		var at := ORIGIN + Vector2(slots[category] * row[1], row[0])
		slots[category] += 1
		units.append(_place(entry, at))
	_view("overview")
	_build_hint()
	var args := OS.get_cmdline_user_args()
	if args.has("--poligon-audit"):
		_write_audit(args[args.find("--poligon-audit") + 1])
		get_tree().quit()
	elif args.has("--poligon-shots"):
		await _capture(args[args.find("--poligon-shots") + 1])
		get_tree().quit()


func _place(entry: Dictionary, at: Vector2) -> Dictionary:
	var node: Node3D
	if entry.assetCategory == "character":
		node = load(SQUADS + entry.id + ".tscn").instantiate()
	else:
		node = (load("res://" + entry.glb) as PackedScene).instantiate()
		preload("res://godot/scripts/TruckFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/BmdFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/UazFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/BlackhawkFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/Mi24Finish.gd").apply(node, entry.id)
		preload("res://godot/scripts/CobraFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/KiowaFinish.gd").apply(node, entry.id)
		preload("res://godot/scripts/Mi8Finish.gd").apply(node, entry.id)
		preload("res://godot/scripts/ChinookFinish.gd").apply(node, entry.id)
	node.name = entry.id
	add_child(node)
	var gaps: Array = []
	if entry.assetCategory == "character":
		node.position = Vector3(at.x, map.terrain.height_at(at.x, at.y), at.y)
		for member: Node3D in node.member_nodes:
			gaps.append_array(_seat_soldier(member))
	else:
		gaps = _seat_rigid(node, at)
	var label := Label3D.new()
	label.text = entry.id
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.pixel_size = 0.012
	label.font_size = 40
	label.outline_size = 8
	label.no_depth_test = true
	label.visibility_range_end = 95.0
	label.position = Vector3(0, 3.2 if entry.assetCategory == "character" else 5.0, 0)
	node.add_child(label)
	var limit := SOLDIER_GAP_M if entry.assetCategory == "character" else _suspension_travel(entry)
	var floating := 0.0
	var sunk := 0.0
	for gap: float in gaps:
		floating = maxf(floating, gap)
		sunk = maxf(sunk, -gap)
	return {"id": entry.id, "category": entry.assetCategory, "node": node,
		"position": [snappedf(at.x, 0.1), snappedf(node.global_position.y, 0.01), snappedf(at.y, 0.1)],
		"contactGapsM": gaps.map(func(g): return snappedf(g, 0.001)), "maxGapM": snappedf(floating, 0.001), "maxSinkM": snappedf(sunk, 0.001), "limitM": snappedf(limit, 0.001),
		"ok": floating <= limit and sunk <= limit}


## A rigid model's wheels may hang by at most the suspension travel from the vehicle's datasheet.
func _suspension_travel(entry: Dictionary) -> float:
	var path: String = "res://" + String(entry.glb).trim_suffix(".glb") + ".vehicle.json"
	if not FileAccess.file_exists(path):
		return VEHICLE_GAP_M
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	return float(sheet.get("godot", {}).get("suspension_travel", VEHICLE_GAP_M))


## Soldiers stand upright; each one is lifted to the ground under its own feet.
func _seat_soldier(member: Node3D) -> Array:
	var base := member.global_position
	member.global_position.y = map.terrain.height_at(base.x, base.z) - _bounds(member).position.y
	var bottom := member.global_position.y + _bounds(member).position.y
	var gaps: Array = []
	for offset: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		var p := Vector2(base.x, base.z) + offset * SOLDIER_FOOT_M
		gaps.append(bottom - map.terrain.height_at(p.x, p.y))
	return gaps


## Vehicles and helicopters follow the slope. Contact points are the model's lowest vertices (wheels, tracks,
## skids, gear, tail bumper), grouped into patches. Pitch and roll are searched so that, with the lowest patch
## touching, the largest gap under the others is smallest (the pose a rigid model settles in).
## Returns each patch's gap (positive = floating above the ground).
func _seat_rigid(node: Node3D, at: Vector2) -> Array:
	var patches := _contact_patches(node)
	var best := [INF, 0.0, 0.0]
	for step: float in [2.0, 0.5, 0.125]:
		var centre_pitch: float = best[1]
		var centre_roll: float = best[2]
		for i in range(-8, 9):
			for j in range(-8, 9):
				var pitch_deg := centre_pitch + i * step
				var roll_deg := centre_roll + j * step
				if absf(pitch_deg) > 25.0 or absf(roll_deg) > 25.0:
					continue
				var spread: float = _gaps(patches, _tilt(pitch_deg, roll_deg), at)[1]
				if spread < best[0]:
					best = [spread, pitch_deg, roll_deg]
	var basis := _tilt(best[1], best[2])
	var lift: float = _gaps(patches, basis, at)[0]
	node.transform = Transform3D(basis, Vector3(at.x, lift, at.y))
	var gaps: Array = []
	for point: Vector3 in patches:
		var world: Vector3 = node.transform * point
		gaps.append(world.y - map.terrain.height_at(world.x, world.z))
	return gaps


func _tilt(pitch_deg: float, roll_deg: float) -> Basis:
	return Basis.from_euler(Vector3(deg_to_rad(pitch_deg), 0.0, deg_to_rad(roll_deg)))


## [lift that makes the lowest patch touch, largest remaining gap] for one tilt.
func _gaps(patches: Array, basis: Basis, at: Vector2) -> Array:
	var ground: Array = []
	var lift := -INF
	for point: Vector3 in patches:
		var tilted := basis * point
		var h: float = map.terrain.height_at(at.x + tilted.x, at.y + tilted.z) - tilted.y
		ground.append(h)
		lift = maxf(lift, h)
	var spread := 0.0
	for h: float in ground:
		spread = maxf(spread, lift - h)
	return [lift, spread]


## Lowest point of each ground-contact patch, in the node's frame: vertices within CONTACT_BAND_M of the
## model's bottom, binned on a CONTACT_CELL_M grid.
func _contact_patches(node: Node3D) -> Array:
	var bottom := _bounds(node).position.y
	var inverse := node.global_transform.affine_inverse()
	var effects := RegEx.create_from_string(EFFECT_MESH)
	var cells := {}
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if not mesh.is_visible_in_tree() or mesh.mesh == null or effects.search(String(mesh.name)) != null:
			continue
		var to_node := inverse * mesh.global_transform
		for surface in mesh.mesh.get_surface_count():
			var vertices: PackedVector3Array = mesh.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			for vertex in vertices:
				var p := to_node * vertex
				if p.y > bottom + CONTACT_BAND_M:
					continue
				var cell := Vector2i(floori(p.x / CONTACT_CELL_M), floori(p.z / CONTACT_CELL_M))
				if not cells.has(cell) or p.y < cells[cell].y:
					cells[cell] = p
	return cells.values()


## Bounds of every mesh under `node`, in the node's own frame.
func _bounds(node: Node3D) -> AABB:
	var result := AABB()
	var first := true
	var inverse := node.global_transform.affine_inverse()
	var effects := RegEx.create_from_string(EFFECT_MESH)
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if not mesh.is_visible_in_tree() or mesh.mesh == null or effects.search(String(mesh.name)) != null:
			continue
		var local := (inverse * mesh.global_transform) * mesh.get_aabb()
		result = local if first else result.merge(local)
		first = false
	return result


func _write_audit(path: String) -> void:
	var counts := {"character": 0, "vehicle": 0, "air": 0}
	var failed: Array = []
	var rows: Array = []
	for unit: Dictionary in units:
		counts[unit.category] += 1
		if not unit.ok:
			failed.append(unit.id)
		var row := unit.duplicate()
		row.erase("node")
		rows.append(row)
	var report := {"schema": "alpenfront1985.poligon.v1", "squads": counts.character,
		"groundVehicles": counts.vehicle, "helicopters": counts.air, "failed": failed,
		"limitsM": {"soldier": SOLDIER_GAP_M, "vehicle": "suspension_travel from <id>.vehicle.json"}, "units": rows}
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "\t"))
	print("Poligon audit: %d squads, %d vehicles, %d helicopters, failed %s" % [counts.character, counts.vehicle, counts.air, failed])


func _build_hint() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var hint := Label.new()
	hint.text = "POLIGON · %d jednostek · F1–F5: widoki (%s) · F10: menu" % [units.size(), ", ".join(VIEWS.keys())]
	hint.position = Vector2(24, 96)
	hint.add_theme_font_size_override("font_size", 17)
	hint.add_theme_color_override("font_shadow_color", Color("#232b27"))
	layer.add_child(hint)


func _view(key: String) -> void:
	var view: Array = VIEWS[key]
	map.focus = Vector3(view[0].x, map.terrain.height_at(view[0].x, view[0].y) + 1.5, view[0].y)
	map.distance = view[1]
	map.heading = view[2]
	map.pitch = view[3]
	map._update_camera()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var keys := VIEWS.keys()
		var index: int = event.physical_keycode - KEY_F1
		if index >= 0 and index < keys.size():
			_view(keys[index])
			get_viewport().set_input_as_handled()


func _capture(output: String) -> void:
	DirAccess.make_dir_recursive_absolute(output)
	for key: String in VIEWS:
		_view(key)
		for frame in 8:
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(output.path_join(key + ".png"))
