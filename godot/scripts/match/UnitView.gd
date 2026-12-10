extends Node3D
## One simulated unit on the map (integration stage I3): its real model (squad scene or vehicle GLB), the screen-size
## icon and name above it, the selection ring. Match feeds it a pose per frame; the simulation decides where it is.

const SQUADS := "res://godot/scenes/squads/"
const SYMBOL := preload("res://godot/scripts/match/MilSymbol.gd")
const SYMBOL_FADE_FROM_M := 90.0    # closer than this the symbol is gone (the models speak)
const SYMBOL_FADE_TO_M := 320.0     # from here on the full symbol
const SYMBOL_GROW_TO_M := 1400.0    # far away it grows to 125%
const SYMBOL_PIXEL := 0.00026   # on-screen size of the NATO symbol (fixed size, ~42 px tall)
const SIDE_COLOR := {"US": Color("#4a86e8"), "VDV": Color("#de4b3c")}
const NAME_RANGE_M := 650.0
const FLIGHT_HEIGHT_M := 45.0
const RUN_SPEED_MPS := 2.4
const COLUMN_SPACING_M := 2.2

var unit: Dictionary
var kind := "infantry"
var model: Node3D
var squad: SquadController
var footprint := Vector2(2.0, 4.0)
var ring: MeshInstance3D
var icon: Sprite3D
var caption: Label3D
var terrain: RefCounted
var heading := Vector3.FORWARD
var gait := ""
var game_speed := 1.0
# I4: what the model is doing (vehicles and aircraft: one AnimationPlayer, one clip at a time).
var player: AnimationPlayer
var clip := ""
var busy_until := 0.0          # a one-shot clip (fire, hit) plays to here before the loop comes back
var member_busy: Dictionary = {}   # squad member -> time his shot or reload ends
var bodies: Node3D             # where the fallen stay when the squad moves on or leaves the picture
var wrecked := false
var damaged := false
var halted := true
var smoke: CPUParticles3D

const LOOPING := ["drive", "fly_forward", "damaged_flight", "track_cycle_l", "track_cycle_r", "idle", "walk", "run"]
const CASUALTY_LIE_S := 14.0   # a wounded soldier lies this long (seconds of game time) before he is carried off


func setup(data: Dictionary, entry: Dictionary, land: RefCounted, hostile := false) -> void:
	unit = data
	terrain = land
	kind = data.get("kind", "infantry")
	name = String(data.id).replace(":", "_")
	if entry.get("assetCategory") == "character" and ResourceLoader.exists(SQUADS + entry.id + ".tscn"):
		squad = load(SQUADS + entry.id + ".tscn").instantiate()
		model = squad
	elif entry.has("glb") and ResourceLoader.exists("res://" + entry.glb):
		model = (load("res://" + entry.glb) as PackedScene).instantiate()
	if model != null:
		model.name = "Model"
		add_child(model)
		if squad == null:
			var box := _bounds(model)
			footprint = Vector2(box.size.x, box.size.z)
			player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if player != null:
				for name_: String in LOOPING:
					if player.has_animation(name_):
						player.get_animation(name_).loop_mode = Animation.LOOP_LINEAR
	var radius := maxf(footprint.length() * 0.6, 3.0) if squad == null else 3.4
	ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = radius
	torus.outer_radius = radius + 0.25
	torus.rings = 48
	ring.mesh = torus
	ring.visible = false
	var ring_material := StandardMaterial3D.new()
	ring_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring_material.albedo_color = Color("#ffe08a")
	ring_material.no_depth_test = true
	ring.material_override = ring_material
	add_child(ring)
	# NATO symbol above the unit: own side a rectangle, the enemy a diamond (APP-6).
	icon = Sprite3D.new()
	icon.texture = SYMBOL.texture(data.type, data.side, hostile)
	icon.fixed_size = true
	icon.pixel_size = SYMBOL_PIXEL
	icon.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	icon.no_depth_test = true
	icon.render_priority = 3
	icon.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	icon.position.y = 6.0 if kind in ["infantry", "team"] else 9.0
	icon.offset = Vector2(0, 80)
	add_child(icon)
	caption = _label(entry.get("label", data.type), 24, 0.0008)
	caption.offset = Vector2(0, 82)
	caption.visibility_range_end = NAME_RANGE_M
	caption.modulate = SIDE_COLOR.get(data.side, Color.WHITE).lightened(0.6)
	caption.visible = false


func _label(text: String, size: int, pixel: float) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.fixed_size = true
	label.pixel_size = pixel
	label.font_size = size
	label.outline_size = 9
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.position.y = 6.0 if kind in ["infantry", "team"] else 9.0
	add_child(label)
	return label


var selected := false


func set_selected(on: bool) -> void:
	ring.visible = on
	selected = on


## The symbol is for the tactical picture from afar: close to the camera it shrinks and fades so the models and the
## ground stay readable (as Wargame/WARNO and Supreme Commander swap models and icons with the zoom). A selected or
## hovered unit keeps a small, clear symbol. Far away it grows a little so it stays readable.
func update_symbol(camera_distance: float, hovered: bool) -> void:
	var near := smoothstep(SYMBOL_FADE_FROM_M, SYMBOL_FADE_TO_M, camera_distance)
	var far := smoothstep(SYMBOL_FADE_TO_M, SYMBOL_GROW_TO_M, camera_distance)
	var scale := lerpf(0.5, 1.0, near) * lerpf(1.0, 1.25, far)
	var alpha := near
	if selected or hovered:
		scale = maxf(scale, 0.7)
		alpha = maxf(alpha, 0.9)
	icon.pixel_size = SYMBOL_PIXEL * scale * (1.12 if selected else 1.0)
	var tint := Color(1.25, 1.2, 0.85) if selected else Color.WHITE
	tint.a = alpha
	icon.modulate = tint
	icon.visible = alpha > 0.02


## The name shows only for the unit under the cursor or a single selected unit, so columns do not stack text.
func set_caption(on: bool) -> void:
	caption.visible = on


## On the move: the unit's point on the road axis and its travel direction; `speed_mps` from the simulation.
func pose_moving(point: Vector3, direction: Vector3, speed_mps: float, flying: bool) -> void:
	var flat := Vector3(direction.x, 0.0, direction.z)
	if flat.length() > 0.01:
		heading = flat.normalized()
	position = point + (Vector3.UP * FLIGHT_HEIGHT_M if flying else Vector3.ZERO)
	halted = false
	if squad != null:
		_column()
		_gait("run" if speed_mps > RUN_SPEED_MPS else "walk")
	else:
		_orient(not flying)
		if flying:
			_loop("damaged_flight" if damaged else "fly_forward")
		else:
			_loop("drive")


## Halted: a squad stands at the given points (behind cover), a vehicle at `point` facing `facing`.
func pose_halted(point: Vector3, facing: Vector3, members: Array) -> void:
	if facing.length() > 0.01:
		heading = Vector3(facing.x, 0.0, facing.z).normalized()
	position = point
	var was_moving := not halted
	halted = true
	if squad != null:
		for i in squad.member_nodes.size():
			if not squad.alive_mask[i]:
				continue
			var member: Node3D = squad.member_nodes[i]
			var at: Vector3 = members[i] if i < members.size() else point
			member.global_position = at
			member.global_basis = Basis.looking_at(heading, Vector3.UP, true)
		_gait("idle")
	else:
		var flying: bool = kind == "air" and unit.get("phase") == "flying"
		_orient(not flying)
		if flying:
			_loop("damaged_flight" if damaged else "fly_forward")
		elif was_moving and clip in ["drive", "fly_forward", "damaged_flight"]:
			_once("landing" if kind == "air" else "brake")


func set_game_speed(speed: float) -> void:
	game_speed = speed
	if squad != null:
		for p: AnimationPlayer in squad.players:
			if p != null:
				p.speed_scale = maxf(speed, 0.0)
	elif player != null:
		player.speed_scale = maxf(speed, 0.0)


func _gait(next: String) -> void:
	if next == gait or squad == null:
		return
	gait = next
	member_busy.clear()
	if squad.has_animation(next):
		squad.play_state(next)


## A moving squad: a staggered column behind its point, every soldier on the ground.
func _column() -> void:
	var across := heading.cross(Vector3.UP)
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i]:
			continue
		var member: Node3D = squad.member_nodes[i]
		var at := global_position - heading * (i * COLUMN_SPACING_M) + across * (0.7 if i % 2 else -0.7)
		at.y = terrain.height_at(at.x, at.z)
		member.global_position = at
		member.global_basis = Basis.looking_at(heading, Vector3.UP, true)


## Vehicles follow the slope: pitch from the ground ahead and behind, roll from the ground left and right.
func _orient(on_ground: bool) -> void:
	var forward := heading
	var across := forward.cross(Vector3.UP).normalized()
	if on_ground:
		var p := global_position
		var half_l := footprint.y * 0.45
		var half_w := footprint.x * 0.45
		var front: float = terrain.height_at(p.x + forward.x * half_l, p.z + forward.z * half_l)
		var back: float = terrain.height_at(p.x - forward.x * half_l, p.z - forward.z * half_l)
		var left: float = terrain.height_at(p.x - across.x * half_w, p.z - across.z * half_w)
		var right: float = terrain.height_at(p.x + across.x * half_w, p.z + across.z * half_w)
		forward = (forward * (2.0 * half_l) + Vector3.UP * (front - back)).normalized()
		across = (across * (2.0 * half_w) + Vector3.UP * (right - left)).normalized()
		global_position.y = (front + back + left + right) * 0.25
	var up := across.cross(forward).normalized()
	model.global_basis = Basis(across, up, forward).orthonormalized() if model != null else Basis()


func _bounds(node: Node3D) -> AABB:
	var result := AABB()
	var first := true
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null:
			continue
		var local := (node.global_transform.affine_inverse() * mesh.global_transform) * mesh.get_aabb()
		result = local if first else result.merge(local)
		first = false
	return result


# --- I4: what the simulation did to the unit, shown on the model -----------------------------------------------------

func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


## A looping clip (drive, flight) unless a one-shot is still playing or the unit is a wreck.
func _loop(next: String) -> void:
	if player == null or wrecked or next == clip or _now() < busy_until:
		return
	if not player.has_animation(next):
		next = "fly_forward" if next == "damaged_flight" else next
		if not player.has_animation(next):
			return
	clip = next
	player.play(next, 0.25)
	player.speed_scale = maxf(game_speed, 0.0)


## A one-shot clip (fire, hit, brake, landing): plays to its end, then the loop of the moment comes back.
func _once(next: String) -> void:
	if player == null or not player.has_animation(next):
		return
	clip = next
	player.play(next, 0.1)
	player.speed_scale = maxf(game_speed, 1.0)
	busy_until = _now() + player.get_animation(next).length / maxf(game_speed, 1.0)


## The unit fired: soldiers in cover kneel and shoot (one in three reloads after), a vehicle plays its gun, an aircraft
## its cannon. Moving squads fire on the move without a pose of their own.
func shoot(salvo: int) -> void:
	if wrecked:
		return
	if squad != null:
		if not halted:
			return
		var now := _now()
		var free: Array = []
		for i in squad.member_nodes.size():
			if squad.alive_mask[i] and member_busy.get(i, 0.0) < now:
				free.append(i)
		free.shuffle()
		for k in mini(free.size(), clampi(salvo, 1, 4)):
			var i: int = free[k]
			var shot := "reload" if randf() < 0.3 else "crouch_shoot"
			if squad._play(i, shot, false):
				var player_i: AnimationPlayer = squad.players[i]
				member_busy[i] = now + player_i.get_animation(shot).length / maxf(game_speed, 1.0)
		return
	if kind == "air":
		_once("fire_rocket" if randf() < 0.25 and player != null and player.has_animation("fire_rocket") else "fire_cannon")
	else:
		_once("fire_atgm" if randf() < 0.2 and player != null and player.has_animation("fire_atgm") else "fire")


func _process(_delta: float) -> void:
	if squad == null or member_busy.is_empty():
		return
	var now := _now()
	for i: int in member_busy.keys():
		if member_busy[i] <= now:
			member_busy.erase(i)
			if squad.alive_mask[i]:
				squad._play(i, gait if gait != "" else "idle", true)


## A soldier is hit. Killed: he falls (death clip) and stays where he fell. Wounded: he flinches, goes down and is
## carried off a while later. Either way he is out of the squad's poses from now on.
func fell(member: int, how: String, instant := false) -> void:
	if squad == null or member < 0 or member >= squad.member_nodes.size() or not squad.alive_mask[member]:
		return
	var body: Node3D = squad.member_nodes[member]
	member_busy.erase(member)
	if instant:
		# Fallen before this unit came into the picture: he lies where it happened, not here.
		squad.alive_mask[member] = false
		body.visible = false
		return
	if how == "death":
		squad.kill_member(member)
		body.set_meta("fallen", "death")
	else:
		squad.alive_mask[member] = false
		var p: AnimationPlayer = squad.players[member]
		if p != null and p.has_animation("hit_react"):
			p.play("hit_react", 0.05)
			if p.has_animation("crouch_to_prone"):
				p.queue("crouch_to_prone")
		body.set_meta("fallen", "wound")
	if bodies != null:
		body.reparent(bodies, true)
	if how != "death":
		var tween := body.create_tween()
		tween.tween_interval(CASUALTY_LIE_S / maxf(game_speed, 1.0))
		tween.tween_property(body, "position:y", body.position.y - 1.2, 1.5)
		tween.tween_callback(body.queue_free)


## A hull hit (the hit clip) or a fault (the damage clip); badly hurt vehicles smoke from then on.
func vehicle_hit(how: String, hull_fraction: float) -> void:
	if wrecked:
		return
	_once("damage" if how == "fault" else "hit")
	if hull_fraction < 0.5 and not damaged:
		damaged = true
		smoke = _smoke_column(Color(0.22, 0.22, 0.22, 0.55), 2.5, false)


## Destroyed: the destroy clip (aircraft: they crash to the ground), the model goes dark and burns. The wreck stays on
## the map; it is no longer a unit (no symbol, no name, no ring, no orders).
func wreck() -> void:
	if wrecked:
		return
	_once("crash" if kind == "air" and player != null and player.has_animation("crash") else "destroy")
	wrecked = true
	icon.visible = false
	caption.visible = false
	ring.visible = false
	set_process(false)
	if squad != null:
		for i in squad.member_nodes.size():
			if squad.alive_mask[i]:
				fell(i, "death")
		return
	if model != null:
		var char_ := StandardMaterial3D.new()
		char_.albedo_color = Color(0.05, 0.045, 0.04, 0.7)
		char_.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			mesh.material_overlay = char_
	if kind == "air" and terrain != null:
		var ground: float = terrain.height_at(position.x, position.z)
		var fall := create_tween()
		fall.tween_property(self, "position:y", ground, 2.0).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	if smoke != null:
		smoke.queue_free()
	smoke = _smoke_column(Color(0.08, 0.08, 0.08, 0.75), 7.0, true)
	var fire := OmniLight3D.new()
	fire.light_color = Color(1.0, 0.55, 0.2)
	fire.light_energy = 2.5
	fire.omni_range = 9.0
	fire.position.y = 1.5
	add_child(fire)
	var flicker := fire.create_tween().set_loops()
	flicker.tween_property(fire, "light_energy", 1.2, 0.18)
	flicker.tween_property(fire, "light_energy", 2.8, 0.22)


## A column of smoke over the model (grey for damage, black over a burning wreck, with flames at its foot).
func _smoke_column(color: Color, size: float, flames: bool) -> CPUParticles3D:
	var column := CPUParticles3D.new()
	column.amount = 48 if flames else 20
	column.lifetime = 7.0
	column.preprocess = 3.0
	column.local_coords = false
	column.direction = Vector3.UP
	column.spread = 12.0
	column.gravity = Vector3(0.6, 0.9, 0.2)
	column.initial_velocity_min = 1.2
	column.initial_velocity_max = 2.4
	column.scale_amount_min = size * 0.6
	column.scale_amount_max = size
	var grow := Curve.new()
	grow.add_point(Vector2(0, 0.3))
	grow.add_point(Vector2(1, 1.6))
	column.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_color(0, Color(color.r, color.g, color.b, color.a))
	fade.set_color(1, Color(color.r * 1.6, color.g * 1.6, color.b * 1.6, 0.0))
	if flames:
		fade.add_point(0.0, Color(1.0, 0.55, 0.15, 0.9))
		fade.add_point(0.12, color)
	column.color_ramp = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.vertex_color_use_as_albedo = true
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	var tex := GradientTexture2D.new()
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	var soft := Gradient.new()
	soft.set_color(0, Color(1, 1, 1, 1))
	soft.set_color(1, Color(1, 1, 1, 0))
	tex.gradient = soft
	material.albedo_texture = tex
	quad.material = material
	column.mesh = quad
	column.position.y = 1.2
	add_child(column)
	return column
