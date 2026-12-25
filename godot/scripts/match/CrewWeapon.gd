class_name CrewWeapon
extends SkeletonModifier3D
## Broń obsługi (TOW, Fagot, moździerze): rozstawiona przed celowniczym, gdy stoi, złożona na jego plecach, gdy idzie.
## Przy rozstawionej broni karabin znika z rąk: kość `item_held` jest zwijana po animacji, więc klipy zostają nietknięte.

const DIR := "res://assets/out/weapons/"
## broń z metadanych członka oddziału -> {rozstawiona, niesiona, front = odległość przed celowniczym, side}
const KIT := {
	"bgm71_tow": {"set": "bgm71_tow", "pack": "bgm71_carried", "front": 0.95, "side": -0.12},
	"m224_mortar": {"set": "m224_mortar", "pack": "m224_carried", "front": 0.62, "side": 0.28},
	"fagot_9k111": {"set": "fagot", "pack": "fagot_carried", "front": 0.80, "side": 0.0},
	"podnos_2b14": {"set": "podnos_mortar", "pack": "podnos_carried", "front": 0.62, "side": 0.32},
}
const SETTLE_S := 0.7                   # tyle celowniczy musi stać, zanim broń stanie na ziemi
const BACK := Vector3(0.0, 1.27, -0.17) # punkt na plecach w postawie wzorcowej

var gunner: Node3D
var placed: Node3D
var pack: Node3D
var last := Vector3.INF
var still := SETTLE_S
var rifle := -1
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
	own.placed.position = Vector3(kit.side, 0.0, kit.front)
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
	_show(still >= SETTLE_S)


func _process_modification() -> void:
	if rifle >= 0 and placed.visible:
		get_skeleton().set_bone_pose_scale(rifle, Vector3.ONE * 0.001)


func _show(down: bool) -> void:
	if placed.visible != down:
		placed.visible = down
	for part: Node in loose:
		if part is Node3D and part.visible == down:
			part.visible = not down
	if pack != null and pack.visible == down:
		pack.visible = not down
