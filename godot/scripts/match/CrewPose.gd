class_name CrewPose
extends SkeletonModifier3D
## Ciało człowieka z obsługi działa po animacji nóg: tułów, głowa i ręce sięgające wskazanych miejsc, przysiad i siad.
## Kończyny liczone od pozy wzorcowej (T), więc nie dziedziczą skrętów z chwytu karabinu.

const ARMS := [["LeftUpperArm", "LeftLowerArm", "LeftHand", "l"], ["RightUpperArm", "RightLowerArm", "RightHand", "r"]]
const LEGS := [["LeftUpperLeg", "LeftLowerLeg", "LeftFoot"], ["RightUpperLeg", "RightLowerLeg", "RightFoot"]]
const PALM_M := 0.08                # od nadgarstka do środka dłoni

var hands: Array[Vector3] = [Vector3.INF, Vector3.INF]    # świat; INF = ręka opuszczona
var warned := false
var palms: Array[float] = [0.0, 0.0]                      # przedramię w skali Anatomy.SUPINE: 0 kciuk w górę, + dłoń w górę, - dłoń w dół
var feet: Array[Vector3] = [Vector3.INF, Vector3.INF]     # świat; INF = stopy z animacji
var foot_tilt: Array[float] = [0.0, 0.0]                  # stopa palcami w dół, radiany
var knees: Array[Vector3] = [Vector3.INF, Vector3.INF]    # układ ciała: dokąd zgina się kolano; INF = do przodu
var hips := Vector3.INF             # świat; INF = biodra z animacji
var hips_tilt := 0.0                # położenie miednicy na brzuch, radiany
var spine_part := 0.55              # udział odcinka lędźwiowego w pochyleniu
var lean := 0.0                     # pochylenie do przodu, radiany
var drop := 0.0                     # obniżenie bioder, metry
var look := Vector3.INF             # świat
var swing := 0.0                    # faza kroku: wymach opuszczonych rąk
var swinging := 0.0
var bones: Dictionary = {}
var rest: Dictionary = {}
var size := 1.0                     # wzrost względem człowieka 1.80 m


func prepare() -> void:
	var skeleton := get_skeleton()
	for i in skeleton.get_bone_count():
		bones[skeleton.get_bone_name(i)] = i
		rest[skeleton.get_bone_name(i)] = skeleton.get_bone_global_rest(i)


func _process_modification() -> void:
	var skeleton := get_skeleton()
	if skeleton == null:
		return
	if bones.is_empty():
		prepare()
	var to_body := skeleton.global_transform.affine_inverse()
	if bones.has("item_held"):
		skeleton.set_bone_pose_scale(bones.item_held, Vector3.ONE * 0.001)
	_legs(skeleton, to_body)
	_torso(skeleton, to_body)
	for side in 2:
		_arm(skeleton, to_body, side)


func _legs(skeleton: Skeleton3D, to_body: Transform3D) -> void:
	if drop < 0.005 and feet[0] == Vector3.INF:
		return
	var planted: Array[Transform3D] = []
	for side in 2:
		var foot := skeleton.get_bone_global_pose(bones[LEGS[side][2]])
		if feet[side] != Vector3.INF:
			foot = Transform3D(Basis(Vector3.RIGHT, foot_tilt[side]) * rest[LEGS[side][2]].basis, to_body * feet[side])
		planted.append(foot)
	var pelvis := skeleton.get_bone_global_pose(bones.Hips)
	if hips != Vector3.INF:
		pelvis = Transform3D(Basis(Vector3.RIGHT, hips_tilt) * rest.Hips.basis, to_body * hips)
	pelvis.origin.y -= drop
	pelvis.origin.z -= drop * (0.0 if feet[0] != Vector3.INF else 0.22)    # przysiad cofa biodra
	skeleton.set_bone_global_pose(bones.Hips, pelvis)
	for side in 2:
		var out := 0.28 if side == 0 else -0.28
		var bend := knees[side] if knees[side] != Vector3.INF else Vector3(out, 0.35, 1.0)
		var turns := _limb(skeleton, LEGS[side], planted[side].origin, bend, Vector3.BACK)
		if turns.is_empty():
			continue
		skeleton.set_bone_global_pose(bones[LEGS[side][2]], Transform3D(planted[side].basis, skeleton.get_bone_global_pose(bones[LEGS[side][2]]).origin))


func _torso(skeleton: Skeleton3D, to_body: Transform3D) -> void:
	for part: Array in [["Spine", spine_part], ["Chest", 1.0]]:
		var at := skeleton.get_bone_global_pose(bones[part[0]]).origin
		skeleton.set_bone_global_pose(bones[part[0]], Transform3D(Basis(Vector3.RIGHT, lean * part[1]) * rest[part[0]].basis, at))
	for name: String in ["LeftShoulder", "RightShoulder"]:
		skeleton.reset_bone_pose(bones[name])
	var gaze := Basis(Vector3.RIGHT, lean * 0.35)
	if look != Vector3.INF:
		var to := to_body * look - skeleton.get_bone_global_pose(bones.Head).origin
		var yaw := clampf(atan2(to.x, to.z), -1.15, 1.15)
		var pitch := clampf(-atan2(to.y, Vector2(to.x, to.z).length()), -0.7, 0.8)
		gaze = Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
	var body := Basis(Vector3.RIGHT, lean)
	for part: Array in [["Neck", 0.45], ["Head", 1.0]]:
		var turn := body.get_rotation_quaternion().slerp(gaze.get_rotation_quaternion(), part[1])
		var at := skeleton.get_bone_global_pose(bones[part[0]]).origin
		skeleton.set_bone_global_pose(bones[part[0]], Transform3D(Basis(turn) * rest[part[0]].basis, at))


func _arm(skeleton: Skeleton3D, to_body: Transform3D, side: int) -> void:
	var chain: Array = ARMS[side]
	var out := 1.0 if side == 0 else -1.0
	var shoulder := skeleton.get_bone_global_pose(bones[chain[0]]).origin
	var target: Vector3
	var elbow: Vector3
	if hands[side] == Vector3.INF:
		var wave := sin(swing + (0.0 if side == 0 else PI)) * 0.17 * swinging
		target = shoulder + Vector3(out * 0.07, -0.49, 0.06 + wave)
		elbow = Vector3(out * 0.25, 0.0, -1.0)
	else:
		target = to_body * hands[side]
		# W drodze do głowy dłoń omija staw barkowy łukiem z przodu.
		var near := maxf(0.30 - target.distance_to(shoulder), 0.0)
		target.z += near * (1.0 - smoothstep(0.02, 0.16, target.y - shoulder.y))
		target -= (target - shoulder).normalized() * PALM_M
		# Dłoń przy głowie: łokieć idzie w bok i do przodu, bo z łokciem z tyłu bark wykręciłby się poza zakres.
		elbow = Vector3(out * 0.55, -1.0, -0.25).lerp(Vector3(out, -0.45, 0.6), smoothstep(-0.05, 0.12, target.y - shoulder.y))
	if hands[side] != Vector3.INF:
		elbow = _clear_elbow(side, target, elbow)
	var turns := _limb(skeleton, chain, target, elbow, Vector3.FORWARD)
	if turns.is_empty():
		return
	var letter: String = chain[3]
	var upper: Quaternion = turns[0]
	var lower: Quaternion = turns[1]
	var along: Vector3 = turns[2]
	if OS.is_debug_build() and (palms[side] < Anatomy.SUPINE[0] - 0.01 or palms[side] > Anatomy.SUPINE[1] + 0.01) and not warned:
		warned = true
		push_warning("%s: przedramię %.2f rad poza zakresem człowieka (Anatomy.SUPINE)" % [get_path(), palms[side]])
	var roll := -clampf(palms[side], Anatomy.SUPINE[0], Anatomy.SUPINE[1]) * out
	var hand := Quaternion(along, roll) * lower
	_turn(skeleton, chain[2], hand)
	_turn(skeleton, "elbow_mid_" + letter, upper.slerp(lower, 0.5))
	_turn(skeleton, "hand_mid_" + letter, lower.slerp(hand, 0.5))
	for k in range(1, 5):
		_turn(skeleton, "forearm_tw%d_%s" % [k, letter], Quaternion(along, roll * k / 5.0) * lower)
	for k in 3:
		_turn(skeleton, "upper_arm_tw%d_%s" % [k, letter], upper)


func _pose(bone: String) -> Transform3D:
	return get_skeleton().get_bone_global_pose(bones[bone])


## Między pozami łokieć mógłby przejść przez tułów albo wykręcić bark: odchyla się o najmniejszy kąt, który tego unika.
func _clear_elbow(side: int, target: Vector3, pole: Vector3) -> Vector3:
	var arm: Array = ARMS[side]
	var shoulder := _pose(arm[0]).origin
	var chest := _pose("Chest")
	var trunk := (chest.basis.orthonormalized() * (rest.Chest as Transform3D).basis.orthonormalized().inverse()).get_rotation_quaternion()
	var sternum := chest.origin + trunk * Vector3(0, 0.07, 0) * size
	var belly := _pose("Hips").origin + Vector3(0, 0.04, 0) * size
	var first := (rest[arm[0]] as Transform3D).origin.distance_to((rest[arm[1]] as Transform3D).origin)
	var second := (rest[arm[1]] as Transform3D).origin.distance_to((rest[arm[2]] as Transform3D).origin)
	var line := target - shoulder
	var reach := clampf(line.length(), absf(first - second) + 0.02, (first + second) * 0.995)
	line = line.normalized()
	var out := pole - line * pole.dot(line)
	if out.length() < 0.001:
		return pole
	out = out.normalized()
	var along := (first * first + reach * reach - second * second) / (2.0 * reach)
	var off := sqrt(maxf(first * first - along * along, 0.0))
	var least := INF
	var best := out
	for k in 25:
		var by := (k + 1) / 2 * 0.12 * (1.0 if k % 2 == 1 else -1.0)
		var way := out.rotated(line, by) if k > 0 else out
		var joint := line * along + way * off
		var deep := maxf(0.125 * size - (shoulder + joint).distance_to(Geometry3D.get_closest_point_to_segment(shoulder + joint, belly, sternum)), 0.0)
		var upper := (_frame(joint.normalized(), way) * _frame(Vector3.RIGHT if side == 0 else Vector3.LEFT, Vector3.FORWARD).transposed()).get_rotation_quaternion()
		var wrong := deep * 10.0 + Anatomy.arm_excess(Anatomy.arm_turn(trunk, upper))
		var bad := wrong + absf(by) * 0.15
		if bad < least:
			least = bad
			best = way
		if wrong <= 0.0:                                         # kąty idą od najmniejszego, dalszy nie będzie lepszy
			return best if k > 0 else pole
	return best


func _turn(skeleton: Skeleton3D, bone: String, by: Quaternion) -> void:
	if bones.has(bone):
		skeleton.set_bone_global_pose(bones[bone], Transform3D(Basis(by) * rest[bone].basis, skeleton.get_bone_global_pose(bones[bone]).origin))


## Dwie kości do celu, zgięcie w stronę `pole`; `bent` = strona zgięcia w pozie wzorcowej. Zwraca obroty obu kości i kierunek dolnej.
func _limb(skeleton: Skeleton3D, chain: Array, target: Vector3, pole: Vector3, bent: Vector3) -> Array:
	var from := skeleton.get_bone_global_pose(bones[chain[0]]).origin
	var a: Vector3 = rest[chain[1]].origin - rest[chain[0]].origin
	var b: Vector3 = rest[chain[2]].origin - rest[chain[1]].origin
	var first := a.length()
	var second := b.length()
	var line := target - from
	var reach := clampf(line.length(), absf(first - second) + 0.02, (first + second) * 0.995)
	if line.length() < 0.001:
		return []
	line = line.normalized()
	var side := (pole - line * pole.dot(line)).normalized()
	if side.length() < 0.5:
		return []
	var along := (first * first + reach * reach - second * second) / (2.0 * reach)
	var off := sqrt(maxf(first * first - along * along, 0.0))
	var joint := line * along + side * off
	var one := joint.normalized()
	var two := (line * reach - joint).normalized()
	var upper := _frame(one, side) * _frame(a.normalized(), bent).transposed()
	var lower := _frame(two, side) * _frame(b.normalized(), bent).transposed()
	skeleton.set_bone_global_pose(bones[chain[0]], Transform3D(upper * rest[chain[0]].basis, from))
	skeleton.set_bone_global_pose(bones[chain[1]], Transform3D(lower * rest[chain[1]].basis, from + joint))
	return [upper.get_rotation_quaternion(), lower.get_rotation_quaternion(), two]


static func _frame(along: Vector3, side: Vector3) -> Basis:
	var across := (side - along * side.dot(along)).normalized()
	return Basis(along, across, along.cross(across))
