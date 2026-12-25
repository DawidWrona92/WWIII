extends "res://godot/tests/pose_audit.gd"
## Kuźnia Ruchu, dopasowanie: ustawia pozę tak, by pokryła się ze zdjęciem i nie złamała żadnej miary z pose_audit.
## godot --headless --path . --fixed-fps 30 -s godot/tests/pose_fit.gd -- wzor=kucki [s=45] [model=us_rifle] [od_nowa]
## Samonaprawa bez zdjęcia: -- popraw=scan at=0 free=gun,aim,top,er s=15 [gun=-0.1,-0.3,0]  drukuje najbliższą pozę bez błędów.
## Wynik ze zdjęcia trafia do godot/wzory/<wzor>.json i do scripts/match/PhotoPoses.gd, skąd biorą go ruchy.

const OUT := "res://godot/scripts/match/PhotoPoses.gd"
const TURNS := ["pelvis", "chest", "head", "tl", "tr"]
const AIMS := ["kl", "kr", "el", "er", "pl", "pr", "dl", "dr", "aim", "top"]

var man: SoldierBody
var spec: Dictionary
var act := ""
var clip: Dictionary
var bones: Array[Transform3D] = []
var start: Dictionary = {}


func _run() -> void:
	var name := "kucki"
	var id := "us_rifle"
	var long := 45.0
	var fresh := false
	var repair := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=")
		if pair.size() == 2:
			repair[pair[0]] = pair[1]
		if arg.begins_with("wzor="):
			name = arg.trim_prefix("wzor=")
		elif arg.begins_with("model="):
			id = arg.trim_prefix("model=")
		elif arg.begins_with("s="):
			long = float(arg.trim_prefix("s="))
		elif arg == "od_nowa":
			fresh = true
	if repair.has("popraw"):
		spec = {"act": repair.popraw, "at": float(repair.get("at", "0")), "points": {}, "free": Array(repair.free.split(",")), "fixed": {}, "camera": [0, 0]}
	else:
		spec = PhotoMatch.load_spec(name)
	act = spec.act
	man = SoldierBody.new()
	await man.load_model(self, id)
	clip = SoldierPose.library()[act]
	await man.start(act, id)
	await man.at(spec.at)
	var base := _key_at(clip.keys, spec.at)
	var values := {}
	for field: String in spec.free:
		values[field] = base.get(field)
	for field: String in spec.fixed:
		values[field] = spec.fixed[field]
	if spec.has("pose") and not fresh:
		for field: String in spec.pose:
			values[field] = _read_value(spec.pose[field])
	for field: String in spec.free:
		if repair.has(field):
			var parts: PackedFloat64Array = repair[field].split_floats(",")
			values[field] = Vector3(parts[0], parts[1], parts[2])
	start = values.duplicate()
	var camera: Array = spec.camera.duplicate()
	clip.prop = [-INF, INF]
	if spec.get("mouth", false):                                   # zdjęcie nie mówi, jak daleko od twarzy jest dłoń
		clip.glow = [[-INF, INF]]
	man.pose.breath = 0.0
	for i in man.skeleton.get_bone_count():
		bones.append(man.skeleton.get_bone_pose(i))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var best := _cost(base, values, camera)
	print("start: koszt %.4f, zdjęcie %.3f m" % [best.cost, best.photo])
	# Pierwsza połowa czasu: niezależne podejścia z różnych stron, w drugiej dopracowanie najlepszego.
	var runs: Array = []
	for yaw: float in [0.0, -30.0, 30.0, -55.0, 0.0]:
		var one := _search(base, values, [camera[0] + yaw, camera[1]], long * 0.1, 0.16, rng)
		print("  podejście %d°: koszt %.4f, zdjęcie %.3f m, kamera %d°" % [camera[0] + yaw, one.got.cost, one.got.photo, one.camera[0]])
		runs.append(one)
	runs.sort_custom(func(x, y): return x.got.cost < y.got.cost)
	var second := _search(base, runs[1].values, runs[1].camera, long * 0.2, 0.05, rng)
	var first := _search(base, runs[0].values, runs[0].camera, long * 0.3, 0.05, rng)
	best = first if first.got.cost < second.got.cost else second
	values = best.values
	camera = best.camera
	var last := _cost(base, values, camera)
	print("koniec: koszt %.4f, zdjęcie %.3f m, najgorzej %s, kamera %d° i %d°" % [last.cost, last.photo, last.worst, camera[0], camera[1]])
	for part: Array in last.bad:
		print("  zostaje: ", part[0], " ", part[1])
	for name2: String in last.off:
		print("    %-11s %.3f" % [name2, last.off[name2]])
	if repair.has("popraw"):
		var line: PackedStringArray = []
		for field: String in spec.free:
			line.append("\"%s\": Vector3(%.2f, %.2f, %.2f)" % [field, values[field].x, values[field].y, values[field].z])
		print("POPRAWKA ", act, " ", spec.at, "  ", ", ".join(line))
		man.free_all()
		quit()
		return
	spec["camera"] = [snappedf(camera[0], 0.1), snappedf(camera[1], 0.1)]
	spec["error"] = snappedf(last.photo, 0.001)
	var pose_out := {}
	for field: String in values:
		var value: Variant = values[field]
		pose_out[field] = [snappedf(value.x, 0.001), snappedf(value.y, 0.001), snappedf(value.z, 0.001)] if value is Vector3 else value
	spec["pose"] = pose_out
	var file := FileAccess.open(PhotoMatch.DIR + name + ".json", FileAccess.WRITE)
	file.store_string(JSON.stringify(spec, "", false, true) + "\n")
	file.close()
	_write_all()
	man.free_all()
	quit()


## Losowe szukanie: co próbę rusza się jedno do trzech pól albo kamera, krok maleje z czasem, zostaje tylko poprawa.
func _search(base: SoldierPose.P, values: Dictionary, camera: Array, long: float, stride: float, rng: RandomNumberGenerator) -> Dictionary:
	var pitch: Array = spec.get("pitch", [-5, 35])
	var fields: Array = spec.free
	var best := _cost(base, values, camera)
	var since := Time.get_ticks_msec()
	while Time.get_ticks_msec() - since < long * 1000.0:
		var done := (Time.get_ticks_msec() - since) / (long * 1000.0)
		var step := lerpf(stride, 0.006, sqrt(done)) * exp(rng.randfn() * 0.8)
		var next := values.duplicate()
		var view := camera.duplicate()
		for k in rng.randi_range(1, 3):
			if rng.randf() < 0.12:
				view[0] += rng.randfn() * step * 120.0
				view[1] = clampf(view[1] + rng.randfn() * step * 60.0, pitch[0], pitch[1])
			else:
				var field: String = fields[rng.randi() % fields.size()]
				var by := Vector3(rng.randfn(), rng.randfn(), rng.randfn()) * step * (2.2 if field in TURNS else (4.0 if field in AIMS else 1.0))
				if rng.randf() < 0.5:
					by *= [Vector3.RIGHT, Vector3.UP, Vector3.BACK][rng.randi() % 3]
				var value: Vector3 = values[field] + by
				next[field] = value.limit_length(1.5) if field in AIMS else value
		var got := _cost(base, next, view)
		if got.cost < best.cost:
			best = got
			values = next
			camera = view
	return {"got": best, "values": values, "camera": camera}


static func _read_value(value: Variant) -> Variant:
	return Vector3(value[0], value[1], value[2]) if value is Array else value


## Poza klucza, który w tej chwili ma największą wagę.
func _key_at(keys: Array, t: float) -> SoldierPose.P:
	var best: Array = keys[0]
	for key: Array in keys:
		if absf(key[0] - t) < absf(best[0] - t):
			best = key
	return best[1]


func _cost(base: SoldierPose.P, values: Dictionary, camera: Array) -> Dictionary:
	var p := SoldierPose.P.new(values, base)
	if p.br > 0.5:
		SoldierPose.on_barrel(p, 1, spec.get("along_r", 0.17), Vector3(-1, 0, 0.15))
	if p.bl > 0.5:
		SoldierPose.on_barrel(p, 0, spec.get("along_l", 0.30), Vector3(1, 0, 0.15))
	clip.keys = [[0.0, p], [1.0, p]]
	var pose := man.pose
	pose.fits.clear()
	pose.time = 0.5
	pose.fade = 1.0
	pose.influence = 1.0
	for i in bones.size():
		man.skeleton.set_bone_pose(i, bones[i])
	pose._process_modification()
	man._read()
	var at := PhotoMatch.points(pose, act)
	var seen := PhotoMatch.compare(at, spec, camera)
	var out := {"photo": seen.error, "worst": seen.worst, "off": seen.off, "bad": []}
	var cost: float = seen.square * 100.0
	for rule: String in man.shown:
		if RULES.has(rule) and man.shown[rule] is Array and RULES[rule][0] > 0.0:
			var over: float = man.shown[rule][0] / RULES[rule][0] - float(spec.get("margin", 0.7))
			if over > 0.0:
				cost += over * over * 2.0 + over * 0.2
				if over > 0.3:
					out.bad.append([RULES[rule][1], man.shown[rule]])
	for touch: Array in PhotoMatch.touches(at, spec):
		var gap := absf(touch[2])
		cost += gap * gap * 60.0
		if gap > 0.05:
			out.bad.append(["styk %s i %s" % [touch[0], touch[1]], touch[2]])
	for order: Array in PhotoMatch.hidden(at, spec, seen):
		cost += order[2] * order[2] * 60.0
		if order[2] > 0.04:
			out.bad.append(["%s ma być przed %s" % [order[0], order[1]], order[2]])
	# Czego zdjęcie nie mówi (głębia, skręty), zostaje blisko punktu wyjścia i wygody stawów.
	for field: String in spec.free:
		cost += (values[field] - start[field]).length_squared() * ((0.004 if field in AIMS else 0.03) if not spec.points.is_empty() else (0.05 if field in AIMS else 1.0))
	for field: String in spec.get("prior", {}):
		var hint: Array = spec.prior[field]
		cost += (values[field] - Vector3(hint[0], hint[1], hint[2])).length_squared() * hint[3]
	for side in 2:
		var arm: Array = CrewPose.ARMS[side]
		var m := Anatomy.wrist(man._turn(arm[1]), man._turn(arm[2]), side)
		cost += m.y * m.y * 0.03 + m.z * m.z * 0.08 + m.x * m.x * 0.01
	var bent := (man._turn("Chest").inverse() * man._turn("Head")).get_euler()
	cost += (values.chest as Vector3).z ** 2 * 0.2 + bent.z ** 2 * 0.1 if values.has("chest") else 0.0
	out["cost"] = cost
	return out


## Wszystkie wzory w jednym skrypcie gry.
static func _write_all() -> void:
	var text := "class_name PhotoPoses\nextends RefCounted\n## Pozy dopasowane do zdjęć. Plik pisze tests/pose_fit.gd z godot/wzory/*.json; ręcznych zmian nie ma sensu robić.\n\nconst POSES := {\n"
	var files := Array(DirAccess.get_files_at(PhotoMatch.DIR))
	files.sort()
	for file: String in files:
		if not file.ends_with(".json"):
			continue
		var one := PhotoMatch.load_spec(file.trim_suffix(".json"))
		if not one.has("pose"):
			continue
		var parts: PackedStringArray = []
		for field: String in one.pose:
			var value: Variant = one.pose[field]
			parts.append("\"%s\": %s" % [field, "Vector3(%s, %s, %s)" % value if value is Array else str(value)])
		text += "\t\"%s\": {%s},\n" % [file.trim_suffix(".json"), ", ".join(parts)]
	var out := FileAccess.open(OUT, FileAccess.WRITE)
	out.store_string(text + "}\n")
	out.close()
