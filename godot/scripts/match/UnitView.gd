extends Node3D
## One simulated unit on the map (integration stage I3): its real model (squad scene or vehicle GLB), the screen-size
## icon and name above it, the selection ring. Match feeds it a pose per frame; the simulation decides where it is.

const LoadingRamp := preload("res://godot/scripts/LoadingRamp.gd")
const CabinDoor := preload("res://godot/scripts/match/CabinDoor.gd")
const SQUADS := "res://godot/scenes/squads/"
const SYMBOL := preload("res://godot/scripts/match/MilSymbol.gd")
const SYMBOL_FADE_FROM_M := 90.0    # closer than this the symbol is gone (the models speak)
const SYMBOL_FADE_TO_M := 320.0     # from here on the full symbol
const SYMBOL_GROW_TO_M := 1400.0    # far away it grows to 125%
const SYMBOL_PIXEL := 0.00026   # on-screen size of the NATO symbol (fixed size, ~42 px tall)
const SIDE_COLOR := {"US": Color("#4a86e8"), "VDV": Color("#de4b3c")}
const NAME_RANGE_M := 650.0
const HEALTH_PIXEL := 0.0005
const FLIGHT_HEIGHT_M := 45.0
const MIN_CLEARANCE_M := 28.0
const HELI_SIDESTEP_MPS := 18.0
const INFANTRY_SHADOW_RANGE_M := 150.0
const VEHICLE_SHADOW_RANGE_M := 260.0
const INFANTRY_ANIM_RANGE_M := 280.0
const RUN_SPEED_MPS := 0.5
const SHORT_WALK_M := 2.5
const REPOS_WALK_MPS := 1.9
const REPOS_RUN_MPS := 5.5
const RIDERS_RANGE_M := 110.0
const CRAWL_MPS := 0.75
const COLUMN_SPACING_M := 2.4

var unit: Dictionary
var kind := "infantry"
var model: Node3D
var squad: SquadController
var crew: GunCrew                 # men serving a towed gun
var footprint := Vector2(2.0, 4.0)
var ring: MeshInstance3D
var icon: Sprite3D
var caption: Label3D
var terrain: RefCounted
var heading := Vector3.FORWARD
var gait := ""
var game_speed := 1.0
var initialized := false
var air_y := INF
var meshes: Array[MeshInstance3D] = []
var shadows_on := true
var anim_paused := false
var anim_rate := 1.0
var member_moving: Dictionary = {}   # member -> "walk" | "run" while closing into a halted cover slot
# I4: what the model is doing (vehicles and aircraft: one AnimationPlayer, one clip at a time).
var player: AnimationPlayer
var clip := ""
var busy_until := 0.0          # a one-shot clip (fire, hit) plays to here before the loop comes back
var member_busy: Dictionary = {}   # squad member -> time his shot or reload ends
var bodies: Node3D             # where the fallen stay when the squad moves on or leaves the picture
var wrecked := false
var damaged := false
var halted := true

# I4-3: soldiers in a fight. Facing the enemy, kneeling behind cover, in the open two of three go prone; a machine
# gun is set up lying down (or resting on the cover) whenever the team stands; magazines run dry and are changed.
var sim_second := 0.0
var aim := Vector3.INF            # where the squad's last shots went
var engaged_until := 0.0          # sim second: the squad keeps its fighting posture until then
var in_cover := false
var member_pose: Dictionary = {}  # member -> "stand" | "kneel" | "prone"
var member_rounds: Dictionary = {} # member -> bursts since his last reload
var travelled := 0.0              # metres moved (subtle natural sway)
var last_point := Vector3.INF
const ENGAGED_S := 15.0
const MAGAZINE_BURSTS := 3        # rifle: a magazine lasts about three bursts
const GRENADE_WEAPONS := ["m16a1_m203"]
const BELT_BURSTS := 6            # machine gun: a belt lasts longer

const LOOPING := ["drive", "fly_forward", "damaged_flight", "track_cycle_l", "track_cycle_r", "idle", "walk", "run"]
# What each man does beyond the baked clips (fear, cover, small habits at a halt).
var life: SquadLife
var near_camera := true
var close_camera := true             # fingers and skin twist are worth computing
var boarding_acts: Dictionary = {}   # member -> true while he climbs in or out of a transport
var settling: Array = []             # poses of the fallen until they lie still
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
		preload("res://godot/scripts/ReplicaFinish.gd").apply(model, entry.id)
		preload("res://godot/scripts/BmdFinish.gd").apply(model, entry.id)
	if model != null:
		model.name = "Model"
		add_child(model)
		meshes.clear()
		for m: Node in model.find_children("*", "MeshInstance3D", true, false):
			meshes.append(m as MeshInstance3D)
		if squad == null:
			var box := _bounds(model)
			footprint = Vector2(box.size.x, box.size.z)
			player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if player != null:
				for name_: String in LOOPING:
					if player.has_animation(name_):
						player.get_animation(name_).loop_mode = Animation.LOOP_LINEAR
				player.mixer_applied.connect(_keep_aim)
			if kind == "air":
				if entry.id in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
					# door_world_pos() directs boarding to local +X.
					var leaf := model.find_child("cabin_door_l", true, false) as Node3D
					if leaf:
						cabin_door = CabinDoor.new(leaf)
				elif LoadingRamp.SPECS.has(entry.id):
					var spec: Dictionary = LoadingRamp.SPECS[entry.id]
					loading_ramp = model.find_child(spec.node, true, false) as Node3D
					ramp_open_angle = spec.open
					ramp_reach = spec.reach
				rotor_rear = model.find_child("rotor_rear", true, false) as Node3D
				var main_name := "rotor_front" if rotor_rear else "rotor_main"
				rotor_main = model.find_child(main_name, true, false) as Node3D
				rotor_tail = model.find_child("rotor_tail", true, false) as Node3D
				turret_node = model.find_child("chin_turret", true, false) as Node3D
				cradle_node = model.find_child("chin_gun", true, false) as Node3D
				muzzle_node = model.find_child("muzzle_flash", true, false) as Node3D
				engine_on = data.get("phase") == "flying"
				rotor_rpm = 1.0 if engine_on else 0.0
				heli_agl = FLIGHT_HEIGHT_M if engine_on else 0.0
				if player != null:
					player.stop()
			else:
				turret_node = model.find_child("turret", true, false) as Node3D
				cradle_node = model.find_child("gun_cradle", true, false) as Node3D
				muzzle_node = model.find_child("muzzle_flash", true, false) as Node3D
			if turret_node != null:
				turret_rest_y = turret_node.rotation.y
			if cradle_node != null:
				cradle_rest_x = cradle_node.rotation.x
			if GunCrew.serves(entry.id) and cradle_node != null:
				crew = GunCrew.new()
				add_child(crew)
				crew.setup(self, model, entry.id)
				for m: Node in crew.find_children("*", "MeshInstance3D", true, false):
					meshes.append(m as MeshInstance3D)
	if squad != null:
		life = SquadLife.new(self)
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
	# WARNO-style aiming (green) / reloading (blue) progress bar right below the unit symbol.
	status_bar = Sprite3D.new()
	status_bar.fixed_size = true
	status_bar.pixel_size = 0.00056
	status_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	status_bar.no_depth_test = true
	status_bar.render_priority = 4
	status_bar.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	status_bar.position.y = 6.0 if kind in ["infantry", "team"] else 9.0
	status_bar.offset = Vector2(0, 26)
	status_bar.visible = false
	add_child(status_bar)
	# Strength (men or hull) under the symbol, once something is lost.
	health_bar = Sprite3D.new()
	health_bar.fixed_size = true
	health_bar.pixel_size = HEALTH_PIXEL
	health_bar.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	health_bar.no_depth_test = true
	health_bar.render_priority = 4
	health_bar.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	health_bar.position.y = icon.position.y
	health_bar.visible = false
	add_child(health_bar)
	# Clear loaded-infantry / boarding badge for transports and helicopters.
	cargo_badge = _label("", 22, 0.00072)
	cargo_badge.offset = Vector2(0, 128)
	cargo_badge.modulate = Color("#6ef28a")
	cargo_badge.visible = false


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
var status_bar: Sprite3D
var health_bar: Sprite3D
var symbol_shift := Vector2.ZERO        # screen pixels the symbol gives way to its neighbours
var symbol_target := Vector2.ZERO
static var _health_tex_cache: Dictionary = {}
var cargo_badge: Label3D
var boarding_status := ""
var cabin_door: CabinDoor
var loading_ramp: Node3D
var ramp_open_angle := 0.0
var ramp_reach := 0.0
var _status_bar_key := ""
var _smooth_sim_s := 0.0
var _last_sim_s := -1.0
var _aim_visual_t := 0.0
static var _bar_tex_cache: Dictionary = {}
var rotor_main: Node3D
var rotor_tail: Node3D
var rotor_rear: Node3D
var turret_node: Node3D
var cradle_node: Node3D
var muzzle_node: Node3D
var turret_rest_y := 0.0
var cradle_rest_x := 0.0
var turret_yaw := INF              # where the aim put them last
var cradle_pitch := INF
var combat_target := Vector3.INF
var rotor_rpm := 0.0
var engine_on := false
var ground_idle_s := 0.0
var heli_alert := false

const ENGINE_SPOOL_UP_S := 3.5
const ENGINE_SPOOL_DOWN_S := 4.5
const GROUND_SHUTDOWN_DELAY_S := 7.0
const TURRET_TURN_RPS := 2.0
const CHIN_TURRET_TURN_RPS := 3.0
const CRADLE_PITCH_RPS := 1.4


func set_combat_target(target_pos: Vector3) -> void:
	combat_target = target_pos


func _active_aim() -> Vector3:
	if combat_target != Vector3.INF:
		return combat_target
	if sim_second < engaged_until and aim != Vector3.INF:
		return aim
	return Vector3.INF


func muzzle_world_pos() -> Vector3:
	if muzzle_node != null and is_instance_valid(muzzle_node):
		return muzzle_node.global_position
	var lift := 0.0 if kind == "air" else 2.2
	return global_position + Vector3.UP * lift + heading * 3.0


func start_engine() -> void:
	engine_on = true
	ground_idle_s = 0.0


func set_heli_alert(on: bool) -> void:
	heli_alert = on
	if on and kind == "air":
		engine_on = true
		ground_idle_s = 0.0


func is_rotor_ready() -> bool:
	return kind != "air" or rotor_rpm >= 0.78


func set_selected(on: bool) -> void:
	ring.visible = on
	selected = on
	if on and kind == "air":
		start_engine()


## The symbol is for the tactical picture from afar: close to the camera it shrinks and fades so the models and the
## ground stay readable (as Wargame/WARNO and Supreme Commander swap models and icons with the zoom). A selected or
## hovered unit keeps a small, clear symbol. Far away it grows a little so it stays readable.
## Also culls expensive shadow casting and distant infantry skeletal updates when far from the camera.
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
	_update_health(alpha)
	var shadow_limit := INFANTRY_SHADOW_RANGE_M if squad != null else VEHICLE_SHADOW_RANGE_M
	var want_shadows := camera_distance <= shadow_limit
	if want_shadows != shadows_on:
		shadows_on = want_shadows
		var mode := GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows_on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for m: MeshInstance3D in meshes:
			if is_instance_valid(m):
				m.cast_shadow = mode
	if squad != null:
		near_camera = camera_distance < SquadLife.RANGE_M
		close_camera = camera_distance < SquadLife.FINE_M
		var want_paused := camera_distance > INFANTRY_ANIM_RANGE_M
		if want_paused != anim_paused:
			anim_paused = want_paused
			_sync_squad_anim_speed()


func _update_health(alpha: float) -> void:
	var share := 1.0
	if int(unit.get("maxHullHp", 0)) > 0:
		share = float(unit.get("hullHp", 0)) / float(unit.maxHullHp)
	elif int(unit.get("billets", 0)) > 0:
		share = float(unit.get("assigned", 0)) / float(unit.billets)
	health_bar.visible = share < 0.995 and alpha > 0.3
	if health_bar.visible:
		health_bar.texture = _health_texture(clampi(ceili(share * 10.0), 1, 10))
		health_bar.modulate.a = alpha


static func _health_texture(tenths: int) -> ImageTexture:
	if not _health_tex_cache.has(tenths):
		var image := Image.create(62, 9, false, Image.FORMAT_RGBA8)
		image.fill(Color(0.02, 0.07, 0.09, 0.95))
		var tint := Color("#7ed957") if tenths > 6 else (Color("#ffc84a") if tenths > 3 else Color("#ff5a45"))
		image.fill_rect(Rect2i(1, 1, tenths * 6, 7), tint)
		_health_tex_cache[tenths] = ImageTexture.create_from_image(image)
	return _health_tex_cache[tenths]


## Middle of the symbol on the screen; `pixels`: screen pixels per metre at a metre from the camera
func symbol_centre(camera: Camera3D, pixels: float) -> Vector2:
	return camera.unproject_position(icon.global_position) + symbol_shift - Vector2(0.0, 80.0 * icon.pixel_size * pixels)


## Moves the symbol and everything around it by `symbol_shift` screen pixels
func place_symbol(delta: float, pixels: float) -> void:
	symbol_shift = symbol_shift.lerp(symbol_target, 1.0 - exp(-delta * 10.0))
	var shift := Vector2(symbol_shift.x, -symbol_shift.y) / pixels
	icon.offset = Vector2(0, 80) + shift / icon.pixel_size
	status_bar.offset = Vector2(0, 26) + shift / status_bar.pixel_size
	health_bar.offset = Vector2(0, 30.0 * icon.pixel_size / HEALTH_PIXEL) + shift / HEALTH_PIXEL
	caption.offset = Vector2(0, 14.0 + 145.0 * icon.pixel_size / caption.pixel_size) + shift / caption.pixel_size
	cargo_badge.offset = Vector2(0, 128) + shift / cargo_badge.pixel_size


## The name shows only for the unit under the cursor or a single selected unit, so columns do not stack text.
func set_caption(on: bool) -> void:
	caption.visible = on


var heli_agl := 0.0
var heli_vel := Vector2.ZERO
var heli_pitch := 0.0
var heli_roll := 0.0
var heli_hover_t := 0.0
const HELI_CLIMB_MPS := 12.0
const HELI_DESCENT_MPS := 9.0
const HELI_ACCEL := 22.0
const HELI_DECEL := 15.0


## Continuous WARNO-style helicopter flight controller: runs every render frame with smooth rotor spool-up,
## gentle takeoff/touchdown, acceleration/braking with flare, curved turns, and sideways tactical strafing.
func update_helicopter(sim_pos: Vector3, flying: bool, air_dest: Variant, land_after: bool, max_speed := 45.0) -> void:
	var dt := get_process_delta_time() * maxf(game_speed, 0.0)
	if not initialized:
		heli_agl = FLIGHT_HEIGHT_M if flying else 0.0
		heli_vel = Vector2.ZERO
		heli_pitch = 0.0
		heli_roll = 0.0
		var y0: float = terrain.height_at(sim_pos.x, sim_pos.z) + heli_agl
		position = Vector3(sim_pos.x, y0, sim_pos.z)
		if heli_agl > 0.15:
			_orient_heli_angles(0.0, 0.0)
		else:
			_orient(true)
		initialized = true
		return

	var cur_xz := Vector2(position.x, position.z)
	var has_dest: bool = air_dest is Dictionary and air_dest.has("x") and air_dest.has("y")
	var target_xz := Vector2(float(air_dest.x), float(air_dest.y)) if has_dest else cur_xz
	if not flying and not has_dest:
		target_xz = Vector2(sim_pos.x, sim_pos.z)
	var to_target := target_xz - cur_xz
	var dist := to_target.length()

	# Vertical target AGL: stay grounded until rotors spool up; descend only once braked over the LZ.
	var want_agl := 0.0
	if flying:
		if land_after and dist <= 6.0 and heli_vel.length() <= 4.5:
			want_agl = 0.0
		elif heli_agl < 0.5 and rotor_rpm < 0.72:
			want_agl = 0.0
		else:
			want_agl = FLIGHT_HEIGHT_M

	if dt > 0.0:
		heli_hover_t += dt
		# Smooth vertical climb and gentle touchdown.
		if heli_agl < want_agl:
			var climb := HELI_CLIMB_MPS * clampf(0.28 + (want_agl - heli_agl) / 14.0, 0.25, 1.0)
			heli_agl = minf(want_agl, heli_agl + climb * dt)
		elif heli_agl > want_agl:
			var desc := HELI_DESCENT_MPS * clampf(0.18 + (heli_agl - want_agl) / 10.0, 0.18, 1.0)
			heli_agl = maxf(want_agl, heli_agl - desc * dt)

		# Horizontal kinematics: accelerate smoothly and brake into a clean hover once above ground clearance.
		var prev_vel := heli_vel
		var want_vel := Vector2.ZERO
		if heli_agl >= 5.0 and dist > 0.35:
			var spd := maxf(max_speed, 25.0)
			var brake_spd := sqrt(2.0 * HELI_DECEL * dist)
			want_vel = to_target.normalized() * minf(spd, brake_spd)
		heli_vel = heli_vel.move_toward(want_vel, HELI_ACCEL * dt)
		cur_xz += heli_vel * dt

		# Gentle drift correction towards simulation position if fast-forwarded (4x/16x) without snapping.
		if flying and not has_dest:
			var sim_xz := Vector2(sim_pos.x, sim_pos.z)
			if cur_xz.distance_to(sim_xz) > 35.0:
				cur_xz = cur_xz.lerp(sim_xz, clampf(dt * 0.8, 0.0, 1.0))

		# Nose heading: track target when focused/firing, turn into long flights (> 240 m), strafe on short tactical hops.
		var aim_pt := _active_aim()
		if aim_pt != Vector3.INF:
			var to_aim := Vector3(aim_pt.x - cur_xz.x, 0.0, aim_pt.z - cur_xz.y)
			if to_aim.length() > 1.0:
				_turn_towards(to_aim, dt * 3.0)
		elif heli_vel.length() > 5.0 and dist > 240.0:
			_turn_towards(Vector3(heli_vel.x, 0.0, heli_vel.y), dt * 2.2)

		# Smooth physical pitch (nose down when accelerating, flare up when braking) and roll (bank into turns/strafe).
		var fwd2 := Vector2(heading.x, heading.z).normalized()
		if fwd2.length() < 0.01:
			fwd2 = Vector2(0.0, 1.0)
		var right2 := Vector2(-fwd2.y, fwd2.x)
		var accel2 := (heli_vel - prev_vel) / maxf(dt, 0.008)
		var fwd_v := heli_vel.dot(fwd2)
		var side_v := heli_vel.dot(right2)
		var fwd_a := accel2.dot(fwd2)
		var side_a := accel2.dot(right2)
		var hover_sway := sin(heli_hover_t * 1.35) * 0.014 if heli_agl > 3.0 else 0.0
		var target_pitch := clampf((fwd_v * 0.0045 + fwd_a * 0.0075), -0.22, 0.24) + hover_sway
		var target_roll := clampf((side_v * 0.0065 + side_a * 0.0085), -0.28, 0.28) + cos(heli_hover_t * 1.1) * (0.012 if heli_agl > 3.0 else 0.0)
		if heli_agl <= 1.0:
			target_pitch = 0.0
			target_roll = 0.0
		heli_pitch = lerpf(heli_pitch, target_pitch, clampf(dt * 4.5, 0.0, 1.0))
		heli_roll = lerpf(heli_roll, target_roll, clampf(dt * 4.5, 0.0, 1.0))

	# Terrain-following altitude with forward ridge lookahead when cruising.
	var ground_here: float = terrain.height_at(cur_xz.x, cur_xz.y)
	var extra_ridge := 0.0
	if want_agl > 1.0 and heli_vel.length() > 2.0:
		var max_ground := ground_here
		var dir2 := heli_vel.normalized()
		var side2 := Vector2(-dir2.y, dir2.x)
		for ahead in [18.0, 42.0, 75.0]:
			max_ground = maxf(max_ground, terrain.height_at(cur_xz.x + dir2.x * ahead, cur_xz.y + dir2.y * ahead))
		for offset in [-14.0, 14.0]:
			max_ground = maxf(max_ground, terrain.height_at(cur_xz.x + side2.x * offset, cur_xz.y + side2.y * offset))
		extra_ridge = maxf(0.0, (max_ground - ground_here) * clampf(heli_agl / FLIGHT_HEIGHT_M, 0.0, 1.0))

	position = Vector3(cur_xz.x, ground_here + heli_agl + extra_ridge, cur_xz.y)
	halted = not flying and heli_agl <= 0.15
	if heli_agl > 0.15:
		_orient_heli_angles(heli_pitch, heli_roll)
	else:
		_orient(true)


func _orient_heli_angles(pitch: float, roll: float) -> void:
	if model == null:
		return
	var forward := Vector3(heading.x, 0.0, heading.z).normalized()
	if forward.length() < 0.01:
		forward = Vector3.FORWARD
	var across := Vector3.UP.cross(forward).normalized()
	var up := (Vector3.UP - forward * pitch - across * roll).normalized()
	var right := up.cross(forward).normalized()
	var pitched_fwd := right.cross(up).normalized()
	model.global_basis = Basis(right, up, pitched_fwd).orthonormalized()


func _flight_altitude(x: float, z: float, move_dir: Vector3, want_agl := FLIGHT_HEIGHT_M) -> float:
	var ground_here: float = terrain.height_at(x, z)
	return ground_here + want_agl


func _orient_heli(move_dir: Vector3) -> void:
	_orient_heli_angles(heli_pitch, heli_roll)


const VEHICLE_REPOS_MPS := 9.0
const VEHICLE_TURN_RPS := 2.4


func _turn_towards(want: Vector3, max_angle: float) -> void:
	var target := Vector3(want.x, 0.0, want.z)
	if target.length() < 0.01:
		return
	target = target.normalized()
	var cur := Vector3(heading.x, 0.0, heading.z)
	if cur.length() < 0.01 or not initialized or max_angle <= 0.0:
		heading = target
		return
	cur = cur.normalized()
	var angle := cur.signed_angle_to(target, Vector3.UP)
	if absf(angle) <= max_angle:
		heading = target
	else:
		heading = cur.rotated(Vector3.UP, signf(angle) * max_angle).normalized()


## On the move: the unit's point on the road axis and its travel direction; `formation_mode` is "column" (fast march),
## "wedge" (normal march / hunt), or "scatter" (in combat / enemy nearby). `strafe` keeps a helicopter's nose on
## its current heading/target while translating sideways; `lift_factor` blends takeoff/landing altitude.
func pose_moving(point: Vector3, direction: Vector3, speed_mps: float, flying: bool, formation_mode := "wedge", strafe := false, lift_factor := 1.0) -> void:
	if crew != null and crew.travelling():
		crew.end_trip()
	var flat := Vector3(direction.x, 0.0, direction.z)
	var engaged := sim_second < engaged_until and aim != Vector3.INF
	var dt := get_process_delta_time() * maxf(game_speed, 0.0)
	var prev_members: Array[Vector3] = []
	if squad != null:
		prev_members.resize(squad.member_nodes.size())
		for i in squad.member_nodes.size():
			if is_instance_valid(squad.member_nodes[i]):          # a wounded man already carried off is gone
				prev_members[i] = squad.member_nodes[i].global_position
	if flying:
		if engaged:
			var to_aim := Vector3(aim.x - point.x, 0.0, aim.z - point.z)
			if to_aim.length() > 1.0:
				_turn_towards(to_aim, maxf(dt, 0.016) * 3.2)
		elif not strafe and flat.length() > 0.01:
			_turn_towards(flat, maxf(dt, 0.016) * 2.6)
		var next_x := point.x
		var next_z := point.z
		if initialized and dt > 0.0 and Vector2(position.x - point.x, position.z - point.z).length() < 160.0:
			var f := clampf(dt * 8.0, 0.0, 1.0)
			next_x = lerpf(position.x, point.x, f)
			next_z = lerpf(position.z, point.z, f)
		var want_agl := FLIGHT_HEIGHT_M
		if bool(unit.get("airLandAfter", false)) and Vector2(next_x - point.x, next_z - point.z).length() < 12.0:
			want_agl = 0.0
		var y := _flight_altitude(next_x, next_z, flat, want_agl)
		position = Vector3(next_x, y, next_z)
	else:
		if flat.length() > 0.01:
			if squad != null or not initialized:
				heading = flat.normalized()
			else:
				var face_vec := -flat if bool(unit.get("reversing", false)) else flat
				_turn_towards(face_vec, maxf(dt, 0.016) * 3.6)
		if initialized and dt > 0.0 and position.distance_to(point) < 80.0:
			var next_p := position.lerp(point, clampf(dt * (8.0 if squad != null else 12.0), 0.0, 1.0))
			next_p.y = terrain.height_at(next_p.x, next_p.z)
			position = next_p
		else:
			position = point
	var was_halted := halted
	halted = false
	if squad != null:
		if garrisoned:
			_set_garrisoned(false)
		for i in squad.member_nodes.size():
			if squad.alive_mask[i] and not squad.member_nodes[i].visible and not boarding_acts.has(i):
				squad.member_nodes[i].visible = true
		if was_halted:
			march_elapsed = 0.0
			member_started_march.clear()
		if dt > 0.0:
			march_elapsed += dt
		member_moving.clear()
		if last_point != Vector3.INF:
			travelled += Vector2(point.x - last_point.x, point.z - last_point.z).length()
		last_point = point
		var pinned: bool = int(unit.get("suppression", 0)) >= 65
		var next_gait := "walk" if (pinned or (speed_mps > 0.01 and speed_mps < RUN_SPEED_MPS)) else "run"
		anim_rate = clampf(speed_mps / 3.6, 1.0, 1.45) if next_gait == "run" else 1.0
		gait = next_gait
		_sync_squad_anim_speed()
		_formation(formation_mode, prev_members, next_gait, speed_mps)
		initialized = true
	else:
		if flying:
			_orient_heli(flat)
		else:
			_orient(true)
			_loop("drive")
		initialized = true


var garrisoned := false


func _set_garrisoned(on: bool) -> void:
	garrisoned = on
	if squad != null:
		for i in squad.member_nodes.size():
			if squad.alive_mask[i]:
				squad.member_nodes[i].visible = not on
	if icon != null:
		icon.position.y = 11.0 if on else (6.0 if kind in ["infantry", "team"] else 9.0)


## Halted: a squad stands at the given points (behind cover), a vehicle at `point` facing `facing`.
## Soldiers, ground vehicles, and helicopters already on the map move and turn smoothly to their new slots instead of snapping.
var cover_gaps: Array = []              # metres from each man's place to the wall he hides behind
var cover_ends: Array = []              # way along the wall to its near end, zero when it is far
var cover_height := 0.0
var low_from := 99                      # soldiers from this one on lie down in a fight: they are behind a crater's bank


func pose_halted(point: Vector3, facing: Vector3, members: Array, cover := false, garrison := false) -> void:
	in_cover = cover or garrison
	if crew != null and crew.travelling():
		return
	if life != null:
		life.gaps = cover_gaps
		life.ends = cover_ends
		life.cover_height = cover_height
	var was_moving := not halted
	halted = true
	var dt := get_process_delta_time() * maxf(game_speed, 0.0)
	if squad != null:
		if garrison:
			if not garrisoned:
				# Entering a building takes time: soldiers run up to the entrance and step inside one by one.
				var done := pose_boarding(point, get_process_delta_time())
				if done:
					_set_garrisoned(true)
			position = point
			initialized = true
			return
		elif garrisoned:
			_set_garrisoned(false)
		var prev_members: Array[Vector3] = []
		prev_members.resize(squad.member_nodes.size())
		for i in squad.member_nodes.size():
			if is_instance_valid(squad.member_nodes[i]):          # a wounded man already carried off is gone
				prev_members[i] = squad.member_nodes[i].global_position
		if facing.length() > 0.01:
			heading = Vector3(facing.x, 0.0, facing.z).normalized()
		if initialized and dt > 0.0 and position.distance_to(point) < 80.0:
			var next_p := position.lerp(point, clampf(dt * 8.0, 0.0, 1.0))
			next_p.y = terrain.height_at(next_p.x, next_p.z)
			position = next_p
		else:
			position = point
		last_point = Vector3.INF
		if anim_rate != 1.0:
			anim_rate = 1.0
			_sync_squad_anim_speed()
		if was_moving or gait == "":
			_gait("idle")
		var engaged := sim_second < engaged_until
		for i in squad.member_nodes.size():
			if not squad.alive_mask[i] or boarding_acts.has(i):
				continue
			var member: Node3D = squad.member_nodes[i]
			var at: Vector3 = members[i] if i < members.size() else point
			var post: Array = life.post(i) if life != null else []
			if not post.is_empty():                                # a loader's place is by the tube, a helper's by the wounded
				at = post[0]
			var now_at: Vector3 = prev_members[i]
			var diff := Vector2(at.x - now_at.x, at.z - now_at.z)
			var dist := diff.length()
			if not initialized or dist > 60.0:
				member.global_position = at
				member_moving.erase(i)
			elif dist > 0.18:
				if dt <= 0.0:
					member.global_position = now_at
					continue
				var move_clip := "run" if dist > SHORT_WALK_M else "walk"
				var step_speed := REPOS_RUN_MPS if move_clip == "run" else REPOS_WALK_MPS
				if life != null and life.act_of(i) == "crawl":
					step_speed = CRAWL_MPS
				# He gathers speed and slows down before his place instead of starting and stopping dead.
				var pace := move_toward(float(member_pace.get(i, 0.6)), step_speed, dt * STEP_ACCEL)
				pace = minf(pace, 0.5 + sqrt(2.0 * STEP_ACCEL * dist))
				member_pace[i] = pace
				var step := minf(dist, pace * dt)
				var next_xz := Vector2(now_at.x, now_at.z) + diff.normalized() * step
				member.global_position = Vector3(next_xz.x, terrain.height_at(next_xz.x, next_xz.y), next_xz.y)
				var move_dir := Vector3(diff.x, 0.0, diff.y).normalized()
				var want_b := Basis.looking_at(move_dir, Vector3.UP, true)
				_swing_round(member, want_b, 10.0, RUN_TURN_RPS, dt)
				if member_moving.get(i, "") != move_clip:
					member_moving[i] = move_clip
					member_pose[i] = "stand"
					member_busy.erase(i)
					squad._play(i, move_clip, true)
				continue
			else:
				member_pace.erase(i)
				member.global_position = member.global_position.move_toward(at, dt * 0.6) if initialized and dt > 0.0 else at
				var player_i: AnimationPlayer = squad.players[i] if i < squad.players.size() else null
				var stuck_loco := player_i != null and player_i.current_animation in ["walk", "run"]
				if member_moving.has(i) or stuck_loco:
					member_moving.erase(i)
					member_pose[i] = "stand"
					squad._play(i, "idle", true)
			var look := heading
			var aim_pt := _active_aim()
			if aim_pt != Vector3.INF:
				var to_aim := Vector3(aim_pt.x - at.x, 0.0, aim_pt.z - at.z)
				if to_aim.length() > 0.5:
					look = to_aim.normalized()
			if not post.is_empty():
				look = post[1]
			var look_b := Basis.looking_at(look, Vector3.UP, true)
			if not initialized or dt <= 0.0:
				member.global_basis = look_b
			else:
				_turn_on_the_spot(i, member, look_b, dt)
		initialized = true
		_posture()
	else:
		var flying: bool = kind == "air" and unit.get("phase") == "flying"
		if kind == "air":
			var want_agl := FLIGHT_HEIGHT_M if flying else 0.0
			var next_x := point.x
			var next_z := point.z
			if initialized and dt > 0.0:
				var diff := Vector2(point.x - position.x, point.z - position.z)
				var dist := diff.length()
				if dist > 0.3 and dist < 260.0:
					var step := minf(dist, HELI_SIDESTEP_MPS * dt)
					var next_xz := Vector2(position.x, position.z) + diff.normalized() * step
					next_x = next_xz.x
					next_z = next_xz.y
					var move_dir := Vector3(diff.x, 0.0, diff.y).normalized()
					var y := _flight_altitude(next_x, next_z, move_dir, FLIGHT_HEIGHT_M if (flying or dist > 6.0) else 0.0)
					position = Vector3(next_x, y, next_z)
					_orient_heli(move_dir)
					return
			var y_h := _flight_altitude(next_x, next_z, Vector3.ZERO, want_agl)
			position = Vector3(next_x, y_h, next_z)
			if heli_agl > 0.15:
				_orient_heli(Vector3.ZERO)
			else:
				_orient(true)
			initialized = true
			return
		elif initialized:
			var diff := Vector2(point.x - position.x, point.z - position.z)
			var dist := diff.length()
			if dist > 0.35 and dist < 120.0 and dt > 0.0:
				# Ground vehicle / tank reposition: drive and turn smoothly instead of teleporting.
				var move_dir := Vector3(diff.x, 0.0, diff.y).normalized()
				_turn_towards(move_dir, VEHICLE_TURN_RPS * dt)
				var step := minf(dist, VEHICLE_REPOS_MPS * dt)
				var next_xz := Vector2(position.x, position.z) + diff.normalized() * step
				position = Vector3(next_xz.x, terrain.height_at(next_xz.x, next_xz.y), next_xz.y)
				_orient(true)
				_loop("drive")
				return
		var aim_veh := _active_aim()
		if turret_node == null and aim_veh != Vector3.INF:
			# Non-turreted vehicle or towed gun: turn hull toward target when halted and engaged.
			var to_aim_v := Vector3(aim_veh.x - point.x, 0.0, aim_veh.z - point.z)
			if to_aim_v.length() > 1.0:
				if initialized and dt > 0.0:
					_turn_towards(to_aim_v, VEHICLE_TURN_RPS * dt)
				else:
					heading = to_aim_v.normalized()
		elif facing.length() > 0.01:
			var want_f := Vector3(facing.x, 0.0, facing.z).normalized()
			if initialized and dt > 0.0:
				_turn_towards(want_f, VEHICLE_TURN_RPS * dt)
			else:
				heading = want_f
		position = point
		_orient(true)
		if (was_moving or clip == "drive") and clip == "drive":
			_once("brake")
		initialized = true


var board_cooldown := 0.0
const BOARD_STEP_S := 0.28


## World-space boarding door: side cabin door for helicopters, rear ramp/tailgate for ground transports.
func door_world_pos() -> Vector3:
	var p: Vector3
	if loading_ramp:
		p = loading_ramp.global_position - global_basis.z * ramp_reach
	elif kind == "air":
		p = global_position + global_basis.x * 1.9 + global_basis.z * 0.4
	else:
		p = global_position - global_basis.z * (maxf(footprint.y * 0.5, 1.8) + 0.8)
	p.y = terrain.height_at(p.x, p.z)
	return p


func set_boarding_status(text: String) -> void:
	boarding_status = text


func boarding_progress() -> Vector2i:
	if squad == null:
		return Vector2i(0, 0)
	var total := 0
	var boarded := 0
	if passage != null:
		return Vector2i(passage.boarded(), passage.men.size())
	for i in squad.member_nodes.size():
		if squad.alive_mask[i]:
			total += 1
			if not squad.member_nodes[i].visible:
				boarded += 1
	return Vector2i(boarded, total)


func cancel_boarding() -> void:
	board_cooldown = 0.0
	if crew != null and crew.travelling():
		crew.end_trip()
	if passage != null and not passage.out:
		passage.finish()
		passage = null
	if squad == null:
		return
	for i in squad.member_nodes.size():
		if squad.alive_mask[i]:
			squad.member_nodes[i].visible = true


var passage: Boarding                    # men on their way into or out of a transport


## Boards man by man (near the camera); from afar the soldiers just run to the door as before.
func board_carrier(carrier: Node3D, dt: float) -> bool:
	if squad == null:
		return crew == null or not near_camera or crew.hitch(carrier, dt * maxf(game_speed, 0.0))
	halted = false
	if passage == null and near_camera and life != null and carrier.model != null:
		passage = Boarding.new(self, carrier, false)
	if passage == null or passage.out:
		return pose_boarding(carrier.door_world_pos(), dt)
	return passage.tick(dt * maxf(game_speed, 0.0))


## The squad has just been let out of `carrier`: its men come out one by one.
func leave_carrier(carrier: Node3D) -> void:
	if crew != null and carrier.model != null and TowedGun.can(carrier.unit.type, unit.type):
		var place := TowedGun.parked(carrier.model, carrier.unit.type, unit.type, terrain)
		if is_instance_valid(carrier.trailer):
			place = [carrier.trailer.axle, carrier.trailer.global_basis.z * Vector3(1, 0, 1)]
		position = place[0]
		heading = (place[1] as Vector3).normalized()
		_orient(true)
		initialized = true
		crew.unhitch(carrier)
		return
	if squad == null or life == null or carrier.model == null:
		return
	position = carrier.global_position
	for member: Node3D in squad.member_nodes:
		member.global_position = carrier.door_world_pos()
	initialized = true
	passage = Boarding.new(self, carrier, true)


var trailer: TowedGun                    # the gun hitched behind this vehicle


func show_towed(gun_type: String) -> void:
	if is_instance_valid(trailer) and trailer.type == gun_type:
		return
	if is_instance_valid(trailer):
		trailer.queue_free()
		trailer = null
	if gun_type != "" and model != null and TowedGun.can(unit.type, gun_type):
		trailer = TowedGun.new()
		add_child(trailer)
		trailer.setup(self, gun_type)


## A gunner has just climbed in: he takes his seat before the simulation knows of it.
func count_rider(squad_type: String, how_many: int) -> void:
	show_riders(settled_crews + [[squad_type, how_many]], false)


var settled_crews: Array = []
var riders: Array[Node3D] = []
var riders_key := ""


## Men sitting in the open bed of a truck: `crews` = [[squad type, how many are left], ...]. They hold one pose each and
## cost no animation.
func show_riders(crews: Array, settled := true) -> void:
	if settled:
		settled_crews = crews
	var spec := Boarding.spec_of(String(unit.type))
	if spec.way != "bed" or model == null:
		return
	var key := str(crews)
	if key == riders_key:
		return
	riders_key = key
	for man: Node3D in riders:
		if is_instance_valid(man):
			man.queue_free()
	riders.clear()
	var seat := 0
	for crew_: Array in crews:
		var path := SQUADS + String(crew_[0]) + ".tscn"
		var gunners := GunCrew.serves(crew_[0])
		if not gunners and not ResourceLoader.exists(path):
			continue
		var group: Node = GunCrew.men_of(crew_[0]) if gunners else (load(path) as PackedScene).instantiate()
		var left := int(crew_[1])
		for man: Node in group.get_children():
			if left <= 0 or seat >= int(spec.side) * 2 or not String(man.name).begins_with("Member_"):
				continue
			left -= 1
			group.remove_child(man)
			man.owner = null
			model.add_child(man)
			(man as Node3D).transform = Boarding.seat(spec, seat)
			CrewWeapon.equip(man)
			var heavy := CrewWeapon.of(man)
			if heavy != null:
				var load_: Node3D = heavy.lay_down()
				man.add_child(load_)
				load_.transform = man.transform.affine_inverse() * Transform3D(Basis.IDENTITY, Vector3(0, spec.floor, man.position.z))
			seat += 1
			for mesh: MeshInstance3D in man.find_children("*", "MeshInstance3D", true, false):
				mesh.visibility_range_end = RIDERS_RANGE_M
			var pose := SoldierPose.of(man)
			if pose != null:
				pose.unarmed = gunners
				pose.act("bench:" + String(unit.type) + Boarding.tube(man), 1.0, randf() * 7.0)
				pose.influence = 1.0
				pose.freeze()
			riders.append(man)
		group.free()


func _tick_leaving(dt: float) -> void:
	if passage == null or not passage.out:
		return
	if not is_instance_valid(passage.carrier) or passage.carrier.wrecked or passage.tick(dt):
		passage.finish()
		passage = null
		for i in squad.member_nodes.size():
			if squad.alive_mask[i]:
				squad.member_nodes[i].visible = true


## Moves each living soldier toward `door_pos` and boards them sequentially; returns true once all are aboard.
func pose_boarding(door_pos: Vector3, dt: float) -> bool:
	if squad == null:
		return true
	halted = false
	var step_dt := maxf(dt * maxf(game_speed, 0.0), 0.0)
	board_cooldown = maxf(0.0, board_cooldown - step_dt)
	var remaining := 0
	var boarded_this_tick := false
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i]:
			continue
		var member: Node3D = squad.member_nodes[i]
		if not member.visible:
			continue
		remaining += 1
		var now_at := member.global_position
		var diff := Vector2(door_pos.x - now_at.x, door_pos.z - now_at.z)
		var dist := diff.length()
		if dist <= 1.25:
			if not boarded_this_tick and board_cooldown <= 0.0:
				member.visible = false
				member_moving.erase(i)
				remaining -= 1
				boarded_this_tick = true
				board_cooldown = BOARD_STEP_S
			continue
		if step_dt > 0.0:
			var move_clip := "run" if dist > 2.2 else "walk"
			var spd := REPOS_RUN_MPS if move_clip == "run" else REPOS_WALK_MPS
			var step := minf(dist, spd * step_dt)
			var next_xz := Vector2(now_at.x, now_at.z) + diff.normalized() * step
			member.global_position = Vector3(next_xz.x, terrain.height_at(next_xz.x, next_xz.y), next_xz.y)
			var move_dir := Vector3(diff.x, 0.0, diff.y).normalized()
			var want_b := Basis.looking_at(move_dir, Vector3.UP, true)
			_swing_round(member, want_b, 10.0, RUN_TURN_RPS, step_dt)
			if member_moving.get(i, "") != move_clip:
				member_moving[i] = move_clip
				member_pose[i] = "stand"
				member_busy.erase(i)
				squad._play(i, move_clip, true)
	return remaining == 0


func _sync_squad_anim_speed() -> void:
	if squad == null:
		return
	var s := 0.0 if anim_paused else maxf(game_speed, 0.0) * anim_rate
	squad.set_anim_speed(s)


func set_game_speed(speed: float) -> void:
	game_speed = speed
	if squad != null:
		_sync_squad_anim_speed()
	elif player != null:
		player.speed_scale = maxf(speed, 0.0)


func _gait(next: String) -> void:
	if next == gait or squad == null:
		return
	gait = next
	member_busy.clear()
	member_pose.clear()
	if squad.has_animation(next):
		squad.play_state(next)


var march_elapsed := 0.0
var member_started_march: Dictionary = {}


## Moving squad formations:
## - "column"  (fast march): staggered column along the road axis
## - "wedge"   (normal march / hunt): tactical V-shaped wedge
## - "scatter" (combat / enemy nearby): wide irregular skirmish dispersion
## Soldiers step off naturally (center point man first, then wingmen with 0.16 s stagger) at realistic running speed.
func _formation(mode: String, prev_members: Array[Vector3] = [], next_gait := "run", speed_mps := 5.5) -> void:
	var across := heading.cross(Vector3.UP)
	var dt := get_process_delta_time() * maxf(game_speed, 0.0)
	var max_step := clampf(maxf(speed_mps * 1.38, REPOS_RUN_MPS), 4.5, 9.2) * dt
	var rank_i := 0
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i] or boarding_acts.has(i):
			continue
		var member: Node3D = squad.member_nodes[i]
		var sway := sin(travelled * 0.045 + i * 1.7) * 0.5
		var place: Vector3
		match mode:
			"column":
				place = global_position - heading * (rank_i * COLUMN_SPACING_M + sway * 0.4) \
					+ across * ((1.15 if rank_i % 2 else -1.15) + sway * 0.3)
			"scatter":
				var row := int(rank_i / 3)
				var lane := (rank_i % 3) - 1
				var jitter_f := sin(i * 2.3 + 0.7) * 1.8
				var jitter_s := cos(i * 1.9 + 0.4) * 1.6
				place = global_position - heading * (row * 4.5 + jitter_f) \
					+ across * (lane * 5.2 + jitter_s + sway * 0.6)
			_:  # "wedge"
				var rank := int((rank_i + 1) / 2)
				var side := -1.0 if rank_i % 2 == 1 else 1.0
				place = global_position - heading * (rank * 2.8) + across * (side * rank * 2.4 + sway * 0.4)
		var delay := float(rank_i) * 0.16
		rank_i += 1
		place.y = terrain.height_at(place.x, place.z)
		var now_at: Vector3 = prev_members[i] if i < prev_members.size() else member.global_position
		var diff2 := Vector2(place.x - now_at.x, place.z - now_at.z)
		var dist := diff2.length()
		var at: Vector3
		if not initialized or dist > 65.0:
			at = place
			member_started_march[i] = next_gait
			squad._play(i, next_gait, true)
		elif dt <= 0.0:
			at = now_at
		elif march_elapsed < delay and dist < 24.0:
			# Wait briefly for point man / front pair to step off first (natural human reaction stagger).
			at = now_at
		else:
			if member_started_march.get(i, "") != next_gait:
				member_started_march[i] = next_gait
				member_busy.erase(i)
				member_pose[i] = "stand"
				squad._play(i, next_gait, true)
			if dist <= max_step or dist < 0.05:
				at = place
			else:
				var next_xz := Vector2(now_at.x, now_at.z) + diff2.normalized() * max_step
				at = Vector3(next_xz.x, terrain.height_at(next_xz.x, next_xz.y), next_xz.y)
		at.y = terrain.height_at(at.x, at.z)
		member.global_position = at
		var move_vec := Vector3(at.x - now_at.x, 0.0, at.z - now_at.z)
		var face_dir := move_vec.normalized() if move_vec.length() > 0.04 else heading
		var want_b := Basis.looking_at(face_dir, Vector3.UP, true)
		if not initialized or dt <= 0.0:
			member.global_basis = want_b
		else:
			_swing_round(member, want_b, 9.0, RUN_TURN_RPS, dt)


const STEP_ACCEL := 7.0                 # m/s2
const RUN_TURN_RPS := 7.0
const STAND_TURN_RPS := 4.5
const TURN_STEPS := 0.55                # radians from which a standing man steps round instead of just twisting
var member_pace: Dictionary = {}        # member -> his speed while closing into a slot
var member_turning: Dictionary = {}     # member -> seconds left of a turn made with steps


## Turns a man towards `to`: softly at the end and never faster than a body can.
func _swing_round(member: Node3D, to: Basis, rate: float, limit: float, dt: float) -> void:
	var from := member.global_basis.orthonormalized()
	var angle := from.get_rotation_quaternion().angle_to(to.get_rotation_quaternion())
	if angle > 0.0001:
		member.global_basis = from.slerp(to, clampf(minf(angle * rate, limit) * dt / angle, 0.0, 1.0))


## A standing man turns with steps (the turn clips), a kneeling or lying one just swings round.
func _turn_on_the_spot(i: int, member: Node3D, look_b: Basis, dt: float) -> void:
	var from := member.global_basis.orthonormalized()
	var angle := from.z.signed_angle_to(look_b.z, Vector3.UP)
	var own: AnimationPlayer = squad.players[i] if i < squad.players.size() else null
	var rate := 8.0
	if member_turning.has(i):
		member_turning[i] -= dt
		rate = 4.0
		if member_turning[i] <= 0.0:
			member_turning.erase(i)
			if own != null and is_instance_valid(own) and own.current_animation in ["turn_left", "turn_right", ""] and member_pose.get(i, "stand") == "stand" and not member_busy.has(i):
				squad._play(i, "idle", true)
	elif absf(angle) > TURN_STEPS and near_camera and own != null and is_instance_valid(own) and own.current_animation == "idle" and not member_busy.has(i) and (life == null or life.act_of(i) in ["", "slung_stand"]):
		var clip := "turn_left" if angle > 0.0 else "turn_right"
		if own.has_animation(clip):
			member_turning[i] = own.get_animation(clip).length
			squad._play(i, clip, false)
			rate = 4.0
	_swing_round(member, look_b, rate, STAND_TURN_RPS, dt)


## Vehicles follow the slope: pitch from the ground ahead and behind, roll from the ground left and right.
func _orient(on_ground: bool) -> void:
	var forward := heading
	var across := Vector3.UP.cross(forward).normalized()
	if across.length() < 0.01:
		across = Vector3.RIGHT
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
	var up := forward.cross(across).normalized()
	var right_v := up.cross(forward).normalized()
	if model != null:
		var target_basis := Basis(right_v, up, forward).orthonormalized()
		var dt := get_process_delta_time() * maxf(game_speed, 0.0)
		model.global_basis = target_basis if (not initialized or dt <= 0.0) else model.global_basis.orthonormalized().slerp(target_basis, clampf(dt * 8.0, 0.0, 1.0))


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
## its cannon (`heavy`: its missile or rockets). Moving squads fire on the move without a pose of their own.
func shoot(salvo: int, target := Vector3.INF, heavy := false) -> Array:
	var muzzles: Array = []
	if wrecked:
		return muzzles
	if squad != null:
		aim = target
		engaged_until = sim_second + ENGAGED_S
		if not halted:
			# Firing on the move (I5): a couple of men shoot as they walk.
			var walkers: Array = []
			for i in squad.member_nodes.size():
				if squad.alive_mask[i]:
					walkers.append(i)
			walkers.shuffle()
			for k in mini(walkers.size(), 2):
				var walker: Node3D = squad.member_nodes[walkers[k]]
				muzzles.append(walker.global_position + Vector3.UP * 1.3 + walker.global_basis.z * 0.9)
			return muzzles
		if heavy and life != null and life.team != null and life.team.weapon() != null:
			life.team.fired(sim_second, float(unit.get("cooldownTotal", 0.0)))
			return [life.team.muzzle()]
		var now := _now()
		var free: Array = []
		for i in squad.member_nodes.size():
			if squad.alive_mask[i] and member_busy.get(i, 0.0) < now and not boarding_acts.has(i) and (life == null or not life.errands.has(i) and (life.team == null or not life.team.serving(i))):
				free.append(i)
		# The launcher fires the heavy shot and only that; the riflemen fire the rest.
		var launcher := _launcher() if heavy else -1
		if launcher >= 0:
			return [_fire_launcher(launcher, free.has(launcher), now)]
		var riflemen := free.filter(func(i): return not String(squad.member_nodes[i].get_meta("weapon", "")) in CrewWeapon.SHOULDER)
		if not heavy and not riflemen.is_empty():
			free = riflemen
		free.shuffle()
		if life != null:
			free.sort_custom(func(a, b): return life.readiness(a) < life.readiness(b))
		var gunners := 1 if _is_mg() else clampi(salvo + 1, 2, 4)
		while free.size() > 1 and gunners > 1 and life != null and life.readiness(free[mini(gunners, free.size()) - 1]) >= 3:
			gunners -= 1                        # those with their hands over their heads do not shoot
		for k in mini(free.size(), gunners):
			var i: int = free[k]
			var pose: String = member_pose.get(i, "stand")
			var body: Node3D = squad.member_nodes[i]
			member_rounds[i] = int(member_rounds.get(i, 0)) + 1
			var reload: bool = member_rounds[i] > (BELT_BURSTS if _is_mg() else MAGAZINE_BURSTS)
			if reload:
				member_rounds[i] = 0
			if life != null and reload and pose == "prone":
				life.reload_lying(i)
			elif life != null:
				life.fight(i, 4.0)
			var clip_i := "reload" if reload else ("prone_shoot" if pose == "prone" else "crouch_shoot")
			if pose == "prone" and (reload or not squad.has_animation("prone_shoot")):
				# Lying down there is no reload move: the soldier holds his fire for a moment.
				member_busy[i] = now + (2.5 if reload else 0.6) / maxf(game_speed, 1.0)
			elif squad._play(i, clip_i, false):
				var player_i: AnimationPlayer = squad.players[i]
				member_busy[i] = now + player_i.get_animation(clip_i).length / maxf(game_speed, 1.0)
				if pose == "stand":
					member_pose[i] = "kneel"
			if not reload:
				var lift := 0.35 if pose == "prone" else 1.1
				muzzles.append(body.global_position + Vector3.UP * lift + body.global_basis.z * 0.9)
		return muzzles
	aim = target
	engaged_until = sim_second + ENGAGED_S
	if kind == "air":
		_once("fire_rocket" if heavy and player != null and player.has_animation("fire_rocket") else "fire_cannon")
	else:
		if crew != null:
			crew.fired(sim_second, float(unit.get("cooldownTotal", 0.0)))
		_once("fire_atgm" if heavy and player != null and player.has_animation("fire_atgm") else "fire")
	muzzles.append(muzzle_world_pos())
	return muzzles


## The living man with the squad's launcher, or -1.
func _launcher() -> int:
	for weapons: Array in [CrewWeapon.SHOULDER, GRENADE_WEAPONS]:
		for i in squad.member_nodes.size():
			if squad.alive_mask[i] and not boarding_acts.has(i) and String(squad.member_nodes[i].get_meta("weapon", "")) in weapons:
				return i
	return -1


## He kneels, fires and loads the next round. Returns the muzzle.
func _fire_launcher(i: int, free: bool, now: float) -> Vector3:
	var body: Node3D = squad.member_nodes[i]
	var prone: bool = member_pose.get(i, "stand") == "prone"
	if free:
		if life != null:
			life.fight(i, 6.0)
		if squad._play(i, "prone_shoot" if prone else "crouch_shoot", false):
			var player_i: AnimationPlayer = squad.players[i]
			var busy: float = player_i.get_animation(player_i.assigned_animation).length
			if not prone:
				member_pose[i] = "kneel"
				if player_i.has_animation("reload"):
					player_i.get_animation("reload").loop_mode = Animation.LOOP_NONE
					player_i.queue("reload")
					busy += player_i.get_animation("reload").length
			member_busy[i] = now + busy / maxf(game_speed, 1.0)
	return body.global_position + Vector3.UP * (0.35 if prone else 1.1) + body.global_basis.z * 0.9


func _is_mg() -> bool:
	return String(unit.get("type", "")).ends_with("_mg")


## Each soldier takes the posture the simulation gives the squad (I5: the same posture its cover and accuracy are
## counted with): standing, crouching (kneeling) or lying; getting down or up is a move of its own.
func _posture() -> void:
	var now := _now()
	var sim: String = unit.get("posture", "stand")
	var want: String = {"prone": "prone", "crouch": "kneel"}.get(sim, "stand")
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i] or boarding_acts.has(i):
			continue
		if member_moving.has(i):
			continue
		if member_busy.get(i, 0.0) > now:
			continue
		var pose: String = member_pose.get(i, "stand")
		var own: AnimationPlayer = squad.players[i]
		var knows := func(name: String) -> bool: return own != null and own.has_animation(name)
		var wanted := "prone" if i >= low_from and sim != "stand" else want
		if life != null and (life.errands.has(i) or life.team != null and life.team.serving(i) and i != life.team.gunner):
			wanted = "stand"                    # the pose of the loader or helper does the kneeling
		if wanted == "kneel" and not knows.call("stand_to_crouch") and knows.call("prone_shoot"):
			wanted = "prone"                    # some models never learnt to kneel: better lying than standing up behind cover
		if wanted == pose:
			continue
		var change := ""
		match wanted:
			"prone":
				change = "crouch_to_prone" if knows.call("crouch_to_prone") else "prone_shoot"
			"kneel":
				change = "prone_to_stand" if pose == "prone" else "stand_to_crouch"
			"stand":
				change = "prone_to_stand" if pose == "prone" else "idle"
		member_pose[i] = wanted if not (wanted == "kneel" and pose == "prone") else "stand"
		if squad._play(i, change, change == "idle"):
			var player_i: AnimationPlayer = squad.players[i]
			# A man getting down or up is busy for the length of the move (the MG team: setting up its gun).
			member_busy[i] = now + player_i.get_animation(change).length / maxf(game_speed, 1.0) + randf() * 0.4


## A clip in progress puts every node any clip animates back to rest, the aimed turret and barrel too: they stay aimed.
func _keep_aim() -> void:
	if wrecked:
		return
	if turret_node != null and is_instance_valid(turret_node) and turret_yaw != INF:
		turret_node.rotation.y = turret_yaw
	if cradle_node != null and is_instance_valid(cradle_node) and cradle_pitch != INF:
		cradle_node.rotation.x = cradle_pitch


## Rotates vehicle `turret` / helicopter `chin_turret` around local Y and `gun_cradle` / `chin_gun` around local X
## to track the active combat target (or returns smoothly to rest pose when idle).
func _update_turret_aim(dt: float) -> void:
	if dt <= 0.0 or wrecked or (turret_node == null and cradle_node == null):
		return
	var target_pos := _active_aim()
	var has_target := target_pos != Vector3.INF
	if turret_node != null and is_instance_valid(turret_node):
		var want_yaw := turret_rest_y
		if has_target and turret_node.get_parent() is Node3D:
			var parent_n := turret_node.get_parent() as Node3D
			var local_t := parent_n.to_local(target_pos)
			var d := local_t - turret_node.position
			if Vector2(d.x, d.z).length() > 0.5:
				want_yaw = atan2(d.x, d.z)
				if kind == "air":
					want_yaw = clampf(wrapf(want_yaw, -PI, PI), -1.05, 1.05)
		var turn_spd := CHIN_TURRET_TURN_RPS if kind == "air" else TURRET_TURN_RPS
		var delta_y := wrapf(want_yaw - turret_node.rotation.y, -PI, PI)
		var max_step := turn_spd * dt
		if absf(delta_y) <= max_step:
			turret_node.rotation.y = want_yaw
		else:
			turret_node.rotation.y += signf(delta_y) * max_step
		turret_yaw = turret_node.rotation.y
	if cradle_node != null and is_instance_valid(cradle_node):
		var want_pitch := cradle_rest_x
		if has_target and cradle_node.get_parent() is Node3D:
			var parent_c := cradle_node.get_parent() as Node3D
			var local_c := parent_c.to_local(target_pos)
			var dc := local_c - cradle_node.position
			var horiz := Vector2(dc.x, dc.z).length()
			if horiz > 0.5:
				# Forward is +Z, so negative X rotation elevates barrel upward toward +Y.
				var raw_pitch := -atan2(dc.y, horiz)
				if kind == "air":
					want_pitch = clampf(raw_pitch, -0.25, 0.78)
				elif String(unit.get("type", "")).contains("zu"):
					want_pitch = clampf(raw_pitch, -1.15, 0.14)
				else:
					want_pitch = clampf(raw_pitch, -0.58, 0.16)
		var max_p := CRADLE_PITCH_RPS * dt
		if crew != null and crew.kit.has("elevation"):          # a howitzer lobs: high to fire, low to load
			want_pitch = -deg_to_rad(crew.elevation(global_position.distance_to(target_pos) if has_target else -1.0)) if has_target or crew.engaged() else cradle_rest_x
			max_p = 0.32 * dt
		var delta_p := want_pitch - cradle_node.rotation.x
		if absf(delta_p) <= max_p:
			cradle_node.rotation.x = want_pitch
		else:
			cradle_node.rotation.x += signf(delta_p) * max_p
		cradle_pitch = cradle_node.rotation.x


static func _bar_texture(mode: String, pct_step: int) -> ImageTexture:
	var key := "%s|%d" % [mode, pct_step]
	if _bar_tex_cache.has(key):
		return _bar_tex_cache[key]
	var w := 52
	var h := 9
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var border := Color(0.06, 0.08, 0.11, 0.94)
	var bg := Color(0.14, 0.17, 0.22, 0.88)
	var fill := Color("#3fa9ff") if mode == "reload" else Color("#4ce86b")
	var fill_hi := fill.lightened(0.28)
	var fill_w := int(round(float(w - 4) * clampf(float(pct_step) / 25.0, 0.0, 1.0)))
	for y in h:
		for x in w:
			if x == 0 or y == 0 or x == w - 1 or y == h - 1:
				img.set_pixel(x, y, border)
			elif x >= 2 and x < 2 + fill_w and y >= 2 and y <= h - 3:
				img.set_pixel(x, y, fill_hi if y == 2 else fill)
			else:
				img.set_pixel(x, y, bg)
	var tex := ImageTexture.create_from_image(img)
	_bar_tex_cache[key] = tex
	return tex


func _update_status_bar(dt: float) -> void:
	if cargo_badge != null and not wrecked:
		if not boarding_status.is_empty():
			cargo_badge.text = boarding_status
			cargo_badge.modulate = Color("#ffd24a")
			cargo_badge.visible = true
		else:
			var pax: Array = unit.get("passengers", [])
			if not pax.is_empty():
				cargo_badge.text = "DESANT ×%d" % pax.size()
				cargo_badge.modulate = Color("#6ef28a")
				cargo_badge.visible = true
			else:
				cargo_badge.visible = false
	if status_bar == null or wrecked:
		return
	if sim_second != _last_sim_s:
		_last_sim_s = sim_second
		_smooth_sim_s = sim_second
	elif dt > 0.0:
		_smooth_sim_s = minf(_smooth_sim_s + dt, sim_second + 1.05)
	var mode := ""
	var frac := 0.0
	var cd_until := float(unit.get("cooldownUntil", 0.0))
	var cd_total := float(unit.get("cooldownTotal", 0.0))
	var setup_val: Variant = unit.get("setupReadyAt", 0)
	var setup_until := float(setup_val) if (setup_val is float or setup_val is int) else 0.0
	var setup_total := float(unit.get("setupTotal", 0.0))
	if cd_total > 0.0 and cd_until > _smooth_sim_s:
		# Blue bar: reloading after firing (0% -> 100%).
		mode = "reload"
		frac = clampf(1.0 - (cd_until - _smooth_sim_s) / cd_total, 0.0, 1.0)
		_aim_visual_t = 0.0
	elif setup_total > 0.0 and setup_until > _smooth_sim_s:
		# Green bar: crew weapon (ATGM/Dragon/MG) setting up & aiming (0% -> 100%).
		mode = "aim"
		frac = clampf(1.0 - (setup_until - _smooth_sim_s) / setup_total, 0.0, 1.0)
	elif bool(unit.get("aiming", false)) or combat_target != Vector3.INF:
		# Green bar: actively acquiring/aiming at enemy target before firing.
		if dt > 0.0:
			_aim_visual_t = minf(1.0, _aim_visual_t + dt / 1.15)
		mode = "aim"
		frac = _aim_visual_t
	else:
		_aim_visual_t = 0.0
	if mode.is_empty():
		status_bar.visible = false
		return
	var step := clampi(int(round(frac * 25.0)), 1, 25)
	var key := "%s|%d" % [mode, step]
	if key != _status_bar_key:
		_status_bar_key = key
		status_bar.texture = _bar_texture(mode, step)
	status_bar.visible = true


func _process(delta: float) -> void:
	var dt := delta * maxf(game_speed, 0.0)
	_update_status_bar(dt)
	if cabin_door:
		cabin_door.advance(not boarding_status.is_empty(), dt)
	if kind == "air":
		var airborne: bool = unit.get("phase", "") == "flying"
		if loading_ramp:
			var opening := not airborne and not boarding_status.is_empty()
			var angle := ramp_open_angle if opening else 0.0
			loading_ramp.rotation.x = move_toward(loading_ramp.rotation.x, angle, dt * 1.6)
		if airborne or selected or heli_alert:
			engine_on = true
			ground_idle_s = 0.0
		elif dt > 0.0:
			ground_idle_s += dt
			if ground_idle_s >= GROUND_SHUTDOWN_DELAY_S:
				engine_on = false
		if dt > 0.0:
			if engine_on:
				rotor_rpm = minf(1.0, rotor_rpm + dt / ENGINE_SPOOL_UP_S)
			else:
				rotor_rpm = maxf(0.0, rotor_rpm - dt / ENGINE_SPOOL_DOWN_S)
			if rotor_rpm > 0.005:
				if rotor_main != null:
					rotor_main.rotate_y(rotor_rpm * 26.0 * dt)
				if rotor_rear != null:
					rotor_rear.rotate_y(-rotor_rpm * 26.0 * dt)
				if rotor_tail != null:
					# Keep the axis fixed in the inclined hub.
					rotor_tail.rotate_object_local(Vector3.RIGHT, rotor_rpm * 48.0 * dt)
	if squad == null:
		_update_turret_aim(dt)
		return
	for own: SoldierPose in settling.duplicate():
		if is_instance_valid(own) and own.active:
			own.advance(maxf(dt, delta))
		else:
			settling.erase(own)
	if life != null and initialized:
		_tick_leaving(dt)
		life.tick(dt, near_camera)
	_keep_step(dt)
	if member_busy.is_empty():
		return
	var now := _now()
	for i: int in member_busy.keys():
		if member_busy[i] <= now:
			member_busy.erase(i)
			if squad.alive_mask[i] and not member_moving.has(i) and halted:
				var hold: String = {"kneel": "crouch_hold", "prone": "prone_hold"}.get(member_pose.get(i, "stand"), "")
				squad._play(i, hold if hold != "" else (gait if gait != "" else "idle"), true)


## Each man's walk or run clip plays as fast as he really moves, so his feet do not slide.
var stepped_from: Array[Vector3] = []


func _keep_step(dt: float) -> void:
	if not near_camera or anim_paused or dt <= 0.0:
		stepped_from.clear()
		return
	var fresh := stepped_from.size() != squad.member_nodes.size()
	if fresh:
		stepped_from.resize(squad.member_nodes.size())
	for i in squad.member_nodes.size():
		var member: Node3D = squad.member_nodes[i]
		if not is_instance_valid(member) or not squad.alive_mask[i]:
			continue
		var at := member.global_position
		var speed := Vector2(at.x - stepped_from[i].x, at.z - stepped_from[i].z).length() / dt
		stepped_from[i] = at
		var own: AnimationPlayer = squad.players[i]
		if fresh or speed > 12.0 or own == null or not is_instance_valid(own):
			continue
		var native: float = {"walk": SoldierClips.WALK_MPS, "run": SoldierClips.RUN_MPS}.get(own.current_animation, 0.0)
		if native > 0.0 and speed > 0.2:
			own.speed_scale = lerpf(own.speed_scale, maxf(game_speed, 0.0) * clampf(speed / native, 0.7, 1.7), clampf(dt * 8.0, 0.0, 1.0))
		elif native == 0.0 and own.speed_scale != squad.base_anim_speed:
			own.speed_scale = squad.base_anim_speed


## A soldier is hit. Killed: he falls (death clip) and stays where he fell. Wounded: he flinches, goes down and is
## carried off a while later. If he carried a specialist AT/AA/MG weapon, a surviving squadmate picks it up.
func fell(member: int, how: String, instant := false) -> void:
	if crew != null:
		crew.fell(member, how, instant, bodies, CASUALTY_LIE_S / maxf(game_speed, 1.0))
		return
	if squad == null or member < 0 or member >= squad.member_nodes.size() or not squad.alive_mask[member]:
		return
	var body: Node3D = squad.member_nodes[member]
	member_busy.erase(member)
	if instant:
		# Fallen before this unit came into the picture: he lies where it happened, not here.
		squad.alive_mask[member] = false
		body.visible = false
		if squad.handover_specialist(member):
			_refresh_meshes()
		return
	if how == "death":
		if life != null and life.die(member):
			squad.alive_mask[member] = false
		else:
			squad.kill_member(member)
		body.set_meta("fallen", "death")
	elif life != null and (life.hurt(member) or life.die(member)):
		squad.alive_mask[member] = false
		body.set_meta("fallen", "wound")
	else:
		squad.alive_mask[member] = false
		var p: AnimationPlayer = squad.players[member]
		if p != null and is_instance_valid(p) and p.has_animation("hit_react"):
			p.get_animation("hit_react").loop_mode = Animation.LOOP_NONE
			p.play("hit_react", 0.05)
			if p.has_animation("crouch_to_prone"):
				p.get_animation("crouch_to_prone").loop_mode = Animation.LOOP_NONE
				p.queue("crouch_to_prone")
		else:
			# No hit_react clip (e.g. AT gunners): stop looping walk/run immediately before laying down!
			if p != null and is_instance_valid(p):
				p.stop()
			body.rotation_degrees.x = 85.0
			body.position.y = 0.14
		body.set_meta("fallen", "wound")
	if squad.handover_specialist(member):
		_refresh_meshes()
		if life != null:
			life.regroup()
	if bodies != null:
		body.reparent(bodies, true)
	if how != "death":
		if life != null:
			life.tend(body, CASUALTY_LIE_S / maxf(game_speed, 1.0) - 1.0)
		var tween := body.create_tween()
		tween.tween_interval(CASUALTY_LIE_S / maxf(game_speed, 1.0))
		tween.tween_property(body, "position:y", body.position.y - 1.2, 1.5)
		tween.tween_callback(body.queue_free)


func _refresh_meshes() -> void:
	if model == null:
		return
	meshes.clear()
	for m: Node in model.find_children("*", "MeshInstance3D", true, false):
		meshes.append(m as MeshInstance3D)


## A hull hit (the hit clip) or a fault (the damage clip); badly hurt vehicles smoke from then on (BattleFx).
func vehicle_hit(how: String, hull_fraction: float) -> void:
	if wrecked:
		return
	_once("damage" if how == "fault" else "hit")
	if hull_fraction < 0.5 and not damaged:
		damaged = true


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
	if status_bar != null:
		status_bar.visible = false
	if health_bar != null:
		health_bar.visible = false
	if cargo_badge != null:
		cargo_badge.visible = false
	set_process(false)
	if crew != null:
		for i in crew.men.size():
			crew.fell(i, "death", false, bodies, CASUALTY_LIE_S)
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
	var fire := OmniLight3D.new()
	fire.light_color = Color(1.0, 0.55, 0.2)
	fire.light_energy = 2.5
	fire.omni_range = 9.0
	fire.position.y = 1.5
	add_child(fire)
	var flicker := fire.create_tween().set_loops()
	flicker.tween_property(fire, "light_energy", 1.2, 0.18)
	flicker.tween_property(fire, "light_energy", 2.8, 0.22)
