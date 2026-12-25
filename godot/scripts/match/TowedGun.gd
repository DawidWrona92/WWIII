class_name TowedGun
extends Node3D
## Działo na haku: jedzie za pojazdem jak przyczepa. Koła toczą się po śladzie, zaczep trzyma się haka.

const DIR := "res://assets/out/vehicles/"
## Hak pojazdu w jego układzie (+z przód) i ucho działa w układzie działa. D-30 holuje się za lufę, resztę za ogon.
const HOOKS := {"us_m35": Vector3(0, 0.86, -3.60), "su_gaz": Vector3(0, 0.80, -2.90), "su_btrd": Vector3(0, 0.74, -2.62)}
const GUNS := {
	"us_art": {"eye": Vector3(0, 0.59, -3.60), "wheel": 0.38},
	"vdv_d30": {"eye": Vector3(0, 0.66, 3.90), "wheel": 0.465},
	"vdv_zu": {"eye": Vector3(0, 0.53, -2.85), "wheel": 0.38},
}
## Położenie marszowe: ogony złożone pod lufę, koła opuszczone z podnośnika na ziemię.
const FOLDS := {"vdv_d30": {"trails": {"trail_c": PI, "trail_l": deg_to_rad(-55.0), "trail_r": deg_to_rad(55.0)}, "tilt": 0.085, "wheels": 0.24, "lift": 0.08, "bar": -2.12}}

var tractor: Node3D
var type := ""
var gun: Node3D
var axle := Vector3.INF             # punkt między kołami, na ziemi
var wheels: Array[Node3D] = []
var rolled := 0.0


## `k` = 0 na stanowisku, 1 w marszu.
static func fold(gun_model: Node3D, gun_type: String, k: float) -> void:
	if not FOLDS.has(gun_type):
		return
	var spec: Dictionary = FOLDS[gun_type]
	var turned := smoothstep(0.15, 1.0, k)
	for id: String in spec.trails:
		var trail := gun_model.find_child(id, true, false) as Node3D
		if trail != null:
			trail.basis = Basis(Vector3.RIGHT, -float(spec.tilt) * k) * Basis(Vector3.UP, float(spec.trails[id]) * turned)
	for side: String in ["l", "r"]:
		var hub := gun_model.find_child("hub_main_" + side, true, false) as Node3D
		if hub != null:
			if not hub.has_meta("rest_y"):
				hub.set_meta("rest_y", hub.position.y)
			hub.position.y = float(hub.get_meta("rest_y")) - float(spec.wheels) * k
	var bar := gun_model.find_child("tow_bar", true, false) as Node3D
	if bar != null:
		bar.rotation.x = float(spec.bar) * turned
	gun_model.position.y = float(spec.lift) * k


static func can(tractor_type: String, gun_type: String) -> bool:
	return HOOKS.has(tractor_type) and GUNS.has(gun_type)


## Odległość koła działa od haka w poziomie.
static func reach(gun_type: String) -> float:
	return absf(float(GUNS[gun_type].eye.z))


## Miejsce działa (punkt między kołami, na ziemi) i kierunek jego lufy, gdy stoi prosto za pojazdem.
static func parked(tractor_model: Node3D, tractor_type: String, gun_type: String, terrain: Object) -> Array:
	var frame := tractor_model.global_transform.orthonormalized()
	var ahead := Vector3(frame.basis.z.x, 0, frame.basis.z.z).normalized()
	var hook := frame * (HOOKS[tractor_type] as Vector3)
	var at := hook - ahead * reach(gun_type)
	at.y = terrain.height_at(at.x, at.z)
	return [at, ahead * signf(GUNS[gun_type].eye.z)]


func setup(tractor_view: Node3D, gun_type: String) -> void:
	tractor = tractor_view
	type = gun_type
	name = "TowedGun"
	top_level = true
	gun = (load(DIR + type + ".glb") as PackedScene).instantiate() as Node3D
	preload("res://godot/scripts/ReplicaFinish.gd").apply(gun, type)
	add_child(gun)
	fold(gun, type, 1.0)
	var player := gun.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player != null:
		player.active = false
	for side: String in ["l", "r"]:
		var wheel := gun.find_child("wheel_main_" + side, true, false) as Node3D
		if wheel != null:
			wheels.append(wheel)
	follow()


func _process(_delta: float) -> void:
	if is_instance_valid(tractor) and not tractor.wrecked:
		follow()


func follow() -> void:
	if tractor.model == null or not (tractor.model as Node3D).is_inside_tree():
		return
	var spec: Dictionary = GUNS[type]
	var frame := (tractor.model as Node3D).global_transform.orthonormalized()
	var hook := frame * (HOOKS[String(tractor.unit.type)] as Vector3)
	var length := reach(type)
	var flat := Vector2(axle.x - hook.x, axle.z - hook.z)
	if axle == Vector3.INF or flat.length() > length * 3.0 or flat.length() < 0.05:
		axle = parked(tractor.model, tractor.unit.type, type, tractor.terrain)[0]
	else:
		# Ślad ciągnionego koła: idzie zawsze w stronę haka. Dyszel nie składa się pod pojazd.
		var ahead := Vector2(frame.basis.z.x, frame.basis.z.z).normalized()
		var back := flat.normalized()
		var bend := clampf((-ahead).angle_to(back), -1.15, 1.15)
		back = (-ahead).rotated(bend)
		var next := Vector3(hook.x + back.x * length, 0, hook.z + back.y * length)
		rolled += Vector2(next.x - axle.x, next.z - axle.z).dot(-back) / float(spec.wheel)
		axle = next
	axle.y = tractor.terrain.height_at(axle.x, axle.z)
	var to_hook := hook - (axle + Vector3.UP * float(spec.wheel))
	var toward := signf(spec.eye.z)
	var eye_rise := float(spec.eye.y) - float(spec.wheel)
	var span := Vector2(to_hook.x, to_hook.z).length()
	var pitch := atan2(to_hook.y, span) - atan2(eye_rise, length)
	var way := Vector3(to_hook.x, 0, to_hook.z).normalized()
	var ahead_of_gun := (way * cos(pitch) + Vector3.UP * sin(pitch)) * toward
	var across := Vector3.UP.cross(ahead_of_gun).normalized()
	# Przechył na boki z wysokości ziemi pod kołami.
	var left: float = tractor.terrain.height_at(axle.x + across.x * 0.85, axle.z + across.z * 0.85)
	var right: float = tractor.terrain.height_at(axle.x - across.x * 0.85, axle.z - across.z * 0.85)
	across = (across * 1.7 + Vector3.UP * (left - right)).normalized()
	var up := ahead_of_gun.cross(across).normalized()
	var turn := Basis(across, up, ahead_of_gun).orthonormalized()
	global_transform = Transform3D(turn, axle + Vector3.UP * ((left + right) * 0.5 - axle.y) + Vector3.UP * float(spec.wheel) - turn * Vector3(0, float(spec.wheel), 0))
	for wheel: Node3D in wheels:
		wheel.rotation.x = rolled * toward
