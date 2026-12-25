class_name PhotoMatch
extends RefCounted
## Porównuje postać z punktami odczytanymi ze zdjęcia (godot/wzory/*.json; opis w docs/KUZNIA-RUCHU.md).

const DIR := "res://godot/wzory/"
## Punkt zdjęcia -> [kość, przesunięcie w układzie pozy wzorcowej T, metry]
const JOINTS := {
	"head": ["Head", Vector3(0, 0.09, 0.02)], "nose": ["Head", Vector3(0, 0.02, 0.12)], "hips": ["Hips", Vector3(0, 0, -0.02)],
	"l_shoulder": ["LeftUpperArm", Vector3.ZERO], "r_shoulder": ["RightUpperArm", Vector3.ZERO],
	"l_elbow": ["LeftLowerArm", Vector3.ZERO], "r_elbow": ["RightLowerArm", Vector3.ZERO],
	"l_wrist": ["LeftHand", Vector3.ZERO], "r_wrist": ["RightHand", Vector3.ZERO],
	"l_hand": ["LeftHand", Vector3(0.15, -0.02, 0)], "r_hand": ["RightHand", Vector3(-0.15, -0.02, 0)],
	"l_knee": ["LeftLowerLeg", Vector3.ZERO], "r_knee": ["RightLowerLeg", Vector3.ZERO],
	"l_ankle": ["LeftFoot", Vector3.ZERO], "r_ankle": ["RightFoot", Vector3.ZERO],
	"l_toe": ["LeftFoot", Vector3(0, -0.07, 0.16)], "r_toe": ["RightFoot", Vector3(0, -0.07, 0.16)],
}
const LIMBS := {"l_foot": ["l_ankle", "l_toe"], "r_foot": ["r_ankle", "r_toe"], "l_palm": ["l_wrist", "l_hand"], "r_palm": ["r_wrist", "r_hand"], "l_forearm": ["l_elbow", "l_wrist"], "r_forearm": ["r_elbow", "r_wrist"], "l_thigh": ["l_hip", "l_knee"], "r_thigh": ["r_hip", "r_knee"], "l_shin": ["l_knee", "l_ankle"], "r_shin": ["r_knee", "r_ankle"], "gun": ["butt", "muzzle"], "l_heel": ["l_ankle", "l_ankle"], "r_heel": ["r_ankle", "r_ankle"], "seat": ["hips", "hips"]}


static func load_spec(name: String) -> Dictionary:
	var spec: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + name + ".json"))
	assert(spec is Dictionary, "wzór %s: zły plik" % name)
	return spec


## Wszystkie punkty postaci w układzie ciała, w metrach człowieka 1,80 m.
static func points(pose: SoldierPose, act: String) -> Dictionary:
	var skeleton := pose.get_skeleton()
	var out := {}
	var s := pose.size
	for name: String in JOINTS:
		var spec: Array = JOINTS[name]
		var bone := skeleton.get_bone_global_pose(pose.bones[spec[0]])
		out[name] = (bone.origin + bone.basis.orthonormalized() * ((pose.rest[spec[0]] as Transform3D).basis.orthonormalized().inverse() * (spec[1] as Vector3)) * s) / s
	out["l_hip"] = skeleton.get_bone_global_pose(pose.bones["LeftUpperLeg"]).origin / s
	out["r_hip"] = skeleton.get_bone_global_pose(pose.bones["RightUpperLeg"]).origin / s
	var gun := skeleton.get_bone_global_pose(pose.bones["item_held"])
	out["butt"] = gun * Vector3(0, 0, pose.gun_ends.x) / s
	out["muzzle"] = gun * Vector3(0, 0, pose.gun_ends.y) / s
	if act == "map" and is_instance_valid(pose.held):
		for corner: Array in [["map_lt", 1, 1], ["map_rt", -1, 1], ["map_lb", 1, -1], ["map_rb", -1, -1]]:
			out[corner[0]] = pose.held.transform * Vector3(0.21 * corner[1], 0, 0.15 * corner[2]) / s
	return out


## Błąd zdjęcia dla kamery [obrót, pochylenie w stopniach]. Skala i przesunięcie kadru wychodzą z najmniejszych kwadratów.
## Zwraca {"error": średnia odległość w metrach człowieka, "worst": punkt, "off": {punkt: metry}, "scale", "shift"}.
static func compare(at: Dictionary, spec: Dictionary, camera: Array) -> Dictionary:
	var yaw := deg_to_rad(camera[0])
	var pitch := deg_to_rad(camera[1])
	var right := Vector3(cos(yaw), 0, -sin(yaw))
	var toward := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	var up := toward.cross(right)
	var names: Array = spec.points.keys()
	var ours: PackedVector2Array = []
	var theirs: PackedVector2Array = []
	var weights: PackedFloat32Array = []
	var a := Vector2.ZERO
	var b := Vector2.ZERO
	var sum := 0.0
	for name: String in names:
		var p: Vector3 = at[name]
		var q: Array = spec.points[name]
		var w: float = q[2] if q.size() > 2 else 1.0
		ours.append(Vector2(p.dot(right), -p.dot(up)))
		theirs.append(Vector2(q[0], q[1]))
		weights.append(w)
		a += ours[-1] * w
		b += theirs[-1] * w
		sum += w
	if names.is_empty():
		return {"error": 0.0, "square": 0.0, "worst": "", "off": {}, "scale": 1.0, "shift": Vector2.ZERO, "right": right, "up": up}
	a /= sum
	b /= sum
	var top := 0.0
	var low := 0.0
	for k in ours.size():
		top += weights[k] * (ours[k] - a).dot(theirs[k] - b)
		low += weights[k] * (ours[k] - a).length_squared()
	var scale := maxf(top / maxf(low, 0.0001), 1.0)
	var out := {"error": 0.0, "square": 0.0, "worst": "", "off": {}, "scale": scale, "shift": b - a * scale, "right": right, "up": up}
	var most := 0.0
	for k in ours.size():
		var off := ((ours[k] - a) * scale + b).distance_to(theirs[k]) / scale
		out.off[names[k]] = off
		out.error += off * weights[k] / sum
		out.square += off * off * weights[k] / sum
		if off * weights[k] > most:
			most = off * weights[k]
			out.worst = names[k]
	return out


## Styki widoczne na zdjęciu: [[co, z czym, ile metrów za daleko]].
static func touches(at: Dictionary, spec: Dictionary) -> Array:
	var out: Array = []
	for pair: Array in spec.get("touch", []):
		var a: Array = LIMBS[pair[0]]
		var b: Array = LIMBS[pair[1]]
		var near := Geometry3D.get_closest_points_between_segments(at[a[0]], at[a[1]] + Vector3(0.0001, 0, 0), at[b[0]], at[b[1]])
		out.append([pair[0], pair[1], near[0].distance_to(near[1]) - float(pair[2])])
	return out


## Co na zdjęciu zasłania co: [["gun", "l_shin"], ...] = pierwsze jest bliżej aparatu tam, gdzie się krzyżują. Zwraca braki w metrach.
static func hidden(at: Dictionary, spec: Dictionary, seen: Dictionary) -> Array:
	var out: Array = []
	var toward: Vector3 = (seen.right as Vector3).cross(seen.up)
	var flat := func(p: Vector3) -> Vector3: return Vector3(p.dot(seen.right), p.dot(seen.up), 0)
	for pair: Array in spec.get("front", []):
		var a: Array = LIMBS[pair[0]]
		var b: Array = LIMBS[pair[1]]
		var a0: Vector3 = flat.call(at[a[0]])
		var a1: Vector3 = flat.call(at[a[1]])
		var b0: Vector3 = flat.call(at[b[0]])
		var b1: Vector3 = flat.call(at[b[1]])
		var near := Geometry3D.get_closest_points_between_segments(a0, a1, b0, b1)
		var ka := clampf((near[0] - a0).dot(a1 - a0) / maxf((a1 - a0).length_squared(), 0.0001), 0.0, 1.0)
		var kb := clampf((near[1] - b0).dot(b1 - b0) / maxf((b1 - b0).length_squared(), 0.0001), 0.0, 1.0)
		var lead := ((at[a[0]] as Vector3).lerp(at[a[1]], ka) - (at[b[0]] as Vector3).lerp(at[b[1]], kb)).dot(toward)
		out.append([pair[0], pair[1], maxf(0.08 - lead, 0.0)])
	return out
