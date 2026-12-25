extends Node3D
## Match on a map of GameShell.MAPS: MatchEngine runs in Node (SimBridge), this scene draws it and sends the player's orders.
## Kinds (GameShell.session.kind): "single" (the player commands one side under fog of war, the doctrinal AI the other)
## and "ai_vs_ai" (both sides AI, the whole field visible). Every rule (movement, fire, losses, score) is the simulation's.
##
## Stage I3: units are their real models; between simulation steps they travel along the baked road axes; a squad at a
## site stands behind cover (the chosen position or the best free one); the planned route is a dashed line.
##
## Controls (single player), after Company of Heroes and WARNO (docs/PLAN-INTEGRACJI.md, I3e):
##   LPM unit / drag a box: select (Shift adds) · double click: every unit of that type on screen
##   PPM: move to the site under the cursor; squads take the cover nearest the cursor (shown before the click)
##   drag PPM: the same, facing the drag (the front) · Shift + PPM: add the leg to the queue · F + PPM: along roads
##   PPM on an own transport with infantry selected: board it · U: unload · R: retreat to base
##   C then LPM: smoke · V held: line of sight from the first selected unit · Ctrl + 1–9 / 1–9: groups
##   Camera: WASD or screen edges, Q/E or ŚPM drag turn, wheel zoom · B: reinforcements · Space: pause
##   Esc: cancel / deselect · F9: performance · F10: menu
## Review arguments after `--`: --kind --side --mode --seed --steps N --demo-orders SITE --match-shot FILE
## --focus SITE --distance M --follow --hover-cover SITE --reserve --front-drag --sight --dump-units

const ROUTES := preload("res://godot/scripts/match/RouteGeometry.gd")
const COVER := preload("res://godot/scripts/match/CoverPoints.gd")
const UNIT_VIEW := preload("res://godot/scripts/match/UnitView.gd")
const HUD := preload("res://godot/scripts/match/MatchHud.gd")
const BATTLE_FX := preload("res://godot/scripts/match/BattleFx.gd")
const CATALOG := "res://assets/asset-catalog.json"
const SIDE_COLOR := {"US": Color("#4a86e8"), "VDV": Color("#de4b3c")}
var step_s := 5.0
var free_move_enabled := false
const SPEEDS := [0.0, 1.0, 4.0, 16.0]
const UNIT_PICK_PX := 34.0
const SYMBOL_GAP := Vector2(128.0, 104.0)       # room of one symbol, in its texture's pixels
const SYMBOL_STEPS := [Vector2.ZERO, Vector2(0, -1), Vector2(1, 0), Vector2(-1, 0), Vector2(1, -1), Vector2(-1, -1), Vector2(0, -2),
	Vector2(1, -2), Vector2(-1, -2), Vector2(2, 0), Vector2(-2, 0), Vector2(2, -1), Vector2(-2, -1), Vector2(2, -2), Vector2(-2, -2),
	Vector2(0, -3), Vector2(1, -3), Vector2(-1, -3), Vector2(2, -3), Vector2(-2, -3), Vector2(0, -4)]
const SITE_REACH_M := 600.0
const CLICK_PX := 6.0
const DASH_M := 4.0
const COLUMN_GAP_SQUAD_M := 16.0
const COLUMN_GAP_VEHICLE_M := 22.0
const OLD_CRATER_M := 2.0         # smaller holes of the shelling hide nobody
const COVER_PICK_M := 9.0        # cover objects this close to the cursor are offered to the selected squads
const OPEN_SPACING_M := 12.0
const VEHICLE_SPACING_M := 14.0
const DRAG_PX := 14.0
const EDGE_PX := 6.0
const GHOST_COLOR := {"physical": Color("#7fd16a"), "partial": Color("#e8c34a"), "garrison": Color("#ffdd33", 0.95), "none": Color(0.95, 0.95, 0.9, 0.85)}
const SURFACE_SPEED_PCT := {"road": 100, "bridge": 90, "dirt": 75, "offroad": 55, "mountain_trail": 50}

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
var slots: Dictionary          # unit id -> {"site", "object" (cover or open ground), "facing": Vector2, "point": Vector2}
var queues: Dictionary         # unit id -> legs still to do: {"kind": "move", "site", "fastest", "slot"} or {"kind": "board", "carrier"}
var groups: Dictionary         # 1–9 -> unit ids
var last_group := -1
var last_group_at := 0
var tool := ""                 # "smoke" while C waits for the target
var rotating := false
var press_ground := Vector3.INF
var dragging_front := false
var sight: Dictionary = {}
var sight_cache: Dictionary = {}
var sight_wait := 0.0
var sight_forced := false
var ring_labels: Node3D
var zones: MeshInstance3D       # sight zones (V): what the selected unit sees, by the simulation's own rules
var zones_key := ""
var zones_wait := 0.0
var zones_info: Dictionary = {}
var zones_forced := ""          # review: "unit" or "cursor" without holding V
var craters_known := 0
var battle_fx := BATTLE_FX.new()   # muzzle flashes, tracers, explosions, smoke, dust
var selected: Array = []
var spread_wait := 0.0
var speed_index := 2
var since_step := 0.0
var finished := false
var bodies_root: Node3D      # I4: the fallen stay here where they fell
var wrecks: Array = []       # I4: destroyed vehicles, kept on the map
var corpses := 0             # I4: soldiers seen to die on the map
var i4_off := false          # review (`--i4-off`): hits not shown, as before I4
var last_hit_at := {}        # review: where the last wreck / death happened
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
	map = (load(GameShell.MAPS[session.map].scene) as PackedScene).instantiate()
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
	cover.forget(map.ruined)
	add_child(battle_fx)
	battle_fx.setup(map)
	battle_fx.set_speed(SPEEDS[speed_index])
	_build_lines()
	_build_zones()
	_build_ghost()
	hud = HUD.new()
	add_child(hud)
	hud.setup(labels, session, SPEEDS, map)
	hud.show_speed(speed_index)
	hud.speed_chosen.connect(_set_speed)
	hud.unit_pressed.connect(_on_card)
	hud.unit_focus.connect(_focus_unit)
	hud.reserve_called.connect(func(id): _order({"type": "call", "unitId": id}))
	hud.order_requested.connect(_on_hud_order)
	hud.ability_pressed.connect(_on_ability)
	hud.map_looked.connect(_look_at)
	hud.map_ordered.connect(_order_on_map)
	if not bridge.open():
		hud.show_error(bridge.last_error)
		return
	var args := OS.get_cmdline_user_args()
	var is_single_live: bool = session.kind == "single" and not args.has("--selftest") and not args.has("--demo-orders")
	var req_step := 1 if is_single_live else 5
	free_move_enabled = is_single_live
	var started := bridge.request({"cmd": "start", "kind": session.kind, "side": session.side,
		"map": session.map, "mode": session.mode, "seed": session.seed, "stepSeconds": req_step, "craters": _old_craters()})
	if not started.ok:
		hud.show_error(started.error)
		return
	step_s = float(started.match.get("stepSeconds", 5.0))
	contract = started.map
	for site: Dictionary in contract.sites:
		sites[site.id] = site
	_apply_view(started.view, [])
	if args.has("--demo-orders") and session.kind == "single":
		_demo_orders(_argument(args, "--demo-orders", "wp-pass-village"))
		if args.has("--demo-queue") and sites.has(_argument(args, "--demo-queue", "")):
			var leg: Dictionary = sites[_argument(args, "--demo-queue", "")]
			_command_move(_ground(leg.x, leg.y, 0.0), Vector2.ZERO, true)
	var warm := int(_argument(args, "--steps", "0"))
	if warm > 0:
		_advance(warm)
	since_step = step_s * 0.5 if warm > 0 else 0.0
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
		var used: Array = slots.values().map(func(slot): return slot.object)
		var objects: Array = cover.by_site.get(site_id, []).filter(func(o): return not used.has(o))
		if not objects.is_empty():
			var target: Dictionary = objects[mini(1, objects.size() - 1)]
			var p: Vector2 = target.point
			map.focus = _ground(p.x, p.y, 0.0)
			map.distance = float(_argument(args, "--distance", "70"))
			map.pitch = 0.85
			map._update_camera()
			cursor_override = map.camera.unproject_position(_ground(p.x, p.y, 0.5))
			if args.has("--front-drag"):
				# A PPM drag from the cover towards the north-west, as a player turning the squad's front.
				press_ground = _ground(p.x, p.y, 0.0)
				dragging_front = true
				cursor_override = map.camera.unproject_position(_ground(p.x - 18.0, p.y - 18.0, 0.0))
			if args.has("--sight"):
				sight_forced = true
				cursor_override = map.camera.unproject_position(_ground(p.x + 60.0, p.y - 90.0, 0.0))
	if args.has("--smoke-demo"):
		# A squad with grenades throws smoke north-east of where it stands; the camera looks at it.
		var throwers: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.phase == "stationary" and units[id].data.profile.get("smoke") != null and units[id].data.profile.smoke.kind == "grenade")
		if not throwers.is_empty():
			_select(throwers.slice(0, 1))
			var at := _ground(float(units[throwers[0]].data.x), float(units[throwers[0]].data.y), 0.0)
			units[throwers[0]].view.global_position = at
			_unit_smoke_at(at + Vector3(50.0, 0.0, -40.0))
			_advance(1)
			map.focus = at
			map.distance = float(_argument(args, "--distance", "120"))
			map.pitch = 0.8
			map._update_camera()
	if args.has("--zones"):
		# Review: the sight zones of a squad standing at --focus SITE (default: the village), seen from above.
		var at_site := _argument(args, "--focus", "wp-pass-village")
		var squad: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.get("site") == at_site and units[id].view.squad != null)
		if not squad.is_empty():
			_select(squad.slice(0, 1))
			zones_forced = _argument(args, "--zones", "unit")
			var unit: Dictionary = units[squad[0]].data
			map.focus = _ground(unit.x, unit.y, 0.0)
			map.distance = float(_argument(args, "--distance", "650"))
			map.pitch = 1.2
			map._update_camera()
			_update_zones(1.0)
	if args.has("--i4-demo"):
		# Review: play until the first wreck (or the first soldier killed), then look at it from close by.
		i4_off = args.has("--i4-off")
		var wanted: String = {"wreck": "destroyed", "body": "death", "fight": "fight"}.get(_argument(args, "--i4-demo", "wreck"), "destroyed")
		for i in 800:
			if last_hit_at.has(wanted) or finished:
				break
			_place_units(1.0)   # stand every unit where it is before the next step's hits land on it
			_advance(1)
		if last_hit_at.has(wanted):
			_select([])
			map.focus = last_hit_at[wanted]
			map.distance = float(_argument(args, "--distance", "45"))
			map.pitch = float(_argument(args, "--pitch", "0.85"))
			map._update_camera()
			print("I4DEMO %s at %s, second %d" % [wanted, last_hit_at[wanted], int(view.frame.second)])
			for w: Node3D in wrecks:
				print("  wreck ", w.unit.id, " ", w.global_position, " visible ", w.is_visible_in_tree())
			await get_tree().create_timer(float(_argument(args, "--wait", "2.5"))).timeout
	if args.has("--i5-demo") and session.kind == "single":
		# Review: a rifle squad hunting towards the village stops at the first contact and goes to cover; the panel
		# shows its cover, posture and the pressure on it.
		var hunters: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.type.ends_with("_rifle") and units[id].data.phase == "stationary")
		if not hunters.is_empty():
			var hunter: String = hunters[0]
			_order({"type": "move_mode", "unitId": hunter, "mode": "hunt"}, true)
			_order({"type": "move", "unitId": hunter, "targetSite": _argument(args, "--i5-demo", "wp-pass-village")}, true)
			for i in 300:
				_place_units(1.0)
				_advance(1)
				if not units.has(hunter) or finished or units[hunter].data.get("halted", false):
					break
			for i in 4:
				_place_units(1.0)
				_advance(1)
			if units.has(hunter):
				_select([hunter])
				var at := _ground(float(units[hunter].data.x), float(units[hunter].data.y), 0.0)
				map.focus = at
				map.distance = float(_argument(args, "--distance", "40"))
				map.pitch = float(_argument(args, "--pitch", "0.85"))
				map._update_camera()
				print("I5DEMO %s halted=%s posture=%s cover=%s suppression=%s" % [hunter, units[hunter].data.get("halted"), units[hunter].data.get("posture"), units[hunter].data.get("coverPct"), units[hunter].data.get("suppression")])
				await get_tree().create_timer(float(_argument(args, "--wait", "2.0"))).timeout
	if args.has("--tug-demo") and session.kind == "single":
		# Review (I5b): a squad standing in a sector pulls its bar over time; stop half way and show the panel.
		var site := _argument(args, "--tug-demo", "wp-west-lz")
		var pullers: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.type.ends_with("_rifle") and units[id].data.phase == "stationary")
		if not pullers.is_empty():
			var puller: String = pullers[0]
			_order({"type": "move", "unitId": puller, "targetSite": site}, true)
			var stop_at := int(_argument(args, "--tug-pct", "50"))
			for i in 400:
				_place_units(1.0)
				_advance(1)
				var sector: Dictionary = {}
				for s: Dictionary in view.observe.conquer.sectors:
					if s.site == site:
						sector = s
				var pct := int(sector.get("progress", 0)) * (1 if session.side == "US" else -1)
				if not units.has(puller) or finished or pct >= stop_at:
					print("TUGDEMO %s at %s progress %d owner %s second %d" % [puller, site, pct, sector.get("owner"), int(view.frame.second)])
					break
			for i in 2:
				_place_units(1.0)
			if units.has(puller):
				_select([puller])
				map.focus = _ground(float(units[puller].data.x), float(units[puller].data.y), 0.0)
				map.distance = float(_argument(args, "--distance", "60"))
				map.pitch = float(_argument(args, "--pitch", "0.85"))
				map._update_camera()
				await get_tree().create_timer(float(_argument(args, "--wait", "2.0"))).timeout
	if args.has("--ring-view"):
		map.distance = float(_argument(args, "--ring-view", "1300"))
		map.pitch = 1.0
		map._update_camera()
	if args.has("--reserve"):
		hud.toggle_reserve()
	if args.has("--selftest"):
		_selftest()
	elif args.has("--i4-check"):
		_i4_check()
		return
	if args.has("--match-shot"):
		await _shot(_argument(args, "--match-shot", ""))


func _exit_tree() -> void:
	bridge.close()


func _apply_arguments() -> void:
	var args := OS.get_cmdline_user_args()
	for key: String in ["kind", "side", "map", "mode"]:
		if args.has("--" + key):
			session[key] = _argument(args, "--" + key, session[key])
	if args.has("--seed"):
		session.seed = int(_argument(args, "--seed", "1985"))


func _argument(args: PackedStringArray, key: String, default: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else default


# --- simulation ------------------------------------------------------------------------------------------------------

var _abilities_timer := 0.0
var _hover_rev := 0
var pending_air_orders: Dictionary = {}
var pending_boarding: Dictionary = {}
var aboard_of: Dictionary = {}      # passenger -> carrier, as of the last view
var landing_markers: Dictionary = {}


func _process(delta: float) -> void:
	if map == null or map.terrain == null or contract.is_empty():
		return
	var speed: float = SPEEDS[speed_index]
	if not finished and speed > 0.0:
		since_step += delta * speed
		if since_step >= step_s:
			since_step = 0.0
			_advance(1)
	var blend := clampf(since_step / step_s, 0.0, 1.0) if speed > 0.0 else 1.0
	_place_units(blend)
	_tick_boarding(delta)
	_tick_helicopters()
	_update_captions(delta)
	if session.kind == "single":
		_camera_keys(delta)
	_update_hover()
	_update_sight(delta)
	_update_zones(delta)
	_draw_lines()
	battle_fx.tick(delta, units)
	_abilities_timer -= delta
	if _abilities_timer <= 0.0:
		_abilities_timer = 0.1
		hud.show_abilities(_ability_slots())


func _cancel_boarding_for(unit_id: String, notify := false) -> void:
	if pending_boarding.has(unit_id):
		var cid: String = pending_boarding[unit_id]
		pending_boarding.erase(unit_id)
		if units.has(unit_id):
			units[unit_id].view.cancel_boarding()
		if units.has(cid):
			units[cid].view.set_boarding_status("")
	var cancelled := false
	for sid: String in pending_boarding.keys():
		if pending_boarding[sid] == unit_id:
			pending_boarding.erase(sid)
			if units.has(sid):
				units[sid].view.cancel_boarding()
			cancelled = true
	if cancelled:
		if units.has(unit_id):
			units[unit_id].view.set_boarding_status("")
		if notify:
			hud.say("Przerwano załadunek — transport ruszył")


func _tick_boarding(delta: float) -> void:
	var active_carriers := {}
	for id: String in pending_boarding.keys():
		var carrier_id: String = pending_boarding[id]
		if not units.has(id) or not units.has(carrier_id):
			if units.has(id):
				units[id].view.cancel_boarding()
			if units.has(carrier_id):
				units[carrier_id].view.set_boarding_status("")
			pending_boarding.erase(id)
			continue
		var carrier: Dictionary = units[carrier_id].data
		var carrier_view: Node3D = units[carrier_id].view
		var carrier_moving: bool = carrier.phase != "stationary" or carrier.get("airDest") != null \
			or not carrier.get("freePath", []).is_empty() or (carrier.get("kind") == "air" and carrier_view.heli_agl > 0.35)
		if carrier_moving:
			units[id].view.cancel_boarding()
			carrier_view.set_boarding_status("")
			pending_boarding.erase(id)
			hud.say("Przerwano załadunek — transport ruszył")
			continue
		if units[id].view.board_carrier(carrier_view, delta):
			pending_boarding.erase(id)
			carrier_view.set_boarding_status("")
			if not _order({"type": "board", "carrierId": carrier_id, "passengerId": id}).get("ok", false):
				units[id].view.cancel_boarding()
		else:
			var prog: Vector2i = units[id].view.boarding_progress()
			carrier_view.set_boarding_status("ZAŁADUNEK %d/%d..." % [prog.x, prog.y])
			active_carriers[carrier_id] = true
	for cid: String in units:
		if not active_carriers.has(cid) and not units[cid].view.boarding_status.is_empty():
			units[cid].view.set_boarding_status("")


func _tick_helicopters() -> void:
	for id: String in units.keys():
		var entry: Dictionary = units[id]
		if entry.data.get("kind") != "air":
			continue
		var uv: Node3D = entry.view
		if landing_markers.has(id) and entry.data.phase == "stationary" and uv.heli_agl <= 0.2:
			landing_markers.erase(id)
		var my_side: String = entry.data.side
		var near_enemy := false
		for other_id: String in units:
			var other: Dictionary = units[other_id]
			if other.data.side == my_side:
				continue
			if Vector2(other.view.position.x - uv.position.x, other.view.position.z - uv.position.z).length() <= 450.0:
				near_enemy = true
				break
		uv.set_heli_alert(near_enemy)
		if pending_air_orders.has(id) and uv.is_rotor_ready():
			var ord: Dictionary = pending_air_orders[id]
			pending_air_orders.erase(id)
			_order(ord)
		elif queues.has(id) and not queues[id].is_empty() and entry.data.get("airDest") == null and entry.data.phase == "flying":
			var q: Array = queues[id]
			if q[0].get("kind") == "air_move":
				var leg: Dictionary = q.pop_front()
				if q.is_empty():
					queues.erase(id)
				_order({"type": "move", "unitId": id, "hover": true, "spot": leg.spot})
			elif q[0].get("kind") == "unload":
				var leg: Dictionary = q.pop_front()
				if q.is_empty():
					queues.erase(id)
				_on_hud_order({"type": "air_land", "unitId": id})
				queues[id] = [{"kind": "unload_landed"}]
		elif queues.has(id) and not queues[id].is_empty() and entry.data.phase == "stationary" and queues[id][0].get("kind") == "unload_landed":
			queues[id].pop_front()
			if queues[id].is_empty():
				queues.erase(id)
			for passenger: String in entry.data.get("passengers", []):
				_order({"type": "leave", "carrierId": id, "passengerId": passenger}, true)


func _is_flat_landing_spot(p: Vector2) -> bool:
	var h0: float = map.terrain.height_at(p.x, p.y)
	for offset: Vector2 in [Vector2(6, 0), Vector2(-6, 0), Vector2(0, 6), Vector2(0, -6)]:
		var h1: float = map.terrain.height_at(p.x + offset.x, p.y + offset.y)
		if absf(h1 - h0) / 6.0 > 0.15:
			return false
	if map.env_query != null:
		var q: Dictionary = map.env_query.query(p.x, p.y)
		if float(q.get("water_depth", 0.0)) > 0.05:
			return false
		if String(q.get("surface", "")) in ["water", "forest", "dense_forest", "rock", "cliff"]:
			return false
	if cover != null and not cover.around("", p, 9.0).is_empty():
		return false
	return true


func _find_landing_zone(near: Vector2) -> Vector2:
	if _is_flat_landing_spot(near):
		return near
	for r_i in range(1, 22):
		var r := float(r_i) * 6.0
		var steps := maxi(8, int(r * 0.7))
		for s in steps:
			var ang := TAU * float(s) / float(steps)
			var cand := near + Vector2(cos(ang), sin(ang)) * r
			if _is_flat_landing_spot(cand):
				return cand
	return near


func _advance(count: int) -> void:
	var reply := bridge.request({"cmd": "step", "count": count})
	if not reply.ok:
		hud.show_error(reply.error)
		finished = true
		return
	var fire: Array = []
	for frame: Dictionary in reply.frames:
		fire.append_array(frame.get("fire", []))
	_apply_view(reply.view, fire, reply.get("hits", []), true)
	if session.kind == "single":
		_run_queues()


func _apply_view(next: Dictionary, fire: Array, hits: Array = [], stepped := true) -> void:
	view = next
	_hover_rev += 1
	_abilities_timer = 0.0
	finished = view.finished
	var fallen: Dictionary = view.get("fallen", {})
	_apply_hits(hits)
	var seen := {}
	var came_from := aboard_of
	aboard_of = {}
	var riding := {}
	for unit: Dictionary in _visible_units():
		for passenger: String in unit.get("passengers", []):
			aboard_of[passenger] = unit.id
		if unit.get("phase") == "aboard":
			riding[unit.id] = [unit.type, int(unit.get("assigned", 99))]
	for unit: Dictionary in _visible_units():
		if unit.get("phase") == "aboard":
			continue
		seen[unit.id] = true
		var entry: Dictionary = units.get(unit.id, {})
		var sample := _sample(unit)
		if entry.is_empty():
			var unit_view: Node3D = UNIT_VIEW.new()
			add_child(unit_view)
			unit_view.setup(unit, entries.get(unit.type, {}), map.terrain, unit.side != (session.side if session.kind == "single" else "US"))
			unit_view.set_game_speed(SPEEDS[speed_index])
			unit_view.bodies = bodies_root
			for casualty: Array in fallen.get(unit.id, []):
				unit_view.fell(int(casualty[0]), casualty[1], true)
			entry = {"view": unit_view, "prev": sample, "next": sample, "speed": 0.0, "fastest": false}
			units[unit.id] = entry
			if came_from.has(unit.id) and units.has(came_from[unit.id]):
				entry.view.unit = unit
				entry.view.leave_carrier(units[came_from[unit.id]].view)
		elif stepped:
			var a := _sample_point(entry.next)
			var b := _sample_point(sample)
			entry.speed = Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z)) / step_s
			entry.prev = entry.next
			entry.next = sample
		if unit.get("phase") != "moving":
			entry.fastest = false
		entry.data = unit
		entry.view.unit = unit
		if unit.has("passengers") and entry.view.squad == null:
			entry.view.show_riders(unit.passengers.filter(func(p): return riding.has(p)).map(func(p): return riding[p]))
		if entry.view.squad == null:
			entry.view.show_towed(unit.towing if unit.get("towing") is String else "")
		entry.view.sim_second = float(view.observe.second if session.kind == "single" else (view.frame.second if view.frame != null else 0))
	for id: String in units.keys():
		if not seen.has(id):
			units[id].view.queue_free()
			units.erase(id)
			selected.erase(id)
	# Feed live focusTarget 3D position into UnitView so turrets, noses, and infantry aim before the first shot.
	for id: String in units:
		var u_entry: Dictionary = units[id]
		var ft_val: Variant = u_entry.data.get("focusTarget")
		var ft: String = ft_val if ft_val is String else ""
		if not ft.is_empty() and units.has(ft):
			var t_view: Node3D = units[ft].view
			var t_lift := 0.0 if units[ft].data.get("kind") == "air" else 1.2
			u_entry.view.set_combat_target(t_view.global_position + Vector3.UP * t_lift)
		else:
			u_entry.view.set_combat_target(Vector3.INF)
	var salvo := {}
	var aimed := {}
	var shots_by_from := {}
	for shot: Dictionary in fire:
		if session.kind == "single" and not (units.has(shot.from) or units.has(shot.to)):
			continue
		var to_pos := _ground(shot.tx, shot.ty, 1.2)
		if units.has(shot.to):
			var tv: Node3D = units[shot.to].view
			var t_lift := 0.0 if units[shot.to].data.get("kind") == "air" else 1.2
			if tv.global_position != Vector3.ZERO:
				to_pos = tv.global_position + Vector3.UP * t_lift
		if units.has(shot.to) and units[shot.to].view.life != null:
			units[shot.to].view.life.incoming(1)
		if shot.has("fall"):
			_frighten(_ground(shot.fall.x, shot.fall.y, 0.0))
		salvo[shot.from] = salvo.get(shot.from, 0) + 1
		aimed[shot.from] = to_pos
		if not shots_by_from.has(shot.from):
			shots_by_from[shot.from] = []
		shots_by_from[shot.from].append({"shot": shot, "to": to_pos})
	var struck := {}
	for hit: Dictionary in hits:
		struck["%s>%s" % [hit.get("from"), hit.to]] = true
	for id: String in salvo:
		var shot_list: Array = shots_by_from[id]
		var first: Dictionary = shot_list[0].shot
		var shooter: Dictionary = units[id].data if units.has(id) else {}
		var target: Dictionary = units[first.to].data if units.has(first.to) else {}
		var weapon: String = "howitzer" if first.has("fall") else BATTLE_FX.weapon(shooter, target)
		var muzzles: Array = []
		if units.has(id):
			if units[id].view.squad != null and units[id].view.halted and units[id].view.global_position != Vector3.ZERO:
				last_hit_at["fight"] = units[id].view.global_position
			muzzles = units[id].view.shoot(salvo[id], aimed[id], BATTLE_FX.is_heavy(weapon))
		if muzzles.is_empty():
			muzzles = [_ground(first.fx, first.fy, 1.6)]
		for item: Dictionary in shot_list:
			battle_fx.fire(weapon, item.shot.side, muzzles, item.to, struck.has("%s>%s" % [id, item.shot.to]), target,
				_ground(item.shot.fall.x, item.shot.fall.y, 0.0) if item.shot.has("fall") else Vector3.INF)
	_sync_craters(view.observe.craters if session.kind == "single" else view.get("craters", []), fire)
	_assign_positions()
	_sync_throws(view.observe.smokeClouds if session.kind == "single" else view.get("smokeClouds", []))
	battle_fx.sync_screens(view.observe.smokeClouds if session.kind == "single" else view.get("smokeClouds", []),
		float(view.observe.second if session.kind == "single" else (view.frame.second if view.frame != null else 0)))
	_sync_sectors()
	hud.refresh(view, _bar_units(), selected)


var thrown := {}                     # smoke clouds whose thrower has already been shown


## A cloud made by a squad's grenade: one of its men throws it.
func _sync_throws(clouds: Array) -> void:
	for cloud: Dictionary in clouds:
		var from: Variant = cloud.get("unitId")
		var key := "%s|%d" % [from, int(cloud.get("expiresAt", 0))]
		if from == null or thrown.has(key):
			continue
		thrown[key] = true
		if units.has(from) and units[from].view.life != null and units[from].data.get("profile", {}).get("smoke", {}).get("kind", "grenade") == "grenade":
			units[from].view.life.throw_smoke(_ground(float(cloud.x), float(cloud.y), 0.0))


## A shell came down here: everyone near it ducks.
func _frighten(at: Vector3) -> void:
	for id: String in units:
		if units[id].view.life != null:
			units[id].view.life.explosion(units[id].view.global_position.distance_to(at))


func _show_on_minimap() -> void:
	var shown: Array = []
	for id: String in units:
		var entry: Dictionary = units[id]
		if entry.view.visible and entry.data.get("phase") != "aboard":
			shown.append({"at": Vector2(entry.view.global_position.x, entry.view.global_position.z), "side": entry.data.side,
				"kind": entry.data.kind, "chosen": selected.has(id)})
	hud.minimap.show_state(shown, sector_states.values().map(func(s): return {"at": Vector2(s.x, s.y), "owner": s.owner, "contested": s.contested}))


## A line for the player and a ring on the minimap: vehicles lost, own soldiers killed
func _report_hit(hit: Dictionary) -> void:
	var data: Dictionary = units[hit.to].data
	var own: bool = session.kind == "single" and data.side == session.side
	var called: String = labels.get(data.type, data.type)
	var at := Vector2(float(data.x), float(data.y))
	if hit.kind == "destroyed":
		if session.kind == "single":
			hud.report(("Straciliśmy: " if own else "Zniszczony: ") + called, Color("#ff7a68") if own else Color("#ffe066"))
		else:
			hud.report("%s traci: %s" % [data.side, called], hud.SIDE_COLOR.get(data.side, Color.WHITE))
		hud.minimap.alarm(at)
	elif own and Time.get_ticks_msec() - int(reported_at.get(hit.to, -100000)) > 20000:
		reported_at[hit.to] = Time.get_ticks_msec()
		hud.report("Pod ostrzałem: " + called, Color("#ffb060"))
		hud.minimap.alarm(at)


var reported_at: Dictionary = {}
var sector_badges: Dictionary = {}
var sector_states: Dictionary = {}
var sector_tex_cache: Dictionary = {}


func _sync_sectors() -> void:
	var sec_list: Array = []
	if session.kind == "single" and view.has("observe") and view.observe.get("conquer") is Dictionary:
		sec_list = view.observe.conquer.get("sectors", [])
	elif view.get("frame") is Dictionary and view.frame.get("sectors") is Array:
		sec_list = view.frame.sectors
	if sec_list.is_empty():
		return
	for s: Dictionary in sec_list:
		var site_id: String = String(s.get("site", ""))
		if not sites.has(site_id):
			continue
		var site_info: Dictionary = sites[site_id]
		var owner_val: Variant = s.get("owner")
		var owner: String = owner_val if owner_val is String else ""
		if owner == "neutral":
			owner = ""
		var progress: int = int(s.get("progress", 0))
		var contested: bool = bool(s.get("contested", false))
		var vp_rate: int = int(site_info.get("sector", {}).get("vpRate", s.get("vpRate", 1)))
		sector_states[site_id] = {
			"owner": owner,
			"progress": progress,
			"contested": contested,
			"vpRate": vp_rate,
			"x": float(site_info.x),
			"y": float(site_info.y),
		}
		if not sector_badges.has(site_id):
			var root := Node3D.new()
			root.name = "SectorBadge_" + site_id.replace(":", "_")
			root.position = _ground(float(site_info.x), float(site_info.y), 0.0)
			add_child(root)
			var sprite := Sprite3D.new()
			sprite.fixed_size = true
			sprite.pixel_size = 0.00052
			sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			sprite.no_depth_test = true
			sprite.render_priority = 4
			sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
			sprite.position.y = 14.0
			root.add_child(sprite)
			var lbl := Label3D.new()
			lbl.fixed_size = true
			lbl.pixel_size = 0.00056
			lbl.font_size = 24
			lbl.outline_size = 8
			lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			lbl.no_depth_test = true
			lbl.position.y = 14.0
			lbl.offset = Vector2(0, -48)
			root.add_child(lbl)
			sector_badges[site_id] = {"root": root, "sprite": sprite, "label": lbl, "key": ""}
			if map != null and map.overlay_labels.has(site_id):
				map.overlay_labels[site_id].visible = false
		var badge: Dictionary = sector_badges[site_id]
		var bucket := int(round(float(progress) / 2.0)) * 2
		var tex_key := "%s|%d|%d" % [owner, bucket, 1 if contested else 0]
		if badge.key != tex_key:
			badge.key = tex_key
			badge.sprite.texture = _sector_badge_texture(owner, bucket, contested)
		var pretty := site_id.trim_prefix("wp-").replace("-", " ").capitalize()
		var pct := absi(progress)
		var capturer := "US" if progress > 0 else ("VDV" if progress < 0 else "")
		var status_txt := ""
		var col := Color("#e8e4d8")
		if contested:
			status_txt = " · SPÓR %d%%" % pct
			col = Color("#ffbe3b")
		elif not owner.is_empty():
			status_txt = " · %s +%d VP" % [owner, vp_rate]
			if pct < 100:
				status_txt += " (%d%%)" % pct
			col = SIDE_COLOR.get(owner, col).lightened(0.35)
		elif not capturer.is_empty():
			status_txt = " · %s %d%%" % [capturer, pct]
			col = SIDE_COLOR.get(capturer, col).lightened(0.45)
		else:
			status_txt = " · +%d VP" % vp_rate
		badge.label.text = pretty + status_txt
		badge.label.modulate = col


func _sector_badge_texture(owner: String, progress: int, contested: bool) -> ImageTexture:
	var key := "%s|%d|%d" % [owner, progress, 1 if contested else 0]
	if sector_tex_cache.has(key):
		return sector_tex_cache[key]
	var size := 64
	var half := 32.0
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	var fill_col := Color("#4a86e8") if progress > 0 else (Color("#de4b3c") if progress < 0 else Color("#b8bec7"))
	var core_col := Color("#4a86e8") if owner == "US" else (Color("#de4b3c") if owner == "VDV" else Color("#525864"))
	var ring_bg := Color(0.14, 0.16, 0.2, 0.88)
	var border_col := Color("#ffbe3b") if contested else Color(0.92, 0.94, 0.96, 0.92)
	var frac := clampf(absf(float(progress)) / 100.0, 0.0, 1.0)
	for y in size:
		for x in size:
			var dx := float(x) + 0.5 - half
			var dy := float(y) + 0.5 - half
			var r := sqrt(dx * dx + dy * dy)
			if r > 30.5:
				continue
			if r >= 27.5:
				img.set_pixel(x, y, border_col)
			elif r >= 18.5:
				# Clockwise progress arc starting from 12 o'clock (0, -1).
				var ang := fposmod(atan2(dx, -dy), TAU) / TAU
				img.set_pixel(x, y, fill_col if ang <= frac and frac > 0.01 else ring_bg)
			elif r >= 16.0:
				img.set_pixel(x, y, Color(0.08, 0.1, 0.13, 0.95))
			else:
				# Inner owner medallion + subtle white diamond emblem in center.
				var diamond := absf(dx) + absf(dy)
				if diamond <= 6.5:
					img.set_pixel(x, y, Color(0.98, 0.97, 0.92, 0.96))
				else:
					img.set_pixel(x, y, core_col)
	var tex := ImageTexture.create_from_image(img)
	sector_tex_cache[key] = tex
	return tex


## I4: what the simulation's hits did, on the models: soldiers wounded or killed (their place in the squad's roster),
## hull hits and faults, and destroyed vehicles, which stay on the map as burning wrecks.
func _apply_hits(hits: Array) -> void:
	for hit: Dictionary in hits:
		if not units.has(hit.to):
			continue
		if hit.kind == "destroyed" or hit.kind == "death":
			last_hit_at[hit.kind] = _ground(float(units[hit.to].data.x), float(units[hit.to].data.y), 0.0)
		_report_hit(hit)
		if i4_off:
			continue
		var unit_view: Node3D = units[hit.to].view
		match String(hit.kind):
			"death", "wound":
				unit_view.fell(int(hit.member), hit.kind)
				if hit.kind == "death":
					corpses += 1
			"hull":
				unit_view.vehicle_hit("hull", float(hit.hullHp) / maxf(float(hit.get("maxHullHp", 100.0)), 1.0))
			"fault":
				unit_view.vehicle_hit("fault", 1.0)
			"destroyed":
				# The wreck lies where the simulation destroyed the vehicle (an aircraft falls from its height).
				var flying: bool = units[hit.to].data.get("phase") == "flying"
				unit_view.global_position = _ground(float(hit.x), float(hit.y), UNIT_VIEW.FLIGHT_HEIGHT_M if flying else 0.0)
				if not flying:
					unit_view._orient(true)
				unit_view.wreck()
				battle_fx.wrecked(unit_view)
				wrecks.append(unit_view)
				units.erase(hit.to)
				selected.erase(hit.to)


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
	if phase == "moving" and unit.get("halted", false):
		# Stopped on the road (I5: hunting after contact, or stopped to fire): it stands where the simulation has it.
		return {"kind": "free", "x": unit.x, "y": unit.y, "halted": true}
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

## Halted units stand where the simulation has them (I3f: a real place inside the site, the player's spot or the
## cover the simulation picked). A squad takes the cover object at that place, if there is one, and faces the
## player's front or the enemy.
## The big craters left by the shelling before the battle: the simulation gives them as cover, like those of the match.
func _old_craters() -> Array:
	var war: Variant = map.get("war")
	return war.craters.filter(func(c): return c.z >= OLD_CRATER_M).map(func(c): return {"x": c.x, "y": c.y, "radiusM": c.z}) if war != null else []


func _open_crater(at: Vector2, radius: float) -> void:
	var known: int = map.ruined.size()
	map.crater(at, radius)
	cover.forget(map.ruined.slice(known))


## New craters open when their shell comes down; those of a match joined later are there at once.
func _sync_craters(list: Array, fire: Array) -> void:
	for index in range(craters_known, list.size()):
		var at := Vector2(float(list[index].x), float(list[index].y))
		var radius := float(list[index].radiusM)
		cover.add_crater(at, radius)
		if map.get("war") != null and map.war.craters.any(func(c): return Vector2(c.x, c.y).distance_to(at) < 1.0):
			continue
		if fire.any(func(shot): return shot.has("fall") and float(shot.fall.x) == at.x and float(shot.fall.y) == at.y):
			battle_fx.fx.later(BATTLE_FX.SHELL_S + 0.2, _open_crater.bind(at, radius))
		else:
			_open_crater(at, radius)
	craters_known = list.size()


func _assign_positions() -> void:
	var ids: Array = units.keys()
	ids.sort()
	for id: String in ids:
		var entry: Dictionary = units[id]
		var unit: Dictionary = entry.data
		if entry.next.get("halted", false):
			var stop := Vector2(float(entry.next.x), float(entry.next.y))
			var toward: Vector2 = cover.enemy_direction(unit.side, stop)
			entry.halt = {"point": _ground(stop.x, stop.y, 0.0), "facing": Vector3(toward.x, 0, toward.y), "members": _ring(stop, entry.view)}
			continue
		if entry.next.kind != "site":
			entry.erase("halt")
			continue
		var site: String = entry.next.site
		var side: String = unit.side
		var at := Vector2(float(unit.x), float(unit.y))
		var slot: Dictionary = slots.get(id, {})
		if slot.get("site") != site:
			slot = {}
		var facing: Vector2 = slot.get("facing", Vector2.ZERO)
		if entry.view.squad != null:
			# 1:1 fidelity with preview dots: if this squad arrived at its planned slot, place soldiers on the exact previewed dots.
			if not slot.is_empty() and slot.has("members") and not slot.members.is_empty() and slot.point.distance_to(at) < 9.0:
				var fvec: Vector3 = slot.get("facing_vec", Vector3(facing.x, 0.0, facing.y))
				var cls_s: String = String(slot.object.get("class", "none"))
				entry.halt = {
					"point": _ground(slot.point.x, slot.point.y, 0.0),
					"facing": fvec,
					"members": slot.members,
					"low_from": slot.get("low_from", 99),
					"cover": cls_s not in ["none", ""] and slot.object.get("kind") != "open",
					"wall": cover.wall(slot.object, slot.members),
				}
				continue
			var object: Dictionary = {}
			if not slot.is_empty() and not slot.object.is_empty() and slot.point.distance_to(at) < 9.0:
				object = slot.object
			else:
				var near: Array = cover.around(site, at, 6.0)
				if not near.is_empty():
					object = near[0]
			if object.is_empty():
				object = {"point": at, "class": "none", "kind": "open", "radius": 0.0}
			var formation: Dictionary = cover.formation(object, side, entry.view.squad.member_nodes.size(), facing)
			entry.halt = {"point": formation.centre, "facing": formation.facing, "members": formation.points, "low_from": formation.get("low_from", 99),
				"cover": object.get("class", "none") not in ["none", ""] and object.get("kind") != "open", "wall": cover.wall(object, formation.points)}
			continue
		var f: Vector2 = facing if facing.length() > 0.01 else cover.enemy_direction(side, at)
		entry.halt = {"point": _ground(at.x, at.y, 0.0), "facing": Vector3(f.x, 0, f.y), "members": _ring(at, entry.view)}


func _ring(spot: Vector2, unit_view: Node3D) -> Array:
	var out: Array = []
	if unit_view.squad == null:
		return out
	for i in unit_view.squad.member_nodes.size():
		var p: Vector2 = spot + Vector2(cos(i * 1.3), sin(i * 1.3)) * (1.5 + i * 0.4)
		out.append(_ground(p.x, p.y, 0.0))
	return out


## Where the given units will stand at `site` when sent to `point` facing `facing` (zero: side chosen from the cursor
## relative to the cover object, or towards the enemy on open ground). Cursor strictly inside a building offers yellow
## interior garrison slots; cursor outside a building snaps to green cover behind its wall.
func _plan_slots(site: String, point: Vector2, facing: Vector2, ids: Array) -> Dictionary:
	var centre := Vector2(sites[site].x, sites[site].y)
	var reach: float = maxf(float(sites[site].radiusM) * 0.8, 260.0)
	if point.distance_to(centre) > reach:
		point = centre + (point - centre).normalized() * reach
	var toward: Vector2 = facing.normalized() if facing.length() > 0.01 else cover.enemy_direction(session.side, point)
	var across := Vector2(-toward.y, toward.x)
	var inside_bldg: Dictionary = cover.point_inside_building(point) if facing.length() <= 0.01 else {}
	var taken: Array = []
	for id: String in slots:
		if not ids.has(id) and slots[id].site == site and not slots[id].object.is_empty():
			taken.append(slots[id].object)
	var candidates: Array = cover.around(site, point, COVER_PICK_M).filter(func(o): return not taken.has(o) and o.point.distance_to(centre) <= reach)
	var out := {}
	var squads: Array = ids.filter(func(id): return units.has(id) and units[id].view.squad != null)
	var vehicles: Array = ids.filter(func(id): return units.has(id) and units[id].view.squad == null and units[id].data.kind != "air")
	var aircraft: Array = ids.filter(func(id): return units.has(id) and units[id].data.kind == "air")
	for i in squads.size():
		var object: Dictionary
		var slot_facing := facing
		if not inside_bldg.is_empty() and i == 0:
			object = inside_bldg.duplicate()
			object["garrison"] = true
			object["class"] = "garrison"
		elif i < candidates.size():
			object = candidates[i]
			if slot_facing.length() <= 0.01:
				var to_cover := (object.point as Vector2) - point
				if to_cover.length() > 0.6:
					slot_facing = to_cover.normalized()
		else:
			var offset := (float(i - candidates.size()) - (squads.size() - candidates.size() - 1) * 0.5) * OPEN_SPACING_M
			object = {"point": point + across * offset, "class": "none", "kind": "open", "radius": 0.0}
		var form: Dictionary = cover.formation(object, session.side, units[squads[i]].view.squad.member_nodes.size(), slot_facing)
		var spot := Vector2(form.centre.x, form.centre.z)
		if spot.distance_to(centre) > reach:
			spot = centre + (spot - centre).normalized() * reach
		out[squads[i]] = {
			"site": site,
			"object": object,
			"facing": slot_facing,
			"facing_vec": form.facing,
			"point": spot,
			"members": form.points,
			"low_from": form.get("low_from", 99),
			"garrison": bool(form.get("garrison", false)),
		}
	var veh_back := 10.0 if not squads.is_empty() else 0.0
	for i in vehicles.size():
		var offset := (float(i) - (vehicles.size() - 1) * 0.5) * VEHICLE_SPACING_M
		var spot := point - toward * veh_back + across * offset
		out[vehicles[i]] = {"site": site, "object": {}, "facing": facing, "point": spot}
	for i in aircraft.size():
		var offset := (float(i) - (aircraft.size() - 1) * 0.5) * (VEHICLE_SPACING_M * 1.4)
		var spot := point + across * offset
		if spot.distance_to(centre) > reach:
			spot = centre + (spot - centre).normalized() * reach
		out[aircraft[i]] = {"site": site, "object": {}, "facing": facing, "point": spot}
	return out


const COMBAT_FORMATION_RANGE_M := 280.0
const HELI_STRAFE_RANGE_M := 280.0


func _march_formation(entry: Dictionary, at: Vector3) -> String:
	var unit: Dictionary = entry.data
	var unit_view: Node3D = entry.view
	if int(unit.get("suppression", 0)) > 0 or unit_view.sim_second < unit_view.engaged_until:
		return "scatter"
	var my_side: String = unit.side
	for other_id: String in units:
		var other: Dictionary = units[other_id]
		if other.data.side == my_side:
			continue
		if Vector2(other.view.position.x - at.x, other.view.position.z - at.z).length() <= COMBAT_FORMATION_RANGE_M:
			return "scatter"
	if entry.get("fastest", false):
		return "column"
	return "wedge"


func _place_units(blend: float) -> void:
	var column := {}   # units sharing a stretch of road walk one behind another instead of stacking
	var ids: Array = units.keys()
	ids.sort()
	for id: String in ids:
		if pending_boarding.has(id):
			continue
		var entry: Dictionary = units[id]
		var unit_view: Node3D = entry.view
		if entry.data.get("kind") == "air":
			var sim_pt := _ground(float(entry.data.get("x", 0.0)), float(entry.data.get("y", 0.0)), 0.0)
			var air_flying: bool = entry.data.get("phase", "") == "flying"
			var air_dest: Variant = entry.data.get("airDest", null)
			if air_dest == null and entry.data.get("movingTo") != null and sites.has(String(entry.data.get("movingTo"))):
				var s_dest: Dictionary = sites[String(entry.data.get("movingTo"))]
				air_dest = {"x": float(s_dest.x), "y": float(s_dest.y)}
			var land_after: bool = bool(entry.data.get("airLandAfter", false))
			var raw_spd: Variant = entry.data.get("airSpeedMps", 45.0)
			var air_spd: float = float(raw_spd) if (raw_spd is float or raw_spd is int) else 45.0
			unit_view.update_helicopter(sim_pt, air_flying, air_dest, land_after, air_spd)
			if follow and not selected.is_empty() and id == selected[0]:
				map.focus = unit_view.position
				map._update_camera()
			continue
		var from: Dictionary = entry.prev
		var to: Dictionary = entry.next
		var site_moving := false
		if from.kind == "site" and to.kind == "site" and from.get("x") != null and to.get("x") != null and from.get("y") != null and to.get("y") != null:
			site_moving = Vector2(float(from.x) - float(to.x), float(from.y) - float(to.y)).length() > 0.5
		var stopped: bool = (to.kind == "site" and not site_moving) or to.get("halted", false)
		if stopped and entry.has("halt") and (from.kind == to.kind or blend >= 0.999):
			var is_garrisoned: bool = entry.data.get("garrison") != null
			unit_view.low_from = entry.halt.get("low_from", 99)
			unit_view.cover_gaps = entry.halt.get("wall", {}).get("gaps", [])
			unit_view.cover_ends = entry.halt.get("wall", {}).get("ends", [])
			unit_view.cover_height = entry.halt.get("wall", {}).get("height", 0.0)
			unit_view.pose_halted(entry.halt.point, entry.halt.facing, entry.halt.members, entry.halt.get("cover", false), is_garrisoned)
			continue
		var pose := _blend_pose(from, to, blend, entry.data.get("route", []))
		if pose.has("edge"):
			var key := "%s|%s|%d" % [pose.edge[0], pose.edge[1], int(pose.f * 40.0)]
			var back: float = column.get(key, 0.0)
			column[key] = back + (COLUMN_GAP_SQUAD_M if unit_view.squad != null else COLUMN_GAP_VEHICLE_M)
			pose = _on_edge(pose.edge[0], pose.edge[1], pose.f, pose.sign, back)
			entry.shown = pose
			entry.back = back
		else:
			entry.erase("shown")
		if follow and not selected.is_empty() and id == selected[0]:
			map.focus = pose.point
			map._update_camera()
		var formation_mode := _march_formation(entry, pose.point) if unit_view.squad != null else "wedge"
		var is_flying: bool = to.kind == "air" or from.kind == "air"
		var lift_factor := 1.0
		var strafe := false
		if is_flying:
			if from.kind == "site" and to.kind == "air":
				lift_factor = smoothstep(0.0, 0.35, blend)
			elif from.kind == "air" and to.kind == "site":
				lift_factor = 1.0 - smoothstep(0.65, 1.0, blend)
			var hop_dist := Vector2(float(to.get("x", 0.0)) - float(from.get("x", 0.0)), float(to.get("y", 0.0)) - float(from.get("y", 0.0))).length()
			strafe = hop_dist <= HELI_STRAFE_RANGE_M
		unit_view.pose_moving(pose.point, pose.direction, entry.speed, is_flying, formation_mode, strafe, lift_factor)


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
			var end_pose := _on_edge(to.from, to.to, to.fraction, sign)
			var end_p: Vector3 = end_pose.point
			var start_p := _sample_point(from)
			var mid_p := start_p.lerp(end_p, t)
			mid_p.y = map.terrain.height_at(mid_p.x, mid_p.z)
			var dir_v := end_p - start_p
			return {"point": mid_p, "direction": dir_v.normalized() if dir_v.length() > 0.1 else end_pose.direction}
		return _on_edge(to.from, to.to, to.fraction, sign)
	if to.kind == "site" and from.kind == "edge":
		var end := 1.0 if from.to == to.site else 0.0
		return _on_edge(from.from, from.to, lerpf(from.fraction, end, t), 1.0 if end > 0.5 else -1.0)
	var a := _sample_point(from)
	var b := _sample_point(to)
	var direction := b - a
	var mid := a.lerp(b, t)
	if to.kind == "air" or from.kind == "air":
		mid.y = map.terrain.height_at(mid.x, mid.z)
	return {"point": mid, "direction": direction.normalized() if direction.length() > 0.01 else Vector3.FORWARD}


# --- orders ----------------------------------------------------------------------------------------------------------

func _order(order: Dictionary, quiet := false) -> Dictionary:
	var reply := bridge.request({"cmd": "orders", "orders": [order]})
	if not reply.ok:
		hud.say(reply.error)
		return {}
	var result: Dictionary = reply.results[0]
	if not result.ok and not quiet:
		hud.say("Rozkaz odrzucony: " + _reason(str(result.get("reason", "?"))))
	_apply_view(reply.view, [], [], false)
	return result


func _reason(code: String) -> String:
	return {"NO_PASSABLE_ROUTE": "brak przejezdnej drogi", "BUSY_MOVING": "jednostka jest w ruchu",
		"INVALID_SITE": "już tam jest", "NOT_LANDING_ELIGIBLE": "tu nie można lądować",
		"INSUFFICIENT_RP": "za mało RP", "NOT_ACTIVE": "jednostka niedostępna", "ALREADY_HOME": "już jest w bazie",
		"NO_SMOKE_AVAILABLE": "brak dostępnej zasłony dymnej", "CALLER_UNAVAILABLE": "nikt nie może wezwać wsparcia",
		"NO_SMOKE_KIT": "jednostka nie ma dymu", "NO_SMOKE_LEFT": "dym się skończył", "SMOKE_RELOADING": "dym jeszcze niegotowy",
		"OUT_OF_RANGE": "poza zasięgiem"}.get(code, code)


func _on_hud_order(order: Dictionary) -> void:
	if order.type == "retreat":
		queues.erase(order.unitId)
		slots.erase(order.unitId)
		pending_air_orders.erase(order.unitId)
		landing_markers.erase(order.unitId)
	elif order.type == "air_takeoff":
		var id: String = order.unitId
		landing_markers.erase(id)
		if units.has(id):
			var uv: Node3D = units[id].view
			if not uv.is_rotor_ready():
				uv.start_engine()
				pending_air_orders[id] = order
				hud.say("Rozruch silnika — start i zawis za chwilę...")
				return
	elif order.type == "air_land":
		var id: String = order.unitId
		pending_air_orders.erase(id)
		if units.has(id):
			var uv: Node3D = units[id].view
			var lz := _find_landing_zone(Vector2(uv.position.x, uv.position.z))
			landing_markers[id] = Vector3(lz.x, map.terrain.height_at(lz.x, lz.y) + 0.35, lz.y)
			var land_ord := order.duplicate()
			land_ord["spot"] = {"x": lz.x, "y": lz.y}
			_order(land_ord)
			hud.say("Podejście do lądowania — wyznaczone lądowisko (LZ)")
			return
	_order(order)


func _own_selected() -> Array:
	return selected.filter(func(id): return units.has(id) and units[id].data.side == session.side)


func _can_attack(id: String) -> bool:
	return units.has(id) and not units[id].data.get("profile", {}).get("weapons", []).is_empty()


## PPM (click or drag): helicopters fly to any map point and hover (spooling up first if landed);
## ground units go to the site nearest `ground` and take cover slots around that point.
func _command_move(ground: Vector3, facing: Vector2, queued: bool, force_fastest := false, force_reverse := false, force_hunt := false) -> void:
	var ids := _own_selected()
	if ids.is_empty():
		return
	var air_ids: Array = ids.filter(func(id): return units[id].data.get("kind") == "air")
	var ground_ids: Array = ids.filter(func(id): return units[id].data.get("kind") != "air")
	var air_moved := 0
	var air_spooling := 0
	var air_queued := 0
	for i in air_ids.size():
		var id: String = air_ids[i]
		_cancel_boarding_for(id, true)
		var uv: Node3D = units[id].view
		var spread := Vector2(float(i) * 18.0 - float(air_ids.size() - 1) * 9.0, 0.0)
		var dest_xz := Vector2(ground.x, ground.z) + spread
		var busy_air: bool = units[id].data.get("airDest") != null or pending_air_orders.has(id) or not queues.get(id, []).is_empty()
		if queued and busy_air:
			queues[id] = queues.get(id, []) + [{"kind": "air_move", "spot": {"x": dest_xz.x, "y": dest_xz.y}}]
			air_queued += 1
			continue
		queues.erase(id)
		landing_markers.erase(id)
		var near_site := _site_near(ground)
		var air_ord := {"type": "move", "unitId": id, "hover": true, "spot": {"x": dest_xz.x, "y": dest_xz.y}}
		if not near_site.is_empty():
			air_ord["targetSite"] = near_site
		if units[id].data.phase == "stationary" and not uv.is_rotor_ready():
			uv.start_engine()
			pending_air_orders[id] = air_ord
			air_spooling += 1
		else:
			pending_air_orders.erase(id)
			if _order(air_ord).get("ok", false):
				air_moved += 1
	if ground_ids.is_empty():
		if air_queued > 0:
			hud.say("Dodano punkt pośredni do trasy lotu (Shift+PPM)")
		elif air_spooling > 0:
			hud.say("Rozruch silnika — śmigłowiec wystartuje za chwilę do zawisu")
		elif air_moved > 0:
			hud.say("Lot do wyznaczonego punktu · zawis")
		return
	var site := _site_near(ground)
	if site.is_empty():
		hud.say("Tu nie ma pozycji: wskaż miejsce bliżej osady, skrzyżowania lub wzgórza")
		return
	var fastest := force_fastest or Input.is_physical_key_pressed(KEY_F)
	var reverse := force_reverse or Input.is_physical_key_pressed(KEY_Z)
	var bldg: Dictionary = cover.building_at(Vector2(ground.x, ground.z)) if cover != null else {}
	var bldg_id := "b:" + str(bldg.get("building_idx", -1)) if not bldg.is_empty() else ""
	var planned := _plan_slots(site, Vector2(ground.x, ground.z), facing, ground_ids)
	var moved := 0
	var shifted := 0
	var garrisoning := 0
	for id: String in ground_ids:
		_cancel_boarding_for(id, true)
		var unit: Dictionary = units[id].data
		var leg := {"kind": "move", "site": site, "fastest": fastest, "reverse": reverse, "hunt": force_hunt}
		if not bldg_id.is_empty() and unit.kind in ["infantry", "team"]:
			leg["garrison"] = bldg_id
			leg.slot = {"site": site, "object": bldg, "facing": facing, "point": bldg.point}
			garrisoning += 1
		elif planned.has(id):
			leg.slot = planned[id]
		if queued and (_rolling(unit) or not queues.get(id, []).is_empty()):
			queues[id] = queues.get(id, []) + [leg]
			moved += 1
			continue
		queues.erase(id)
		if pending_boarding.has(id):
			pending_boarding.erase(id)
			units[id].view.cancel_boarding()
		if unit.phase == "stationary" and unit.get("site") == site:
			# Already there: a new place at the site (another cover, another facing, or entering a building).
			if leg.has("slot"):
				var walk_ord := {"type": "move", "unitId": id, "targetSite": site,
					"spot": {"x": leg.slot.point.x, "y": leg.slot.point.y}}
				if leg.has("garrison"):
					walk_ord["garrison"] = leg.garrison
				elif leg.slot.has("object") and leg.slot.object.get("class", "none") not in ["none", ""] and leg.slot.get("facing", Vector2.ZERO).length() > 0.01:
					walk_ord["facing"] = {"x": leg.slot.facing.x, "y": leg.slot.facing.y}
				if free_move_enabled:
					walk_ord["freeMove"] = true
					if fastest:
						walk_ord["route"] = "fastest"
				if reverse:
					walk_ord["reverse"] = true
				if force_hunt:
					walk_ord["hunt"] = true
				var walked := _order(walk_ord, true)
				if walked.get("ok", false):
					slots[id] = leg.slot
					shifted += 1
			continue
		if _issue_leg(id, leg):
			moved += 1
	_assign_positions()
	var where: String = _site_name(site)
	if garrisoning > 0:
		var enemy_inside := false
		for other_id: String in units:
			var other: Dictionary = units[other_id].data
			if other.side != session.side and other.get("garrison") == bldg_id:
				enemy_inside = true
				break
		hud.say("Szturm CQB na budynek! · " + where if enemy_inside else "Obsadzenie budynku (osłona 75%) · " + where)
	elif moved > 0:
		var tag := "Jazda wstecz" if reverse else ("Atak w ruchu" if force_hunt else ("Do kolejki" if queued else "Ruch"))
		hud.say("%s: %s · %s%s" % [tag, where, "najszybciej drogami" if fastest else "najkrótszą drogą",
			" · front ustawiony" if facing.length() > 0.01 else ""])
	elif shifted > 0:
		hud.say(("Jazda wstecz · " if reverse else ("Atak w ruchu · " if force_hunt else "Nowa pozycja przy: ")) + where)


## Sends one leg of a unit's orders; a unit on the road is redirected (it turns back or carries on, the simulation
## picks the quicker). The slot applies once the unit stands at the leg's site.
func _issue_leg(id: String, leg: Dictionary) -> bool:
	if not units.has(id):
		return false
	var unit: Dictionary = units[id].data
	if leg.kind == "unload":
		for passenger: String in unit.get("passengers", []):
			_order({"type": "leave", "carrierId": id, "passengerId": passenger}, true)
		return true
	if leg.kind == "board":
		if not units.has(leg.carrier):
			hud.say("Transport już niedostępny")
			return false
		if units[id].view.squad != null or units[id].view.crew != null:
			pending_boarding[id] = leg.carrier
			return true
		return _order({"type": "board", "carrierId": leg.carrier, "passengerId": id}).get("ok", false)
	var order := {"type": "move", "unitId": id, "targetSite": leg.site}
	if leg.has("slot"):
		# The simulation keeps the unit exactly at this place (I3f): what it sees and who sees it start here.
		order.spot = {"x": leg.slot.point.x, "y": leg.slot.point.y}
		if free_move_enabled:
			order["freeMove"] = true
		if not leg.has("garrison") and leg.slot.has("object") and leg.slot.object.get("class", "none") not in ["none", ""] and leg.slot.get("facing", Vector2.ZERO).length() > 0.01:
			order["facing"] = {"x": leg.slot.facing.x, "y": leg.slot.facing.y}
	if leg.has("garrison"):
		order["garrison"] = leg.garrison
	if leg.get("reverse", false):
		order["reverse"] = true
	if leg.get("hunt", false):
		order["hunt"] = true
	if leg.fastest:
		order.route = "fastest"
	if unit.phase == "moving":
		order.redirect = true
	var result := _order(order)
	if result.get("ok", false):
		if units.has(id):
			units[id].fastest = leg.fastest
		if leg.has("slot"):
			slots[id] = leg.slot
		else:
			slots.erase(id)
		return true
	return false


## On its way. In free movement (live play) the phase says "stationary" all the way and only the path tells.
func _rolling(unit: Dictionary) -> bool:
	return unit.phase == "moving" or not unit.get("freePath", []).is_empty()


## After each simulation step: a unit that has come to a halt takes the next leg of its queue.
func _run_queues() -> void:
	for id: String in queues.keys():
		if not units.has(id):
			queues.erase(id)
			continue
		var unit: Dictionary = units[id].data
		if unit.phase != "stationary" or _rolling(unit):
			continue
		var queue: Array = queues[id]
		var leg: Dictionary = queue.pop_front()
		if queue.is_empty():
			queues.erase(id)
		if not _issue_leg(id, leg):
			queues.erase(id)


# --- the orders panel (bottom right) ---------------------------------------------------------------------------------

var context_orders: Array = []


## What the selected own units can do and how they are set; `group` is the column of the panel. The last ones are up to
## two actions of the place the first unit stands.
func _ability_slots() -> Array:
	if session.kind != "single":
		return []
	var ids := _own_selected()
	if ids.is_empty():
		return []
	var first: Dictionary = units[ids[0]].data
	var ground: Array = ids.filter(func(id): return units[id].data.kind != "air")
	var squares: Array = []
	var any_ground := not ground.is_empty()
	var soldiers: Array = ids.filter(func(id): return units[id].data.kind in ["infantry", "team"])
	var armed := ids.filter(_can_attack)
	var lead: Dictionary = units[armed[0]].data if not armed.is_empty() else first
	squares.append(_setting_square("fire", lead, not armed.is_empty()))
	squares.append(_setting_square("stance", first, not soldiers.is_empty()))
	squares.append(_setting_square("move", first, any_ground))
	squares.append(_setting_square("fire_move", first, any_ground))
	squares.append({"code": "tool:attack_move", "group": "fight", "caption": "Atak\nw ruchu", "key": "M", "enabled": not armed.is_empty(),
		"active": tool == "attack_move", "tip": "Idzie do celu i staje, by walczyć z napotkanym wrogiem: potem LPM"})
	squares.append({"code": "tool:fast_move", "group": "move", "caption": "Szybki\nmarsz", "key": "F", "enabled": any_ground,
		"active": tool == "fast_move", "tip": "Najszybciej drogami: potem LPM"})
	squares.append({"code": "tool:reverse", "group": "move", "caption": "Jazda\nwstecz", "key": "Z",
		"enabled": ground.any(func(id): return units[id].data.kind == "vehicle"), "active": tool == "reverse", "tip": "Pojazd cofa przodem do wroga: potem LPM"})
	var smokers := _smokers()
	var smoke_caption := "Dym"
	if smokers.size() == 1:
		var kit: Dictionary = units[smokers[0]].data.profile.smoke
		var left = units[smokers[0]].data.get("smokeLeft")
		smoke_caption = "Dym\n%s%s" % [{"grenade": "granaty", "launcher": "wyrzutnie", "shell": "pociski"}.get(kit.kind, ""),
			" ×%d" % int(left) if left != null else ""]
	elif smokers.size() > 1:
		smoke_caption = "Dym\n%d jednostek" % smokers.size()
	squares.append({"code": "smoke", "group": "fight", "caption": smoke_caption, "key": "C", "enabled": not smokers.is_empty(), "active": tool == "smoke",
		"tip": "Własny dym zaznaczonych: potem LPM w miejscu" if not smokers.is_empty() else "Zaznaczone jednostki nie mają dymu"})
	var callers := _callers()
	squares.append({"code": "barrage", "group": "fight", "caption": "Zasłona\nartylerii (%d)" % _smoke_available(), "key": "⇧C",
		"enabled": not callers.is_empty() and _smoke_available() > 0, "active": tool == "barrage",
		"tip": "Dym artylerii spoza mapy: wzywa dowództwo albo obserwator"})
	var can_retreat := ids.any(func(id): return units[id].data.phase in ["moving", "stationary", "flying"] and not (units[id].data.phase == "stationary" and units[id].data.get("site") == session.side + ":HOME"))
	squares.append({"code": "stop", "group": "move", "caption": "Stop", "key": "T", "enabled": true, "tip": "Zatrzymuje i kasuje kolejkę rozkazów"})
	squares.append({"code": "retreat", "group": "move", "caption": "Odwrót", "key": "R", "enabled": can_retreat, "tip": "Najszybciej do bazy, także z drogi lub z powietrza"})
	context_orders = hud._actions(view.observe, first).filter(func(o): return o.type != "retreat").slice(0, 2)
	for i in context_orders.size():
		var order: Dictionary = context_orders[i]
		squares.append({"code": "order:%d" % i, "group": "special", "caption": String(order.caption).replace(": ", ":\n"),
			"key": "U" if order.type == "leave" else "", "enabled": true, "tip": order.caption})
	return squares


func _on_ability(code: String) -> void:
	if code.begins_with("cycle:"):
		_cycle_setting(code.trim_prefix("cycle:"))
	elif code.begins_with("tool:"):
		_start_tool(code.trim_prefix("tool:"))
	elif code == "stop":
		_stop_selected()
	elif code == "smoke":
		tool = "smoke" if not _smokers().is_empty() else ""
	elif code == "barrage":
		tool = "barrage" if not _callers().is_empty() and _smoke_available() > 0 else ""
	elif code == "retreat":
		_retreat()
	elif code.begins_with("order:"):
		var index := int(code.trim_prefix("order:"))
		if index < context_orders.size():
			var order: Dictionary = context_orders[index].duplicate()
			order.erase("caption")
			var otype := String(order.get("type", ""))
			if otype in ["air_takeoff", "air_land"]:
				for id: String in _own_selected():
					if units[id].data.get("kind") == "air":
						var want_phase := "stationary" if otype == "air_takeoff" else "flying"
						if units[id].data.phase == want_phase:
							_on_hud_order({"type": otype, "unitId": id})
			elif otype == "leave":
				_unload()
			else:
				_on_hud_order(order)


## The unit settings (I5), each a square in the grid and a key that turns it to the next value for the selection:
## G fire discipline, X stance (soldiers), H movement (march / hunt), J on the move (fire / stop to fire).
const SETTINGS := {
	"fire": {"field": "fireMode", "order": "fire_mode", "key": "G", "values": ["free", "return", "hold"], "title": "Ogień",
		"names": {"free": "swobodny", "return": "na odpowiedź", "hold": "wstrzymany"},
		"tips": {"free": "strzela do każdego widocznego wroga w zasięgu broni",
			"return": "strzela dopiero, gdy wróg ją wykryje albo do niej strzela: zasadzka, oszczędzanie amunicji",
			"hold": "nie strzela wcale"}},
	"stance": {"field": "stance", "order": "stance", "key": "X", "values": ["auto", "prone", "crouch"], "title": "Postawa",
		"names": {"auto": "samoczynna", "prone": "leżąca", "crouch": "klęcząca"},
		"tips": {"auto": "stoi w spokoju; w walce klęczy za osłoną, w polu leży",
			"prone": "leży zawsze na postoju: +20 osłony, +10% celności, trudniej ją wykryć",
			"crouch": "klęczy zawsze na postoju: +10 osłony, +5% celności"}},
	"move": {"field": "moveMode", "order": "move_mode", "key": "H", "values": ["march", "hunt"], "title": "Ruch",
		"names": {"march": "marsz", "hunt": "polowanie"},
		"tips": {"march": "idzie do celu bez zatrzymywania",
			"hunt": "przy pierwszym kontakcie (wróg w zasięgu albo ostrzał) staje; piechota idzie do najbliższej osłony"}},
	"fire_move": {"field": "fireMove", "order": "fire_move", "key": "J", "values": ["fire", "stop"], "title": "W ruchu",
		"names": {"fire": "strzela", "stop": "staje do strzału"},
		"tips": {"fire": "strzela w ruchu, gdy broń pozwala: pojazdy 50% celności, piechota 35% i tylko z bliska",
			"stop": "zatrzymuje się, gdy ma cel, strzela z pełną celnością i idzie dalej"}},
}


func _setting_square(setting: String, first: Dictionary, enabled: bool) -> Dictionary:
	var spec: Dictionary = SETTINGS[setting]
	var value: String = first.get(spec.field, spec.values[0])
	# Lit when the unit is set away from its default (soldiers stop to fire by default, vehicles fire on the move).
	var default: String = spec.values[0]
	if setting == "fire_move" and first.get("kind") in ["infantry", "team"]:
		default = "stop"
	return {"code": "cycle:" + setting, "group": "move" if setting in ["move", "fire_move"] else "fight", "caption": "%s:\n%s" % [spec.title, spec.names.get(value, value)], "key": spec.key,
		"enabled": enabled, "active": value != default, "tip": "%s: %s. %s zmienia." % [spec.title, spec.tips.get(value, ""), spec.key]}


## The selection's setting goes to its next value (from the first unit's), for every unit it applies to.
func _cycle_setting(setting: String) -> void:
	var spec: Dictionary = SETTINGS[setting]
	var ids: Array = _own_selected().filter(func(id):
		if setting == "fire":
			return _can_attack(id)
		if setting == "stance":
			return units[id].data.kind in ["infantry", "team"]
		return units[id].data.kind != "air"
	)
	if ids.is_empty():
		return
	var values: Array = spec.values
	var next: String = values[(values.find(String(units[ids[0]].data.get(spec.field, values[0]))) + 1) % values.size()]
	for id: String in ids:
		_order({"type": spec.order, "unitId": id, "mode": next}, true)
	hud.say("%s: %s — %s" % [spec.title, spec.names[next], spec.tips[next]])


func _stop_selected() -> void:
	var ids := _own_selected()
	if ids.is_empty():
		return
	for id: String in ids:
		queues.erase(id)
		pending_air_orders.erase(id)
		landing_markers.erase(id)
		if pending_boarding.has(id):
			pending_boarding.erase(id)
			units[id].view.cancel_boarding()
		_order({"type": "stop", "unitId": id}, true)
	hud.say("STOP — zatrzymano zaznaczone jednostki (%d)" % ids.size())


## G: fire discipline free -> return -> hold -> free (the selftest and the key).
func _cycle_fire() -> void:
	_cycle_setting("fire")


## R: back to base at once, by the fastest way, also from the middle of a road.
func _retreat() -> void:
	var count := 0
	for id: String in _own_selected():
		queues.erase(id)
		slots.erase(id)
		if _order({"type": "retreat", "unitId": id}).get("ok", false):
			if units.has(id):
				units[id].fastest = true
			count += 1
	if count > 0:
		hud.say("Odwrót do bazy: %d %s" % [count, "jednostka" if count == 1 else "jednostki"])


## PPM on an own transport with infantry selected: board it (walking to its site first when needed).
func _command_board(carrier: Dictionary) -> bool:
	var riders := _own_selected().filter(func(id): return units[id].data.kind in ["infantry", "team"])
	if riders.is_empty() or int(carrier.get("profile", {}).get("passengerCap", 0)) <= 0:
		return false
	if carrier.phase != "stationary" or _rolling(carrier) or carrier.get("site") == null:
		hud.say("Transport jest w drodze: wskaż go, gdy stanie")
		return true
	var c_pos := Vector2(float(carrier.get("x", 0.0)), float(carrier.get("y", 0.0)))
	var towing: bool = carrier.get("towing") is String
	for id: String in riders.duplicate():
		var gun: String = units[id].data.type
		if not GunCrew.serves(gun):
			continue
		if not TowedGun.can(carrier.type, gun):
			hud.say("Działo ciągną tylko ciężarówki i BTR-D")
		elif towing:
			hud.say("Ten pojazd ciągnie już działo")
		else:
			towing = true
			continue
		riders.erase(id)
	if riders.is_empty():
		return true
	for id: String in riders:
		var unit: Dictionary = units[id].data
		queues.erase(id)
		var u_pos := Vector2(float(unit.get("x", 0.0)), float(unit.get("y", 0.0)))
		var close_enough: bool = unit.phase == "stationary" and not _rolling(unit) and (unit.get("site") == carrier.site or u_pos.distance_to(c_pos) <= 25.0)
		if close_enough:
			_issue_leg(id, {"kind": "board", "carrier": carrier.id})
		elif _issue_leg(id, {"kind": "move", "site": carrier.site, "fastest": false, "slot": {"site": carrier.site, "object": {}, "facing": Vector2.ZERO, "point": c_pos}}):
			queues[id] = [{"kind": "board", "carrier": carrier.id}]
	hud.say("Do transportu: " + labels.get(carrier.type, carrier.type))
	return true


## U: selected transports set down every passenger at the site where they stand.
func _unload() -> void:
	var count := 0
	for id: String in _own_selected():
		for passenger: String in units[id].data.get("passengers", []):
			if _order({"type": "leave", "carrierId": id, "passengerId": passenger}).get("ok", false):
				count += 1
	hud.say("Wysadzono: %d" % count if count > 0 else "Zaznacz transport z desantem, który stoi na miejscu")


## Shift + C, then LPM: the off-map artillery smoke screen on the site nearest the point. Only a command or observer
## unit calls it (the support mission, limited per side).
func _barrage_at(ground: Vector3) -> void:
	tool = ""
	var site := _site_near(ground)
	if site.is_empty():
		hud.say("Zasłona artylerii kładzie się na miejsce: wskaż bliżej osady, skrzyżowania lub wzgórza")
		return
	var callers := _callers()
	if callers.is_empty():
		hud.say("Zasłonę z artylerii wzywa tylko dowództwo albo zwiad: zaznacz takiego")
		return
	var result := _order({"type": "smoke", "targetSite": site, "callerId": callers[0]})
	if result.get("ok", false):
		hud.say("Zasłona artylerii: %s (wzywa %s)" % [_site_name(site), labels.get(units[callers[0]].data.type, callers[0])])


func _callers() -> Array:
	return _own_selected().filter(func(id): return units[id].data.profile.canCommand or units[id].data.profile.canObserve)


## C, then LPM: every selected unit that carries smoke uses its own: a squad throws grenades towards the point (they
## screen the squad), a BMD fires its dischargers, a mortar or gun puts shells on the point.
func _unit_smoke_at(ground: Vector3) -> void:
	tool = ""
	var used: Array = []
	var reason := ""
	for id: String in _smokers():
		# Grenades and dischargers go from where the unit stands on screen (its cover slot) towards the point.
		var target := Vector2(ground.x, ground.z)
		var kit: Dictionary = units[id].data.profile.smoke
		if kit.kind != "shell" and units.has(id):
			var from := Vector2(units[id].view.global_position.x, units[id].view.global_position.z)
			target = from + (target - from).limit_length(float(kit.reachM))
		var result := _order({"type": "unit_smoke", "unitId": id, "x": target.x, "y": target.y}, true)
		if result.get("ok", false):
			used.append(labels.get(units[id].data.type, id) if units.has(id) else id)
		else:
			reason = str(result.get("reason", "?"))
	if not used.is_empty():
		hud.say("Dym: " + ", ".join(PackedStringArray(used)))
	elif not reason.is_empty():
		hud.say("Dym odrzucony: " + _reason(reason))


## Selected own units with smoke left (a shell kit is paid in X; the simulation says if there is any).
func _smokers() -> Array:
	return _own_selected().filter(func(id): return units[id].data.profile.get("smoke") != null and units[id].data.get("smokeLeft", 0) != 0)


func _smoke_kit_text() -> String:
	var parts: Array = []
	for id: String in _smokers():
		var kit: Dictionary = units[id].data.profile.smoke
		var name: String = {"grenade": "granaty", "launcher": "wyrzutnie", "shell": "pociski"}.get(kit.kind, kit.kind)
		var left = units[id].data.get("smokeLeft")
		parts.append("%s %s%s, %d m" % [labels.get(units[id].data.type, id), name, " ×%d" % int(left) if left != null else "", int(kit.reachM)])
	return " · ".join(PackedStringArray(parts))


func _smoke_available() -> int:
	return view.observe.supportMissions.filter(func(m): return m.category == "externalIndirect" and m.status == "available").size()


func _site_name(site: String) -> String:
	return site.trim_prefix("wp-").replace("-", " ")


func _site_near(ground: Vector3) -> String:
	var best := ""
	var best_d := SITE_REACH_M
	for site: Dictionary in contract.sites:
		var d := Vector2(site.x, site.y).distance_to(Vector2(ground.x, ground.z))
		if d < best_d:
			best_d = d
			best = site.id
	return best


## The way a unit would take between two sites (the simulation's rule: distance, or time by surface for F), for the
## dashed line of queued legs.
func _plan_path(from: String, to: String, vehicle: bool, fastest: bool) -> Array:
	if from == to:
		return [from]
	var adjacency := {}
	for route: Dictionary in contract.routes:
		if vehicle and not (route.vehiclePassable and sites[route.from].vehiclePassable and sites[route.to].vehiclePassable):
			continue
		if not vehicle and not route.infantryPassable:
			continue
		var weight: float = route.distanceM * (100.0 / SURFACE_SPEED_PCT.get(route.surface, 70) if fastest else 1.0)
		adjacency[route.from] = adjacency.get(route.from, []) + [[route.to, weight]]
		adjacency[route.to] = adjacency.get(route.to, []) + [[route.from, weight]]
	var distance := {from: 0.0}
	var previous := {}
	var open: Array = [from]
	while not open.is_empty():
		open.sort_custom(func(a, b): return distance[a] < distance[b])
		var current: String = open.pop_front()
		if current == to:
			break
		for link: Array in adjacency.get(current, []):
			var d: float = distance[current] + link[1]
			if not distance.has(link[0]) or d < distance[link[0]]:
				distance[link[0]] = d
				previous[link[0]] = current
				open.append(link[0])
	if not distance.has(to):
		return []
	var path: Array = [to]
	while path[0] != from:
		path.push_front(previous[path[0]])
	return path


# --- input -----------------------------------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if contract.is_empty():
		return
	if event is InputEventKey:
		_key(event)
	if session.kind != "single":
		return
	if event is InputEventMouseButton:
		match event.button_index:
			MOUSE_BUTTON_LEFT:
				_left_button(event)
			MOUSE_BUTTON_RIGHT:
				_right_button(event)
				if hud.over_interface(event.position):
					return                               # the minimap takes its own clicks
				get_viewport().set_input_as_handled()   # PPM gives orders in a match; the camera turns on ŚPM
			MOUSE_BUTTON_MIDDLE:
				rotating = event.pressed
				get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion:
		if rotating:
			map.heading -= event.relative.x * 0.004
			map.pitch = clampf(map.pitch + event.relative.y * 0.004, 0.12, 1.52)
			map._update_camera()
			get_viewport().set_input_as_handled()
		if press_left != Vector2.INF:
			hud.show_box(Rect2(press_left, event.position - press_left).abs())
		if press_right != Vector2.INF and event.position.distance_to(press_right) > DRAG_PX:
			dragging_front = true


func _key(event: InputEventKey) -> void:
	var code := event.physical_keycode
	# Keys the map uses for its own review (walk mode F, observation points T, mode M, view presets 1–5) are orders here.
	if code in [KEY_F, KEY_T, KEY_M, KEY_V, KEY_Q, KEY_E, KEY_G, KEY_X, KEY_H, KEY_J] or (code >= KEY_0 and code <= KEY_9):
		get_viewport().set_input_as_handled()
	if not event.pressed or event.echo:
		return
	match code:
		KEY_SPACE:
			_set_speed(0 if speed_index != 0 else 1)
		KEY_ESCAPE:
			if not tool.is_empty():
				tool = ""
			else:
				_select([])
		KEY_B:
			hud.toggle_reserve()
		KEY_F1:
			hud.toggle_shortcuts()
	if session.kind != "single":
		return
	if code >= KEY_1 and code <= KEY_9:
		_group(code - KEY_0, event.ctrl_pressed)
		return
	match code:
		KEY_T, KEY_BACKSPACE:
			_stop_selected()
		KEY_F:
			_start_tool("fast_move")
		KEY_Z:
			_start_tool("reverse")
		KEY_M:
			_start_tool("attack_move")
		KEY_R:
			_retreat()
		KEY_G:
			_cycle_fire()
		KEY_X:
			_cycle_setting("stance")
		KEY_H:
			_cycle_setting("move")
		KEY_J:
			_cycle_setting("fire_move")
		KEY_U:
			var has_moving_carrier := _own_selected().any(func(id): return not units[id].data.get("passengers", []).is_empty() and (units[id].data.phase != "stationary" or _rolling(units[id].data)))
			if event.shift_pressed or has_moving_carrier:
				tool = "unload_at"
				hud.say("Wysadź desant w punkcie (LPM wskaż miejsce · Esc anuluje)")
			else:
				_unload()
		KEY_C:
			if event.shift_pressed:
				if _callers().is_empty():
					hud.say("Zasłonę z artylerii wzywa tylko dowództwo albo zwiad: zaznacz takiego")
				elif _smoke_available() <= 0:
					hud.say("Artyleria nie ma już zasłony dymnej")
				else:
					tool = "barrage"
			elif _smokers().is_empty():
				hud.say("Zaznaczone jednostki nie mają dymu (granaty, wyrzutnie, pociski dymne)")
			else:
				tool = "smoke"


## An order that waits for its place on the ground (key or button)
func _start_tool(wanted: String) -> void:
	var own := _own_selected()
	if own.is_empty() or (wanted == "attack_move" and not own.any(_can_attack)):
		return
	tool = wanted
	hud.say({"fast_move": "Szybki marsz drogami (LPM wskaż cel · Esc anuluje)",
		"reverse": "Jazda wstecz dla pojazdów (LPM wskaż punkt · Esc anuluje)",
		"attack_move": "Atak w ruchu / polowanie (LPM wskaż cel · Esc anuluje)"}[wanted])


func _look_at(point: Vector2) -> void:
	map.focus = _ground(point.x, point.y, 0.0)
	map._update_camera()


func _order_on_map(point: Vector2, queued: bool) -> void:
	if session.kind == "single" and not _own_selected().is_empty():
		_command_move(_ground(point.x, point.y, 0.0), Vector2.ZERO, queued)


func _command_unload_at(ground: Vector3) -> void:
	var carriers := _own_selected().filter(func(id): return not units[id].data.get("passengers", []).is_empty())
	if carriers.is_empty():
		hud.say("Zaznacz transport z desantem")
		return
	_command_move(ground, Vector2.ZERO, false)
	for id: String in carriers:
		queues[id] = queues.get(id, []) + [{"kind": "unload"}]
	hud.say("Transport wysadzi desant po dotarciu na miejsce")


func _left_button(event: InputEventMouseButton) -> void:
	if event.pressed and hud.over_interface(event.position):
		return
	if not tool.is_empty():
		if event.pressed:
			var ground := _ground_under(event.position)
			if ground != Vector3.INF:
				match tool:
					"smoke":
						_unit_smoke_at(ground)
					"barrage":
						_barrage_at(ground)
					"fast_move":
						tool = ""
						_command_move(ground, Vector2.ZERO, event.shift_pressed, true)
					"reverse":
						tool = ""
						_command_move(ground, Vector2.ZERO, event.shift_pressed, false, true)
					"attack_move":
						tool = ""
						_command_move(ground, Vector2.ZERO, event.shift_pressed, false, false, true)
					"unload_at":
						tool = ""
						_command_unload_at(ground)
		get_viewport().set_input_as_handled()
		return
	if event.pressed and event.double_click:
		var unit := _unit_under(event.position)
		if not unit.is_empty() and unit.side == session.side:
			_select_type(unit.type)
			press_left = Vector2.INF
			return
	if event.pressed:
		press_left = event.position
	elif press_left != Vector2.INF:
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


func _right_button(event: InputEventMouseButton) -> void:
	if event.pressed:
		if hud.over_interface(event.position) or selected.is_empty():
			return
		press_right = event.position
		press_ground = _ground_under(event.position)
		dragging_front = false
		return
	if press_right == Vector2.INF:
		return
	var start := press_ground
	var dragged := dragging_front
	press_right = Vector2.INF
	dragging_front = false
	if start == Vector3.INF:
		return
	if dragged:
		var end := _ground_under(event.position)
		var facing := Vector2(end.x - start.x, end.z - start.z) if end != Vector3.INF else Vector2.ZERO
		_command_move(start, facing, event.shift_pressed)
		return
	var target := _unit_under(event.position)
	if not target.is_empty() and target.side != session.side:
		var attackers := _own_selected().filter(_can_attack)
		if attackers.is_empty():
			hud.say("Wybrane jednostki nie mają uzbrojenia.")
			return
		for id: String in attackers:
			if units[id].data.get("kind") == "air":
				units[id].view.start_engine()
			_order({"type": "focus_fire", "unitId": id, "targetId": target.id}, true)
		hud.say("Skupienie ognia na: " + labels.get(target.type, target.type))
		return
	if not target.is_empty() and target.side == session.side and _command_board(target):
		return
	_command_move(start, Vector2.ZERO, event.shift_pressed)


## Ctrl + 1–9 stores the selection as a group; 1–9 selects it; pressed twice quickly, the camera goes to it.
func _group(number: int, store: bool) -> void:
	if store:
		groups[number] = _own_selected()
		hud.say("Grupa %d: %d %s" % [number, groups[number].size(), "jednostka" if groups[number].size() == 1 else "jednostki"])
		return
	var members: Array = groups.get(number, []).filter(func(id): return units.has(id))
	if members.is_empty():
		return
	var now := Time.get_ticks_msec()
	if last_group == number and now - last_group_at < 400:
		_focus_unit(members[0])
	_select(members)
	last_group = number
	last_group_at = now


## Double click on an own unit: every own unit of that type on screen.
func _select_type(type: String) -> void:
	var size := get_viewport().get_visible_rect().size
	var out: Array = []
	for id: String in units:
		var entry: Dictionary = units[id]
		if entry.data.side != session.side or entry.data.type != type or map.camera.is_position_behind(entry.view.global_position):
			continue
		var at: Vector2 = map.camera.unproject_position(entry.view.global_position)
		if Rect2(Vector2.ZERO, size).has_point(at):
			out.append(id)
	_select(out)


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
		if entry.view.icon.visible:
			px = minf(px, entry.view.symbol_centre(map.camera, _symbol_pixels()).distance_to(screen) * 1.4)
		if px < best_px:
			best_px = px
			best = entry.data
	return best


## Screen pixels of a metre at a metre from the camera: the scale of the fixed-size symbols
func _symbol_pixels() -> float:
	return get_viewport().get_visible_rect().size.y * 0.5 / tan(deg_to_rad(map.camera.fov) * 0.5)


## Symbols that would cover each other stand side by side, the nearest unit's in its own place
func _spread_symbols() -> void:
	var pixels := _symbol_pixels()
	var waiting: Array = []
	for id: String in units:
		var view_node: Node3D = units[id].view
		if view_node.icon.visible and view_node.is_visible_in_tree() and not map.camera.is_position_behind(view_node.global_position):
			waiting.append([view_node.symbol_centre(map.camera, pixels) - view_node.symbol_shift, view_node, id])
		view_node.symbol_target = Vector2.ZERO
	waiting.sort_custom(func(a, b): return a[2] < b[2] if is_equal_approx(a[0].y, b[0].y) else a[0].y > b[0].y)
	var taken: Array[Vector2] = []
	for badge: Dictionary in sector_badges.values():           # the sector's mark and its name stay readable
		var mark: Vector3 = badge.sprite.global_position
		if not map.camera.is_position_behind(mark):
			var at: Vector2 = map.camera.unproject_position(mark)
			taken.append_array([at, at + Vector2(-30.0, 26.0), at + Vector2(30.0, 26.0)])
	for entry: Array in waiting:
		var gap: Vector2 = SYMBOL_GAP * entry[1].icon.pixel_size * pixels
		for step: Vector2 in SYMBOL_STEPS:
			var at: Vector2 = entry[0] + step * gap
			var is_free := true
			for other: Vector2 in taken:
				if absf(other.x - at.x) < gap.x * 0.96 and absf(other.y - at.y) < gap.y * 0.96:
					is_free = false
					break
			if is_free or step == SYMBOL_STEPS[-1]:
				taken.append(at)
				entry[1].symbol_target = step * gap
				break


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
	battle_fx.set_speed(SPEEDS[index])
	for entry: Dictionary in units.values():
		entry.view.set_game_speed(SPEEDS[index])


func _update_captions(delta: float) -> void:
	var pixels := _symbol_pixels()
	spread_wait -= delta
	if spread_wait <= 0.0:
		spread_wait = 0.15
		_spread_symbols()
		_show_on_minimap()
	var under: Dictionary = _unit_under(_mouse())
	var eye: Vector3 = map.camera.global_position
	for id: String in units:
		var view_node: Node3D = units[id].view
		var hovered: bool = id == under.get("id", "")
		view_node.set_caption(hovered or (selected.size() == 1 and selected[0] == id))
		view_node.update_symbol(eye.distance_to(view_node.global_position), hovered)
		view_node.place_symbol(delta, pixels)


## Camera in a single-player match: WASD and the screen edges move it, Q/E and ŚPM drag turn it, the wheel zooms.
func _camera_keys(delta: float) -> void:
	var turn := float(Input.is_physical_key_pressed(KEY_E)) - float(Input.is_physical_key_pressed(KEY_Q))
	if turn != 0.0:
		map.heading -= turn * delta * 1.6
		map._update_camera()
	if cursor_override != Vector2.INF or not DisplayServer.window_is_focused():
		return
	var mouse := get_viewport().get_mouse_position()
	var size := get_viewport().get_visible_rect().size
	var push := Vector2(float(mouse.x >= size.x - EDGE_PX) - float(mouse.x <= EDGE_PX),
		float(mouse.y >= size.y - EDGE_PX) - float(mouse.y <= EDGE_PX))
	if push != Vector2.ZERO and Rect2(Vector2.ZERO, size).has_point(mouse):
		map._pan(push.normalized() * delta * map.distance * 0.75)


# --- hover: where the units will stand, line of sight ----------------------------------------------------------------

func _mouse() -> Vector2:
	return cursor_override if cursor_override != Vector2.INF else get_viewport().get_mouse_position()


func _build_ghost() -> void:
	ghost = Node3D.new()
	ghost.visible = false
	add_child(ghost)


## With own units selected, the cursor shows where they will stand: for a squad the soldiers' points behind the cover
## nearest the cursor (green full cover, yellow partial, white open ground), for a vehicle its place; during a PPM drag
## the same, turned to face the drag.
var _last_hover_key := ""


func _update_hover() -> void:
	if session.kind != "single" or selected.is_empty() and tool.is_empty():
		hover = {}
		ghost.visible = false
		_last_hover_key = ""
		hud.set_hint("")
		return
	var screen := _mouse()
	if hud.over_interface(screen):
		hover = {}
		ghost.visible = false
		_last_hover_key = ""
		return
	var shift := Input.is_physical_key_pressed(KEY_SHIFT)
	var cam_pos: Vector3 = map.camera.global_position if map != null and map.camera != null else Vector3.ZERO
	var key := "%d,%d|%d,%d,%d|%s|%s|%d|%d" % [
		int(screen.x * 0.5), int(screen.y * 0.5),
		int(cam_pos.x), int(cam_pos.y), int(cam_pos.z),
		tool, str(dragging_front), 1 if shift else 0, selected.hash() ^ _hover_rev
	]
	if key == _last_hover_key:
		return
	_last_hover_key = key
	hover = {}
	ghost.visible = false
	if tool == "smoke":
		hud.set_hint("Dym (LPM wskaż kierunek lub cel): %s · Esc anuluje" % _smoke_kit_text())
		return
	if tool == "barrage":
		hud.set_hint("Zasłona artylerii: LPM wskaż miejsce · zostało %d · Esc anuluje" % _smoke_available())
		return
	if tool == "fast_move":
		hud.set_hint("Szybki marsz drogami (F): LPM wskaż cel · Esc anuluje")
		return
	if tool == "reverse":
		hud.set_hint("Jazda wstecz (Z): LPM wskaż punkt odwrotu tyłem · Esc anuluje")
		return
	if tool == "attack_move":
		hud.set_hint("Atak w ruchu (M): LPM wskaż cel (zatrzyma się przy kontakcie) · Esc anuluje")
		return
	if tool == "unload_at":
		hud.set_hint("Wysadź desant w punkcie (U): LPM wskaż miejsce lądowania/wyładunku · Esc anuluje")
		return
	var ids := _own_selected()
	if ids.is_empty():
		hud.set_hint("")
		return
	var anchor := press_ground if dragging_front and press_ground != Vector3.INF else _ground_under(screen)
	if anchor == Vector3.INF:
		return
	var facing := Vector2.ZERO
	if dragging_front:
		var end := _ground_under(screen)
		if end != Vector3.INF:
			facing = Vector2(end.x - anchor.x, end.z - anchor.z)
	var target := _unit_under(screen)
	if not dragging_front and not target.is_empty() and target.side != session.side:
		var attackers := ids.filter(_can_attack)
		if attackers.is_empty():
			hud.set_hint("Wybrane jednostki nie mają uzbrojenia.")
			return
		var best_reach := 0.0
		var min_dist := INF
		var t_pos := Vector2(float(target.x), float(target.y))
		for id: String in attackers:
			var u_data: Dictionary = units[id].data
			best_reach = maxf(best_reach, _weapon_reach(u_data))
			min_dist = minf(min_dist, Vector2(float(u_data.x), float(u_data.y)).distance_to(t_pos))
		var dist_m := int(round(min_dist)) if min_dist < INF else 0
		var state := "w zasięgu" if best_reach > 0.0 and min_dist <= best_reach * 0.92 else "podejście na zasięg"
		hud.set_hint("PPM: atakuj %s (%s, %d m)" % [labels.get(target.type, target.type), state, dist_m])
		return
	if not dragging_front and not target.is_empty() and target.side == session.side \
			and int(target.get("profile", {}).get("passengerCap", 0)) > 0 and target.id not in ids:
		hud.set_hint("PPM: wsiądź do %s" % labels.get(target.type, target.type))
		return
	var air_only: bool = ids.all(func(id): return units[id].data.get("kind") == "air")
	if air_only:
		hover = {"site": "", "ground": anchor, "facing": facing}
		var air_planned := {}
		for i in ids.size():
			var spread := Vector2(float(i) * 18.0 - float(ids.size() - 1) * 9.0, 0.0)
			var p := Vector2(anchor.x, anchor.z) + spread
			air_planned[ids[i]] = {"site": "", "object": {"point": p, "class": "none", "kind": "open", "radius": 0.0},
				"facing": facing, "point": p}
		_show_ghost(air_planned)
		hud.set_hint("PPM: lot śmigłowca i zawis dokładnie tutaj (dowolny teren, nawet nad lasem)")
		return
	var site := _site_near(anchor)
	hover = {"site": site, "ground": anchor, "facing": facing}
	if site.is_empty():
		hud.set_hint("Poza pozycjami: PPM tu nie wyda rozkazu")
		return
	var planned := _plan_slots(site, Vector2(anchor.x, anchor.z), facing, ids)
	_show_ghost(planned)
	var where: String = _site_name(site)
	var first: Dictionary = {}
	for id: String in ids:
		if planned.has(id) and units[id].view.squad != null:
			first = planned[id]
			break
	if not first.is_empty() and bool(first.get("garrison", false)):
		var verb_g := "Shift: do kolejki" if Input.is_physical_key_pressed(KEY_SHIFT) else "PPM"
		hud.set_hint("%s: wejdź do budynku (%s · osłona 75%%)" % [verb_g, where])
		return
	var detail := ""
	if not first.is_empty():
		detail = " · " + ({"physical": "pełna osłona", "partial": "częściowa osłona"}.get(first.object.class, "otwarty teren"))
		if first.object.class != "none":
			detail += " (%s)" % _cover_name(first.object.kind)
	var verb := "Shift: do kolejki" if Input.is_physical_key_pressed(KEY_SHIFT) else "PPM"
	hud.set_hint("%s: %s%s · przeciągnij PPM: front · F: drogami" % [verb, where, detail])


func _cover_name(kind: String) -> String:
	if kind.begins_with("vehicle__postbus"):
		return "autobus"
	if kind.begins_with("vehicle__t3"):
		return "furgonetka"
	if kind.begins_with("vehicle__tractor"):
		return "ciągnik"
	if kind.begins_with("vehicle__"):
		return "samochód"
	return {"stonewall": "mur kamienny", "building": "budynek", "rock": "skała", "outcrop": "skała", "logs": "kłody",
		"fence": "płot", "fence_broken": "płot", "woodpile": "stos drewna", "pallets": "palety", "fallenwood": "powalone drzewo",
		"concrete_kerb": "krawężnik", "hatchback": "samochód", "barrels": "beczki", "branch_pile": "chrust",
		"timber_trailer": "przyczepa z drewnem", "spill_crate": "skrzynie", "hay_stack": "stóg",
		"bus_shelter": "wiata przystankowa", "kiosk": "kiosk", "forest_shelter": "wiata",
		"pump_island": "dystrybutor", "guardrail": "bariera", "roadworks": "zapora drogowa",
		"crater": "lej", "trough": "koryto", "feed_rack": "paśnik"}.get(kind, kind)


var ghost_pool: Array[MeshInstance3D] = []
var ghost_mesh: CylinderMesh
var ghost_materials: Dictionary = {}


func _ghost_material(cover_class: String) -> StandardMaterial3D:
	if not ghost_materials.has(cover_class):
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_color = GHOST_COLOR.get(cover_class, GHOST_COLOR.none)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.no_depth_test = true
		ghost_materials[cover_class] = material
	return ghost_materials[cover_class]


func _show_ghost(planned: Dictionary) -> void:
	if ghost_mesh == null:
		ghost_mesh = CylinderMesh.new()
		ghost_mesh.top_radius = 1.0
		ghost_mesh.bottom_radius = 1.0
		ghost_mesh.height = 0.08
	var used := 0
	for id: String in planned:
		var slot: Dictionary = planned[id]
		if units[id].view.squad != null:
			var pts: Array = slot.get("members", [])
			if pts.is_empty():
				var formation: Dictionary = cover.formation(slot.object, session.side, units[id].view.squad.member_nodes.size(), slot.facing)
				pts = formation.points
			var is_garr: bool = bool(slot.get("garrison", false))
			var cls: String = "garrison" if is_garr else String(slot.object.get("class", "none"))
			var rad := 0.62 if is_garr else 0.45
			for point: Vector3 in pts:
				_place_marker(used, point, rad, cls)
				used += 1
		else:
			var p: Vector2 = slot.point
			_place_marker(used, _ground(p.x, p.y, 0.0), 2.2, "none")
			used += 1
	for i in range(used, ghost_pool.size()):
		ghost_pool[i].visible = false
	ghost.visible = used > 0


func _place_marker(index: int, point: Vector3, radius: float, cover_class: String) -> void:
	var marker: MeshInstance3D
	if index < ghost_pool.size():
		marker = ghost_pool[index]
	else:
		marker = MeshInstance3D.new()
		marker.mesh = ghost_mesh
		marker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ghost.add_child(marker)
		ghost_pool.append(marker)
	marker.material_override = _ghost_material(cover_class)
	marker.scale = Vector3(radius, 1.0, radius)
	marker.position = point + Vector3.UP * 0.1
	marker.visible = true


## V held: does the first selected unit see the point under the cursor (the simulation's own line-of-sight rule)?
func _update_sight(delta: float) -> void:
	sight = {}
	if session.kind != "single" or not Input.is_physical_key_pressed(KEY_V) and not sight_forced:
		return
	var ids := _own_selected()
	if ids.is_empty():
		hud.set_hint("V: zaznacz jednostkę, by sprawdzić linię wzroku")
		return
	var ground := _ground_under(_mouse())
	if ground == Vector3.INF:
		return
	var unit: Dictionary = units[ids[0]].data
	sight_wait -= delta
	if sight_wait <= 0.0 or sight_cache.get("ground", Vector3.INF).distance_to(ground) > 6.0:
		sight_wait = 0.15
		var reply := bridge.request({"cmd": "los", "from": {"x": unit.x, "y": unit.y, "elevationM": unit.elevationM,
			"air": unit.phase == "flying"}, "to": {"x": ground.x, "y": ground.z}})
		if reply.ok:
			sight_cache = {"ground": ground, "visible": reply.visible, "distance": reply.distanceM}
	if sight_cache.is_empty():
		return
	sight = {"from": units[ids[0]].view.global_position + Vector3.UP * 1.7, "to": ground + Vector3.UP * 1.0,
		"visible": sight_cache.visible}
	var reach := _weapon_reach(unit)
	var range_text := "w zasięgu broni" if reach > 0.0 and sight_cache.distance <= reach else ("poza zasięgiem broni" if reach > 0.0 else "bez broni")
	hud.set_hint("Linia wzroku: %s · %d m · %s" % ["widać" if sight_cache.visible else "zasłonięte", sight_cache.distance, range_text])


# --- sight zones (I3f) -----------------------------------------------------------------------------------------------

const ZONES_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, cull_disabled, shadows_disabled;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (COLOR.r < 0.5) {
		// Out of sight: terrain, roofs, woods or smoke in the way.
		ALBEDO = vec3(0.02, 0.03, 0.07);
		ALPHA = 0.52;
	} else {
		// In sight, but an enemy hiding here stays unseen at this distance (buildings always): hatched.
		float stripe = fract((world.x + world.z) / 6.0);
		ALBEDO = vec3(1.0, 0.78, 0.3);
		ALPHA = stripe < 0.28 ? 0.5 : 0.08;
	}
}
"""


func _build_zones() -> void:
	zones = MeshInstance3D.new()
	zones.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var shader := Shader.new()
	shader.code = ZONES_SHADER
	var material := ShaderMaterial.new()
	material.shader = shader
	material.render_priority = 2
	zones.material_override = material
	zones.visible = false
	add_child(zones)


## V held: the zones of the first selected own unit from where it stands; Shift+V: from the ground under the cursor
## (where it could go: planning an ambush). The simulation answers cell by cell with the rules it fights by.
func _update_zones(delta: float) -> void:
	var mode := zones_forced
	if session.kind == "single" and Input.is_physical_key_pressed(KEY_V):
		mode = "cursor" if Input.is_physical_key_pressed(KEY_SHIFT) else "unit"
	var ids := _own_selected().filter(func(id): return units[id].data.phase != "aboard")
	if mode.is_empty() or ids.is_empty():
		zones.visible = false
		zones_key = ""
		return
	var id: String = ids[0]
	var at := Vector2(float(units[id].data.x), float(units[id].data.y))
	if mode == "cursor":
		var ground := _ground_under(_mouse())
		if ground != Vector3.INF:
			at = Vector2(ground.x, ground.z)
	var key := "%s|%s|%d|%d|%d" % [id, mode, int(at.x / 6.0), int(at.y / 6.0), view.get("observe", {}).get("smokeClouds", []).size()]
	zones_wait -= delta
	if key == zones_key or zones_wait > 0.0:
		zones.visible = true
		return
	zones_wait = 0.2
	var request := {"cmd": "viewshed", "unitId": id}
	if mode == "cursor":
		request.at = {"x": at.x, "y": at.y}
	var reply := bridge.request(request)
	if not reply.get("ok", false):
		zones.visible = false
		hud.set_hint("Strefy widoczności: " + str(reply.get("reason", reply.get("error", "?"))))
		return
	zones_key = key
	zones_info = reply
	zones.mesh = _zones_mesh(reply)
	zones.visible = true
	var where := "z miejsca pod kursorem" if mode == "cursor" else "z obecnej pozycji"
	hud.set_hint("Strefy widoczności %s · ciemne: nie widzi · kreskowane: wróg może się ukryć · czyste: wykryje wroga · wzrok %d m" % [where, int(reply.visionM)])


func _zones_mesh(reply: Dictionary) -> ArrayMesh:
	var cells := Marshalls.base64_to_raw(reply.cells)
	var cols := int(reply.columns)
	var rows := int(reply.rows)
	var cell := float(reply.cellM)
	var x0 := float(reply.col0) * cell
	var y0 := float(reply.row0) * cell
	var from := Vector2(float(reply.from.x), float(reply.from.y))
	var radius := float(reply.radiusM)
	var heights := PackedFloat32Array()
	heights.resize((cols + 1) * (rows + 1))
	for r in rows + 1:
		for c in cols + 1:
			heights[r * (cols + 1) + c] = map.terrain.height_at(x0 + c * cell, y0 + r * cell) + 0.6
	var verts := PackedVector3Array()
	var colors := PackedColorArray()
	for r in rows:
		for c in cols:
			var value := cells[r * cols + c]
			if value >= 2:
				continue
			var cx := x0 + (c + 0.5) * cell
			var cy := y0 + (r + 0.5) * cell
			if from.distance_to(Vector2(cx, cy)) > radius:
				continue
			var color := Color(float(value), 0, 0)
			var a := Vector3(x0 + c * cell, heights[r * (cols + 1) + c], y0 + r * cell)
			var b := Vector3(a.x + cell, heights[r * (cols + 1) + c + 1], a.z)
			var d := Vector3(a.x, heights[(r + 1) * (cols + 1) + c], a.z + cell)
			var e := Vector3(a.x + cell, heights[(r + 1) * (cols + 1) + c + 1], a.z + cell)
			verts.append_array([a, b, e, a, e, d])
			for i in 6:
				colors.append(color)
	var mesh := ArrayMesh.new()
	if verts.is_empty():
		return mesh
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_COLOR] = colors
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _weapon_reach(unit: Dictionary) -> float:
	var reach := 0.0
	for weapon: Dictionary in unit.get("profile", {}).get("weapons", []):
		reach = maxf(reach, float(weapon.rangeM))
	return reach


# --- lines: planned routes, front, weapon reach, line of sight -------------------------------------------------------

func _build_lines() -> void:
	ring_labels = Node3D.new()
	add_child(ring_labels)
	bodies_root = Node3D.new()
	bodies_root.name = "Fallen"
	add_child(bodies_root)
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


func _draw_lines() -> void:
	lines.clear_surfaces()
	var segments: Array = []
	if session.kind == "single":
		var drawn := {}
		var own := _own_selected()
		for id: String in own:
			var key := ",".join(PackedStringArray(units[id].data.get("route", [])))
			if units[id].get("back", 0.0) == 0.0 and not drawn.has(key):
				drawn[key] = true
				_dash_route(id, segments)
			_dash_queue(id, segments)
			var fpath: Array = units[id].data.get("freePath", [])
			if not fpath.is_empty():
				var col_fp := Color("#f5c259") if units[id].data.get("reversing", false) else Color("#8cd8ff")
				var prev_fp: Vector3 = units[id].view.global_position + Vector3.UP * 0.45
				for wp: Dictionary in fpath:
					var next_fp := _ground(float(wp.x), float(wp.y), 0.45)
					segments.append([prev_fp, next_fp, col_fp])
					prev_fp = next_fp
			var ft_val: Variant = units[id].data.get("focusTarget")
			var ft_id: String = ft_val if ft_val is String else ""
			if not ft_id.is_empty() and units.has(ft_id):
				var atk_col := Color("#ff4c42")
				var from_a: Vector3 = units[id].view.global_position + Vector3.UP * (0.0 if units[id].data.get("kind") == "air" else 1.4)
				var to_a: Vector3 = units[ft_id].view.global_position + Vector3.UP * (0.0 if units[ft_id].data.get("kind") == "air" else 1.4)
				segments.append([from_a, to_a, atk_col])
				var r_t := 4.5
				segments.append([to_a + Vector3(-r_t, 0.2, 0.0), to_a + Vector3(0.0, 0.2, -r_t), atk_col])
				segments.append([to_a + Vector3(0.0, 0.2, -r_t), to_a + Vector3(r_t, 0.2, 0.0), atk_col])
				segments.append([to_a + Vector3(r_t, 0.2, 0.0), to_a + Vector3(0.0, 0.2, r_t), atk_col])
				segments.append([to_a + Vector3(0.0, 0.2, r_t), to_a + Vector3(-r_t, 0.2, 0.0), atk_col])
		_draw_reach(own, segments)
		if dragging_front and press_ground != Vector3.INF:
			var end := _ground_under(_mouse())
			if end != Vector3.INF:
				_arrow(press_ground, end, Color("#f6f1e0"), segments)
		if not sight.is_empty():
			segments.append([sight.from, sight.to, Color("#7fd16a") if sight.visible else Color("#e0533d")])
		var lz_col := Color("#5ae87b")
		for lid: String in landing_markers.keys():
			if not units.has(lid):
				landing_markers.erase(lid)
				continue
			var lz: Vector3 = landing_markers[lid]
			var from_h: Vector3 = units[lid].view.global_position
			segments.append([from_h, lz, lz_col])
			var r := 7.0
			for s in 16:
				var a0 := TAU * float(s) / 16.0
				var a1 := TAU * float(s + 1) / 16.0
				var p0 := Vector3(lz.x + cos(a0) * r, map.terrain.height_at(lz.x + cos(a0) * r, lz.z + sin(a0) * r) + 0.35, lz.z + sin(a0) * r)
				var p1 := Vector3(lz.x + cos(a1) * r, map.terrain.height_at(lz.x + cos(a1) * r, lz.z + sin(a1) * r) + 0.35, lz.z + sin(a1) * r)
				segments.append([p0, p1, lz_col])
			segments.append([lz + Vector3(-4.0, 0.0, 0.0), lz + Vector3(4.0, 0.0, 0.0), lz_col])
			segments.append([lz + Vector3(0.0, 0.0, -4.0), lz + Vector3(0.0, 0.0, 4.0), lz_col])
	# CoH3-style ground sector rings: outer territory boundary + inner radial capture arc.
	for site_id: String in sector_states:
		var st: Dictionary = sector_states[site_id]
		var sx: float = st.x
		var sy: float = st.y
		var owner_s: String = st.owner
		var prog: int = st.progress
		var contested_s: bool = st.contested
		var base_col := Color("#4a86e8", 0.72) if owner_s == "US" else (Color("#de4b3c", 0.72) if owner_s == "VDV" else Color(0.85, 0.86, 0.88, 0.55))
		if contested_s:
			base_col = Color("#ffbe3b", 0.9)
		var ring_r := 28.0
		var segs := 32
		for k in segs:
			if k % 2 == 1 and owner_s.is_empty():
				continue
			var a0 := TAU * float(k) / float(segs)
			var a1 := TAU * float(k + 1) / float(segs)
			var p0 := Vector3(sx + cos(a0) * ring_r, map.terrain.height_at(sx + cos(a0) * ring_r, sy + sin(a0) * ring_r) + 0.35, sy + sin(a0) * ring_r)
			var p1 := Vector3(sx + cos(a1) * ring_r, map.terrain.height_at(sx + cos(a1) * ring_r, sy + sin(a1) * ring_r) + 0.35, sy + sin(a1) * ring_r)
			segments.append([p0, p1, base_col])
		if prog != 0:
			var arc_col := Color("#5aa2ff", 0.95) if prog > 0 else Color("#ff5b4d", 0.95)
			var arc_r := 24.5
			var arc_steps := maxi(1, int(round(32.0 * absf(float(prog)) / 100.0)))
			for k in arc_steps:
				var a0 := -PI * 0.5 + TAU * float(k) / 32.0
				var a1 := -PI * 0.5 + TAU * float(k + 1) / 32.0
				var p0 := Vector3(sx + cos(a0) * arc_r, map.terrain.height_at(sx + cos(a0) * arc_r, sy + sin(a0) * arc_r) + 0.42, sy + sin(a0) * arc_r)
				var p1 := Vector3(sx + cos(a1) * arc_r, map.terrain.height_at(sx + cos(a1) * arc_r, sy + sin(a1) * arc_r) + 0.42, sy + sin(a1) * arc_r)
				segments.append([p0, p1, arc_col])
	if segments.is_empty():
		return
	lines.surface_begin(Mesh.PRIMITIVE_LINES)
	for segment: Array in segments:
		lines.surface_set_color(segment[2])
		lines.surface_add_vertex(segment[0])
		lines.surface_set_color(segment[2])
		lines.surface_add_vertex(segment[1])
	lines.surface_end()


## Like WARNO: every weapon of the selected units has its ring, named with its range on the far side of the ring; the
## dim ring is how far the unit sees. With V held, distance rings (100 m to 2 km) around the unit that looks.
func _draw_reach(own: Array, segments: Array) -> void:
	var used := 0
	var forward: Vector3 = -map.camera.global_basis.z
	var far_side := Vector3(forward.x, 0, forward.z).normalized()
	var drawn := {}
	for id: String in own:
		var unit: Dictionary = units[id].data
		var at: Vector3 = units[id].view.global_position
		var cell := "%d|%d|%s" % [int(at.x / 60.0), int(at.z / 60.0), unit.type]
		if drawn.has(cell) or drawn.size() >= 3:
			continue
		drawn[cell] = true
		var by_range := {}
		for weapon: Dictionary in unit.profile.get("weapons", []):
			var key := int(weapon.rangeM)
			by_range[key] = by_range.get(key, []) + [str(weapon.get("label", weapon.action))]
		var ranges: Array = by_range.keys()
		ranges.sort()
		for i in ranges.size():
			var radius := float(ranges[i])
			_circle(at, radius, Color(SIDE_COLOR[session.side], 0.6), segments, 160, true)
			used = _ring_label(used, at + far_side.rotated(Vector3.UP, 0.12 * i) * radius,
				"%s: %d m" % [" / ".join(PackedStringArray(by_range[ranges[i]])), int(radius)], Color(SIDE_COLOR[session.side]).lightened(0.45))
		var vision := float(unit.profile.get("visionM", 0))
		if vision > 0.0:
			_circle(at, vision, Color(1, 1, 1, 0.28), segments, 160, true)
			used = _ring_label(used, at - far_side.rotated(Vector3.UP, 0.5) * vision, "wzrok: %d m" % int(vision), Color(1, 1, 1, 0.75))
	if not sight.is_empty():
		for distance: float in [100.0, 500.0, 1000.0, 1500.0, 2000.0]:
			_circle(sight.from, distance, Color(1, 1, 1, 0.35), segments, 128, true)
			used = _ring_label(used, sight.from + far_side.rotated(Vector3.UP, -0.45) * distance, "%d m" % int(distance), Color(1, 1, 1, 0.8))
	for i in range(used, ring_labels.get_child_count()):
		ring_labels.get_child(i).visible = false


func _ring_label(index: int, at: Vector3, text: String, color: Color) -> int:
	var label: Label3D
	if index < ring_labels.get_child_count():
		label = ring_labels.get_child(index)
	else:
		label = Label3D.new()
		label.fixed_size = true
		label.pixel_size = 0.0007
		label.font_size = 26
		label.outline_size = 8
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = true
		ring_labels.add_child(label)
	label.visible = true
	label.text = text
	label.modulate = color
	label.position = Vector3(at.x, map.terrain.height_at(at.x, at.z) + 3.0, at.z)
	return index + 1


func _circle(centre: Vector3, radius: float, color: Color, segments: Array, count := 12, on_ground := false) -> void:
	for k in count:
		var a0 := TAU * k / count
		var a1 := TAU * (k + 1) / count
		var p0 := centre + Vector3(cos(a0), 0, sin(a0)) * radius
		var p1 := centre + Vector3(cos(a1), 0, sin(a1)) * radius
		if on_ground:
			p0.y = map.terrain.height_at(p0.x, p0.z) + 1.0
			p1.y = map.terrain.height_at(p1.x, p1.z) + 1.0
		segments.append([p0, p1, color])


func _arrow(from: Vector3, to: Vector3, color: Color, segments: Array) -> void:
	var lift := Vector3.UP * 0.8
	var flat := Vector3(to.x - from.x, 0, to.z - from.z)
	if flat.length() < 1.0:
		return
	var tip := from + flat.normalized() * clampf(flat.length(), 8.0, 40.0)
	tip.y = map.terrain.height_at(tip.x, tip.z)
	segments.append([from + lift, tip + lift, color])
	var back := -flat.normalized() * 4.0
	var side := Vector3(-flat.normalized().z, 0, flat.normalized().x) * 2.5
	segments.append([tip + lift, tip + back + side + lift, color])
	segments.append([tip + lift, tip + back - side + lift, color])


func _dashes(points: PackedVector3Array, color: Color, segments: Array) -> void:
	var lift := Vector3.UP * 0.6
	var carry := 0.0
	var drawing := true
	for i in range(1, points.size()):
		var a := points[i - 1]
		var b := points[i]
		var length := a.distance_to(b)
		if length < 0.001:
			continue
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
	if not points.is_empty():
		_circle(points[points.size() - 1] + lift, 3.0, color, segments)


## The selected unit's planned route as a thin dashed line along the road axes, ending at its destination.
func _dash_route(id: String, segments: Array) -> void:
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
	_dashes(points, color, segments)


## Queued legs after the current one, dimmer, each from where the previous ends.
func _dash_queue(id: String, segments: Array) -> void:
	var queue: Array = queues.get(id, [])
	if queue.is_empty():
		return
	var entry: Dictionary = units[id]
	var route: Array = entry.data.get("route", [])
	var at: String = route[route.size() - 1] if not route.is_empty() else str(entry.data.get("site", ""))
	var vehicle: bool = entry.data.kind == "vehicle"
	var color := Color("#ffe08a", 0.5) if entry.view.squad != null else Color("#f6f1e0", 0.5)
	for leg: Dictionary in queue:
		if leg.kind != "move" or at.is_empty():
			continue
		var path := _plan_path(at, leg.site, vehicle, leg.fastest)
		if path.size() >= 2:
			_dashes(routes.path_points(path, 0.0), color, segments)
		at = leg.site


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


## `--selftest`: the I3e orders through the same functions the mouse and keys call; prints CHECK lines, then quits.
func _selftest() -> void:
	var failures: Array = []   # lambdas capture by value: count through a shared array
	var check := func(label: String, ok: bool) -> void:
		print(("CHECK ok   " if ok else "CHECK FAIL ") + label)
		if not ok:
			failures.append(label)
	var squads: Array = view.observe.ownUnits.filter(func(u): return u.kind == "infantry" and u.phase == "stationary")
	var truck: Array = view.observe.ownUnits.filter(func(u): return int(u.profile.passengerCap) > 0 and u.kind == "vehicle" and u.phase == "stationary")
	check.call("start: a squad and a truck at home", not squads.is_empty() and not truck.is_empty())
	var a: String = squads[0].id
	var b: String = squads[1].id
	# Own smoke: C then LPM. The truck has none; a rifle squad throws a grenade.
	_select([truck[0].id])
	check.call("C: a truck carries no smoke", _smokers().is_empty())
	var rifle: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.type.ends_with("_rifle") and units[id].data.phase == "stationary")
	_select(rifle.slice(0, 1))
	var clouds_before: int = view.observe.smokeClouds.size()
	_unit_smoke_at(_ground(units[rifle[0]].data.x + 100.0, units[rifle[0]].data.y, 0.0))
	check.call("C + LPM: grenade thrown, one left", view.observe.smokeClouds.size() == clouds_before + 1 and units[rifle[0]].data.smokeLeft == 1)
	# Artillery smoke (Shift + C): only a command or observer unit calls it.
	check.call("Shift+C: a rifle squad cannot call artillery", _callers().is_empty())
	var command: Array = units.keys().filter(func(id): return units[id].data.side == session.side and units[id].data.profile.canCommand)
	_select(command.slice(0, 1))
	var before := _smoke_available()
	_barrage_at(_ground(sites["wp-west-lz"].x, sites["wp-west-lz"].y, 0.0))
	check.call("Shift+C + LPM by command: artillery smoke (%d -> %d)" % [before, _smoke_available()], before > 0 and _smoke_available() == before - 1)
	# Groups.
	_select([a, b])
	_group(1, true)
	_select([])
	_group(1, false)
	check.call("Ctrl+1 / 1: group restored", selected == [a, b])
	# Queue: PPM to one site, Shift+PPM to a second; the second leg waits, then runs.
	var first: Dictionary = sites["wp-west-lz"]
	var second: Dictionary = sites[session.side + ":HOME"]   # behind the own lines: the queue, not a firefight, is tested
	_select([a])
	_command_move(_ground(first.x, first.y, 0.0), Vector2.ZERO, false)
	_command_move(_ground(second.x, second.y, 0.0), Vector2.ZERO, true)
	check.call("Shift+PPM: second leg queued", queues.get(a, []).size() == 1)
	var reached_first := false
	for i in 200:
		var waiting: bool = queues.has(a)
		_advance(1)
		if waiting and not queues.has(a) and units.has(a):
			# The queue moved on in this step: the unit stood at the first site and set out from there.
			reached_first = units[a].data.get("route", []).front() == "wp-west-lz"
		if units.has(a) and units[a].data.get("site") == second.id and units[a].data.phase == "stationary":
			break
	check.call("queue: first leg reached", reached_first)
	check.call("queue: second leg reached", units.has(a) and units[a].data.get("site") == second.id)
	# Front: a drag at the site turns the squad's slot.
	_command_move(_ground(second.x + 10.0, second.y, 0.0), Vector2(0, -1), false)
	check.call("drag PPM at the site: slot faces the drag", slots.has(a) and slots[a].facing == Vector2(0, -1))
	# I3f: the simulation keeps the squad exactly at its chosen place; moving within the site is a walk there.
	for i in 6:
		_advance(1)
	var at_spot: bool = units.has(a) and slots.has(a) and Vector2(units[a].data.x, units[a].data.y).distance_to(slots[a].point) < 1.5
	check.call("I3f: the simulation has the squad at its spot %s" % [Vector2(units[a].data.x, units[a].data.y)], at_spot)
	# Sight zones (squad b at home, clear of any smoke the AI may have laid on the village), then fire discipline.
	_select([b])
	zones_forced = "unit"
	_update_zones(1.0)
	zones_forced = ""
	_select([a])
	var counts := [0, 0, 0]
	if zones_info.has("cells"):
		for value in Marshalls.base64_to_raw(zones_info.cells):
			counts[value] += 1
	check.call("V: sight zones from the simulation %s" % [counts], zones_info.get("ok", false) and counts[0] > 0 and counts[2] > 0)
	_cycle_fire()
	check.call("G: fire discipline free -> return", units[a].data.get("fireMode") == "return")
	_cycle_fire()
	_cycle_fire()
	check.call("G: back to free fire", units[a].data.get("fireMode") == "free")
	# I5: stance (X), movement (H), on the move (J), each a square in the grid; the simulation takes the setting.
	_select([a])
	_cycle_setting("stance")
	_cycle_setting("move")
	_cycle_setting("fire_move")
	var set_a: Dictionary = units[a].data
	check.call("X / H / J: prone, hunt, fire on the move", set_a.get("stance") == "prone" and set_a.get("moveMode") == "hunt" and set_a.get("fireMove") == "fire")
	var grid := _ability_slots()
	check.call("grid: fire, stance, movement, on the move first", grid.size() >= 6 and grid.slice(0, 4).map(func(q): return q.code) == ["cycle:fire", "cycle:stance", "cycle:move", "cycle:fire_move"])
	_cycle_setting("stance")
	_cycle_setting("stance")
	_cycle_setting("move")
	_cycle_setting("fire_move")
	# The orders panel and the minimap give the same orders as the keys and the ground.
	_on_ability("tool:fast_move")
	check.call("panel: fast march waits for its place", tool == "fast_move" and grid.all(func(q): return q.group in ["move", "fight", "special"]))
	tool = ""
	var spot := Vector2(sites["wp-pass-village"].x, sites["wp-pass-village"].y)
	hud.minimap.size = hud.minimap.custom_minimum_size
	check.call("minimap: a place on it and back", hud.minimap.to_world(hud.minimap.to_picture(spot)).distance_to(spot) < 1.0)
	hud.minimap.looked.emit(spot)
	check.call("minimap LPM: the camera looks there", Vector2(map.focus.x, map.focus.z).distance_to(spot) < 1.0)
	hud.minimap.ordered.emit(spot, false)
	check.call("minimap PPM: the selected unit goes there", units[a].data.get("route", []).back() == "wp-pass-village")
	# Redirect on the road, then retreat from the middle of the road.
	_command_move(_ground(first.x, first.y, 0.0), Vector2.ZERO, false)
	_advance(3)
	var moving: bool = units.has(a) and units[a].data.phase == "moving"
	_command_move(_ground(sites["wp-pass-village"].x, sites["wp-pass-village"].y, 0.0), Vector2.ZERO, false)
	check.call("PPM while moving: redirected", moving and units.has(a) and units[a].data.get("route", []).back() == "wp-pass-village")
	_retreat()
	check.call("R: route ends at home", units.has(a) and units[a].data.get("route", []).back() == session.side + ":HOME")
	# Board: PPM with a squad on a truck at home, then U.
	_select([b])
	var carrier: Dictionary = units[truck[0].id].data
	_command_board(carrier)
	for _step in 60:
		if pending_boarding.is_empty():
			break
		_tick_boarding(0.5)
	_advance(1)
	var aboard: bool = not units.has(b) or units[b].data.phase == "aboard"
	var passengers: Array = view.observe.ownUnits.filter(func(u): return u.id == carrier.id)[0].get("passengers", [])
	check.call("PPM on transport: boarded", aboard and passengers.has(b))
	_select([carrier.id])
	_unload()
	check.call("U: unloaded", view.observe.ownUnits.filter(func(u): return u.id == b)[0].phase == "stationary")
	# Double click: every own unit of the type on screen.
	_frame_camera()
	_select_type(units[b].data.type)
	check.call("double click: same type selected (%d)" % selected.size(), not selected.is_empty() and selected.all(func(id): return units[id].data.type == units[b].data.type))
	print("SELFTEST %s (%d failures)" % ["PASS" if failures.is_empty() else "FAIL", failures.size()])
	get_tree().quit(0 if failures.is_empty() else 1)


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
		print("GHOST visible=", ghost.visible, " children=", ghost.get_child_count(), " hover=", hover)
		for child in ghost.get_children():
			print("  marker ", child.global_position)
	get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit()


## `--i4-check` (any kind; ai_vs_ai shows the whole field): play until soldiers fall and vehicles burn, then the bodies
## on the map are the simulation's dead, squad by squad, and every destroyed vehicle in the picture is a wreck.
func _i4_check() -> void:
	var failures: Array = []
	var check := func(label: String, ok: bool) -> void:
		print(("CHECK ok   " if ok else "CHECK FAIL ") + label)
		if not ok:
			failures.append(label)
	for i in 400:
		if (corpses >= 6 and not wrecks.is_empty()) or finished:
			break
		_place_units(1.0)
		_advance(3)
	print("  I4: second %d, finished %s, fallen %s" % [int(view.frame.second if view.frame != null else 0), finished, view.get("fallen", {})])
	var bodies := bodies_root.get_children().filter(func(n): return n.get_meta("fallen", "") == "death").size()
	check.call("I4: soldiers died on the map (%d bodies)" % bodies, corpses > 0 and bodies == corpses)
	var parity := true
	for id: String in units:
		var squad: SquadController = units[id].view.squad
		if squad == null:
			continue
		var down := squad.alive_mask.count(false)
		var listed: int = view.get("fallen", {}).get(id, []).size()
		if down != listed:
			parity = false
			print("  %s: %d down on the map, %d in the simulation" % [id, down, listed])
	check.call("I4: every squad on the map is missing exactly its casualties", parity)
	check.call("I4: destroyed vehicles stay as wrecks (%d)" % wrecks.size(), wrecks.all(func(w): return is_instance_valid(w) and w.wrecked))
	print("I4CHECK %s (%d failures)" % ["PASS" if failures.is_empty() else "FAIL", failures.size()])
	get_tree().quit(0 if failures.is_empty() else 1)
