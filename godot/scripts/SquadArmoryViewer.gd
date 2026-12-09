extends Node3D
## Alpenfront 1985 — WARNO-Style Hangar Armory Viewer for all 23 full infantry squads + optional transport backdrop.

const SQUAD_IDS: Array[String] = [
	"us_rifle", "us_assault", "us_scout", "us_mg", "us_sniper", "us_dragon", "us_tow", "us_aa", "us_mortar", "us_engineer", "us_medic", "us_cmd",
	"vdv_rifle", "vdv_assault", "vdv_scout", "vdv_mg", "vdv_sniper", "vdv_fagot", "vdv_aa", "vdv_mortar", "vdv_engineer", "vdv_medic", "vdv_cmd",
]

const TRANSPORT_BACKDROP := {
	"us_rifle": "res://assets/out/vehicles/us_m35.glb",
	"us_assault": "res://assets/out/air/us_uh60.glb",
	"us_scout": "res://assets/out/vehicles/us_m151.glb",
	"us_cmd": "res://assets/out/vehicles/us_m35_c2.glb",
	"vdv_rifle": "res://assets/out/vehicles/su_bmd1.glb",
	"vdv_assault": "res://assets/out/vehicles/su_btrd.glb",
	"vdv_scout": "res://assets/out/vehicles/su_uaz_recon.glb",
	"vdv_cmd": "res://assets/out/vehicles/su_bmd1k.glb",
}

@onready var squad_mount: Node3D = $SquadMount
@onready var vehicle_mount: Node3D = $VehicleMount
@onready var cam_pivot: Node3D = $CameraPivot
@onready var camera: Camera3D = $CameraPivot/Camera3D
@onready var title_label: Label = $HUD/Panel/VBox/TitleLabel
@onready var roles_label: Label = $HUD/Panel/VBox/RolesLabel
@onready var abilities_label: Label = $HUD/Panel/VBox/AbilitiesLabel

const ANIMATION_KEYS := {
	KEY_1: "idle", KEY_2: "walk", KEY_3: "run", KEY_4: "stand_to_crouch", KEY_5: "crouch_shoot",
	KEY_6: "crouch_to_prone", KEY_7: "prone_to_stand", KEY_8: "reload", KEY_9: "hit_react", KEY_0: "turn_left",
}

var current_idx: int = 0
var current_animation: String = "idle"
var squad: Node3D = null
var yaw_deg: float = 18.0
var pitch_deg: float = -14.0
var cam_dist: float = 6.2
var dragging: bool = false
var show_transport: bool = true


func _ready() -> void:
	_load_squad(0)
	_update_camera()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			cam_dist = clampf(cam_dist - 0.5, 2.8, 16.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			cam_dist = clampf(cam_dist + 0.5, 2.8, 16.0)
			_update_camera()
	elif event is InputEventMouseMotion and dragging:
		yaw_deg -= event.relative.x * 0.35
		pitch_deg = clampf(pitch_deg - event.relative.y * 0.25, -55.0, -4.0)
		_update_camera()
	elif event is InputEventKey and event.pressed:
		if event.keycode == KEY_RIGHT or event.keycode == KEY_D:
			_load_squad((current_idx + 1) % SQUAD_IDS.size())
		elif event.keycode == KEY_LEFT or event.keycode == KEY_A:
			_load_squad((current_idx - 1 + SQUAD_IDS.size()) % SQUAD_IDS.size())
		elif ANIMATION_KEYS.has(event.keycode):
			current_animation = ANIMATION_KEYS[event.keycode]
			if squad != null:
				squad.call("play_state", current_animation)
			_update_title()
		elif event.keycode == KEY_K and squad != null:
			var alive: Array = squad.get("alive_mask")
			var slot := alive.rfind(true)
			if slot >= 0:
				squad.call("kill_member", slot)
		elif event.keycode == KEY_R and squad != null:
			squad.call("revive_all")
			squad.call("play_state", current_animation)
		elif event.keycode == KEY_T:
			show_transport = not show_transport
			vehicle_mount.visible = show_transport


var title_text: String = ""


func _update_title() -> void:
	title_label.text = "%s  animacja: %s\n[←/→ drużyna | 1–0 animacja | K trafiony | R reset | T pojazd | LPM obrót]" % [title_text, current_animation]


func _update_camera() -> void:
	cam_pivot.rotation_degrees = Vector3(pitch_deg, yaw_deg, 0.0)
	camera.position = Vector3(0.0, 0.0, cam_dist)


func _clear_node(n: Node) -> void:
	for c in n.get_children():
		c.queue_free()


func _load_squad(idx: int) -> void:
	current_idx = idx
	_clear_node(squad_mount)
	_clear_node(vehicle_mount)

	var sid := SQUAD_IDS[idx]
	var scene_path := "res://godot/scenes/squads/%s.tscn" % sid
	var packed := load(scene_path) as PackedScene
	if packed == null:
		title_label.text = "Missing: " + scene_path
		return

	var sq := packed.instantiate()
	squad_mount.add_child(sq)
	squad = sq
	sq.call("play_state", current_animation)

	var label_txt: String = str(sq.get("squad_label")) if sq.get("squad_label") else sid
	var fac: String = str(sq.get("faction")) if sq.get("faction") else ""
	var hc: int = int(sq.get("headcount")) if sq.get("headcount") else 0
	title_text = "[%d/%d] %s — %s (%d os.)" % [idx + 1, SQUAD_IDS.size(), fac, label_txt, hc]
	_update_title()

	var role_lines: PackedStringArray = PackedStringArray()
	for child in sq.get_children():
		if child.name.begins_with("Member_"):
			var rpl: String = str(child.get_meta("role_pl", child.name))
			var wpn: String = str(child.get_meta("weapon", ""))
			role_lines.append("• %s (%s)" % [rpl, wpn])
	roles_label.text = "\n".join(role_lines)

	var abs_arr: PackedStringArray = sq.get("squad_abilities") if sq.get("squad_abilities") else PackedStringArray()
	abilities_label.text = "Umiejętności: " + ", ".join(abs_arr)

	if TRANSPORT_BACKDROP.has(sid):
		var v_packed := load(TRANSPORT_BACKDROP[sid]) as PackedScene
		if v_packed != null:
			var veh := v_packed.instantiate() as Node3D
			veh.position = Vector3(0.4, 0.0, -4.4)
			veh.rotation_degrees = Vector3(0.0, 26.0, 0.0)
			vehicle_mount.add_child(veh)
	vehicle_mount.visible = show_transport
