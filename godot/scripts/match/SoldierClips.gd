class_name SoldierClips
extends RefCounted
## Poprawki klipów z Kuźni przy wczytaniu, raz na model. Nic nie kosztują w klatce i działają też daleko od kamery:
## postój, klęk i leżenie oddychają i przenoszą ciężar ciała, bieg ma dłuższy krok, więc stopy nie ślizgają się przy prędkości z gry.

const WALK_MPS := 1.39              # prędkość, przy której stopa stoi w miejscu (zmierzona na klipach)
const RUN_STRIDE := 1.25
const RUN_MPS := 3.53 * RUN_STRIDE
const REST_S := 14.0
const KEYS_PER_S := 6.0
const LEGS := [["LeftUpperLeg", "LeftLowerLeg", "LeftFoot"], ["RightUpperLeg", "RightLowerLeg", "RightFoot"]]


static func enrich(player: AnimationPlayer) -> void:
	if player == null or not player.has_animation("idle") or player.has_animation("crouch_hold"):
		return
	var skeleton: Skeleton3D = null
	for found: Node in player.get_parent().find_children("*", "Skeleton3D", true, false):
		if (found as Skeleton3D).find_bone("Hips") >= 0:
			skeleton = found
	if skeleton == null or skeleton.find_bone("RightFoot") < 0:
		return
	var kept: Array[Transform3D] = []
	for i in skeleton.get_bone_count():
		kept.append(skeleton.get_bone_pose(i))
	var library := player.get_animation_library("")
	if player.has_animation("run"):
		_stretch(player.get_animation("run"), skeleton)
	var stand := player.get_animation("idle")
	_rest(stand, stand, 0.0, skeleton, {"sway": 0.022, "breath": 0.014, "look": 0.24, "turn": 0.06})
	for from: Array in [["crouch_hold", "stand_to_crouch", {"sway": 0.010, "breath": 0.016, "look": 0.30, "turn": 0.10}], ["prone_hold", "crouch_to_prone", {"sway": 0.0, "breath": 0.010, "look": 0.22, "turn": 0.0}]]:
		if player.has_animation(from[1]):
			var source := player.get_animation(from[1])
			var made := Animation.new()
			_rest(made, source, source.length, skeleton, from[2])
			library.add_animation(from[0], made)
	for i in kept.size():
		skeleton.set_bone_pose(i, kept[i])


static func _pose_at(skeleton: Skeleton3D, clip: Animation, at: float) -> void:
	for track in clip.get_track_count():
		var bone := skeleton.find_bone(clip.track_get_path(track).get_concatenated_subnames())
		if bone < 0:
			continue
		match clip.track_get_type(track):
			Animation.TYPE_POSITION_3D: skeleton.set_bone_pose_position(bone, clip.position_track_interpolate(track, at))
			Animation.TYPE_ROTATION_3D: skeleton.set_bone_pose_rotation(bone, clip.rotation_track_interpolate(track, at))


static func _at(skeleton: Skeleton3D, bone: String) -> Transform3D:
	return skeleton.get_bone_global_pose(skeleton.find_bone(bone))


## Obrót kości w układzie ciała wokół jej początku, bez ruszania skrętów, które ma z klipu.
static func _swing(skeleton: Skeleton3D, bone: String, by: Basis) -> void:
	var at := _at(skeleton, bone)
	skeleton.set_bone_global_pose(skeleton.find_bone(bone), Transform3D(by * at.basis, at.origin))


## Stopa do wskazanego miejsca; kolano zgina się tam, gdzie w klipie.
static func _step(skeleton: Skeleton3D, side: int, foot: Transform3D) -> void:
	var hip := _at(skeleton, LEGS[side][0]).origin
	var knee := _at(skeleton, LEGS[side][1]).origin
	var ankle := _at(skeleton, LEGS[side][2]).origin
	var first := hip.distance_to(knee)
	var second := knee.distance_to(ankle)
	var line := foot.origin - hip
	var reach := clampf(line.length(), absf(first - second) + 0.02, (first + second) * 0.998)
	line = line.normalized()
	var bend := (knee - hip) - line * (knee - hip).dot(line)
	bend = bend.normalized() if bend.length() > 0.01 else (Vector3.BACK - line * line.z).normalized()
	var along := (first * first + reach * reach - second * second) / (2.0 * reach)
	var joint := hip + line * along + bend * sqrt(maxf(first * first - along * along, 0.0))
	_swing(skeleton, LEGS[side][0], Basis(Quaternion((knee - hip).normalized(), (joint - hip).normalized())))
	var low := _at(skeleton, LEGS[side][1]).origin
	_swing(skeleton, LEGS[side][1], Basis(Quaternion((_at(skeleton, LEGS[side][2]).origin - low).normalized(), (hip + line * reach - low).normalized())))
	skeleton.set_bone_global_pose(skeleton.find_bone(LEGS[side][2]), Transform3D(foot.basis, _at(skeleton, LEGS[side][2]).origin))


## Spokojne trwanie w pozie z klipu `source`: pętla REST_S, zaczyna się dokładnie w tej pozie.
static func _rest(target: Animation, source: Animation, moment: float, skeleton: Skeleton3D, much: Dictionary) -> void:
	_pose_at(skeleton, source, moment)
	var start: Array[Transform3D] = []
	for i in skeleton.get_bone_count():
		start.append(skeleton.get_bone_pose(i))
	var pelvis := _at(skeleton, "Hips")
	var feet := [_at(skeleton, LEGS[0][2]), _at(skeleton, LEGS[1][2])]
	var root: NodePath = source.track_get_path(0)
	var path := String(root).split(":")[0]
	var moving := ["Hips", "Spine", "Chest", "Neck", "Head", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "RightUpperLeg", "RightLowerLeg", "RightFoot"]
	target.clear()
	target.length = REST_S
	target.loop_mode = Animation.LOOP_LINEAR
	var tracks := {}
	for i in start.size():
		var name := skeleton.get_bone_name(i)
		var track := target.add_track(Animation.TYPE_ROTATION_3D)
		target.track_set_path(track, path + ":" + name)
		tracks[name] = track
		if not name in moving:
			target.rotation_track_insert_key(track, 0.0, start[i].basis.get_rotation_quaternion())
	var place := target.add_track(Animation.TYPE_POSITION_3D)
	target.track_set_path(place, path + ":Hips")
	var steps := int(REST_S * KEYS_PER_S)
	for k in steps + 1:
		var t := REST_S * k / steps
		var turn := TAU * t / REST_S
		for i in start.size():
			skeleton.set_bone_pose(i, start[i])
		# Ciężar przechodzi z nogi na nogę: dłużej stoi na jednej, szybko przestępuje.
		var weight := (tanh(3.0 * sin(turn)) + 0.25 * sin(turn * 3.0)) * float(much.sway)
		var air := sin(turn * 4.0)                                        # wdech co 3,5 s
		if much.sway > 0.0:
			var at := pelvis
			at.origin += Vector3(weight, -absf(weight) * 0.22, 0.006 * sin(turn * 2.0))
			at.basis = Basis(Vector3.BACK, weight * 1.6) * at.basis
			skeleton.set_bone_global_pose(skeleton.find_bone("Hips"), at)
			for side in 2:
				_step(skeleton, side, feet[side])
			_swing(skeleton, "Spine", Basis(Vector3.BACK, -weight * 1.9))
		_swing(skeleton, "Chest", Basis(Vector3.RIGHT, -air * float(much.breath)) * Basis(Vector3.UP, sin(turn) * float(much.turn)))
		# Wzrok: chwilę na bok, chwilę przed siebie; na początku pętli zero.
		var look := sin(turn) * maxf(0.0, sin(turn * 2.0 + 0.4)) + 0.55 * sin(turn * 2.0)
		_swing(skeleton, "Neck", Basis(Vector3.UP, look * float(much.look) * 0.4) * Basis(Vector3.RIGHT, air * float(much.breath) * 0.7))
		_swing(skeleton, "Head", Basis(Vector3.UP, look * float(much.look) * 0.6 - sin(turn) * float(much.turn)) * Basis(Vector3.RIGHT, 0.05 * sin(turn * 3.0)))
		for name: String in moving:
			target.rotation_track_insert_key(tracks[name], t, skeleton.get_bone_pose_rotation(skeleton.find_bone(name)))
		target.position_track_insert_key(place, t, skeleton.get_bone_pose_position(skeleton.find_bone("Hips")))


## Dłuższy krok biegu: stopy dalej przed biodrami i za nimi, wahnięcie trochę wyższe.
static func _stretch(clip: Animation, skeleton: Skeleton3D) -> void:
	var tracks := {}
	for track in clip.get_track_count():
		if clip.track_get_type(track) == Animation.TYPE_ROTATION_3D:
			tracks[clip.track_get_path(track).get_concatenated_subnames()] = track
	if not LEGS.all(func(leg): return leg.all(func(bone): return tracks.has(bone))):
		return
	var made: Array[Dictionary] = []
	var steps := 24
	for k in steps + 1:
		var row := {}
		made.append(row)
		_pose_at(skeleton, clip, clip.length * k / steps)
		var middle := _at(skeleton, "Hips").origin.z
		for side in 2:
			var foot := _at(skeleton, LEGS[side][2])
			foot.origin.z = middle + (foot.origin.z - middle) * RUN_STRIDE
			_step(skeleton, side, foot)
			for bone: String in LEGS[side]:
				row[bone] = skeleton.get_bone_pose_rotation(skeleton.find_bone(bone))
	for bone: String in made[0]:
		while clip.track_get_key_count(tracks[bone]) > 0:
			clip.track_remove_key(tracks[bone], 0)
		for k in steps + 1:
			clip.rotation_track_insert_key(tracks[bone], clip.length * k / steps, made[k][bone])
