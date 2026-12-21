extends Node
## Game shell shared by every scene: the session chosen in the main menu and the way back to it.
## The simulation (simulation/, Node 22) stays authoritative; from I2 the session below starts it.

const MENU_SCENE := "res://godot/scenes/MainMenu.tscn"
const SIDES := ["US", "VDV"]
const MAP_MODES := ["conquer", "extraction"]

## Playable maps: contract id -> title and scene.
const MAPS := {
	"waldpass": {"title": "Waldpass", "scene": "res://godot/waldpass/waldpass.tscn"},
	"waldpass-next": {"title": "Waldpass (nowy układ)", "scene": "res://godot/waldpass_next/waldpass_next.tscn"},
}

## kind: "single" (player commands `side`, AI the other side) or "ai_vs_ai" (both sides AI, player watches).
var session := {"kind": "single", "side": "US", "map": "waldpass", "mode": "conquer", "seed": 1985}
## Graphics presets and the performance readout (menu "Grafika", F9).
var graphics: Node


func _ready() -> void:
	graphics = preload("res://godot/scripts/Graphics.gd").new()
	graphics.name = "Graphics"
	add_child(graphics)
	# `-- --shot PATH [--shot-frames N]`: save one frame of whatever scene runs, then quit (review sheets).
	var args := OS.get_cmdline_user_args()
	var index := args.find("--shot")
	if index < 0 or index + 1 >= args.size():
		return
	var frames := 30
	var frames_at := args.find("--shot-frames")
	if frames_at >= 0 and frames_at + 1 < args.size():
		frames = int(args[frames_at + 1])
	for i in range(frames):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args[index + 1])
	get_tree().quit()


func start_session(kind: String, side: String, map: String, mode: String, seed: int) -> void:
	session = {"kind": kind, "side": side, "map": map, "mode": mode, "seed": seed}


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_F10:
		var current := get_tree().current_scene
		if current != null and current.scene_file_path != MENU_SCENE:
			get_tree().change_scene_to_file(MENU_SCENE)
