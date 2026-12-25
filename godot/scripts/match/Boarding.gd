class_name Boarding
extends RefCounted
## Wsiadanie i wysiadanie człowiek po człowieku. Prowadzi węzły żołnierzy przy pojeździe i na nim; symulacja wie tylko,
## że oddział wsiadł albo wysiadł. Układ pojazdu: +z przód, +x lewa strona, y nad ziemią.

## `bed`: skrzynia ładunkowa z ławkami (tył skrzyni, podłoga, górna krawędź burty, ławki). `door`: próg w boku.
## `ramp`: rampa. `hatch`: z tyłu na pancerz i do włazu. Bez wpisu: drzwi zwykłego samochodu.
const SPECS := {
	"us_m35": {"way": "bed", "wide": 0.34, "rear": -3.56, "floor": 1.28, "gate": 1.72, "bench_x": 0.76, "seat": 0.28, "first": 0.0, "step": 0.62, "side": 6},
	"su_gaz": {"way": "bed", "wide": 0.34, "rear": -2.86, "floor": 1.14, "gate": 1.66, "bench_x": 0.72, "seat": 0.40, "first": 0.15, "step": 0.50, "side": 6},
	"us_uh60": {"way": "door", "x": 1.18, "z": 1.05, "floor": 0.72, "wide": 0.42, "low": true},
	"us_uh60_c2": {"way": "door", "x": 1.18, "z": 1.05, "floor": 0.72, "wide": 0.42, "low": true},
	"su_mi8": {"way": "door", "x": 1.30, "z": 4.80, "floor": 0.96, "wide": 0.0, "low": true, "hole": [1.05, 1.42]},
	"us_ch47c": {"way": "ramp", "x": 0.0, "z": -4.9, "floor": 0.97, "foot": -7.4, "wide": 0.45, "low": true},
	"su_btrd": {"way": "hatch", "rear": -2.62, "floor": 1.45, "x": 0.0, "z": -1.0, "wide": 0.35},
	"su_bmd1": {"way": "hatch", "rear": -2.75, "floor": 1.30, "x": 0.0, "z": -1.2, "wide": 0.3},
}
const CAR := {"way": "car", "x": -1.15, "z": -0.15, "wide": 0.0}
const LONG := "|rura"                # siedzący z granatnikiem lub wyrzutnią: `bench:`, `sit:`, `rise:`
const MISSILE := "|pocisk"           # amunicyjny z pociskiem Dragona na plecach
const RUN_MPS := 4.2
const RISE_S := 0.65
const LANE_WAIT_S := 1.0            # odstęp między ludźmi na tym samym pasie

var view: Node3D                    # oddział
var carrier: Node3D                 # pojazd
var spec: Dictionary
var men: Dictionary = {}            # numer -> {"step", "t", "seat", "lane"}
var lane_free := [0.0, 0.0]
var out := false
var clock := 0.0
var hole: MeshInstance3D


static func spec_of(type: String) -> Dictionary:
	return SPECS.get(type, CAR)


func _init(squad_view: Node3D, carrier_view: Node3D, leaving: bool) -> void:
	view = squad_view
	carrier = carrier_view
	spec = spec_of(String(carrier.unit.type))
	out = leaving
	var taken: int = 0
	var seat := taken
	for i in view.squad.member_nodes.size():
		if view.squad.alive_mask[i]:
			men[i] = {"step": "wait" if out else "run", "t": 0.0, "seat": seat, "lane": seat % 2}
			seat += 1
	_stow(true)
	if out:
		for i: int in men:
			var member: Node3D = view.squad.member_nodes[i]
			view.boarding_acts[i] = true
			member.visible = spec.way == "bed"
			if spec.way == "bed":
				_seat(i, men[i])
	if spec.has("hole"):
		hole = MeshInstance3D.new()
		var plate := BoxMesh.new()
		plate.size = Vector3(0.03, spec.hole[1], spec.hole[0])
		hole.mesh = plate
		var dark := StandardMaterial3D.new()
		dark.albedo_color = Color(0.012, 0.012, 0.012)
		dark.roughness = 1.0
		hole.material_override = dark
		hole.position = Vector3(spec.x + 0.012, spec.floor + spec.hole[1] * 0.5, spec.z)
		carrier.model.add_child(hole)


## Koniec, także przerwany: ludzie wracają pod zwykłe sterowanie oddziału.
func finish() -> void:
	_stow(false)
	for i: int in men:
		view.boarding_acts.erase(i)
		var own: SoldierPose = view.life.poses.get(i)
		if own != null and is_instance_valid(own) and not own.slung():
			own.stop()
	if hole != null and is_instance_valid(hole):
		hole.queue_free()


## Broń zespołowa jedzie złożona: nie rozstawia się, gdy człowiek stoi w kolejce albo siedzi.
func _stow(on: bool) -> void:
	for i: int in men:
		var weapon := CrewWeapon.of(view.squad.member_nodes[i]) if is_instance_valid(view.squad.member_nodes[i]) else null
		if weapon != null:
			weapon.stowed = on
			weapon.laid = on and out and spec.way == "bed"


func controls(i: int) -> bool:
	return men.has(i) and men[i].step != "run" and men[i].step != "gone"


func boarded() -> int:
	return men.values().filter(func(m): return m.step in ["sit", "gone"]).size()


## Miejsce na ławce: na zmianę lewa i prawa, od kabiny do tyłu. Zwraca położenie i kierunek patrzenia w układzie wozu.
static func seat(spec_: Dictionary, number: int) -> Transform3D:
	var side := 1.0 if number % 2 == 0 else -1.0
	var z: float = -spec_.first - spec_.step * int(number / 2)
	return Transform3D(Basis(Vector3.UP, -side * PI * 0.5), Vector3(side * spec_.bench_x, spec_.floor, z))


func _truck(local: Transform3D) -> Transform3D:
	return (carrier.model as Node3D).global_transform.orthonormalized() * local


func _ground(local: Vector3) -> Vector3:
	var p := (carrier.model as Node3D).global_transform * local
	p.y = view.terrain.height_at(p.x, p.z)
	return p


func _lane_x(m: Dictionary) -> float:
	return float(spec.get("wide", 0.45)) * (1.0 if m.lane == 0 else -1.0)


## Skąd zaczyna się wchodzenie (układ wozu) i w którą stronę twarz.
func _start(m: Dictionary) -> Transform3D:
	match String(spec.way):
		"bed", "hatch":
			return Transform3D(Basis.IDENTITY, Vector3(_lane_x(m), 0, spec.rear - 0.62))
		"door":
			return Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(spec.x + 0.62, 0, spec.z + _lane_x(m)))
		"ramp":
			return Transform3D(Basis.IDENTITY, Vector3(_lane_x(m), 0, spec.foot - 0.4))
	return Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(spec.x, 0, spec.z))


## Jedna klatka. Zwraca prawdę, gdy wszyscy są na miejscach (albo wszyscy zeszli).
func tick(dt: float) -> bool:
	clock += dt
	var left := 0
	for i: int in men.keys():
		if not view.squad.alive_mask[i]:
			men.erase(i)
			view.boarding_acts.erase(i)
			continue
		if not is_instance_valid(view.squad.member_nodes[i]):
			continue
		if out:
			_leave(i, men[i], dt)
		else:
			_enter(i, men[i], dt)
		if men[i].step not in ["sit", "gone"]:
			left += 1
	return left == 0


func _put(i: int, at: Transform3D) -> void:
	(view.squad.member_nodes[i] as Node3D).global_transform = at


## Miejsce startu na ziemi, twarz jak w układzie wozu, ale pion prawdziwy.
func _stand(local: Transform3D) -> Transform3D:
	var forward := (carrier.model as Node3D).global_basis.orthonormalized() * local.basis.z
	return Transform3D(Basis.looking_at(Vector3(forward.x, 0, forward.z).normalized(), Vector3.UP, true), _ground(local.origin))


func _act(i: int, name: String, seamless := false) -> SoldierPose:
	var own: SoldierPose = view.life.pose_of(i)
	if own == null:
		return null
	if own.act_name != name or not own.acting():
		own.act(name)
		if seamless:
			own.influence = 1.0
			own.fade = 1.0
			own.before = []
	return own


func _enter(i: int, m: Dictionary, dt: float) -> void:
	var member: Node3D = view.squad.member_nodes[i]
	var start := _start(m)
	m.t += dt
	match String(m.step):
		"run":
			var stand := _stand(start)
			var gap := Vector2(stand.origin.x - member.global_position.x, stand.origin.z - member.global_position.z)
			if view.member_moving.has(i) or gap.length() > 0.12:
				# Ostatni w kolejce czeka za plecami poprzedniego.
				var ahead: int = men.values().filter(func(o): return o.lane == m.lane and o.seat < m.seat and o.step in ["run", "queue"]).size()
				var target: Vector3 = stand.origin - stand.basis.z * ahead * 0.8
				gap = Vector2(target.x - member.global_position.x, target.z - member.global_position.z)
				if ahead == 0 and gap.length() <= 0.12:
					m.step = "queue"
					m.t = 0.0
				elif gap.length() > 0.10 and dt > 0.0:
					var pace := RUN_MPS if gap.length() > 1.6 else 2.0
					var go := gap.normalized() * minf(gap.length(), pace * dt)
					var p := member.global_position + Vector3(go.x, 0, go.y)
					p.y = view.terrain.height_at(p.x, p.z)
					var face := Basis.looking_at(Vector3(gap.x, 0, gap.y).normalized(), Vector3.UP, true)
					_put(i, Transform3D(member.global_basis.orthonormalized().slerp(face, clampf(dt * 10.0, 0, 1)), p))
					_walk(i, "run" if pace > 3.0 else "walk")
					view.boarding_acts[i] = true
					if pace < 3.0:
						_act(i, "slung_walk")
					else:
						_act(i, "rotor_run" if spec.get("low", false) and carrier.rotor_rpm > 0.2 and gap.length() < 14.0 else "slung_run")
				else:
					_put(i, Transform3D(member.global_basis.orthonormalized().slerp(stand.basis, clampf(dt * 8.0, 0, 1)), member.global_position))
					_walk(i, "idle")
					_act(i, "wait")
					view.boarding_acts[i] = true
			else:
				m.step = "queue"
				m.t = 0.0
		"queue":
			_walk(i, "idle")
			_act(i, "wait")
			view.boarding_acts[i] = true
			_put(i, Transform3D(member.global_basis.orthonormalized().slerp(_stand(start).basis, clampf(dt * 10.0, 0, 1)), member.global_position))
			var ready: SoldierPose = view.life.poses.get(i)
			if clock >= lane_free[m.lane] and (ready == null or ready.slung() or m.t > 2.0):
				lane_free[m.lane] = clock + LANE_WAIT_S
				m.step = "climb"
				m.t = 0.0
				_put(i, _stand(start))
				_act(i, {"bed": "climb:%s" % carrier.unit.type + tube(view.squad.member_nodes[i]).replace(MISSILE, ""), "hatch": "climb:%s" % carrier.unit.type, "door": "step_in:%s" % carrier.unit.type, "ramp": "ramp_run", "car": "get_in"}[spec.way])
				if spec.way == "ramp":
					_walk(i, "walk")
		"climb":
			var own: SoldierPose = view.life.poses.get(i)
			_hand_over(member, m.t > 0.6)
			if spec.way == "ramp":
				var way := clampf(m.t / 1.9, 0.0, 1.0)
				var foot := _ground(Vector3(_lane_x(m), 0, spec.foot))
				var top := _truck(Transform3D(Basis.IDENTITY, Vector3(_lane_x(m), spec.floor, spec.z + 1.0))).origin
				_put(i, Transform3D(member.global_basis, foot.lerp(top, way)))
				if way >= 1.0:
					_vanish(i, m)
			elif own == null or own.done() or m.t > own.length() + 0.3:
				if spec.way == "bed":
					m.step = "aisle"
					m.t = 0.0
					_put(i, _truck(Transform3D(Basis.IDENTITY, Vector3(_lane_x(m) * 0.8, spec.floor, spec.rear + 0.55))))
					_act(i, "stoop" + tube(view.squad.member_nodes[i]), true)
					_walk(i, "walk")
				else:
					_vanish(i, m)
		"aisle":
			var goal := seat(spec, m.seat)
			var here := (carrier.model as Node3D).global_transform.affine_inverse() * member.global_position
			var stop := Vector3(signf(goal.origin.x) * 0.22, spec.floor, goal.origin.z)
			var path := stop - here
			path.y = 0.0
			if path.length() > 0.08 and dt > 0.0:
				here += path.normalized() * minf(path.length(), 1.7 * dt)
				here.y = spec.floor
				_put(i, _truck(Transform3D(Basis.looking_at(path.normalized(), Vector3.UP, true), here)))
			elif path.length() <= 0.08:
				m.step = "down"
				m.t = 0.0
				m.from = member.global_transform
				_act(i, "sit:%s" % carrier.unit.type + tube(view.squad.member_nodes[i]))
		"down":
			var k := clampf(m.t / 0.65, 0.0, 1.0)
			_put(i, (m.from as Transform3D).interpolate_with(_truck(seat(spec, m.seat)), smoothstep(0, 1, k)))
			if k >= 1.0:
				m.step = "sit"
		"sit":
			_seat(i, m)


## Ciężką broń podają sobie przez burtę: w skrzyni nie ma jej na plecach, bo sięgałaby ponad plandekę.
func _hand_over(member: Node3D, inside: bool) -> void:
	var weapon := CrewWeapon.of(member)
	if weapon != null:
		weapon.laid = inside and spec.way == "bed"


static func tube(member: Node3D) -> String:
	if member.scene_file_path.ends_with("us_at_loader.glb"):
		return MISSILE
	return LONG if String(member.get_meta("weapon", "")) in CrewWeapon.SHOULDER else ""


func _seat(i: int, m: Dictionary) -> void:
	_put(i, _truck(seat(spec, m.seat)))
	_act(i, "bench:%s" % carrier.unit.type + tube(view.squad.member_nodes[i]), true)


func _vanish(i: int, m: Dictionary) -> void:
	m.step = "gone"
	view.squad.member_nodes[i].visible = false
	var own: SoldierPose = view.life.poses.get(i)
	if own != null and is_instance_valid(own):
		own.influence = 0.0
		own.want = 0.0


func _walk(i: int, clip: String) -> void:
	var player: AnimationPlayer = view.squad.players[i]
	if player != null and player.current_animation != clip:
		view.squad._play(i, clip, false)
		view.member_pose[i] = "stand"
		view.member_busy.erase(i)


func _leave(i: int, m: Dictionary, dt: float) -> void:
	var member: Node3D = view.squad.member_nodes[i]
	m.t += dt
	match String(m.step):
		"wait":
			if spec.way == "bed":
				_seat(i, m)
			# Najpierw ci przy wyjściu.
			var before: int = men.values().filter(func(o): return o.lane == m.lane and o.seat > m.seat and o.step == "wait").size()
			if before == 0 and clock >= lane_free[m.lane] + 0.5 * m.lane:
				lane_free[m.lane] = clock + LANE_WAIT_S
				m.t = 0.0
				m.step = "rise" if spec.way == "bed" else "jump"
				member.visible = true
				if spec.way == "bed":
					m.from = member.global_transform
					_act(i, "rise:%s" % carrier.unit.type + tube(view.squad.member_nodes[i]), true)
					_walk(i, "idle")
		"rise":
			var goal := seat(spec, m.seat)
			var edge := Transform3D(Basis(Vector3.UP, PI), Vector3(_lane_x(m) * 0.8, spec.floor, spec.rear + 0.55))
			var stop := Transform3D(Basis(Vector3.UP, PI), Vector3(signf(goal.origin.x) * 0.22, spec.floor, goal.origin.z))
			var way := stop.origin.distance_to(edge.origin) / 1.9
			if m.t < RISE_S:
				_put(i, (m.from as Transform3D).interpolate_with(_truck(stop), smoothstep(0, 1, m.t / RISE_S)))
			elif m.t < RISE_S + way:
				_act(i, "stoop" + tube(view.squad.member_nodes[i]), true)
				_walk(i, "walk")
				_put(i, _truck(Transform3D(stop.basis, stop.origin.lerp(edge.origin, (m.t - RISE_S) / maxf(way, 0.01)))))
			else:
				m.step = "jump"
				m.t = 0.0
		"jump":
			var start := _start(m)
			var face := Transform3D(start.basis * Basis(Vector3.UP, PI), start.origin - start.basis.z * 0.35)
			var name: String = {"bed": "jump:%s" % carrier.unit.type, "hatch": "jump:%s" % carrier.unit.type, "door": "step_out:%s" % carrier.unit.type, "ramp": "ramp_run", "car": "get_out"}[spec.way]
			if spec.way == "ramp":
				var way := clampf(m.t / 1.6, 0.0, 1.0)
				var foot := _ground(Vector3(_lane_x(m), 0, spec.foot - 0.6))
				var top := _truck(Transform3D(Basis.IDENTITY, Vector3(_lane_x(m), spec.floor, spec.z + 1.0))).origin
				_walk(i, "walk")
				_act(i, name)
				_put(i, Transform3D(_stand(face).basis, top.lerp(foot, way)))
				if way >= 1.0:
					_free(i, m)
				return
			var own: SoldierPose = view.life.poses.get(i)
			if own == null or own.act_name != name:
				own = _act(i, name, true)
				_walk(i, "idle")
			_put(i, _stand(face))
			_hand_over(member, m.t < 0.9)
			if own == null or own.done() or m.t > own.length() + 0.3:
				_free(i, m)


## Na ziemi człowiek wraca do oddziału; karabin z pleców zdejmie już SquadLife.
func _free(i: int, m: Dictionary) -> void:
	m.step = "gone"
	view.boarding_acts.erase(i)
