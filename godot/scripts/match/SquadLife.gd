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
const HELD := {"binoculars": "binocular", "drink": "canteen"}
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
var cover_height := 0.0
var signal_in := 0.0
var rng := RandomNumberGenerator.new()


func _init(owner_view: Node3D) -> void:
	view = owner_view
	squad = view.squad
	rng.seed = hash(String(view.unit.id))
	for i in squad.member_nodes.size():
		nerve.append(rng.randf())
		calm_in[i] = rng.randf_range(3.0, 16.0)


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
	for i in squad.member_nodes.size():
		if not squad.alive_mask[i] or not is_instance_valid(squad.member_nodes[i]):
			continue
		for timer: Dictionary in [jump, fighting]:
			if timer.has(i):
				timer[i] -= dt
				if timer[i] <= 0.0:
					timer.erase(i)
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
				if own.acting():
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
	if view.garrisoned:
		return ""
	var pose: String = view.member_pose.get(i, "stand")
	var sim: String = view.unit.get("posture", "stand")
	var doing := act_of(i)
	if not view.halted:
		return "scurry" if pressure >= SHAKEN or jump.has(i) or view.unit.get("pinned", false) else ""
	if view.member_moving.has(i):
		return "crawl" if pressure >= PINNED else ("scurry" if pressure >= SHAKEN or jump.has(i) else "")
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
	var engaged: bool = view.sim_second < view.engaged_until or sim != "stand"
	if pose == "prone":
		return "prone_nervous" if pressure >= SHAKEN and fear < 0.55 else ""
	if engaged and by_wall:
		var now: Array = role.get(i, ["", 0.0])
		now[1] -= dt
		if now[1] <= 0.0:
			var dice := rng.randf()
			if cover_height > 2.0:
				now = ["wall_back" if dice < 0.5 else ("cover_sit" if dice < 0.8 else ""), rng.randf_range(6.0, 14.0)]
			else:
				now = ["cover_peek" if dice < 0.45 else (("cover_sit_low" if pressure >= SHAKEN else "cover_sit") if dice < 0.75 else ""), rng.randf_range(6.0, 14.0)]
			role[i] = now
		else:
			role[i] = now
		return now[0]
	if engaged:
		return "duck" if pressure >= SHAKEN and fear < 0.3 else ""
	return _calm(i, by_wall, doing, dt)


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
	else:
		own.turn = 0.0
		own.shift = Vector3.ZERO


## Przy rozstawionej broni zespołowej człowiek nie ma karabinu w rękach.
func _serves(member: Node3D) -> bool:
	var weapon := member.find_child("CrewWeapon", true, false) as CrewWeapon
	return weapon != null and weapon.placed != null and weapon.placed.visible


func _take(i: int, own: SoldierPose, wish: String) -> void:
	if not HELD.has(wish) or not ResourceLoader.exists(WEAPONS + HELD[wish] + ".glb"):
		own.held = null
		return
	var thing := (load(WEAPONS + HELD[wish] + ".glb") as PackedScene).instantiate() as Node3D
	thing.visible = false
	own.get_skeleton().add_child(thing)
	things[i] = thing
	own.held = thing
