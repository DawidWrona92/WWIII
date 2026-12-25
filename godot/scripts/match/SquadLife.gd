class_name SquadLife
extends RefCounted
## Zachowanie ludzi w oddziale ponad klipami: strach, korzystanie z osłony, postój. Niczego nie rozstrzyga: postawę, ogień
## i przyduszenie podaje symulacja, tu widać, co robi z nimi każdy człowiek z osobna.

const RANGE_M := 120.0              # dalej od kamery zostają same klipy
const FINE_M := 40.0                # bliżej liczą się też palce i skręt przedramion
const MOST := 44                    # tylu ludzi naraz na mapie robi coś ponad klip
const CALM_MOST := 24
const PINNED := 65.0
const SHAKEN := 35.0
const LOW := ["cower", "panic", "prone_nervous", "lying", "dive", "prone_reload", "crawl"]
const HUDDLED := ["cover_sit", "cover_sit_low", "duck"]
const DRAG_M := 3.5                  # tyle ranny jest odciągany od ognia
const DRAG_SPEED := 0.75
const QUIET_S := 25.0                # po tylu sekundach spokoju część ludzi zarzuca broń na plecy
const HELD := {"binoculars": "binocular", "drink": "canteen_%s", "throw": "smoke_can_%s", "smoke": "cigarette_%s", "smoke_low": "cigarette_%s", "eat": "spoon", "map": "field_map"}
const HELD_R := {"eat": "can_%s"}
const RESTING := ["", "slung_stand", "slung_walk", "slung_run", "unsling"]
const GUARD_S := 150.0               # co tyle sekund spokoju zmienia się, kto pilnuje, a kto odpoczywa
const CHORES := ["scan", "check_gun", "watch", "scratch", "helmet", "wipe", "belt", "rest_knee", "sky", "talk", "listen", "talk_armed", "listen_armed", "sit_rest", "eat", "drink", "stretch", "warm_hands", "boot", "map", "smoke", "smoke_low", "doze", "squat_watch"]
const SMOKERS := 6                   # tylu naraz na mapie
## Co robi się na postoju: [czynność, waga]. Z bronią w ręku robi to każdy, resztę ci, którzy mają teraz odpoczynek.
const ON_GUARD := [["scan", 5.0], ["check_gun", 2.0], ["watch", 1.5], ["scratch", 1.5], ["helmet", 1.5], ["wipe", 1.5], ["belt", 1.5], ["rest_knee", 2.0], ["squat_watch", 2.0], ["sky", 0.7], ["talk", 1.2]]
const AT_REST := [["smoke", 3.0], ["smoke_low", 3.0], ["talk", 4.0], ["sit_rest", 3.0], ["eat", 1.6], ["drink", 1.6], ["stretch", 1.5], ["warm_hands", 1.0], ["boot", 1.0]]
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
var pending: Dictionary = {}        # numer -> czynność, na którą czeka zdjęcie broni z pleców
var chat: Dictionary = {}           # numer -> {"with", "act", "goes", "left", "again"}: rozmowa we dwóch
var last_act: Dictionary = {}       # numer -> ostatnia czynność, żeby jej zaraz nie powtórzył
static var smoking_frame := -1
static var smoking_now := 0
static var smoking := 0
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
	if chat.has(i) and chat[i].goes:
		return _next_to(i, chat[i])
	return team.place(i) if team != null else []


## Podchodzi do kolegi na krok i staje twarzą do niego.
func _next_to(i: int, job: Dictionary) -> Array:
	var friend: Node3D = squad.member_nodes[job.with]
	if not job.has("at"):
		var away: Vector3 = (squad.member_nodes[i].global_position - friend.global_position).slide(Vector3.UP)
		var side := away.normalized() if away.length() > 0.1 else Vector3.RIGHT
		job.at = friend.global_position + side * minf(away.length(), 1.25)
		job.at.y = view.terrain.height_at(job.at.x, job.at.z)
		job.face = -side
	return [job.at, job.face]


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
	var from := skeleton.global_transform * own.left_hand_at.origin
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
	for thing: Node in things.get(i, []):
		if is_instance_valid(thing):
			thing.queue_free()
	things.erase(i)


func tick(dt: float, near: bool) -> void:
	stress = maxf(stress - dt * 2.0, 0.0)
	if busy_frame != Engine.get_process_frames():
		busy_frame = Engine.get_process_frames()
		busy_total = busy_now
		busy_now = 0
		smoking = smoking_now
		smoking_now = 0
	signal_in = maxf(signal_in - dt, 0.0)
	var pressure: float = maxf(float(view.unit.get("suppression", 0)), stress)
	quiet = 0.0 if pressure > 5.0 or view.sim_second < view.engaged_until or bool(view.unit.get("aiming", false)) else quiet + dt
	if team != null:
		team.tick(dt, near, pressure)
	_keep_chats(dt, pressure)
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
			var calm := pressure < 15.0 and quiet > 0.0 and not jump.has(i) and not fighting.has(i) and not errands.has(i)
			own.ease_s = SoldierPose.BLEND if not calm else (0.4 if wish != "" and SoldierPose.library()[wish].has("prop") or wish in CHORES else 0.75)
			if wish == "":
				if own.act_name == "unsling" and own.acting() and not own.done():
					pass
				elif own.acting() and own.slung() and not fighting.has(i):
					_drop(i)
					own.act("unsling", 1.0 if calm else 1.8)
				elif own.acting():
					own.stop()
					_drop(i)
			elif wish != own.act_name or not own.acting():
				_drop(i)
				own.act(wish, lerpf(0.9, 1.1, nerve[i]) if wish in CHORES else 1.0, rng.randf() * 1.2 if SoldierPose.library()[wish].has("loop") and wish != "scurry" else 0.0)
				_take(i, own, wish)
			own.tremble = clampf((pressure - 50.0) / 50.0, 0.0, 1.0) if wish in ["cower", "panic", "cover_sit_low", "duck"] else 0.0
			_lean_on_cover(i, own, wish, member)
		if own.acting():
			busy_now += 1
			if own.act_name.begins_with("smoke"):
				smoking_now += 1
		var spent: bool = pressure >= 40.0 or (view.gait == "run" and not view.halted) or view.member_moving.get(i, "") == "run"
		own.effort = move_toward(own.effort, 1.0 if spent else 0.0, dt / (3.0 if spent else 14.0))
		own.loose = move_toward(own.loose, 1.0 if quiet > 6.0 and view.halted else 0.0, dt)
		own.unarmed = _serves(member)
		own.fine = view.close_camera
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
	if chat.has(i):
		return chat[i].act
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
	var idle := _calm(i, by_wall, doing, dt)
	return "slung_stand" if idle == "" and _at_ease(i) else idle


## Długo spokojnie: śmielsza połowa oddziału nosi broń na plecach, reszta ubezpiecza.
func _at_ease(i: int) -> bool:
	return quiet > QUIET_S and fmod(nerve[i] + floorf(quiet / GUARD_S) * 0.5, 1.0) > 0.5 and not jump.has(i) and CrewWeapon.of(squad.member_nodes[i]) == null


func _way_out(i: int) -> Vector3:
	if ends.size() <= i:
		return Vector3.ZERO
	var out := Vector3(ends[i].x, 0, ends[i].y)
	return out if absf(out.normalized().dot(view.heading)) < 0.5 else Vector3.ZERO


## Postój bez wroga: jedni ubezpieczają i zajmują się drobiazgami, drudzy palą, jedzą, gadają, siedzą.
func _calm(i: int, by_wall: bool, doing: String, dt: float) -> String:
	if pending.has(i):
		if doing == "unsling" and not (poses[i] as SoldierPose).done():
			return doing
		var next: String = pending[i]
		pending.erase(i)
		return next
	if not doing in RESTING:
		var own: SoldierPose = poses[i]
		if doing in ["wall_back", "cover_sit"] and role.has(i):
			role[i][1] -= dt
			if role[i][1] > 0.0:
				return doing
		elif not own.done() and own.time < 60.0:
			return doing
		calm_in[i] = rng.randf_range(3.0, 12.0)
		last_act[i] = doing
		return ""
	calm_in[i] = calm_in.get(i, 5.0) - dt
	if calm_in[i] > 0.0 or busy_total >= CALM_MOST:
		return ""
	if _serves(squad.member_nodes[i]):
		calm_in[i] = 20.0
		return ""
	var bare := CrewWeapon.of(squad.member_nodes[i]) == null
	if i == 0 and bare and signal_in <= 0.0 and rng.randf() < 0.6:
		signal_in = 25.0
		var dice := rng.randf()
		return _hands_free(i, "map" if dice < 0.4 and quiet > QUIET_S else ("binoculars" if dice < 0.8 else "signal"), doing)
	if by_wall and rng.randf() < 0.45:
		var pick := "wall_back" if cover_height > 1.6 else "cover_sit"
		role[i] = [pick, rng.randf_range(12.0, 30.0)]
		return _hands_free(i, pick, doing)
	var resting := bare and _at_ease(i)
	var pool: Array = AT_REST if resting else ON_GUARD
	var act := _draw(pool, i)
	if resting and quiet > GUARD_S * 0.7 and rng.randf() < 0.12:
		act = "doze"
	if act.begins_with("smoke") and (smoking >= SMOKERS or _doing("smoke") >= 2):
		act = "sit_rest"
	if act == "talk":
		return _start_chat(i)
	return _hands_free(i, act, doing)


func _draw(pool: Array, i: int) -> String:
	var all := 0.0
	for part: Array in pool:
		all += part[1] if part[0] != last_act.get(i, "") else 0.0
	var at := rng.randf() * all
	for part: Array in pool:
		if part[0] != last_act.get(i, ""):
			at -= part[1]
			if at <= 0.0:
				return part[0]
	return pool[0][0]


func _doing(start: String) -> int:
	return range(squad.member_nodes.size()).filter(func(k): return act_of(k).begins_with(start)).size()


## Do czynności z karabinem w ręku najpierw zdejmuje go z pleców.
func _hands_free(i: int, act: String, doing: String) -> String:
	if doing in ["slung_stand", "slung_walk", "slung_run"] and not SoldierPose.library()[act].get("slung", false):
		pending[i] = act
		return "unsling"
	return act


## Rozmowa: szuka kolegi, który też nic nie robi, podchodzi do niego i gadają na zmianę.
func _start_chat(i: int) -> String:
	var friend := -1
	var least := 5.5
	for k in squad.member_nodes.size():
		if k == i or not squad.alive_mask[k] or chat.has(k) or pending.has(k) or not act_of(k) in RESTING or view.member_moving.has(k) or errands.has(k) or fighting.has(k) \
				or CrewWeapon.of(squad.member_nodes[k]) != null or (team != null and team.serving(k)):
			continue
		var far: float = squad.member_nodes[k].global_position.distance_to(squad.member_nodes[i].global_position)
		if far < least:
			least = far
			friend = k
	if friend < 0 or CrewWeapon.of(squad.member_nodes[i]) != null:
		calm_in[i] = 4.0
		return ""
	chat[i] = {"with": friend, "goes": true, "first": true, "left": 60.0, "again": rng.randf() < 0.6}
	chat[friend] = {"with": i, "goes": false, "first": false, "left": 60.0, "again": chat[i].again}
	for k: int in [i, friend]:
		chat[k].act = _chat_act(k)
	return ""


func _chat_act(i: int) -> String:
	return ("talk" if chat[i].first else "listen") + ("" if _at_ease(i) else "_armed")


func _keep_chats(dt: float, pressure: float) -> void:
	for i: int in chat.keys():
		if not chat.has(i):
			continue
		var job: Dictionary = chat[i]
		var k: int = job.with
		job.left -= dt
		if job.left <= 0.0 or not chat.has(k) or not squad.alive_mask[i] or not squad.alive_mask[k] or not view.halted or view.garrisoned or pressure >= 15.0 or quiet <= 0.0 \
				or jump.has(i) or errands.has(i) or fighting.has(i) or view.boarding_acts.has(i):
			_part(i)
			continue
		var own: SoldierPose = poses.get(i)
		if own == null or not is_instance_valid(own) or own.act_name != job.act or not own.done():
			continue
		if not job.first:                                        # rozmowę prowadzi ten, kto mówi
			continue
		if job.again:
			job.again = false
			for who: int in [i, k]:
				chat[who].first = not chat[who].first
				chat[who].again = false
				chat[who].act = _chat_act(who)
		else:
			_part(i)


func _part(i: int) -> void:
	for who: int in [i, int(chat[i].with)]:
		if chat.has(who):
			chat.erase(who)
			last_act[who] = "talk"
			calm_in[who] = rng.randf_range(4.0, 14.0)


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
		elif chat.has(i) and not chat[i].goes:
			var ahead := member.global_basis.z
			var to: Vector3 = squad.member_nodes[chat[i].with].global_position - member.global_position
			own.turn = wrapf(atan2(to.x, to.z) - atan2(ahead.x, ahead.z), -PI, PI)


## Przesunięcie do ściany idzie po terenie, nie w poziomie.
func _ground(own: SoldierPose, member: Node3D) -> void:
	var at: Vector3 = member.global_transform.orthonormalized() * own.shift
	own.shift.y = clampf(view.terrain.height_at(at.x, at.z) - member.global_position.y, -0.8, 0.8)


## Przy rozstawionej broni zespołowej człowiek nie ma karabinu w rękach.
func _serves(member: Node3D) -> bool:
	var weapon := member.find_child("CrewWeapon", true, false) as CrewWeapon
	return weapon != null and weapon.placed != null and weapon.placed.visible


func _take(i: int, own: SoldierPose, wish: String) -> void:
	things[i] = equip(own, wish, "us" if String(view.unit.type).begins_with("us_") else "su")


## Rzeczy do czynności `wish` w dłoniach człowieka; zwraca je, żeby można było je potem zabrać.
static func equip(own: SoldierPose, wish: String, side: String) -> Array:
	var made: Array = []
	for held: Dictionary in [HELD, HELD_R]:
		var id: String = held.get(wish, "")
		if id.contains("%s"):
			id = id % side
		var thing: Node3D = null
		if id != "" and ResourceLoader.exists(WEAPONS + id + ".glb"):
			thing = (load(WEAPONS + id + ".glb") as PackedScene).instantiate() as Node3D
			thing.visible = false
			own.get_skeleton().add_child(thing)
			WeaponTeam._paint(thing)
			made.append(thing)
		if held == HELD:
			own.held = thing
		else:
			own.held_r = thing
	if wish.begins_with("smoke") and own.held != null:
		var smoke := Cigarette.new()
		smoke.own = own
		own.get_skeleton().add_child(smoke)
		made.append(smoke)
	return made
