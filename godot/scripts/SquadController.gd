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

var alive_mask: Array[bool] = []
var member_nodes: Array[Node3D] = []
var armory_transforms: Array[Transform3D] = []


func _ready() -> void:
	member_nodes.clear()
	armory_transforms.clear()
	alive_mask.clear()
	for child in get_children():
		if child is Node3D and child.name.begins_with("Member_"):
			member_nodes.append(child)
			armory_transforms.append(child.transform)
			alive_mask.append(true)
	headcount = member_nodes.size()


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
	var m := member_nodes[slot_index]
	# Drop casualty flat on ground until dedicated infantry death animation is plugged in
	m.rotation_degrees.x = 88.0
	m.position.y = 0.14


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
