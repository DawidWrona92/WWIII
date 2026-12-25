class_name SquadLife
extends RefCounted
## Zachowanie ludzi w oddziale ponad klipami: strach, korzystanie z osłony, postój. Niczego nie rozstrzyga: postawę, ogień
## i przyduszenie podaje symulacja, tu widać, co robi z nimi każdy człowiek z osobna.

const RANGE_M := 120.0              # dalej od kamery zostają same klipy
const MOST := 44                    # tylu ludzi naraz na mapie robi coś ponad klip
const CALM_MOST := 24
const PINNED := 65.0
const SHAKEN := 35.0
const LOW := ["cower", "panic", "prone_nervous", "lying", "dive", "prone_reload", "crawl"]
const HUDDLED := ["cover_sit", "cover_sit_low", "duck"]
const DRAG_M := 3.5                  # tyle ranny jest odciągany od ognia
const DRAG_SPEED := 0.75
const QUIET_S := 25.0                # po tylu sekundach spokoju część ludzi zarzuca broń na plecy
const HELD := {"binoculars": "binocular", "drink": "canteen_%s", "throw": "smoke_can_%s"}
const WEAPONS := "res://assets/out/weapons/"

static var busy_total := 0
static var busy_frame := -1
static var busy_now := 0

var view: Node3D
var squad: SquadController
var poses: Dictionary = {}          # numer -> SoldierPose
var nerve: Array[float] = []        # odwaga człowieka 0..1
var stress := 0.0                   # z widzianych pocisków, 0..100
var jump: Dictionary = {}           # numer -> ile sekund jeszcze się kuli po wybuchu
var calm_in: Dictionary = {}        # numer -> za ile sekund następna drobna czynność
var role: Dictionary = {}           # numer -> [ruch za osłoną, ile jeszcze]
var fighting: Dictionary = {}       # numer -> ile sekund strzela, więc bez ruchów
var was_pose: Dictionary = {}
var things: Dictionary = {}         # numer -> przedmiot w dłoni
var gaps: Array = []                # odległość każdego miejsca od ściany osłony
var ends: Array = []                # droga wzdłuż ściany do jej bliskiego końca, zero = daleko
var cover_height := 0.0
var signal_in := 0.0
var quiet := 0.0                    # sekundy bez strzału i ostrzału
var errands: Dictionary = {}        # numer -> {"act", "face"} albo {"act", "body", "left"}: zadanie ważniejsze od reszty
var team: WeaponTeam                # ładowniczy przy moździerzu albo wyrzutni
var rng := RandomNumberGenerator.new()


func _init(owner_view: Node3D) -> void:
	view = owner_view
	squad = view.squad
	team = WeaponTeam.of(view)
	rng.seed = hash(String(view.unit.id))
	for i in squad.member_nodes.size():
		nerve.append(rng.randf())
		calm_in[i] = rng.randf_range(3.0, 16.0)


## Ktoś przejął broń po poległym i ma nowy model: zespół przy broni zbiera się od nowa.
func regroup() -> void:
	for i: int in poses.keys():
		if not is_instance_valid(poses[i]) or poses[i].is_queued_for_deletion() or not squad.member_nodes[i].is_ancestor_of(poses[i]):
			poses.erase(i)
			_drop(i)
			_quit(i)
	if team != null:
		var before := team
		team = WeaponTeam.of(view)
		if team != null:
			team.shot_at = before.shot_at
			team.shots = before.shots
			team.cycle_s = before.cycle_s
		before.leave()


func pose_of(i: int) -> SoldierPose:
	var member: Node3D = squad.member_nodes[i]
	var own: SoldierPose = poses.get(i)
	if own == null or not is_instance_valid(own) or not member.is_ancestor_of(own):
		own = SoldierPose.of(member)
		poses[i] = own
	return own


func act_of(i: int) -> String:
	var own: SoldierPose = poses.get(i)
	return own.act_name if own != null and is_instance_valid(own) and own.acting() else ""


## Pociski lecą w oddział.
func incoming(shots: int) -> void:
	stress = minf(stress + 5.0 * shots, 100.0)
	if stress > 20.0 and rng.randf() < 0.5:
		startle(1.1, 0.35)


## Coś wybuchło blisko: kuli się `share` ludzi, tchórzliwsi pierwsi.
func startle(seconds: float, share := 1.0) -> void:
	for i in nerve.size():
		if nerve[i] < share or rng.randf() < share * 0.5:
			jump[i] = maxf(jump.get(i, 0.0), seconds * rng.randf_range(0.7, 1.3))


func explosion(distance: float) -> void:
	if distance < 70.0:
		stress = minf(stress + 45.0 * (1.0 - distance / 70.0), 100.0)
		startle(lerpf(2.6, 1.0, distance / 70.0), clampf(1.25 - distance / 80.0, 0.3, 1.0))


## Ten człowiek ma teraz strzelać: porzuca, co robił.
func fight(i: int, seconds: float) -> void:
	fighting[i] = seconds
	var own: SoldierPose = poses.get(i)
	if own != null and is_instance_valid(own) and own.acting():
		own.stop()


func reload_lying(i: int) -> void:
	fighting.erase(i)
	if view.near_camera and busy_total < MOST and pose_of(i) != null:
		poses[i].act("prone_reload")


## Kto może teraz strzelić; przyduszeni i spanikowani na końcu.
func readiness(i: int) -> int:
	var doing := act_of(i)
	return 0 if doing == "" else (3 if doing in ["panic", "cower"] else (2 if doing in ["cover_sit", "cover_sit_low", "duck"] else 1))


## Trafiony na leżąco nie wstaje, żeby upaść: wiotczeje tam, gdzie leży. Zwraca fałsz, gdy ma zagrać zwykły klip.
func die(i: int) -> bool:
	var own: SoldierPose = poses.get(i)
	_drop(i)
	_quit(i)
	if team != null:
		team.fell(i)
	if own == null or not is_instance_valid(own):
		if view.member_pose.get(i, "stand") != "prone" or not view.near_camera:
			return false
		own = pose_of(i)
		if own == null:
			return false
	var doing := own.act_name if own.acting() else ""
	if doing == "panic":
		own.act("dead_curled")
	elif doing in LOW or (doing == "" and view.member_pose.get(i, "stand") == "prone"):
		own.act("dead_prone")
	else:
		own.influence = 0.0
		own.want = 0.0
		own.active = false
		return false
	own.tremble = 0.0
	own.freeze()
	if squad.players[i] != null and is_instance_valid(squad.players[i]):
		squad.players[i].pause()          # klip w tle postawiłby zastygłe ciało na nogi
	poses.erase(i)
	view.settling.append(own)
	return true


## Gdzie ten człowiek ma teraz stać poza swoim miejscem w szyku: [punkt, kierunek] albo pusta tablica.
func post(i: int) -> Array:
	if errands.has(i) and errands[i].has("body") and is_instance_valid(errands[i].body):
		var body: Node3D = errands[i].body
		if errands[i].get("drag", 0.0) > 0.0:
			var ahead: Vector3 = body.global_basis.z.slide(Vector3.UP).normalized()
			var behind := body.global_position - ahead * 0.92
			behind.y = view.terrain.height_at(behind.x, behind.z)
			return [behind, ahead]
		var across: Vector3 = body.global_basis.x.slide(Vector3.UP).normalized()
		var along: Vector3 = body.global_basis.z.slide(Vector3.UP).normalized()
		var side := 1.0 if (squad.member_nodes[i].global_position - body.global_position).dot(across) >= 0.0 else -1.0
		if errands[i].has("side"):
			side = errands[i].side
		errands[i]["side"] = side
		var at := body.global_position + along * 0.15 + across * side * 0.62
		at.y = view.terrain.height_at(at.x, at.z)
		return [at, -across * side]
	return team.place(i) if team != null else []


## Rzut granatem dymnym w stronę punktu: jeden człowiek, granat leci łukiem i zostaje na ziemi.
func throw_smoke(at: Vector3) -> void:
	if not view.near_camera or not view.halted or view.garrisoned:
		return
	var able: Array = range(squad.member_nodes.size()).filter(func(i): return squad.alive_mask[i] and not errands.has(i) and not view.boarding_acts.has(i) and not (team != null and team.serving(i)) and view.member_pose.get(i, "stand") != "prone")
	if able.is_empty():
		return
	able.sort_custom(func(a, b): return squad.member_nodes[a].global_position.distance_squared_to(at) < squad.member_nodes[b].global_position.distance_squared_to(at))
	var i: int = able[0]
	var member: Node3D = squad.member_nodes[i]
	var face := (at - member.global_position).slide(Vector3.UP).normalized()
	fighting.erase(i)
	errands[i] = {"act": "throw", "face": face, "left": 1.6, "to": at}


## Ranny upadł: najbliższy nieprzyduszony kolega, a w sekcji sanitarnej sanitariusz, klęka przy nim.
func tend(body: Node3D, seconds: float) -> void:
	if not view.near_camera or maxf(float(view.unit.get("suppression", 0)), stress) >= PINNED:
		return
	var best := -1
	var least := 18.0
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i] or errands.has(i) or view.boarding_acts.has(i) or (team != null and (team.serving(i) or i == team.gunner)):
			continue
		var far: float = squad.member_nodes[i].global_position.distance_to(body.global_position)
		if String(squad.member_nodes[i].get_meta("role_en", "")).contains("Medic"):
			far *= 0.3
		if far < least and nerve[i] > 0.25:
			least = far
			best = i
	if best >= 0:
		errands[best] = {"act": "tend", "body": body, "left": seconds}
		if view.sim_second < view.engaged_until or float(view.unit.get("suppression", 0)) >= 15.0:
			var own: Array = view.settling.filter(func(p): return is_instance_valid(p) and p.act_name == "hurt" and body.is_ancestor_of(p))
			if not own.is_empty():
				errands[best].merge({"drag": DRAG_M, "pose": own[0]})


func _run_errand(i: int, dt: float) -> void:
	var job: Dictionary = errands[i]
	job.left -= dt
	if job.left <= 0.0 or not view.halted or (job.has("body") and not is_instance_valid(job.body)) or view.boarding_acts.has(i):
		_let_go(job)
		errands.erase(i)
		return
	if job.get("drag", 0.0) > 0.0:
		_haul(i, job, dt)
	if job.act == "throw" and not job.has("gone") and act_of(i) == "throw" and poses[i].time >= SoldierPose.library()["throw"].prop[1]:
		job.gone = true
		_fly(i, poses[i], job.to)


func _quit(i: int) -> void:
	if errands.has(i):
		_let_go(errands[i])
		errands.erase(i)


func _haul(i: int, job: Dictionary, dt: float) -> void:
	var hurt_man: SoldierPose = job.pose if is_instance_valid(job.pose) else null
	if hurt_man == null or not hurt_man.active:                  # leży już nieruchomo
		job.drag = 0.0
		return
	var member: Node3D = squad.member_nodes[i]
	var spot := post(i)
	if job.act != "drag":
		if view.member_moving.has(i) or Vector2(member.global_position.x - spot[0].x, member.global_position.z - spot[0].z).length() > 0.35:
			return
		job.act = "drag"
		hurt_man.freezing = false
		hurt_man.act("dragged")
		return
	if poses[i].influence < 1.0 or hurt_man.fade < 1.0:
		return
	var step: float = minf(DRAG_SPEED * dt, job.drag)
	job.drag -= step
	var body: Node3D = job.body
	for man: Node3D in [body, member]:
		var at: Vector3 = man.global_position - (spot[1] as Vector3) * step
		at.y = view.terrain.height_at(at.x, at.z)
		man.global_position = at
	if job.drag <= 0.0:
		_let_go(job)


## Ranny zostaje tam, dokąd go dociągnięto.
func _let_go(job: Dictionary) -> void:
	if job.act == "drag":
		job.act = "tend"
		if is_instance_valid(job.pose):
			job.pose.act("hurt", 1.0, 2.6)
			job.pose.freeze()


func _fly(i: int, own: SoldierPose, to: Vector3) -> void:
	var id: String = "smoke_can_us" if String(view.unit.type).begins_with("us_") else "smoke_can_su"
	if not ResourceLoader.exists(WEAPONS + id + ".glb"):
		return
	var can := (load(WEAPONS + id + ".glb") as PackedScene).instantiate() as Node3D
	can.top_level = true
	view.add_child(can)
	WeaponTeam._paint(can)
	var skeleton := own.get_skeleton()
	var from := skeleton.global_transform * skeleton.get_bone_global_pose(own.bones.LeftHand).origin
	var down := to
	down.y = view.terrain.height_at(to.x, to.z) + 0.04
	var seconds := clampf(from.distance_to(down) / 16.0, 0.8, 2.6)
	var peak := 1.2 + from.distance_to(down) * 0.16
	var tween := can.create_tween()
	tween.set_speed_scale(maxf(view.game_speed, 0.01))
	tween.tween_method(func(k: float) -> void:
		can.global_transform = Transform3D(Basis(Vector3(1, 0.3, 0).normalized(), k * 14.0), from.lerp(down, k) + Vector3.UP * 4.0 * peak * k * (1.0 - k)), 0.0, 1.0, seconds)
	tween.tween_interval(20.0)
	tween.tween_callback(can.queue_free)


## Ranny blisko kamery zwija się na ziemi z rękami na brzuchu.
func hurt(i: int) -> bool:
	if not view.near_camera or view.garrisoned:
		return false
	var own := pose_of(i)
	if own == null:
		return false
	_drop(i)
	_quit(i)
	if team != null:
		team.fell(i)
	own.stop()
	own.want = 1.0
	own.act("hurt")
	own.freeze()
	if squad.players[i] != null and is_instance_valid(squad.players[i]):
		squad.players[i].pause()          # klip w tle postawiłby zastygłe ciało na nogi
	poses.erase(i)
	view.settling.append(own)
	return true


func _drop(i: int) -> void:
	if things.has(i) and is_instance_valid(things[i]):
		things[i].queue_free()
	things.erase(i)


func tick(dt: float, near: bool) -> void:
	stress = maxf(stress - dt * 2.0, 0.0)
	if busy_frame != Engine.get_process_frames():
		busy_frame = Engine.get_process_frames()
		busy_total = busy_now
		busy_now = 0
	signal_in = maxf(signal_in - dt, 0.0)
	var pressure: float = maxf(float(view.unit.get("suppression", 0)), stress)
	quiet = 0.0 if pressure > 5.0 or view.sim_second < view.engaged_until or bool(view.unit.get("aiming", false)) else quiet + dt
	if team != null:
		team.tick(dt, near, pressure)
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i] or not is_instance_valid(squad.member_nodes[i]):
			continue
		for timer: Dictionary in [jump, fighting]:
			if timer.has(i):
				timer[i] -= dt
				if timer[i] <= 0.0:
					timer.erase(i)
		if errands.has(i):
			_run_errand(i, dt)
		var own: SoldierPose = poses.get(i)
		if own != null and not is_instance_valid(own):
			own = null
		var member: Node3D = squad.member_nodes[i]
		var wish := ""
		if near and member.visible and not view.boarding_acts.has(i):
			wish = _wish(i, pressure, dt)
			if wish != "" and own == null:
				if busy_total >= MOST:
					wish = ""
				else:
					own = pose_of(i)
		was_pose[i] = view.member_pose.get(i, "stand")
		if own == null:
			continue
		if not view.boarding_acts.has(i):
			if wish == "":
				if own.act_name == "unsling" and own.acting() and not own.done():
					pass
				elif own.acting() and own.slung() and not fighting.has(i):
					_drop(i)
					own.act("unsling")
				elif own.acting():
					own.stop()
					_drop(i)
			elif wish != own.act_name or not own.acting():
				_drop(i)
				own.act(wish, 1.0, rng.randf() * 1.2 if SoldierPose.library()[wish].has("loop") and wish != "scurry" else 0.0)
				_take(i, own, wish)
			own.tremble = clampf((pressure - 50.0) / 50.0, 0.0, 1.0) if wish in ["cower", "panic", "cover_sit_low", "duck"] else 0.0
			_lean_on_cover(i, own, wish, member)
		if own.acting():
			busy_now += 1
		own.unarmed = _serves(member)
		own.advance(dt)


## Co ten człowiek robi w tej chwili ponad klip; pusty napis = nic.
func _wish(i: int, pressure: float, dt: float) -> String:
	if view.garrisoned or (team != null and team.serving(i)):
		return ""
	var pose: String = view.member_pose.get(i, "stand")
	var sim: String = view.unit.get("posture", "stand")
	var doing := act_of(i)
	if not view.halted:
		if _at_ease(i):
			return "slung_run" if squad.current_animation == "run" else "slung_walk"
		return "scurry" if pressure >= SHAKEN or jump.has(i) or view.unit.get("pinned", false) else ""
	if view.member_moving.has(i):
		if _at_ease(i) and not errands.has(i):
			return "slung_" + String(view.member_moving[i])
		return "crawl" if pressure >= PINNED and not errands.has(i) else ("scurry" if pressure >= SHAKEN or jump.has(i) else "")
	if errands.has(i):
		return errands[i].act
	if fighting.has(i):
		return ""
	if doing == "prone_reload" and pressure < PINNED and not (poses[i] as SoldierPose).done():
		return doing
	if doing == "dive" and not (poses[i] as SoldierPose).done():
		return "dive"
	var fear := nerve[i]
	var by_wall: bool = view.in_cover and gaps.size() > i and gaps[i] < 1.7
	if pressure >= PINNED:
		if by_wall:
			return "cover_sit_low" if fear < 0.7 else ("cover_sit" if cover_height > 2.0 else "cover_peek")
		if pose != "prone" and sim != "prone":
			return "duck"
		if pose == "prone" and was_pose.get(i, "prone") == "stand" and doing == "":
			return "dive"
		if fear < 0.28 and pressure >= 78.0:
			return "panic"
		if fear < 0.62:
			return "cower"
		return "prone_nervous"
	if jump.has(i):
		return "cower" if pose == "prone" else "duck"
	if view.member_busy.has(i):
		return ""
	var engaged: bool = view.sim_second < view.engaged_until or sim != "stand" or pressure >= SHAKEN
	if pose == "prone":
		return "prone_nervous" if pressure >= SHAKEN and fear < 0.55 else ""
	if engaged and by_wall:
		var now: Array = role.get(i, ["", 0.0])
		now[1] -= dt
		if now[1] <= 0.0:
			var dice := rng.randf()
			var out := _way_out(i)
			if out != Vector3.ZERO and dice < 0.6:
				var left: bool = view.heading.cross(out).y > 0.0
				now = [("lean_%s" if cover_height > 1.5 else "lean_low_%s") % ("l" if left else "r"), rng.randf_range(8.0, 16.0)]
			elif cover_height > 2.0:
				now = ["wall_back" if dice < 0.5 else ("cover_sit" if dice < 0.8 else ""), rng.randf_range(6.0, 14.0)]
			else:
				now = ["cover_peek" if dice < 0.45 else (("cover_sit_low" if pressure >= SHAKEN else "cover_sit") if dice < 0.75 else ""), rng.randf_range(6.0, 14.0)]
			role[i] = now
		else:
			role[i] = now
		return now[0]
	if engaged:
		return "duck" if pressure >= SHAKEN and fear < 0.3 else ""
	var idle := _calm(i, by_wall, "" if doing in ["slung_stand", "slung_walk", "slung_run", "unsling"] else doing, dt)
	return "slung_stand" if idle == "" and _at_ease(i) else idle


## Długo spokojnie: śmielsza połowa oddziału nosi broń na plecach, reszta ubezpiecza.
func _at_ease(i: int) -> bool:
	return quiet > QUIET_S and nerve[i] > 0.5 and not jump.has(i) and CrewWeapon.of(squad.member_nodes[i]) == null


func _way_out(i: int) -> Vector3:
	if ends.size() <= i:
		return Vector3.ZERO
	var out := Vector3(ends[i].x, 0, ends[i].y)
	return out if absf(out.normalized().dot(view.heading)) < 0.5 else Vector3.ZERO


## Postój bez wroga: co jakiś czas ktoś się rozgląda, siada, poprawia hełm, pije.
func _calm(i: int, by_wall: bool, doing: String, dt: float) -> String:
	if doing != "":
		var own: SoldierPose = poses[i]
		if doing in ["wall_back", "cover_sit"]:
			role[i][1] -= dt
			if role[i][1] > 0.0:
				return doing
		elif not own.done() and own.time < 14.0:
			return doing
		calm_in[i] = rng.randf_range(5.0, 18.0)
		return ""
	calm_in[i] = calm_in.get(i, 5.0) - dt
	if calm_in[i] > 0.0 or busy_total >= CALM_MOST:
		return ""
	if i == 0 and signal_in <= 0.0 and rng.randf() < 0.6:
		signal_in = 25.0
		return "binoculars" if rng.randf() < 0.65 else "signal"
	if by_wall and rng.randf() < 0.55:
		role[i] = ["wall_back" if cover_height > 1.6 else "cover_sit", rng.randf_range(12.0, 30.0)]
		return role[i][0]
	if _serves(squad.member_nodes[i]):
		calm_in[i] = 20.0
		return ""
	return ["scan", "scan", "helmet", "wipe", "rest_knee", "rest_knee", "drink"][rng.randi() % 7]


## Siedzący i oparci odwracają się plecami do ściany i przysuwają do niej.
func _lean_on_cover(i: int, own: SoldierPose, wish: String, member: Node3D) -> void:
	if wish in ["cover_sit", "cover_sit_low", "wall_back"] and gaps.size() > i:
		var wall: Vector3 = view.heading
		var here := member.global_basis.z
		var facing := atan2(wall.x, wall.z) + PI
		own.turn = wrapf(facing - atan2(here.x, here.z), -PI, PI)
		var push: float = maxf(gaps[i] - (0.30 if wish != "wall_back" else 0.24), 0.0)
		own.shift = member.global_basis.orthonormalized().inverse() * (wall * push)
		_ground(own, member)
	elif wish.begins_with("lean_"):
		var out := _way_out(i)
		var here := member.global_basis.z
		own.turn = wrapf(atan2(view.heading.x, view.heading.z) - atan2(here.x, here.z), -PI, PI)
		own.shift = member.global_basis.orthonormalized().inverse() * (out.normalized() * maxf(out.length() - 0.10, 0.0) + view.heading * maxf(gaps[i] - 0.45, 0.0))
		_ground(own, member)
	else:
		own.turn = 0.0
		own.shift = Vector3.ZERO
		if errands.has(i) and errands[i].has("face"):
			var ahead := member.global_basis.z
			own.turn = wrapf(atan2(errands[i].face.x, errands[i].face.z) - atan2(ahead.x, ahead.z), -PI, PI)


## Przesunięcie do ściany idzie po terenie, nie w poziomie.
func _ground(own: SoldierPose, member: Node3D) -> void:
	var at: Vector3 = member.global_transform.orthonormalized() * own.shift
	own.shift.y = clampf(view.terrain.height_at(at.x, at.z) - member.global_position.y, -0.8, 0.8)


## Przy rozstawionej broni zespołowej człowiek nie ma karabinu w rękach.
func _serves(member: Node3D) -> bool:
	var weapon := member.find_child("CrewWeapon", true, false) as CrewWeapon
	return weapon != null and weapon.placed != null and weapon.placed.visible


func _take(i: int, own: SoldierPose, wish: String) -> void:
	var id: String = HELD.get(wish, "")
	if id.contains("%s"):
		id = id % ("us" if String(view.unit.type).begins_with("us_") else "su")
	if id == "" or not ResourceLoader.exists(WEAPONS + id + ".glb"):
		own.held = null
		return
	var thing := (load(WEAPONS + id + ".glb") as PackedScene).instantiate() as Node3D
	thing.visible = false
	own.get_skeleton().add_child(thing)
	WeaponTeam._paint(thing)
	things[i] = thing
	own.held = thing
