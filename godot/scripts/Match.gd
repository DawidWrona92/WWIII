extends Node3D
## Match on Waldpass (integration stage I2): MatchEngine runs in Node (SimBridge), this scene shows it and sends orders.
## Kinds (GameShell.session.kind):
##   "single"    the player commands GameShell.session.side under fog of war, the doctrinal AI plays the other side;
##   "ai_vs_ai"  both sides AI, the whole field visible.
## Units are markers in I2 (models arrive in I3). Every rule (movement, fire, losses, score) is the simulation's.
## Arguments after `--` (review without the menu): --kind single|ai_vs_ai --side US|VDV --mode conquer|extraction
## --seed N --steps N (steps before the first frame) --match-shot FILE (save one frame and quit).
## Controls: LPM own unit: select; LPM site with a unit selected: move there; Esc: deselect; Space: pause;
## 1-4 on the speed bar; F10 menu. Camera as on the map (WASD, PPM rotate, wheel zoom).

const WALDPASS := preload("res://godot/waldpass/waldpass.tscn")
const CATALOG := "res://assets/asset-catalog.json"
const SIDE_COLOR := {"US": Color("#3f78d8"), "VDV": Color("#d24a3c")}
const STEP_S := 5.0
const SPEEDS := [0.0, 1.0, 4.0, 16.0]
const UNIT_PICK_PX := 30.0
const SITE_PICK_PX := 80.0
const FLIGHT_HEIGHT_M := 45.0
const TRACER_S := 0.9
## Unit names show within this camera distance; from the strategic view only the icons remain.
const NAME_RANGE_M := 750.0

var map: Node3D
var bridge := SimBridge.new()
var session: Dictionary
var contract: Dictionary
var sites: Dictionary
var labels: Dictionary
var view: Dictionary
var markers: Dictionary
var selected := ""
var speed_index := 2
var since_step := 0.0
var finished := false
var tracers: Array = []
var tracer_mesh: ImmediateMesh

var top_bar: Label
var message: Label
var unit_panel: VBoxContainer
var reserve_panel: VBoxContainer
var result_panel: PanelContainer
var speed_buttons: Array = []


func _ready() -> void:
	session = GameShell.session.duplicate()
	_apply_arguments()
	map = WALDPASS.instantiate()
	add_child(map)
	if map.terrain == null:
		return
	map.set_mode(session.mode)
	for entry: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(CATALOG)).entries:
		labels[entry.id] = entry.label
	var tracer := MeshInstance3D.new()
	tracer_mesh = ImmediateMesh.new()
	tracer.mesh = tracer_mesh
	var tracer_material := StandardMaterial3D.new()
	tracer_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tracer_material.vertex_color_use_as_albedo = true
	tracer_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tracer.material_override = tracer_material
	add_child(tracer)
	_build_hud()
	if not bridge.open():
		_show_error(bridge.last_error)
		return
	var started := bridge.request({"cmd": "start", "kind": session.kind, "side": session.side,
		"map": session.map, "mode": session.mode, "seed": session.seed})
	if not started.ok:
		_show_error(started.error)
		return
	contract = started.map
	for site: Dictionary in contract.sites:
		sites[site.id] = site
	_apply_view(started.view, [])
	var args := OS.get_cmdline_user_args()
	if args.has("--demo-orders") and session.kind == "single":
		_demo_orders(_argument(args, "--demo-orders", "wp-pass-village"))
	var warm := int(_argument(args, "--steps", "0"))
	if warm > 0:
		_advance(warm)
		for marker: Node3D in markers.values():
			marker.position = marker.get_meta("to")
	_frame_camera()
	if args.has("--match-shot"):
		await _shot(_argument(args, "--match-shot", ""))


func _exit_tree() -> void:
	bridge.close()


func _apply_arguments() -> void:
	var args := OS.get_cmdline_user_args()
	if args.has("--kind"):
		session.kind = _argument(args, "--kind", "single")
	if args.has("--side"):
		session.side = _argument(args, "--side", "US")
	if args.has("--mode"):
		session.mode = _argument(args, "--mode", "conquer")
	if args.has("--seed"):
		session.seed = int(_argument(args, "--seed", "1985"))


func _argument(args: PackedStringArray, key: String, default: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else default


# --- simulation ------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if map == null or map.terrain == null:
		return
	var speed: float = SPEEDS[speed_index]
	if not finished and speed > 0.0 and not contract.is_empty():
		since_step += delta * speed
		if since_step >= STEP_S:
			since_step = 0.0
			_advance(1)
	var blend := clampf(since_step / STEP_S, 0.0, 1.0) if speed > 0.0 else 1.0
	for marker: Node3D in markers.values():
		marker.position = (marker.get_meta("from") as Vector3).lerp(marker.get_meta("to"), blend)
	_draw_tracers(delta)


func _advance(count: int) -> void:
	var reply := bridge.request({"cmd": "step", "count": count})
	if not reply.ok:
		_show_error(reply.error)
		return
	var fire: Array = []
	for frame: Dictionary in reply.frames:
		fire.append_array(frame.get("fire", []))
	_apply_view(reply.view, fire)


func _apply_view(next: Dictionary, fire: Array) -> void:
	view = next
	finished = view.finished
	var shown := _visible_units()
	var seen := {}
	for unit: Dictionary in shown:
		seen[unit.id] = true
		var marker: Node3D = markers.get(unit.id)
		if marker == null:
			marker = _marker(unit)
			markers[unit.id] = marker
			add_child(marker)
			marker.set_meta("to", _ground_point(unit))
		marker.set_meta("from", marker.get_meta("to"))
		marker.set_meta("to", _ground_point(unit))
		marker.set_meta("unit", unit)
	for id: String in markers.keys():
		if not seen.has(id):
			markers[id].queue_free()
			markers.erase(id)
			if id == selected:
				selected = ""
	for shot: Dictionary in fire:
		if session.kind == "single" and not (markers.has(shot.from) or markers.has(shot.to)):
			continue
		tracers.append({"from": _point(shot.fx, shot.fy, 1.6), "to": _point(shot.tx, shot.ty, 1.2),
			"color": SIDE_COLOR[shot.side], "age": 0.0})
	_update_hud()


## The units the screen may show: own and spotted enemies for the player, every unit for an AI match.
func _visible_units() -> Array:
	if session.kind == "single":
		var obs: Dictionary = view.observe
		return obs.ownUnits + obs.visibleEnemies
	return view.frame.units if view.frame != null else []


func _point(x: float, y: float, lift: float) -> Vector3:
	return Vector3(x, map.terrain.height_at(x, y) + lift, y)


func _ground_point(unit: Dictionary) -> Vector3:
	var lift := FLIGHT_HEIGHT_M if unit.get("phase") == "flying" else 0.0
	var at := Vector2(unit.x, unit.y)
	if unit.get("phase") == "stationary":
		# Units at one site share its point in the simulation; on screen they stand around it (I5 sets them in cover).
		var spin := float(hash(unit.id) % 3600) / 3600.0 * TAU
		at += Vector2(cos(spin), sin(spin)) * (14.0 + float(hash(unit.id + "r") % 18))
	return _point(at.x, at.y, lift)


func _order(order: Dictionary) -> void:
	var reply := bridge.request({"cmd": "orders", "orders": [order]})
	if not reply.ok:
		_say(reply.error)
		return
	var result: Dictionary = reply.results[0]
	_say("Rozkaz przyjęty: " + order.type if result.ok else "Odrzucony: " + str(result.get("reason", "?")))
	_apply_view(reply.view, [])


# --- markers ---------------------------------------------------------------------------------------------------

func _marker(unit: Dictionary) -> Node3D:
	var node := Node3D.new()
	node.name = String(unit.id).replace(":", "_")
	var kind: String = unit.get("kind", "infantry")
	var radius: float = {"infantry": 2.6, "team": 2.0, "vehicle": 3.6, "towed": 3.2, "air": 4.4}.get(kind, 2.6)
	var disc := MeshInstance3D.new()
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = radius
	cylinder.bottom_radius = radius
	cylinder.height = 1.2 if kind != "air" else 0.6
	disc.mesh = cylinder
	disc.position.y = 0.6
	var material := StandardMaterial3D.new()
	material.albedo_color = SIDE_COLOR.get(unit.side, Color.GRAY)
	material.emission_enabled = true
	material.emission = material.albedo_color * 0.35
	disc.material_override = material
	node.add_child(disc)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = radius + 0.8
	torus.outer_radius = radius + 1.6
	ring.mesh = torus
	ring.name = "Selection"
	ring.visible = false
	var ring_material := StandardMaterial3D.new()
	ring_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring_material.albedo_color = Color("#ffe08a")
	ring.material_override = ring_material
	node.add_child(ring)
	# Screen-size icon and name, readable from the strategic camera as well as close up.
	var icon := Label3D.new()
	icon.text = {"air": "✈", "vehicle": "■", "towed": "■"}.get(kind, "●")
	icon.fixed_size = true
	icon.pixel_size = 0.0011
	icon.font_size = 34 if kind != "team" else 26
	icon.outline_size = 10
	icon.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	icon.no_depth_test = true
	icon.modulate = SIDE_COLOR.get(unit.side, Color.WHITE)
	icon.position.y = 3.0
	node.add_child(icon)
	var label := Label3D.new()
	label.text = labels.get(unit.type, unit.type)
	label.fixed_size = true
	label.pixel_size = 0.0008
	label.font_size = 26
	label.outline_size = 8
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.offset = Vector2(0, 34)
	label.visibility_range_end = NAME_RANGE_M
	label.modulate = SIDE_COLOR.get(unit.side, Color.WHITE).lightened(0.6)
	label.position.y = 3.0
	node.add_child(label)
	return node


func _draw_tracers(delta: float) -> void:
	tracer_mesh.clear_surfaces()
	var live: Array = []
	for tracer: Dictionary in tracers:
		tracer.age += delta
		if tracer.age < TRACER_S:
			live.append(tracer)
	tracers = live
	if tracers.is_empty():
		return
	tracer_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	for tracer: Dictionary in tracers:
		var color: Color = tracer.color
		color.a = 1.0 - tracer.age / TRACER_S
		tracer_mesh.surface_set_color(color)
		tracer_mesh.surface_add_vertex(tracer.from)
		tracer_mesh.surface_set_color(color)
		tracer_mesh.surface_add_vertex(tracer.to)
	tracer_mesh.surface_end()


# --- input -----------------------------------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_SPACE:
			_set_speed(0 if speed_index != 0 else 2)
		elif event.physical_keycode == KEY_ESCAPE:
			_select("")
	if session.get("kind") != "single" or contract.is_empty():
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var unit := _unit_under(event.position)
		if not unit.is_empty() and unit.side == session.side:
			_select(unit.id)
		elif not selected.is_empty():
			var site := _site_under(event.position)
			if not site.is_empty():
				_order({"type": "move", "unitId": selected, "targetSite": site})
		get_viewport().set_input_as_handled()


func _unit_under(screen: Vector2) -> Dictionary:
	var best := {}
	var best_px := UNIT_PICK_PX
	for marker: Node3D in markers.values():
		if map.camera.is_position_behind(marker.global_position):
			continue
		var px: float = map.camera.unproject_position(marker.global_position).distance_to(screen)
		if px < best_px:
			best_px = px
			best = marker.get_meta("unit")
	return best


func _site_under(screen: Vector2) -> String:
	var best := ""
	var best_px := SITE_PICK_PX
	for site: Dictionary in contract.sites:
		var point := _point(site.x, site.y, 0.0)
		if map.camera.is_position_behind(point):
			continue
		var px: float = map.camera.unproject_position(point).distance_to(screen)
		if px < best_px:
			best_px = px
			best = site.id
	return best


func _select(id: String) -> void:
	selected = id
	for unit_id: String in markers:
		markers[unit_id].get_node("Selection").visible = unit_id == selected
	_update_hud()


func _set_speed(index: int) -> void:
	speed_index = index
	for i in speed_buttons.size():
		speed_buttons[i].button_pressed = i == speed_index


# --- HUD -------------------------------------------------------------------------------------------------------

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	top_bar = Label.new()
	top_bar.position = Vector2(24, 96)
	top_bar.add_theme_font_size_override("font_size", 20)
	top_bar.add_theme_color_override("font_shadow_color", Color("#1d2420"))
	layer.add_child(top_bar)
	var speeds := HBoxContainer.new()
	speeds.position = Vector2(24, 130)
	layer.add_child(speeds)
	for i in SPEEDS.size():
		var button := Button.new()
		button.text = "Pauza" if SPEEDS[i] == 0.0 else "%d×" % int(SPEEDS[i])
		button.toggle_mode = true
		button.button_pressed = i == speed_index
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(_set_speed.bind(i))
		speeds.add_child(button)
		speed_buttons.append(button)
	message = Label.new()
	message.position = Vector2(24, 172)
	message.add_theme_color_override("font_color", Color("#ffe08a"))
	message.add_theme_color_override("font_shadow_color", Color("#1d2420"))
	layer.add_child(message)
	var side := PanelContainer.new()
	side.anchor_left = 1.0
	side.anchor_right = 1.0
	side.offset_left = -330
	side.offset_right = -16
	side.offset_top = 16
	layer.add_child(side)
	var column := VBoxContainer.new()
	column.custom_minimum_size = Vector2(300, 0)
	side.add_child(column)
	unit_panel = VBoxContainer.new()
	column.add_child(unit_panel)
	reserve_panel = VBoxContainer.new()
	column.add_child(reserve_panel)
	result_panel = PanelContainer.new()
	result_panel.visible = false
	result_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	layer.add_child(result_panel)


func _update_hud() -> void:
	if view.is_empty():
		return
	var frame: Dictionary = view.frame if view.frame != null else {}
	var second := int(frame.get("second", 0))
	var score: Dictionary = frame.get("score", {"US": 0, "VDV": 0})
	var mode_name := "Conquer" if session.mode == "conquer" else "Extraction"
	var who: String = "AI kontra AI" if session.kind == "ai_vs_ai" else "Grasz: " + session.side
	var rp := ""
	if session.kind == "single":
		rp = "   ·   RP %d / %d" % [int(view.observe.rp), int(view.observe.rpCap)]
	else:
		rp = "   ·   RP US %d, VDV %d" % [int(frame.get("rp", {}).get("US", 0)), int(frame.get("rp", {}).get("VDV", 0))]
	top_bar.text = "%s · %s · ziarno %d   ·   %02d:%02d   ·   US %d : %d VDV%s" % [mode_name, who, int(session.seed),
		second / 60, second % 60, int(score.get("US", 0)), int(score.get("VDV", 0)), rp]
	_fill_unit_panel()
	_fill_reserve_panel()
	if finished and view.result != null:
		_show_result(view.result)


func _clear(box: Container) -> void:
	for child in box.get_children():
		box.remove_child(child)
		child.queue_free()


func _heading(box: Container, text: String) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 17)
	label.add_theme_color_override("font_color", Color("#f1e6c8"))
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(label)


func _action(box: Container, text: String, order: Dictionary) -> void:
	var button := Button.new()
	button.text = text
	button.clip_text = true
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(_order.bind(order))
	box.add_child(button)


func _fill_unit_panel() -> void:
	_clear(unit_panel)
	if session.kind != "single":
		_heading(unit_panel, "Jednostki na polu: %d" % markers.size())
		return
	var obs: Dictionary = view.observe
	var unit := {}
	for own: Dictionary in obs.ownUnits:
		if own.id == selected:
			unit = own
	if unit.is_empty():
		_heading(unit_panel, "Twoje jednostki: %d. Kliknij znacznik, by wybrać." % obs.ownUnits.size())
		return
	_heading(unit_panel, labels.get(unit.type, unit.type))
	var details := Label.new()
	details.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var place: String = unit.site if unit.site != null else "w drodze"
	details.text = "%s · %s\nludzie %d/%d · %s" % [unit.phase, place, int(unit.assigned), int(unit.billets), unit.tier]
	if unit.kind in ["vehicle", "air", "towed"]:
		details.text += "\nkadłub %d/%d" % [int(unit.hullHp), int(unit.maxHullHp)]
	unit_panel.add_child(details)
	var hint := Label.new()
	hint.text = "LPM na miejscu: ruch tam."
	unit_panel.add_child(hint)
	if unit.phase != "stationary" or unit.site == null:
		return
	if session.mode == "conquer":
		for sector: Dictionary in obs.conquer.sectors:
			if sector.site == unit.site and sector.owner != session.side:
				_action(unit_panel, "Zajmij sektor", {"type": "capture", "unitId": unit.id, "sectorId": sector.id})
	else:
		for objective: Dictionary in obs.extraction.objectives:
			if objective.get("carrier") == unit.id:
				_action(unit_panel, "Dostarcz cel " + objective.id, {"type": "extract_deliver", "carrierId": unit.id, "objectiveId": objective.id})
			elif objective.site == unit.site and objective.get("carrier") == null:
				_action(unit_panel, "Podejmij cel " + objective.id, {"type": "extract_pickup", "carrierId": unit.id, "objectiveId": objective.id})
	for other: Dictionary in obs.ownUnits:
		if other.id == unit.id or other.site != unit.site or other.phase != "stationary":
			continue
		if unit.kind in ["infantry", "team"] and other.kind in ["vehicle", "air"]:
			_action(unit_panel, "Wsiądź: " + labels.get(other.type, other.type), {"type": "board", "carrierId": other.id, "passengerId": unit.id})
	for passenger: String in unit.get("passengers", []):
		_action(unit_panel, "Wysadź: " + passenger, {"type": "leave", "carrierId": unit.id, "passengerId": passenger})


func _fill_reserve_panel() -> void:
	_clear(reserve_panel)
	if session.kind != "single":
		return
	var obs: Dictionary = view.observe
	_heading(reserve_panel, "Rezerwa")
	var shown := 0
	for unit: Dictionary in obs.ownReserve:
		if shown >= 10:
			break
		shown += 1
		var button := Button.new()
		var locked := int(unit.unlock) > int(obs.second)
		button.text = "%s · %d RP%s" % [labels.get(unit.type, unit.type), int(unit.cost), " · od %ds" % int(unit.unlock) if locked else ""]
		button.disabled = locked or int(unit.cost) > int(obs.rp)
		button.clip_text = true
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(_order.bind({"type": "call", "unitId": unit.id}))
		reserve_panel.add_child(button)


func _say(text: String) -> void:
	message.text = text


func _show_result(result: Dictionary) -> void:
	_clear(result_panel)
	var box := VBoxContainer.new()
	result_panel.add_child(box)
	var outcome := "Remis" if result.winner == "DRAW" else "Zwycięża " + str(result.winner)
	_heading(box, "Koniec meczu: " + outcome)
	var score: Dictionary = result.score
	var line := Label.new()
	line.text = "US %d : %d VDV · %d s" % [int(score.get("US", 0)), int(score.get("VDV", 0)), int(result.durationS)]
	box.add_child(line)
	var back := Button.new()
	back.text = "Menu (F10)"
	back.pressed.connect(func(): get_tree().change_scene_to_file(GameShell.MENU_SCENE))
	box.add_child(back)
	result_panel.visible = true


func _show_error(text: String) -> void:
	push_error(text)
	_clear(result_panel)
	var box := VBoxContainer.new()
	result_panel.add_child(box)
	_heading(box, "Symulacja nie działa")
	var label := Label.new()
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD
	label.custom_minimum_size = Vector2(520, 0)
	box.add_child(label)
	var back := Button.new()
	back.text = "Menu (F10)"
	back.pressed.connect(func(): get_tree().change_scene_to_file(GameShell.MENU_SCENE))
	box.add_child(back)
	result_panel.visible = true
	finished = true


## Review aid (`--demo-orders SITE`): the player's first decisions made by script through the same order path as clicks.
func _demo_orders(target: String) -> void:
	var obs: Dictionary = view.observe
	var budget := int(obs.rp)
	for unit: Dictionary in obs.ownReserve:
		if int(unit.unlock) <= int(obs.second) and int(unit.cost) <= budget and unit.kind in ["infantry", "team"]:
			budget -= int(unit.cost)
			_order({"type": "call", "unitId": unit.id})
	for unit: Dictionary in view.observe.ownUnits:
		if unit.phase == "stationary" and unit.kind != "air":
			_order({"type": "move", "unitId": unit.id, "targetSite": target})
	_advance(6)
	for unit: Dictionary in view.observe.ownUnits:
		if unit.phase == "stationary" and unit.kind != "air":
			_order({"type": "move", "unitId": unit.id, "targetSite": target})
	if not view.observe.ownUnits.is_empty():
		_select(view.observe.ownUnits[0].id)


# --- review ----------------------------------------------------------------------------------------------------

## AI match: the whole pass. Single player: the player's home, close enough to read unit names.
func _frame_camera() -> void:
	var at := Vector2(1000, 650)
	map.distance = 1150.0
	if session.kind == "single":
		var home: Dictionary = sites.get(session.side + ":HOME", {})
		if not home.is_empty():
			at = Vector2(lerpf(home.x, 1000.0, 0.25), home.y)
			map.distance = 520.0
	map.focus = Vector3(at.x, map.terrain.height_at(at.x, at.y), at.y)
	map.heading = 0.0
	map.pitch = 1.12
	map._update_camera()


func _shot(path: String) -> void:
	for frame in 10:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit()
