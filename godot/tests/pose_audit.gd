extends SceneTree
## Audyt ruchów żołnierza: czy człowiek tak może i czy naprawdę trzyma to, co niesie. Mierzy gotowy szkielet, nie zamiar.
## godot --headless --path . --fixed-fps 30 --script godot/tests/pose_audit.gd [-- act=smoke,map model=us_rifle all zapisz]
## Bez argumentów: wszystkie ruchy na jednym modelu US i jednym VDV. Kod wyjścia 1, gdy cokolwiek jest poza normą.

const MODELS := ["us_rifle", "vdv_rifle"]
const STEP := 0.10
## Miara: [granica, opis, jednostka]
const RULES := {
	"wrist": [0.12, "nadgarstek albo przedramię poza zakresem", "rad"],
	"shoulder": [0.15, "ramię wykręcone w barku", "rad"],
	"neck": [0.15, "głowa poza zakresem szyi", "rad"],
	"knee": [0.10, "kolano poza zakresem", "rad"],
	"ankle": [0.15, "kostka poza zakresem", "rad"],
	"grip": [0.03, "dłoń nie leży na chwycie broni", "m"],
	"grip_turn": [0.40, "dłoń na chwycie źle obrócona", "rad"],
	"thing": [0.05, "rzecz nie jest trzymana", "m"],
	"reading": [0.60, "rzecz odwrócona od oczu", "rad"],
	"inside": [0.045, "ręka w ciele", "m"],
	"gun_inside": [0.05, "karabin w ciele", "m"],
	"floats": [0.05, "karabin wisi nad ziemią zamiast stać", "m"],
	"ground": [0.045, "ciało pod ziemią", "m"],
	"balance": [0.10, "człowiek by się przewrócił", "m"],
	"stiff": [0.0, "poza lustrzana, jak u manekina", "m"],
	"photo": [0.075, "inaczej niż na zdjęciu", "m"],
	"touch": [0.08, "styk albo kolejność inna niż na zdjęciu", "m"],
	"speed": [7.0, "skok", "m/s"],
}

const WORSE := 0.35                 # o tyle granicy miara może drgnąć, zanim uznamy ruch za pogorszony

var found := {}
var models: Array = MODELS
var save := false
var worse := 0


func _initialize() -> void:
	_run.call_deferred()


## Karta tłumaczy, dlaczego tę miarę wolno tu przekroczyć.
static func _allowed(card: Dictionary, rule: String) -> bool:
	return card.get("wolno", {}).has(rule) or (rule == "balance" and card.has("oprzec"))


func _run() -> void:
	var only: PackedStringArray = []
	var verbose := false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("act="):
			only = arg.trim_prefix("act=").split(",")
		elif arg.begins_with("model="):
			models = Array(arg.trim_prefix("model=").split(","))
		elif arg == "zapisz":
			save = true
		elif arg == "all":
			verbose = true
	var acts: Array = SoldierPose.library().keys().filter(func(name): return only.is_empty() or name in only)
	for id: String in models:
		await _model(id, acts)
	var bad := {}
	for name: String in acts:
		for fault in ActCards.faults(name):
			print("ŹLE  %-22s %s" % [name, fault])
			bad[name] = []
	for key: Array in found:
		var card := ActCards.of(key[0])
		if found[key][0] > RULES[key[1]][0] and not _allowed(card, key[1]):
			bad.get_or_add(key[0], []).append([key[1], found[key]])
	for name: String in acts:
		if bad.has(name):
			bad[name].sort_custom(func(a, b): return a[1][0] / RULES[a[0]][0] > b[1][0] / RULES[b[0]][0])
			for one: Array in bad[name]:
				print("ŹLE  %-22s %-44s %5.2f %-4s w %5.1f s  %s" % [name, RULES[one[0]][1], one[1][0], RULES[one[0]][2], one[1][1], one[1][2]])
		elif verbose:
			print("OK   ", name)
	_against_base(acts, bad)
	var bare: Array = acts.filter(func(name: String) -> bool: return not ActCards.of(name).has("wzor"))
	if not bare.is_empty():
		print("BEZ WZORU ZE ZDJĘCIA (%d z %d): poprawne anatomicznie, ale naturalności nikt nie sprawdził: %s" % [bare.size(), acts.size(), ", ".join(bare)])
	var sums := {}
	for name: String in bad:
		for one: Array in bad[name]:
			sums[one[0]] = sums.get(one[0], 0) + 1
	print("pose_audit: %d ruchów, poprawnych %d, błędy: %s" % [acts.size(), acts.size() - bad.size(), sums])
	if worse > 0:
		print("pose_audit: %d miar gorszych niż zapisane" % worse)
	quit(1 if not bad.is_empty() or worse > 0 else 0)


## Pamięć o tym, jak dobre było już ostatnio: ruch, któremu pogorszyła się miara, nie przechodzi, nawet jeśli mieści się w granicy.
## Świadomą zmianę zapisuje się parametrem `zapisz` (tylko ruchy bez błędów).
func _against_base(acts: Array, bad: Dictionary) -> void:
	var path := "res://godot/wzory/miary_%s.json" % models[0]
	var base := {}
	for id: String in models:                                     # dwa modele naraz: liczy się gorszy z nich
		var file := "res://godot/wzory/miary_%s.json" % id
		var one: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file)) if FileAccess.file_exists(file) else {}
		for name: String in one:
			for rule: String in one[name]:
				var kept: Dictionary = base.get_or_add(name, {})
				kept[rule] = maxf(kept.get(rule, 0.0), one[name][rule])
	if save and models.size() > 1:
		print("zapisz: podaj jeden model, np. model=us_rifle")
		save = false
	for name: String in acts:
		var now := {}
		for rule: String in RULES:
			if found.has([name, rule]):
				now[rule] = snappedf(maxf(found[[name, rule]][0], 0.0), 0.001)
		if save and not bad.has(name):
			base[name] = now
		elif base.has(name):
			for rule: String in now:
				if _allowed(ActCards.of(name), rule):
					continue
				var was: float = base[name].get(rule, 0.0)
				if now[rule] > was + RULES[rule][0] * WORSE and not (bad.has(name) and bad[name].any(func(one: Array) -> bool: return one[0] == rule)):
					worse += 1
					print("GORZEJ %-20s %-44s było %.3f, jest %.3f %s w %.1f s  %s" % [name, RULES[rule][1], was, now[rule], RULES[rule][2], found[[name, rule]][1], found[[name, rule]][2]])
		elif not bad.has(name):
			print("NOWY   %-20s bez zapisanych miar: obejrzyj arkusz i uruchom z `zapisz`" % name)
	if save:
		var file := FileAccess.open(path, FileAccess.WRITE)
		file.store_string(JSON.stringify(base, "\t", true) + "\n")
		file.close()


func _note(act: String, rule: String, value: float, at: float, where: String) -> void:
	var key := [act, rule]
	if not found.has(key) or value > found[key][0]:
		found[key] = [value, at, where]


func _model(id: String, acts: Array) -> void:
	var man := SoldierBody.new()
	if not await man.load_model(self, id):
		print("ŹLE  brak modelu ", id)
		return
	for act: String in acts:
		var clip: Dictionary = SoldierPose.library()[act]
		await man.start(act, id)
		var long: float = clip.keys[-1][0]
		var from := 0.0
		var t := from
		var last := {}
		while t < long:
			var now: Dictionary = await man.at(t)
			for rule: String in now:
				if rule == "balance" and (last.is_empty() or now.mass.distance_to(last.mass) / STEP > 0.10):
					continue                                      # w ruchu trzyma go rozpęd
				if RULES.has(rule) and now[rule] is Array:
					_note(act, rule, now[rule][0], t, now[rule][1])
			if not last.is_empty():
				for bone: String in now.points:
					_note(act, "speed", now.points[bone].distance_to(last.points[bone]) / STEP, t, bone)
				if now.mass.distance_to(last.mass) / STEP < 0.02 and not ActCards.of(act).has("symetria"):
					_note(act, "stiff", 0.05 - now.mirror, t, "lewa i prawa różnią się średnio o %.3f m" % now.mirror)
			last = now
			t += STEP
		var photo: Dictionary = ActCards.of(act).get("wzor", {})
		if not photo.is_empty() and photo.act == act and id == "us_rifle":      # na tym człowieku dopasowuje pose_fit
			var spec := PhotoMatch.load_spec(photo.plik)
			await man.at(spec.at)
			var seen: Dictionary = man.shown.photo
			_note(act, "photo", seen.error, spec.at, "%s: najgorzej %s %.2f m" % [photo.plik, seen.worst, seen.off[seen.worst]])
			for touch: Array in PhotoMatch.touches(man.shown.where, spec):
				_note(act, "touch", absf(touch[2]), spec.at, "%s: styk %s i %s" % [photo.plik, touch[0], touch[1]])
			for order: Array in PhotoMatch.hidden(man.shown.where, spec, seen):
				_note(act, "touch", order[2], spec.at, "%s: %s ma być przed %s" % [photo.plik, order[0], order[1]])
	man.free_all()


## Jeden człowiek do mierzenia.
class SoldierBody:
	var pose: SoldierPose
	var skeleton: Skeleton3D
	var node: Node3D
	var tree: SceneTree
	var things: Array = []
	var shown: Dictionary = {}
	var act := ""
	var spec_name := ""
	var spec := {}


	func load_model(owner: SceneTree, id: String) -> bool:
		tree = owner
		var view: Node3D = load("res://godot/scripts/match/UnitView.gd").new()
		owner.root.add_child(view)
		view.setup({"id": id, "type": id, "side": "US", "kind": "infantry", "posture": "stand", "phase": "stationary", "suppression": 0}, {"id": id, "label": id, "assetCategory": "character"}, Flat.new())
		node = view
		await owner.process_frame
		view.set_process(false)
		var i: int = 1
		for k in view.squad.member_nodes.size():
			if String(view.squad.member_nodes[k].get_meta("weapon", "")) in ["m16a1", "ak74", "ak74s", "aks74"]:
				i = k
				break
		pose = view.life.pose_of(i)
		skeleton = pose.get_skeleton()
		var player: AnimationPlayer = view.squad.players[i]
		player.play("idle")
		player.seek(0.0, true)
		player.speed_scale = 0.0
		skeleton.skeleton_updated.connect(_read)
		return true


	func start(name: String, id: String) -> void:
		for thing: Node in things:
			if is_instance_valid(thing):
				thing.free()
		act = name
		spec_name = ActCards.of(name).get("wzor", {}).get("plik", "")
		spec = PhotoMatch.load_spec(spec_name) if spec_name != "" else {}
		pose.act_name = ""
		pose.influence = 0.0
		pose.before = []
		pose.mix = []
		pose.unarmed = false
		pose.act(name)
		things = SquadLife.equip(pose, name, "us" if id.begins_with("us_") else "su")


	func at(t: float) -> Dictionary:
		pose.time = t
		pose.fade = 1.0
		pose.influence = 1.0
		pose.want = 1.0
		pose.active = true
		shown = {}
		for tries in 3:
			await tree.process_frame
		return shown


	func _bone(name: String) -> Transform3D:
		return skeleton.get_bone_global_pose(pose.bones[name])


	func _turn(name: String) -> Quaternion:
		return (_bone(name).basis.orthonormalized() * (pose.rest[name] as Transform3D).basis.orthonormalized().inverse()).get_rotation_quaternion()


	## Odległość punktu od odcinka minus promień: ujemna znaczy, że punkt jest w środku bryły.
	static func _gap(p: Vector3, a: Vector3, b: Vector3, r: float) -> float:
		var t := clampf((p - a).dot(b - a) / maxf((b - a).length_squared(), 0.000001), 0.0, 1.0)
		return p.distance_to(a.lerp(b, t)) - r


	func _read() -> void:
		var out := {}
		var s := pose.size
		var worst := func(rule: String, value: float, what: String) -> void:
			if not out.has(rule) or value > out[rule][0]:
				out[rule] = [value, what]
		var trunk := _turn("Chest")
		var gun := _bone("item_held")
		var mix: Array = pose.mix
		var hips := _bone("Hips")
		var chest := _bone("Chest")
		var skull := _bone("Head")
		var turned := Basis(trunk)
		# Tułów jako dwa grube odcinki od miednicy do mostka, głowa jako kula z hełmem.
		var belly: Vector3 = hips.origin + Basis(_turn("Hips")) * Vector3(0, 0.04, -0.01) * s
		var sternum: Vector3 = chest.origin + turned * Vector3(0, 0.07, 0.0) * s
		var brain: Vector3 = skull.origin + Basis(_turn("Head")) * Vector3(0, 0.07, 0.025) * s
		for side in 2:
			var arm: Array = CrewPose.ARMS[side]
			var hand := "lewa" if side == 0 else "prawa"
			var m := Anatomy.wrist(_turn(arm[1]), _turn(arm[2]), side)
			worst.call("wrist", Anatomy.wrist_excess(m), "%s: odwrócenie %d°, zgięcie %d°, odchylenie %d°" % [hand, rad_to_deg(m.x), rad_to_deg(m.y), rad_to_deg(m.z)])
			var twist := Anatomy.arm_turn(trunk, _turn(arm[0]))
			worst.call("shoulder", Anatomy.arm_excess(twist), "%s %d°" % [hand, rad_to_deg(twist)])
			var wrist_at := _bone(arm[2]).origin
			var elbow := _bone(arm[1]).origin
			var palm := wrist_at + _bone(arm[2]).basis.orthonormalized() * ((pose.rest[arm[2]] as Transform3D).basis.orthonormalized().inverse() * Vector3(0.08 if side == 0 else -0.08, 0, 0)) * s
			for part: Array in [["dłoń", palm, 0.02], ["nadgarstek", wrist_at, 0.025], ["łokieć", elbow, 0.03]]:
				worst.call("inside", -_gap(part[1], belly, sternum, 0.105 * s) - 0.0, "%s %s w tułowiu" % [hand, part[0]])
				worst.call("inside", -_gap(part[1], brain, brain, 0.095 * s), "%s %s w głowie" % [hand, part[0]])
				for leg: Array in CrewPose.LEGS:
					worst.call("inside", -_gap(part[1], _bone(leg[0]).origin, _bone(leg[1]).origin, 0.065 * s), "%s %s w udzie" % [hand, part[0]])
				worst.call("ground", part[2] - (part[1] as Vector3).y, "%s %s" % [hand, part[0]])
			# Dłoń na łożu
			var on := 0.0
			for part: Array in mix:
				on += (part[0].bl if side == 0 else part[0].br) * part[1]
			if on > 0.99 and not pose.unarmed:
				var spot := gun.affine_inverse() * palm
				worst.call("grip", maxf(Vector2(spot.x, spot.y).length() - 0.075, maxf(0.02 - spot.z, spot.z - pose.gun_ends.y + 0.08)), "%s na łożu: %.2f od osi lufy, %.2f przed chwytem" % [hand, Vector2(spot.x, spot.y).length(), spot.z])
			# Chwyt broni
			var hold := 1.0
			for part: Array in mix:
				var one: float = (part[0].gl if side == 0 else part[0].gr) * part[0].firm
				hold = minf(hold, one) if absf(part[1]) > 0.002 else hold
			if hold > 0.99 and not pose.unarmed:
				var want: Transform3D = gun * pose.grips[side]
				var off := (want.basis.orthonormalized() * _bone(arm[2]).basis.orthonormalized().inverse()).get_rotation_quaternion()
				if side == 1:
					worst.call("grip", want.origin.distance_to(wrist_at), "%s: %.2f m od barku, ręka ma %.2f" % [hand, want.origin.distance_to(_bone(arm[0]).origin), _reach_of(arm)])
					worst.call("grip_turn", off.get_angle(), hand)
				else:
					# Łoże można objąć z dowolnej strony i bliżej magazynka: liczy się odległość od osi lufy i ułożenie w poprzek.
					var here := gun.affine_inverse() * palm
					var there := gun.affine_inverse() * (want * ((pose.rest[arm[2]] as Transform3D).basis.orthonormalized().inverse() * Vector3(0.08, 0, 0) * s))
					var along := here.z - there.z
					worst.call("grip", maxf(absf(Vector2(here.x, here.y).length() - Vector2(there.x, there.y).length()), maxf(along - 0.02, -along - 0.14)), "%s: wzdłuż łoża %.2f, od osi %.2f zamiast %.2f, %.2f m od barku" % [hand, along, Vector2(here.x, here.y).length(), Vector2(there.x, there.y).length(), wrist_at.distance_to(_bone(arm[0]).origin)])
					var axis := gun.basis.orthonormalized().z
					worst.call("grip_turn", (off * axis).angle_to(axis), hand)
		# Karabin: oś od kolby do wylotu w tułowiu, głowie i udach
		var fwd := gun.basis.orthonormalized().z
		for k in 12:
			var spot := gun.origin + fwd * lerpf(pose.gun_ends.x, pose.gun_ends.y, k / 11.0)
			worst.call("gun_inside", -_gap(spot, belly, sternum, 0.09 * s), "w tułowiu")
			worst.call("gun_inside", -_gap(spot, brain, brain, 0.095 * s), "w głowie")
			for leg: Array in CrewPose.LEGS:
				worst.call("gun_inside", -_gap(spot, _bone(leg[0]).origin, _bone(leg[1]).origin, 0.05 * s), "w udzie")
			worst.call("ground", 0.01 - spot.y, "karabin")
		var stands := 0.0
		for part: Array in mix:
			stands += part[0].butt * part[1]
		if ActCards.of(act).get("kolba", false) and stands > 0.97:
			worst.call("floats", absf((gun.origin + fwd * pose.gun_ends.x).y), "kolba na %.2f m" % (gun.origin + fwd * pose.gun_ends.x).y)
		# Szyja, nogi
		var neck: Vector3 = (Basis(trunk).inverse() * Basis(_turn("Head"))).get_euler()
		worst.call("neck", maxf(absf(neck.y) - Anatomy.NECK_YAW, maxf(neck.x - Anatomy.NECK_DOWN, -neck.x - Anatomy.NECK_UP)), "skręt %d°, pochylenie %d°" % [rad_to_deg(neck.y), rad_to_deg(neck.x)])
		for side in 2:
			var leg: Array = CrewPose.LEGS[side]
			var thigh := (_bone(leg[1]).origin - _bone(leg[0]).origin).normalized()
			var shin := (_bone(leg[2]).origin - _bone(leg[1]).origin).normalized()
			worst.call("knee", thigh.angle_to(shin) - Anatomy.KNEE, "zgięcie %d°" % rad_to_deg(thigh.angle_to(shin)))
			var toes := Basis(_turn(leg[2])) * Vector3.BACK
			var up := PI * 0.5 - toes.angle_to(-shin)              # + palce ku goleni
			worst.call("ankle", maxf(up - Anatomy.ANKLE_UP, -up - Anatomy.ANKLE_DOWN), "%s, palce ku goleni %d°" % ["lewa" if side == 0 else "prawa", rad_to_deg(up)])
			worst.call("ground", 0.05 - _bone(leg[1]).origin.y, "kolano")
			worst.call("ground", 0.045 - _bone(leg[2]).origin.y, "stopa")
		worst.call("ground", 0.10 - hips.origin.y, "biodra")
		out["mass"] = Vector2.ZERO
		_balance(out, worst, hips, sternum, brain)
		_things(worst, skull)
		out["mirror"] = _mirror()
		var photo: Dictionary = ActCards.of(act).get("wzor", {})
		if not photo.is_empty() and photo.act == act and spec_name != "":
			out["where"] = PhotoMatch.points(pose, act)
			out["photo"] = PhotoMatch.compare(out.where, spec, spec.camera)
		out["points"] = {"Head": skull.origin, "LeftHand": _bone("LeftHand").origin, "RightHand": _bone("RightHand").origin, "Hips": hips.origin}
		shown = out


	## Środek masy nad podparciem: stopy, kolana, pośladki i dłonie, które dotykają ziemi.
	func _balance(out: Dictionary, worst: Callable, hips: Transform3D, sternum: Vector3, brain: Vector3) -> void:
		var legs := 0.0
		for part: Array in pose.mix:
			legs += part[1] if part[0].legs else 0.0
		if legs < 0.95:
			return
		var mass := hips.origin * 0.30 + sternum * 0.30 + brain * 0.08
		var stands: Array[Vector2] = []
		for side in 2:
			var arm: Array = CrewPose.ARMS[side]
			var leg: Array = CrewPose.LEGS[side]
			mass += (_bone(arm[0]).origin + _bone(arm[1]).origin) * 0.5 * 0.03 + (_bone(arm[1]).origin + _bone(arm[2]).origin) * 0.5 * 0.03
			mass += (_bone(leg[0]).origin + _bone(leg[1]).origin) * 0.5 * 0.06 + (_bone(leg[1]).origin + _bone(leg[2]).origin) * 0.5 * 0.04
			var foot := _bone(leg[2]).origin
			var tip := foot + Basis(_turn(leg[2])) * Vector3(0, -0.07, 0.16) * pose.size
			if foot.y < 0.20:
				stands.append(Vector2(foot.x, foot.z))
			if tip.y < 0.10:
				stands.append(Vector2(tip.x, tip.z))
			for joint: Vector3 in [_bone(leg[1]).origin, _bone(arm[2]).origin, _bone(arm[1]).origin]:
				if joint.y < 0.16:
					stands.append(Vector2(joint.x, joint.z))
		if hips.origin.y < 0.28:
			stands.append(Vector2(hips.origin.x, hips.origin.z - 0.05))
			stands.append(Vector2(hips.origin.x, hips.origin.z + 0.05))
		if sternum.y < 0.30:                                    # leży: opiera się piersią albo bokiem
			stands.append(Vector2(sternum.x, sternum.z))
		if stands.size() < 2:
			return
		var at := Vector2(mass.x, mass.z)
		out.mass = at
		var hull := Geometry2D.convex_hull(PackedVector2Array(stands))
		var away := 0.0
		if hull.size() < 4 or not Geometry2D.is_point_in_polygon(at, hull):
			away = INF
			for k in hull.size() - 1:
				away = minf(away, at.distance_to(Geometry2D.get_closest_point_to_segment(at, hull[k], hull[k + 1])))
		worst.call("balance", away, "środek ciężaru %.2f, %.2f; kolana na %.2f i %.2f m; oparcie %s" % [at.x, at.y, _bone("LeftLowerLeg").origin.y, _bone("RightLowerLeg").origin.y, stands.map(func(v): return v.snapped(Vector2.ONE * 0.01))])


	## Jak bardzo lewa strona jest odbiciem prawej: średnia odległość stawów od lustra, metry.
	func _mirror() -> float:
		var sum := 0.0
		var pairs := [["LeftLowerArm", "RightLowerArm"], ["LeftHand", "RightHand"], ["LeftLowerLeg", "RightLowerLeg"], ["LeftFoot", "RightFoot"]]
		var middle := _bone("Hips").origin.x
		for pair: Array in pairs:
			var a := _bone(pair[0]).origin
			var b := _bone(pair[1]).origin
			sum += Vector3(2.0 * middle - a.x, a.y, a.z).distance_to(b)
		return sum / pairs.size() / pose.size


	func _things(worst: Callable, skull: Transform3D) -> void:
		if pose.held == null or not is_instance_valid(pose.held) or not pose.held.visible:
			return
		var eyes: Vector3 = skull.origin + Basis(_turn("Head")) * Vector3(0, 0.04, 0.085)
		var thing: Transform3D = pose.held.transform
		if act == "map":
			for side in 2:
				var near := INF
				for z in 7:
					near = minf(near, _pinch(side).distance_to(thing * Vector3(0.19 if side == 0 else -0.19, 0, lerpf(-0.14, 0.14, z / 6.0))))
				worst.call("thing", near, "mapa, %s dłoń" % ["lewa" if side == 0 else "prawa"])
			worst.call("reading", thing.basis.orthonormalized().y.angle_to((eyes - thing.origin).normalized()), "mapa: strona z rysunkiem")
			worst.call("reading", (thing.basis.orthonormalized().z.angle_to(Vector3.UP)) - 1.0, "mapa do góry nogami")
			return
		# Każda inna rzecz: bryła styka się z wnętrzem dłoni albo z palcami i nie siedzi w nadgarstku; przy ustach nie musi być w ręce.
		var kind: String = ActCards.of(act).get("rzecz", "")
		var need: Dictionary = ActCards.THINGS.get(kind, {})
		if need.get("hands", []) != [0]:
			return
		var s := pose.size
		var mouth := skull * (SoldierPose.LIPS * s)
		var box := _box(pose.held)
		var at_mouth: bool = need.get("at", "") == "lips" and _to_box(thing, box, mouth) < 0.03
		var hand := _bone("LeftHand") * Transform3D((pose.rest.LeftHand as Transform3D).basis.orthonormalized().inverse())
		var gap := _to_box(thing, box, hand * (Vector3(0.085, -0.03, 0.01) * s))
		if need.has("fingers"):
			gap = minf(_to_box(thing, box, _pinch(0)), _to_box(thing, box, _bone("finger2_2_l").origin.lerp(_bone("finger3_2_l").origin, 0.5)))
		if kind == "cigarette":
			for part: Array in SoldierPose.library()[act].get("glow", []):
				if pose.time >= part[0] and pose.time <= part[1]:
					worst.call("thing", thing.origin.distance_to(mouth), "zaciąga się, a papieros jest poza ustami")
		if not (at_mouth and need.has("fingers")):
			worst.call("thing", gap, "%s poza dłonią" % kind)
		worst.call("thing", 0.1 if not need.has("fingers") and _to_box(thing, box, hand.origin) < 0.012 else 0.0, "%s w nadgarstku" % kind)


	func _box(thing: Node3D) -> AABB:
		for part: Node in [thing] + thing.find_children("*", "MeshInstance3D", true, false):
			if part is MeshInstance3D:
				return (part as MeshInstance3D).get_aabb()
		return AABB()


	func _to_box(at: Transform3D, box: AABB, point: Vector3) -> float:
		var p := at.affine_inverse() * point
		return p.distance_to(p.clamp(box.position, box.end))


	func _reach_of(arm: Array) -> float:
		return (pose.rest[arm[0]] as Transform3D).origin.distance_to((pose.rest[arm[2]] as Transform3D).origin)


	## Miejsce między kciukiem a palcem wskazującym.
	func _pinch(side: int) -> Vector3:
		var l := "l" if side == 0 else "r"
		return (_bone("finger1_3_" + l).origin + _bone("finger2_2_" + l).origin) * 0.5


	func free_all() -> void:
		node.queue_free()


class Flat extends RefCounted:
	func height_at(_x: float, _z: float) -> float: return 0.0
