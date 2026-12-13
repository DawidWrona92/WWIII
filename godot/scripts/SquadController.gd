class_name SquadController
extends Node3D
## Alpenfront 1985 — Full Infantry Squad Controller (WARNO-style staggered formation & individual member tracking).

enum Formation { ARMORY_SHOWCASE, WEDGE, LINE, COLUMN }

@export var squad_id: String = ""
@export var faction: String = "USA"
@export var squad_label: String = ""
@export var headcount: int = 0
@export var squad_abilities: PackedStringArray = PackedStringArray()
@export var active_formation: Formation = Formation.ARMORY_SHOWCASE

## Clips baked by assets/tools/bake_infantry_animations.py (Kuźnia Animacji). Looping states repeat; the rest play once.
const LOOPING_CLIPS: PackedStringArray = ["idle", "walk", "run"]
const BLEND_S := 0.25

@export var start_animation: String = "idle"

var alive_mask: Array[bool] = []
var member_nodes: Array[Node3D] = []
var armory_transforms: Array[Transform3D] = []
var players: Array[AnimationPlayer] = []
var member_speed_mult: Array[float] = []
var base_anim_speed: float = 1.0
var current_animation: String = ""


func _ready() -> void:
	member_nodes.clear()
	armory_transforms.clear()
	alive_mask.clear()
	players.clear()
	member_speed_mult.clear()
	for child in get_children():
		if child is Node3D and child.name.begins_with("Member_"):
			member_nodes.append(child)
			armory_transforms.append(child.transform)
			alive_mask.append(true)
			players.append(child.find_child("AnimationPlayer", true, false) as AnimationPlayer)
			member_speed_mult.append(1.0)
	headcount = member_nodes.size()
	for player in players:
		if player == null:
			continue
		for clip in LOOPING_CLIPS:
			if player.has_animation(clip):
				player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	play_state(start_animation)


func set_anim_speed(speed: float) -> void:
	base_anim_speed = maxf(speed, 0.0)
	for i in range(players.size()):
		var p := players[i]
		if p != null:
			var mult := member_speed_mult[i] if i < member_speed_mult.size() else 1.0
			p.speed_scale = base_anim_speed * mult


## Every living member plays `clip`; members start out of step so the squad never moves in unison.
func play_state(clip: String) -> void:
	current_animation = clip
	for i in range(member_nodes.size()):
		if alive_mask[i]:
			_play(i, clip, true)


func has_animation(clip: String) -> bool:
	for player in players:
		if player != null and player.has_animation(clip):
			return true
	if clip == "run":
		return has_animation("walk")
	if clip == "walk":
		return has_animation("run")
	return false


func _play(i: int, clip: String, stagger: bool) -> bool:
	var player := players[i]
	if player == null:
		return false
	var actual := clip
	var mult := 1.0
	if not player.has_animation(actual):
		if clip == "run" and player.has_animation("walk"):
			actual = "walk"
			mult = 1.65
		elif clip == "walk" and player.has_animation("run"):
			actual = "run"
			mult = 0.68
		else:
			return false
	if i < member_speed_mult.size():
		member_speed_mult[i] = mult
	player.speed_scale = base_anim_speed * mult
	player.play(actual, BLEND_S)
	if stagger and actual in LOOPING_CLIPS:
		var length := player.get_animation(actual).length
		player.seek(fmod(float(i) * 0.37 * length, length), true)
	return true


func get_alive_count() -> int:
	var n := 0
	for a in alive_mask:
		if a:
			n += 1
	return n


func kill_member(slot_index: int) -> void:
	if slot_index < 0 or slot_index >= member_nodes.size():
		return
	alive_mask[slot_index] = false
	if _play(slot_index, "death", false):
		return
	# Model without a baked death clip: lay the casualty flat.
	var m := member_nodes[slot_index]
	m.rotation_degrees.x = 88.0
	m.position.y = 0.14


func revive_all() -> void:
	for i in range(member_nodes.size()):
		alive_mask[i] = true
		member_nodes[i].transform = armory_transforms[i]
	play_state(start_animation)


func set_formation(form: Formation, spacing_m: float = 1.35) -> void:
	active_formation = form
	var n := member_nodes.size()
	for i in range(n):
		if not alive_mask[i]:
			continue
		var target_pos := Vector3.ZERO
		var target_yaw := 0.0
		match form:
			Formation.ARMORY_SHOWCASE:
				member_nodes[i].transform = armory_transforms[i]
				continue
			Formation.WEDGE:
				if i == 0:
					target_pos = Vector3(0.0, 0.0, 0.6)
				else:
					var rank := int((i + 1) / 2)
					var side := -1.0 if (i % 2 == 1) else 1.0
					target_pos = Vector3(side * rank * spacing_m, 0.0, 0.6 - rank * spacing_m * 0.85)
					target_yaw = side * 0.12
			Formation.LINE:
				var offset := (float(i) - float(n - 1) * 0.5) * spacing_m
				var stagger := 0.25 if (i % 2 == 1) else -0.15
				target_pos = Vector3(offset, 0.0, stagger)
			Formation.COLUMN:
				var side_c := -0.55 if (i % 2 == 1) else 0.55
				target_pos = Vector3(side_c, 0.0, -float(i) * spacing_m * 0.85)
		member_nodes[i].position = target_pos
		member_nodes[i].rotation = Vector3(0.0, target_yaw, 0.0)
