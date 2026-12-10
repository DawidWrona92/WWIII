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
	if squad != null:
		_column()
		_gait("run" if speed_mps > RUN_SPEED_MPS else "walk")
	else:
		_orient(not flying)


## Halted: a squad stands at the given points (behind cover), a vehicle at `point` facing `facing`.
func pose_halted(point: Vector3, facing: Vector3, members: Array) -> void:
	if facing.length() > 0.01:
		heading = Vector3(facing.x, 0.0, facing.z).normalized()
	position = point
	if squad != null:
		for i in squad.member_nodes.size():
			var member: Node3D = squad.member_nodes[i]
			var at: Vector3 = members[i] if i < members.size() else point
			member.global_position = at
			member.global_basis = Basis.looking_at(heading, Vector3.UP, true)
		_gait("idle")
	else:
		_orient(kind != "air" or unit.get("phase") != "flying")


func set_game_speed(speed: float) -> void:
	game_speed = speed
	if squad != null:
		for player: AnimationPlayer in squad.players:
			if player != null:
				player.speed_scale = maxf(speed, 0.0)


func _gait(clip: String) -> void:
	if clip == gait or squad == null:
		return
	gait = clip
	if squad.has_animation(clip):
		squad.play_state(clip)


## A moving squad: a staggered column behind its point, every soldier on the ground.
func _column() -> void:
	var across := heading.cross(Vector3.UP)
	for i in squad.member_nodes.size():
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
