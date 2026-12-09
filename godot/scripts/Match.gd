extends Node3D
## Match on Waldpass: MatchEngine runs in Node (SimBridge), this scene draws it and sends the player's orders.
## Kinds (GameShell.session.kind): "single" (the player commands one side under fog of war, the doctrinal AI the other)
## and "ai_vs_ai" (both sides AI, the whole field visible). Every rule (movement, fire, losses, score) is the simulation's.
##
## Stage I3: units are their real models; between simulation steps they travel along the baked road axes; a squad at a
## site stands behind cover (the chosen position or the best free one); the planned route is a dashed line.
##
## Controls (single player):
##   LPM unit / drag a box: select (Shift adds) · LPM on a bottom-bar card: select, double-click: show it
##   PPM: move to the site under the cursor (shortest way, cross-country stretches included)
##   F + PPM: the fastest way, along roads · with infantry selected, the cursor over cover shows where the squad will stand
##   B: reinforcements · Space: pause · Esc: deselect · F10: menu · camera as on the map (WASD, PPM drag, wheel)
## Review arguments after `--`: --kind --side --mode --seed --steps N --demo-orders SITE --match-shot FILE
## --focus SITE --distance M

const WALDPASS := preload("res://godot/waldpass/waldpass.tscn")
const ROUTES := preload("res://godot/scripts/match/RouteGeometry.gd")
const COVER := preload("res://godot/scripts/match/CoverPoints.gd")
const UNIT_VIEW := preload("res://godot/scripts/match/UnitView.gd")
const HUD := preload("res://godot/scripts/match/MatchHud.gd")
const CATALOG := "res://assets/asset-catalog.json"
const SIDE_COLOR := {"US": Color("#4a86e8"), "VDV": Color("#de4b3c")}
const STEP_S := 5.0
const SPEEDS := [0.0, 1.0, 4.0, 16.0]
const UNIT_PICK_PX := 34.0
const SITE_REACH_M := 160.0
const CLICK_PX := 6.0
const TRACER_S := 0.9
const DASH_M := 4.0
const VEHICLE_RING_M := 22.0
const COLUMN_GAP_SQUAD_M := 16.0
const COLUMN_GAP_VEHICLE_M := 22.0

var map: Node3D
var bridge := SimBridge.new()
var session: Dictionary
var contract: Dictionary
var sites: Dictionary
var entries: Dictionary
var labels: Dictionary
var routes: RefCounted
var cover: RefCounted
var hud: CanvasLayer
var view: Dictionary
var units: Dictionary          # id -> {"view": UnitView, "prev": Dictionary, "next": Dictionary, "data": Dictionary, "speed": float}
var chosen_cover: Dictionary   # unit id -> {"site": id, "object": Dictionary}
var selected: Array = []
var speed_index := 2
var since_step := 0.0
var finished := false
var tracers: Array = []
var lines: ImmediateMesh
var ghost: Node3D
var hover := {}
var press_left := Vector2.INF
var press_right := Vector2.INF
var follow := false
var cursor_override := Vector2.INF


func _ready() -> void:
	session = GameShell.session.duplicate()
	_apply_arguments()
	map = WALDPASS.instantiate()
	add_child(map)
	if map.terrain == null:
		return
	map.set_mode(session.mode)
	for layer in map.find_children("*", "CanvasLayer", false, false):
		layer.visible = false
	for entry: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(CATALOG)).entries:
		entries[entry.id] = entry
		labels[entry.id] = entry.label
	routes = ROUTES.new(map.manifest)
	cover = COVER.new(map.manifest, map.terrain)
	_build_lines()
	_build_ghost()
	hud = HUD.new()
	add_child(hud)
	hud.setup(labels, session, SPEEDS)
	hud.show_speed(speed_index)
	hud.speed_chosen.connect(_set_speed)
	hud.unit_pressed.connect(_on_card)
	hud.unit_focus.connect(_focus_unit)
	hud.reserve_called.connect(func(id): _order({"type": "call", "unitId": id}))
	hud.order_requested.connect(_order)
	if not bridge.open():
		hud.show_error(bridge.last_error)
		return
	var started := bridge.request({"cmd": "start", "kind": session.kind, "side": session.side,
		"map": session.map, "mode": session.mode, "seed": session.seed})
	if not started.ok:
		hud.show_error(started.error)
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
	since_step = STEP_S * 0.5 if warm > 0 else 0.0
	_frame_camera()
	if args.has("--dump-units"):
		for id: String in units:
			var e: Dictionary = units[id]
			print("UNIT ", id, " ", e.data.type, " ", e.data.phase, " sim=", Vector2(e.data.x, e.data.y), " next=", e.next, " at=", e.view.global_position, " squad=", e.view.squad != null, " route=", e.data.get("route", []))
		print("SELECTED ", selected, " FOCUS ", map.focus)
	if args.has("--hover-cover"):
		var site_id := _argument(args, "--hover-cover", "")
		var squads: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].view.squad != null and units[id].data.get("site") == site_id)
		_select(squads.slice(0, 1))
		var objects: Array = cover.by_site.get(site_id, [])
		if not objects.is_empty():
			var target: Dictionary = objects[mini(3, objects.size() - 1)]
			var p: Vector2 = target.point
			map.focus = _ground(p.x, p.y, 0.0)
			map.distance = float(_argument(args, "--distance", "70"))
			map.pitch = 0.85
			map._update_camera()
			cursor_override = map.camera.unproject_position(_ground(p.x, p.y, 0.5))
	if args.has("--reserve"):
		hud.toggle_reserve()
	if args.has("--match-shot"):
		await _shot(_argument(args, "--match-shot", ""))


func _exit_tree() -> void:
	bridge.close()


func _apply_arguments() -> void:
	var args := OS.get_cmdline_user_args()
	for key: String in ["kind", "side", "mode"]:
		if args.has("--" + key):
			session[key] = _argument(args, "--" + key, session[key])
	if args.has("--seed"):
		session.seed = int(_argument(args, "--seed", "1985"))


func _argument(args: PackedStringArray, key: String, default: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else default


# --- simulation ------------------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if map == null or map.terrain == null or contract.is_empty():
		return
	var speed: float = SPEEDS[speed_index]
	if not finished and speed > 0.0:
		since_step += delta * speed
		if since_step >= STEP_S:
			since_step = 0.0
			_advance(1)
	var blend := clampf(since_step / STEP_S, 0.0, 1.0) if speed > 0.0 else 1.0
	_place_units(blend)
	_update_captions()
	_update_hover()
	_draw_lines(delta)


func _advance(count: int) -> void:
	var reply := bridge.request({"cmd": "step", "count": count})
	if not reply.ok:
		hud.show_error(reply.error)
		finished = true
		return
	var fire: Array = []
	for frame: Dictionary in reply.frames:
		fire.append_array(frame.get("fire", []))
	_apply_view(reply.view, fire)


func _apply_view(next: Dictionary, fire: Array) -> void:
	view = next
	finished = view.finished
	var seen := {}
	for unit: Dictionary in _visible_units():
		if unit.get("phase") == "aboard":
			continue
		seen[unit.id] = true
		var entry: Dictionary = units.get(unit.id, {})
		var sample := _sample(unit)
		if entry.is_empty():
			var unit_view: Node3D = UNIT_VIEW.new()
			add_child(unit_view)
			unit_view.setup(unit, entries.get(unit.type, {}), map.terrain)
			unit_view.set_game_speed(SPEEDS[speed_index])
			entry = {"view": unit_view, "prev": sample, "next": sample, "speed": 0.0}
			units[unit.id] = entry
		else:
			var a := _sample_point(entry.next)
			var b := _sample_point(sample)
			entry.speed = Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)) / STEP_S
			entry.prev = entry.next
			entry.next = sample
		entry.data = unit
	for id: String in units.keys():
		if not seen.has(id):
			units[id].view.queue_free()
			units.erase(id)
			selected.erase(id)
	for shot: Dictionary in fire:
		if session.kind == "single" and not (units.has(shot.from) or units.has(shot.to)):
			continue
		tracers.append({"from": _ground(shot.fx, shot.fy, 1.6), "to": _ground(shot.tx, shot.ty, 1.2),
			"color": SIDE_COLOR[shot.side], "age": 0.0})
	_assign_positions()
	hud.refresh(view, _bar_units(), selected)


## The units the screen may show: own and spotted enemies for the player, every unit for an AI match.
func _visible_units() -> Array:
	if session.kind == "single":
		return view.observe.ownUnits + view.observe.visibleEnemies
	return view.frame.units if view.frame != null else []


func _bar_units() -> Array:
	if session.kind == "single":
		return view.observe.ownUnits.filter(func(u): return u.phase != "aboard")
	var all: Array = _visible_units().filter(func(u): return u.phase != "aboard")
	all.sort_custom(func(a, b): return a.side < b.side)
	return all


## Where the simulation has a unit: at a site, along a route (read back from x, y), or in the air.
func _sample(unit: Dictionary) -> Dictionary:
	var phase: String = unit.get("phase", "")
	if phase == "flying":
		return {"kind": "air", "x": unit.x, "y": unit.y}
	if unit.get("site") != null and phase != "moving":
		return {"kind": "site", "site": unit.site, "x": unit.x, "y": unit.y}
	var route: Array = unit.get("route", [])
	var located: Dictionary = routes.locate(unit.x, unit.y, route.slice(0, 2) if route.size() >= 2 else [])
	if located.is_empty():
		return {"kind": "free", "x": unit.x, "y": unit.y}
	located.kind = "edge"
	return located


func _sample_point(sample: Dictionary) -> Vector3:
	if sample.kind == "edge":
		return routes.sample(sample.from, sample.to, sample.fraction).point
	return _ground(sample.x, sample.y, 0.0)


func _ground(x: float, y: float, lift: float) -> Vector3:
	return Vector3(x, map.terrain.height_at(x, y) + lift, y)


# --- placing ---------------------------------------------------------------------------------------------------------

## Halted squads take a cover position at their site (the player's choice, else the best free one); vehicles and
## helicopters park around the site facing the enemy.
func _assign_positions() -> void:
	var taken := {}
	for id: String in chosen_cover:
		var choice: Dictionary = chosen_cover[id]
		taken[choice.site] = taken.get(choice.site, []) + [choice.object]
	var parked := {}
	var ids: Array = units.keys()
	ids.sort()
	for id: String in ids:
		var entry: Dictionary = units[id]
		var unit: Dictionary = entry.data
		if entry.next.kind != "site":
			entry.erase("halt")
			continue
		var site: String = entry.next.site
		var side: String = unit.side
		if entry.view.squad != null:
			var choice: Dictionary = chosen_cover.get(id, {})
			if choice.get("site") != site:
				var object: Dictionary = cover.best_free(site, taken.get(site, []))
				choice = {"site": site, "object": object} if not object.is_empty() else {}
				if not choice.is_empty():
					taken[site] = taken.get(site, []) + [object]
					if side == session.side or session.kind != "single":
						chosen_cover[id] = choice
			if not choice.is_empty():
				var formation: Dictionary = cover.formation(choice.object, side, entry.view.squad.member_nodes.size())
				entry.halt = {"point": formation.centre, "facing": formation.facing, "members": formation.points}
				continue
		var index: int = parked.get(site, 0)
		parked[site] = index + 1
		var centre: Vector2 = Vector2(sites[site].x, sites[site].y)
		var angle := index * 2.399 + (0.0 if side == "US" else PI)
		var spot := centre + Vector2(cos(angle), sin(angle)) * (VEHICLE_RING_M + 6.0 * (index / 6))
		var enemy: Dictionary = sites.get(("VDV" if side == "US" else "US") + ":HOME", {})
		var facing := Vector3(enemy.get("x", 1000.0) - spot.x, 0, enemy.get("y", 650.0) - spot.y).normalized()
		entry.halt = {"point": _ground(spot.x, spot.y, 0.0), "facing": facing, "members": _ring(spot, entry.view)}


func _ring(spot: Vector2, unit_view: Node3D) -> Array:
	var out: Array = []
	if unit_view.squad == null:
		return out
	for i in unit_view.squad.member_nodes.size():
		var p: Vector2 = spot + Vector2(cos(i * 1.3), sin(i * 1.3)) * (1.5 + i * 0.4)
		out.append(_ground(p.x, p.y, 0.0))
	return out


func _place_units(blend: float) -> void:
	var queue := {}   # units sharing a stretch of road walk one behind another instead of stacking
	var ids: Array = units.keys()
	ids.sort()
	for id: String in ids:
		var entry: Dictionary = units[id]
		var unit_view: Node3D = entry.view
		var from: Dictionary = entry.prev
		var to: Dictionary = entry.next
		if to.kind == "site" and entry.has("halt") and (from.kind == "site" or blend >= 0.999):
			unit_view.pose_halted(entry.halt.point, entry.halt.facing, entry.halt.members)
			continue
		var pose := _blend_pose(from, to, blend, entry.data.get("route", []))
		if pose.has("edge"):
			var key := "%s|%s|%d" % [pose.edge[0], pose.edge[1], int(pose.f * 40.0)]
			var back: float = queue.get(key, 0.0)
			queue[key] = back + (COLUMN_GAP_SQUAD_M if unit_view.squad != null else COLUMN_GAP_VEHICLE_M)
			pose = _on_edge(pose.edge[0], pose.edge[1], pose.f, pose.sign, back)
			entry.shown = pose
			entry.back = back
		else:
			entry.erase("shown")
		if follow and not selected.is_empty() and id == selected[0]:
			map.focus = pose.point
			map._update_camera()
		unit_view.pose_moving(pose.point, pose.direction, entry.speed, to.kind == "air")


## A point on a road axis, `back_m` metres behind `fraction` against the direction of travel (`sign` +1 towards `to`).
func _on_edge(from: String, to: String, fraction: float, sign: float, back_m := 0.0) -> Dictionary:
	var length: float = maxf(routes.length(from, to), 1.0)
	var at := clampf(fraction - sign * back_m / length, 0.0, 1.0)
	var sample: Dictionary = routes.sample(from, to, at)
	return {"point": sample.point, "direction": sample.direction * sign, "edge": [from, to], "f": at, "sign": sign}


## A pose between two simulation samples, along the road axis when both are on routes. The pose keeps its edge,
## fraction and travel sign so the caller can space a column along the road.
func _blend_pose(from: Dictionary, to: Dictionary, t: float, route: Array) -> Dictionary:
	if to.kind == "edge":
		var same: bool = from.kind == "edge" and from.from == to.from and from.to == to.to
		var sign := 1.0
		if same and to.fraction < from.fraction - 0.0001:
			sign = -1.0
		elif route.size() >= 2 and route[0] == to.to:
			sign = -1.0
		if same:
			return _on_edge(to.from, to.to, lerpf(from.fraction, to.fraction, t), sign)
		if from.kind == "edge":
			# Passed through a site between the steps: finish the old route, then start the new one.
			var junction: String = to.from if to.from in [from.from, from.to] else to.to
			if t < 0.5:
				var old_end := 1.0 if from.to == junction else 0.0
				return _on_edge(from.from, from.to, lerpf(from.fraction, old_end, t * 2.0), 1.0 if old_end > 0.5 else -1.0)
			var new_start := 0.0 if to.from == junction else 1.0
			return _on_edge(to.from, to.to, lerpf(new_start, to.fraction, (t - 0.5) * 2.0), 1.0 if new_start < 0.5 else -1.0)
		if from.kind == "site":
			var start := 0.0 if from.site == to.from else 1.0
			return _on_edge(to.from, to.to, lerpf(start, to.fraction, t), 1.0 if start < 0.5 else -1.0)
		return _on_edge(to.from, to.to, to.fraction, sign)
	if to.kind == "site" and from.kind == "edge":
		var end := 1.0 if from.to == to.site else 0.0
		return _on_edge(from.from, from.to, lerpf(from.fraction, end, t), 1.0 if end > 0.5 else -1.0)
	var a := _sample_point(from)
	var b := _sample_point(to)
	var direction := b - a
	return {"point": a.lerp(b, t), "direction": direction.normalized() if direction.length() > 0.01 else Vector3.FORWARD}


# --- orders ----------------------------------------------------------------------------------------------------------

func _order(order: Dictionary) -> Dictionary:
	var reply := bridge.request({"cmd": "orders", "orders": [order]})
	if not reply.ok:
		hud.say(reply.error)
		return {}
	var result: Dictionary = reply.results[0]
	if not result.ok:
		hud.say("Rozkaz odrzucony: " + _reason(str(result.get("reason", "?"))))
	_apply_view(reply.view, [])
	return result


func _reason(code: String) -> String:
	return {"NO_PASSABLE_ROUTE": "brak przejezdnej drogi", "BUSY_MOVING": "jednostka jest w ruchu",
		"INVALID_SITE": "już tam jest", "NOT_LANDING_ELIGIBLE": "tu nie można lądować",
		"INSUFFICIENT_RP": "za mało RP", "NOT_ACTIVE": "jednostka niedostępna"}.get(code, code)


## PPM: every selected own unit goes to the site nearest the cursor; F picks the fastest way along roads.
func _move_selected(ground: Vector3) -> void:
	var site := _site_near(ground)
	if site.is_empty():
		hud.say("Tu nie ma pozycji: wskaż miejsce bliżej osady, skrzyżowania lub wzgórza")
		return
	var fastest := Input.is_physical_key_pressed(KEY_F)
	var moved := 0
	for id: String in selected:
		if not units.has(id) or units[id].data.side != session.side:
			continue
		var order := {"type": "move", "unitId": id, "targetSite": site}
		if fastest:
			order.route = "fastest"
		var result := _order(order)
		if result.get("ok", false):
			moved += 1
			if units.has(id) and units[id].view.squad != null:
				var object: Dictionary = hover.get("object", {}) if hover.get("site") == site else {}
				if not object.is_empty() and moved == 1:
					chosen_cover[id] = {"site": site, "object": object}
				else:
					chosen_cover.erase(id)
	if moved > 0:
		var where: String = site.trim_prefix("wp-").replace("-", " ")
		hud.say("Ruch: %s · %s" % [where, "najszybciej drogami" if fastest else "najkrótszą drogą"])


func _site_near(ground: Vector3) -> String:
	var best := ""
	var best_d := SITE_REACH_M
	for site: Dictionary in contract.sites:
		var d := Vector2(site.x, site.y).distance_to(Vector2(ground.x, ground.z))
		if d < best_d:
			best_d = d
			best = site.id
	return best


# --- input -----------------------------------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if contract.is_empty():
		return
	if event is InputEventKey and event.physical_keycode == KEY_F:
		get_viewport().set_input_as_handled()  # F modifies the move order; the map's walk mode stays off in a match
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_SPACE:
				_set_speed(0 if speed_index != 0 else 2)
			KEY_ESCAPE:
				_select([])
			KEY_B:
				hud.toggle_reserve()
	if session.kind != "single":
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed and not hud.over_interface(event.position):
			press_left = event.position
		elif not event.pressed and press_left != Vector2.INF:
			var rect := Rect2(press_left, event.position - press_left).abs()
			if rect.size.length() < CLICK_PX:
				var unit := _unit_under(event.position)
				if unit.is_empty():
					if not event.shift_pressed:
						_select([])
				elif unit.side == session.side:
					_select(_toggle(unit.id) if event.shift_pressed else [unit.id])
			else:
				_select_box(rect, event.shift_pressed)
			press_left = Vector2.INF
			hud.show_box(Rect2())
	elif event is InputEventMouseMotion and press_left != Vector2.INF:
		hud.show_box(Rect2(press_left, event.position - press_left).abs())
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		if event.pressed and not hud.over_interface(event.position):
			press_right = event.position
		elif not event.pressed and press_right != Vector2.INF:
			if event.position.distance_to(press_right) < CLICK_PX and not selected.is_empty():
				var ground := _ground_under(event.position)
				if ground != Vector3.INF:
					_move_selected(ground)
			press_right = Vector2.INF


func _toggle(id: String) -> Array:
	var out := selected.duplicate()
	if out.has(id):
		out.erase(id)
	else:
		out.append(id)
	return out


func _select_box(rect: Rect2, additive: bool) -> void:
	var out: Array = selected.duplicate() if additive else []
	for id: String in units:
		var entry: Dictionary = units[id]
		if entry.data.side != session.side or map.camera.is_position_behind(entry.view.global_position):
			continue
		if rect.has_point(map.camera.unproject_position(entry.view.global_position)) and not out.has(id):
			out.append(id)
	_select(out)


func _on_card(id: String, additive: bool) -> void:
	if session.kind == "single" and units.has(id) and units[id].data.side == session.side:
		_select(_toggle(id) if additive else [id])
	else:
		_focus_unit(id)


func _focus_unit(id: String) -> void:
	if not units.has(id):
		return
	var at: Vector3 = units[id].view.global_position
	map.focus = Vector3(at.x, map.terrain.height_at(at.x, at.z), at.z)
	map.distance = minf(map.distance, 260.0)
	map._update_camera()


func _unit_under(screen: Vector2) -> Dictionary:
	var best := {}
	var best_px := UNIT_PICK_PX
	for entry: Dictionary in units.values():
		var at: Vector3 = entry.view.global_position + Vector3.UP * 1.5
		if map.camera.is_position_behind(at):
			continue
		var px: float = map.camera.unproject_position(at).distance_to(screen)
		if px < best_px:
			best_px = px
			best = entry.data
	return best


func _ground_under(screen: Vector2) -> Vector3:
	var origin: Vector3 = map.camera.project_ray_origin(screen)
	var direction: Vector3 = map.camera.project_ray_normal(screen)
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(origin, origin + direction * 9000.0, 1))
	if not hit.is_empty():
		return hit.position
	# No terrain body under the ray (edge of the map): march to the heightfield.
	var t := 0.0
	while t < 9000.0:
		var p: Vector3 = origin + direction * t
		if p.y <= map.terrain.height_at(p.x, p.z):
			return p
		t += 4.0
	return Vector3.INF


func _select(ids: Array) -> void:
	selected = ids.filter(func(id): return units.has(id))
	for id: String in units:
		units[id].view.set_selected(selected.has(id))
	hud.refresh(view, _bar_units(), selected)


func _set_speed(index: int) -> void:
	speed_index = index
	hud.show_speed(index)
	for entry: Dictionary in units.values():
		entry.view.set_game_speed(SPEEDS[index])


func _update_captions() -> void:
	var under: Dictionary = _unit_under(_mouse())
	for id: String in units:
		units[id].view.set_caption(id == under.get("id", "") or (selected.size() == 1 and selected[0] == id))


# --- hover: cover preview and route preview --------------------------------------------------------------------------

func _mouse() -> Vector2:
	return cursor_override if cursor_override != Vector2.INF else get_viewport().get_mouse_position()


func _build_ghost() -> void:
	ghost = Node3D.new()
	ghost.visible = false
	add_child(ghost)


## With own infantry selected, the cursor over cover near a site shows where the squad will stand (like a snap point).
func _update_hover() -> void:
	hover = {}
	ghost.visible = false
	if session.kind != "single" or selected.is_empty():
		hud.set_hint("")
		return
	var screen := _mouse()
	if hud.over_interface(screen):
		return
	var ground := _ground_under(screen)
	if ground == Vector3.INF:
		return
	var site := _site_near(ground)
	hover = {"site": site, "ground": ground}
	if site.is_empty():
		hud.set_hint("Poza pozycjami: PPM tu nie wyda rozkazu")
		return
	var squad := ""
	for id: String in selected:
		if units.has(id) and units[id].view.squad != null and units[id].data.side == session.side:
			squad = id
			break
	var where: String = site.trim_prefix("wp-").replace("-", " ")
	if squad.is_empty():
		hud.set_hint("PPM: %s · F + PPM: najszybciej drogami" % where)
		return
	var object: Dictionary = cover.nearest(site, Vector2(ground.x, ground.z))
	if object.is_empty():
		hud.set_hint("PPM: %s (pozycja dobrana przy miejscu)" % where)
		return
	hover.object = object
	var formation: Dictionary = cover.formation(object, session.side, units[squad].view.squad.member_nodes.size())
	_show_ghost(formation)
	var quality := "pełna osłona" if object.class == "physical" else "częściowa osłona"
	hud.set_hint("PPM: %s · %s (%s)" % [where, quality, _cover_name(object.kind)])


func _cover_name(kind: String) -> String:
	return {"stonewall": "mur kamienny", "building": "budynek", "rock": "skała", "outcrop": "skała", "logs": "kłody",
		"fence": "płot", "woodpile": "stos drewna", "pallets": "palety", "fallenwood": "powalone drzewo",
		"concrete_kerb": "krawężnik", "hatchback": "samochód", "barrels": "beczki", "branch_pile": "chrust",
		"timber_trailer": "przyczepa z drewnem", "spill_crate": "skrzynie", "hay_stack": "stóg"}.get(kind, kind)


func _show_ghost(formation: Dictionary) -> void:
	for child in ghost.get_children():
		child.queue_free()
	var color := Color("#7fd16a") if formation.class == "physical" else Color("#e8c34a")
	for point: Vector3 in formation.points:
		var marker := MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = 0.45
		disc.bottom_radius = 0.45
		disc.height = 0.08
		marker.mesh = disc
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = color
		material.no_depth_test = true
		marker.material_override = material
		marker.position = point + Vector3.UP * 0.1
		ghost.add_child(marker)
	ghost.visible = true


# --- lines: planned routes and tracers -------------------------------------------------------------------------------

func _build_lines() -> void:
	var instance := MeshInstance3D.new()
	lines = ImmediateMesh.new()
	instance.mesh = lines
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.no_depth_test = true
	instance.material_override = material
	add_child(instance)


func _draw_lines(delta: float) -> void:
	lines.clear_surfaces()
	var live: Array = []
	for tracer: Dictionary in tracers:
		tracer.age += delta
		if tracer.age < TRACER_S:
			live.append(tracer)
	tracers = live
	var segments: Array = []
	for tracer: Dictionary in tracers:
		var color: Color = tracer.color
		color.a = 1.0 - tracer.age / TRACER_S
		segments.append([tracer.from, tracer.to, color])
	if session.kind == "single":
		var drawn := {}
		for id: String in selected:
			if units.has(id):
				var key := ",".join(PackedStringArray(units[id].data.get("route", [])))
				if units[id].get("back", 0.0) == 0.0 and not drawn.has(key):
					drawn[key] = true
					_dash_route(id, segments)
	if segments.is_empty():
		return
	lines.surface_begin(Mesh.PRIMITIVE_LINES)
	for segment: Array in segments:
		lines.surface_set_color(segment[2])
		lines.surface_add_vertex(segment[0])
		lines.surface_set_color(segment[2])
		lines.surface_add_vertex(segment[1])
	lines.surface_end()


## The selected unit's planned route as a thin dashed line along the road axes, ending at its destination.
func _dash_route(id: String, segments: Array) -> void:
	if not units.has(id):
		return
	var entry: Dictionary = units[id]
	var route: Array = entry.data.get("route", [])
	if route.size() < 2:
		return
	var shown: Dictionary = entry.get("shown", {})
	var first := 0.0
	if not shown.is_empty():
		first = shown.f if shown.edge[0] == route[0] else 1.0 - shown.f
	var points: PackedVector3Array = routes.path_points(route, first)
	if points.is_empty():
		return
	points[0] = entry.view.global_position
	var color := Color("#ffe08a") if entry.view.squad != null else Color("#f6f1e0")
	color.a = 0.9
	var lift := Vector3.UP * 0.6
	var carry := 0.0
	var drawing := true
	for i in range(1, points.size()):
		var a := points[i - 1]
		var b := points[i]
		var length := a.distance_to(b)
		var at := 0.0
		while at < length:
			var step := minf(DASH_M - carry, length - at)
			if drawing:
				segments.append([a.lerp(b, at / length) + lift, a.lerp(b, (at + step) / length) + lift, color])
			at += step
			carry += step
			if carry >= DASH_M - 0.001:
				carry = 0.0
				drawing = not drawing
	var end := points[points.size() - 1] + lift
	for k in 12:
		var a0 := TAU * k / 12.0
		var a1 := TAU * (k + 1) / 12.0
		segments.append([end + Vector3(cos(a0), 0, sin(a0)) * 3.0, end + Vector3(cos(a1), 0, sin(a1)) * 3.0, color])


# --- review ----------------------------------------------------------------------------------------------------------

## Review aid (`--demo-orders SITE`): the player's first decisions made by script through the same order path as clicks.
func _demo_orders(target: String) -> void:
	var obs: Dictionary = view.observe
	var budget := int(obs.rp)
	for unit: Dictionary in obs.ownReserve:
		if int(unit.unlock) <= int(obs.second) and int(unit.cost) <= budget and unit.kind in ["infantry", "team", "vehicle"]:
			budget -= int(unit.cost)
			_order({"type": "call", "unitId": unit.id})
	_advance(6)
	var ids: Array = []
	for unit: Dictionary in view.observe.ownUnits:
		if unit.phase == "stationary" and unit.kind != "air":
			var order := {"type": "move", "unitId": unit.id, "targetSite": target}
			if unit.kind == "vehicle":
				order.route = "fastest"
			_order(order)
			ids.append(unit.id)
	_select(ids)
	if OS.get_cmdline_user_args().has("--follow"):
		follow = true


## AI match: the whole pass. Single player: the player's home, close enough to see the models.
func _frame_camera() -> void:
	var args := OS.get_cmdline_user_args()
	var at := Vector2(1000, 650)
	map.distance = 1150.0
	map.pitch = 1.12
	if session.kind == "single":
		var home: Dictionary = sites.get(session.side + ":HOME", {})
		if not home.is_empty():
			at = Vector2(lerpf(home.x, 1000.0, 0.2), home.y)
			map.distance = 420.0
			map.pitch = 0.9
	if args.has("--focus") and sites.has(_argument(args, "--focus", "")):
		var site: Dictionary = sites[_argument(args, "--focus", "")]
		at = Vector2(site.x, site.y)
		map.distance = float(_argument(args, "--distance", "160"))
		map.pitch = 0.75
	map.focus = Vector3(at.x, map.terrain.height_at(at.x, at.y), at.y)
	map.heading = 0.0
	map._update_camera()
	if follow:
		map.distance = float(_argument(args, "--distance", "90"))
		map.pitch = 0.6


func _shot(path: String) -> void:
	for frame in 12:
		await RenderingServer.frame_post_draw
	if OS.get_cmdline_user_args().has("--dump-units"):
		for id: String in selected:
			var e: Dictionary = units[id]
			print("SHOT ", id, " at=", e.view.global_position, " visible=", e.view.is_visible_in_tree(), " prev=", e.prev, " next=", e.next, " since=", since_step)
		print("CAM ", map.camera.global_position, " focus ", map.focus)
	get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit()
