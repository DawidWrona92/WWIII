class_name CrewWeapon
extends SkeletonModifier3D
## Broń obsługi (TOW, Fagot, moździerze): rozstawiona przed celowniczym, gdy stoi, złożona na jego plecach, gdy idzie.
## Przy rozstawionej broni karabin znika z rąk: kość `item_held` jest zwijana po animacji, więc klipy zostają nietknięte.

## Broń odpalana z ramienia: nosi ją jeden człowiek i nie rozstawia się na ziemi.
const SHOULDER := ["m47_dragon", "rpg16", "fim92_stinger", "strela3_9k34"]
const DIR := "res://assets/out/weapons/"
## Broń z metadanych członka oddziału -> modele i postawa celowniczego. `man` = gdzie jest celowniczy, `l`, `r` = dłonie na
## pokrętłach i uchwytach, `look` = okular; wszystko w układzie broni (+z lufa, +x lewa strona, y nad ziemią).
const KIT := {
	"bgm71_tow": {"set": "bgm71_tow", "pack": "bgm71_carried", "pose": "kneel", "man": Vector3(0.06, 0, -0.66), "lean": 0.26,
		"l": Vector3(0.105, 0.945, -0.17), "r": Vector3(-0.067, 0.945, -0.17), "look": Vector3(0.076, 1.095, 1.0)},
	"m224_mortar": {"set": "m224_mortar", "pack": "m224_carried", "pose": "kneel", "man": Vector3(0.33, 0, -0.08), "lean": 0.34,
		"l": Vector3(0.085, 0.65, 0.336), "r": Vector3(0.02, 0.36, -0.02), "look": Vector3(0.056, 0.71, 0.31)},
	"fagot_9k111": {"set": "fagot", "pack": "fagot_carried", "pose": "prone", "man": Vector3(0.06, 0, -1.0), "lean": 1.05,
		"l": Vector3(0.11, 0.285, 0.10), "r": Vector3(-0.09, 0.29, -0.12), "look": Vector3(0.06, 0.45, 2.0)},
	"podnos_2b14": {"set": "podnos_mortar", "pack": "podnos_carried", "pose": "kneel", "man": Vector3(-0.38, 0, -0.14), "lean": 0.32,
		"l": Vector3(-0.04, 0.55, 0.20), "r": Vector3(-0.145, 0.71, 0.35), "look": Vector3(-0.07, 0.76, 0.35)},
}
## Postawy w układzie celowniczego: biodra, kostki, pochylenie stóp i miednicy, kierunek zgięcia kolan.
const POSES := {
	"kneel": {"hips": Vector3(0, 0.50, 0), "tilt": 0.10, "spine": 0.55, "feet": [Vector3(0.14, 0.09, 0.36), Vector3(-0.12, 0.13, -0.44)], "foot_tilt": [0.0, 0.95],
		"knees": [Vector3(0.25, 0.6, 1.0), Vector3(-0.15, -1.0, 0.5)]},
	"prone": {"hips": Vector3(0, 0.15, 0), "tilt": 1.50, "spine": 1.25, "feet": [Vector3(0.20, 0.11, -0.86), Vector3(-0.20, 0.11, -0.86)], "foot_tilt": [1.75, 1.75],
		"knees": [Vector3(0.3, -1.0, 0), Vector3(-0.3, -1.0, 0)]},
}
const TAKE_S := 0.45                    # tyle trwa klęknięcie przy broni i wstanie
const SETTLE_S := 0.7                   # tyle celowniczy musi stać, zanim broń stanie na ziemi
const BACK := Vector3(0.0, 1.27, -0.17) # punkt na plecach w postawie wzorcowej

var gunner: Node3D
var placed: Node3D
var pack: Node3D
var last := Vector3.INF
var still := SETTLE_S
var rifle := -1
var kit: Dictionary
var pose: CrewPose
var player: AnimationPlayer
var fallen := false
var stowed := false                     # w pojeździe albo przy wsiadaniu: broń się nie rozstawia
var laid := false                       # pakunek leży na podłodze wozu, nie na plecach
var taken := false                      # broń przejął następca
var loose: Array[Node]                  # magazynek i zamek mają własne siatki


## Dokłada broń każdemu, kto ma ją w metadanych `weapon`.
static func equip(member: Node3D) -> void:
	var kit: Dictionary = KIT.get(String(member.get_meta("weapon", "")), {})
	if kit.is_empty() or not ResourceLoader.exists(DIR + kit.set + ".glb"):
		return
	var own := CrewWeapon.new()
	own.name = "CrewWeapon"
	own.gunner = member
	own.placed = (load(DIR + kit.set + ".glb") as PackedScene).instantiate()
	own.kit = kit
	own.player = member.find_child("AnimationPlayer", true, false) as AnimationPlayer
	own.placed.position = -(kit.man as Vector3)
	member.add_child(own.placed)
	var bones := member.find_child("Skeleton3D", true, false) as Skeleton3D
	if bones == null:
		for found: Node in member.find_children("*", "Skeleton3D", true, false):
			bones = found as Skeleton3D
	var chest := bones.find_bone("Chest") if bones != null else -1
	if chest >= 0:
		var hook := BoneAttachment3D.new()
		hook.bone_name = "Chest"
		bones.add_child(hook)
		own.pack = (load(DIR + kit.pack + ".glb") as PackedScene).instantiate()
		own.pack.transform = bones.get_bone_global_rest(chest).affine_inverse() * Transform3D(Basis.IDENTITY, BACK)
		hook.add_child(own.pack)
	if bones != null:
		own.pose = CrewPose.new()
		own.pose.name = "CrewPose"
		bones.add_child(own.pose)
		own.pose.influence = 0.0
	(bones if bones != null else member).add_child(own)
	own.rifle = bones.find_bone("item_held") if bones != null else -1
	own.loose = member.find_children("*item_prop_*", "", true, false)
	own._show(true)


func _process(delta: float) -> void:
	if last != Vector3.INF and gunner.global_position.distance_to(last) > 0.004:
		still = 0.0
	else:
		still += delta
	last = gunner.global_position
	fallen = taken or gunner.has_meta("fallen") or (player != null and player.assigned_animation == "death")
	if fallen:
		if pose != null:
			pose.active = false
			pose.influence = 0.0
		return
	_show(still >= SETTLE_S and not stowed)
	if pose != null:
		pose.influence = move_toward(pose.influence, 1.0 if placed.visible else 0.0, delta / TAKE_S)
		pose.active = pose.influence > 0.0
		if pose.active:
			_serve()


## Ciało i dłonie celowniczego przy rozstawionej broni.
func _serve() -> void:
	var stance: Dictionary = POSES[kit.pose]
	var man := gunner.global_transform
	var gun := placed.global_transform
	pose.hips = man * (stance.hips as Vector3)
	pose.hips_tilt = stance.tilt
	pose.spine_part = stance.spine
	pose.lean = kit.lean
	for side in 2:
		pose.feet[side] = man * (stance.feet[side] as Vector3)
		pose.foot_tilt[side] = stance.foot_tilt[side]
		pose.knees[side] = stance.knees[side]
	pose.hands[0] = gun * (kit.l as Vector3)
	pose.hands[1] = gun * (kit.r as Vector3)
	pose.palms[0] = kit.get("palm_l", 0.0)
	pose.palms[1] = kit.get("palm_r", 0.0)
	pose.look = gun * (kit.look as Vector3)


static func of(member: Node3D) -> CrewWeapon:
	return member.find_child("CrewWeapon", true, false) as CrewWeapon


## Siedzący w pojeździe zdejmuje pakunek z pleców. Zwraca jego model położony na płask, środek w zerze, spód na y = 0.
func lay_down() -> Node3D:
	stowed = true
	laid = true
	_show(false)
	var thing := (load(DIR + kit.pack + ".glb") as PackedScene).instantiate() as Node3D
	var box := AABB()
	for part: MeshInstance3D in thing.find_children("*", "MeshInstance3D", true, false):
		var at := part.transform
		var up := part.get_parent()
		while up is Node3D and up != thing:
			at = up.transform * at
			up = up.get_parent()
		box = at * part.get_aabb() if box.size == Vector3.ZERO else box.merge(at * part.get_aabb())
	var turn := Basis.IDENTITY
	if box.size.y >= box.size.x and box.size.y >= box.size.z:
		turn = Basis(Vector3.RIGHT, PI * 0.5)
	elif box.size.x > box.size.z:
		turn = Basis(Vector3.UP, PI * 0.5)
	var flat := Transform3D(turn, Vector3.ZERO) * box
	var root := Node3D.new()
	thing.transform = Transform3D(turn, -Vector3(flat.get_center().x, flat.position.y, flat.get_center().z))
	root.add_child(thing)
	return root


## Broń poległego przejmuje następca, więc przy ciele już jej nie ma.
static func give_up(member: Node3D) -> void:
	for own: Node in member.find_children("CrewWeapon", "", true, false):
		own.taken = true
		own.placed.visible = false
		if own.pack != null:
			own.pack.visible = false


func _process_modification() -> void:
	if rifle >= 0 and placed.visible and not fallen:
		get_skeleton().set_bone_pose_scale(rifle, Vector3.ONE * 0.001)


func _show(down: bool) -> void:
	if placed.visible != down:
		placed.visible = down
	for part: Node in loose:
		if part is Node3D and part.visible == down:
			part.visible = not down
	if pack != null:
		pack.visible = not down and not laid
