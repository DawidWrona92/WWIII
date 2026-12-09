extends SceneTree
## Audit of the infantry animations wired into the 23 squad scenes.
##
##   godot --headless --path . -s res://godot/tests/squad_animation_audit.gd -- --out report.json
##   godot --path . -s res://godot/tests/squad_animation_audit.gd -- --shots DIR --squads us_rifle,vdv_rifle
##
## Every member must carry an AnimationPlayer with the clips the bake report lists for its model, and
## SquadController must loop idle/walk/run. With --shots, each listed squad is photographed in a row of states.

const SQUADS := "res://godot/scenes/squads/"
const REPORT := "res://assets/reports/infantry-animations.json"
const SHOT_STATES := ["idle", "walk", "run", "crouch_shoot", "reload", "death"]
const HOLD_S := {"crouch_shoot": 1.0, "reload": 1.4, "death": 2.9}


func _initialize() -> void:
	await process_frame  # the root joins the tree only after the first frame; squads must run their _ready
	var args := OS.get_cmdline_user_args()
	var report: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(REPORT)).models
	if args.has("--shots"):
		await _shots(args[args.find("--shots") + 1], _list(args, "--squads"))
		quit(0)
		return
	var errors: Array = []
	var summary := {}
	for file in DirAccess.get_files_at(SQUADS):
		if not file.ends_with(".tscn"):
			continue
		var squad: Node3D = load(SQUADS + file).instantiate()
		root.add_child(squad)
		var members := 0
		var animated := 0
		for child in squad.get_children():
			if not child.name.begins_with("Member_"):
				continue
			members += 1
			var model := (child.scene_file_path as String).get_file().get_basename()
			var expected: Array = report.get(model, {}).get("kept", [])
			var player := child.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if expected.is_empty():
				continue
			if player == null:
				errors.append("%s/%s: no AnimationPlayer for %s" % [file, child.name, model])
				continue
			animated += 1
			for clip in expected:
				if not player.has_animation(clip):
					errors.append("%s/%s: %s lacks clip %s" % [file, child.name, model, clip])
			for clip in ["idle", "walk", "run"]:
				if player.has_animation(clip) and player.get_animation(clip).loop_mode != Animation.LOOP_LINEAR:
					errors.append("%s/%s: %s does not loop" % [file, child.name, clip])
			if expected.has("idle") and player.current_animation != "idle":
				errors.append("%s/%s: starts in %s, not idle" % [file, child.name, player.current_animation])
		summary[file.get_basename()] = {"members": members, "animated": animated}
		squad.queue_free()
	var out := {"errors": errors, "squads": summary}
	print(JSON.stringify(out, "\t"))
	if args.has("--out"):
		var f := FileAccess.open(args[args.find("--out") + 1], FileAccess.WRITE)
		f.store_string(JSON.stringify(out, "\t"))
	quit(1 if errors.size() > 0 else 0)


func _list(args: PackedStringArray, key: String) -> PackedStringArray:
	return args[args.find(key) + 1].split(",") if args.has(key) else PackedStringArray(["us_rifle", "vdv_rifle"])


func _shots(folder: String, squads: PackedStringArray) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	var world := Node3D.new()
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 35, 0)
	sun.shadow_enabled = true
	world.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.55, 0.6, 0.62)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.62, 0.62, 0.6)
	world.add_child(env)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(40, 40)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.36, 0.42, 0.28)
	ground.material_override = mat
	world.add_child(ground)
	var camera := Camera3D.new()
	camera.fov = 38
	world.add_child(camera)
	camera.look_at_from_position(Vector3(4.6, 2.4, 6.4), Vector3(0, 0.8, 0))
	for sid in squads:
		var squad: Node3D = load(SQUADS + sid + ".tscn").instantiate()
		world.add_child(squad)
		await process_frame
		for state in SHOT_STATES:
			if state == "death":
				for i in squad.get("member_nodes").size():
					squad.call("kill_member", i)
			else:
				squad.call("play_state", state)
			# Let each clip reach its telling moment: loops half a cycle, one-shots their end.
			await create_timer(HOLD_S.get(state, 0.5)).timeout
			var image := root.get_viewport().get_texture().get_image()
			image.save_png("%s/%s-%s.png" % [folder, sid, state])
			if state == "death":
				squad.call("revive_all")
		squad.queue_free()
		await process_frame
