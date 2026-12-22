extends SceneTree
## I2 acceptance: a match played from Godot through the Node bridge has the replay hash of Simulation Lab.
## godot --headless --path . -s res://godot/tests/bridge_replay_test.gd -- [--map waldpass] [--mode conquer] [--seed 1985]

const SimBridgeScript := preload("res://godot/scripts/SimBridge.gd")


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var map := _arg(args, "--map", "waldpass")
	var mode := _arg(args, "--mode", "conquer")
	var seed := int(_arg(args, "--seed", "1985"))
	var bridge := SimBridgeScript.new()
	if not bridge.open():
		_fail(bridge.last_error)
		return
	var started := bridge.request({"cmd": "start", "kind": "ai_vs_ai", "map": map, "mode": mode, "seed": seed})
	if not started.ok:
		_fail(started.error)
		return
	var steps := 0
	var finished := false
	while not finished:
		var reply := bridge.request({"cmd": "step", "count": 1})  # as the game does: one 5 s step per request
		if not reply.ok:
			_fail(reply.error)
			return
		steps += reply.frames.size()
		finished = reply.view.finished
	var godot_hash := bridge.request({"cmd": "hash"})
	bridge.close()

	var output := []
	var runner := ProjectSettings.globalize_path("res://simulation/lab/runner.js")
	var node := OS.get_environment("ALPENFRONT_NODE")
	if node.is_empty():
		node = "node"
	OS.execute(node, [runner, "--cmd", "verify-replay", "--map", map, "--mode", mode, "--base-seed", str(seed)], output)
	var lab: Dictionary = JSON.parse_string(output[0])
	var same: bool = godot_hash.replaySha256 == lab.replaySha256 and godot_hash.telemetrySha256 == lab.telemetrySha256
	print(JSON.stringify({"map": map, "mode": mode, "seed": seed, "steps": steps, "godot": godot_hash.replaySha256,
		"lab": lab.replaySha256, "frames": [godot_hash.frames, lab.frames], "equal": same}))
	quit(0 if same else 1)


func _arg(args: PackedStringArray, key: String, default: String) -> String:
	var index := args.find(key)
	return args[index + 1] if index >= 0 and index + 1 < args.size() else default


func _fail(message: String) -> void:
	push_error(message)
	quit(2)
