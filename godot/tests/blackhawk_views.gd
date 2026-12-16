extends "res://godot/tests/vehicle_studio.gd"
## Use -- OUTPUT_DIRECTORY to capture each variant in identical poses.
const CabinDoor := preload("res://godot/scripts/match/CabinDoor.gd")
const SHOTS := {
	"front": [Vector3(0, 1.94, 3.65), Vector3(-0.74, 0.32, 1), 5.0],
	"level": [Vector3(0, 2.26, -1.60), Vector3(1, 0, 0), 11.14],
	"taper": [Vector3(0, 2.24, -5.75), Vector3(1, 0, 0), 6.14],
	"boom": [Vector3(0, 1.99, -4.85), Vector3(-1, 0, 0), 6.84],
	"aft": [Vector3(0, 2.01, -4.85), Vector3(.94, .36, -.55), 6.84],
	"silhouette": [Vector3(0, 2.03, 2.36), Vector3(-1, 0, 0), 6.05],
	"roof": [Vector3(0, 2.54, 1.98), Vector3(-.86, .46, 1), 5.72],
	"nose": [Vector3(0, 1.91, 4.93), Vector3(-0.88, 0.21, 1), 3.32],
	"profile": [Vector3(0, 1.87, 4.44), Vector3(-1, 0.035, 0), 3.72],
	"head": [Vector3(0, 1.85, 5), Vector3(0, 0.06, 1), 3.7],
	"side": [Vector3(0, 2.45, -1), Vector3(1, 0.14, 0), 13.4],
	"cabin": [Vector3(0, 1.84, 2.45), Vector3(1, 0.06, 0.29), 4.65],
	"rts": [Vector3(0, 2, 0), Vector3(-0.88, 1.35, 1), 37.0],
}


func _initialize():
	run.call_deferred()


func run():
	setup_studio()
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		quit(2)
		return
	var variants := ["us_uh60", "us_uh60_med", "us_uh60_c2"]
	if args.has("--medical-review"):
		variants = ["us_uh60_med"]
	if args.has("--c2-review"):
		variants = ["us_uh60", "us_uh60_c2"]
	for id in variants:
		var model = load("res://assets/out/air/" + id + ".glb").instantiate()
		scene.add_child(model)
		preload("res://godot/scripts/BlackhawkFinish.gd").apply(model, id)
		var count := 0
		var tris := 0
		for m in model.find_children("*", "MeshInstance3D", true, false):
			count += m.mesh.get_surface_count()
			tris += m.mesh.get_faces().size() / 3
		print(id, " surfaces=", count, " tris=", tris)
		for player in model.find_children("*", "AnimationPlayer", true, false):
			player.pause()
		var views := SHOTS.duplicate()
		if id == "us_uh60":
			views["rear"] = [Vector3(0, 2.67, -8), Vector3(0, 0, -1), 6.35]
			views["cover"] = [Vector3(0, 3.64, -9.34), Vector3(1, .24, -.44), 2.52]
			views["hub"] = [Vector3(0, 3.69, -9.34), Vector3(-1, .23, .42), 2.65]
			views["wheel"] = [Vector3(0, .61, -7.21), Vector3(-1, .13, -.39), 1.80]
			views["paint_l"] = [Vector3(0, 1.99, -4.34), Vector3(1, .16, -.09), 4.65]
			views["paint_r"] = [Vector3(0, 1.99, -4.34), Vector3(-1, .16, -.09), 4.65]
			views["serial"] = [Vector3(0, 2.69, -8.84), Vector3(1, .03, .02), 2.68]
		var doors: Array[CabinDoor] = []
		if id in ["us_uh60", "us_uh60_c2", "us_uh60_med"]:
			for side in ["l", "r"]:
				doors.append(CabinDoor.new(model.find_child("cabin_door_" + side, true, false)))
			for key in ["closed", "half", "open", "both"]:
				views[key] = [Vector3(0, 1.76, -0.37), Vector3(1, 0.17, 0.28), 4.95]
		if args.has("--c2-review"):
			views["c2_side"] = [Vector3(0,2.1,-1.4),Vector3(-1,.03,0),13.3]
			views["c2_sensor"] = [Vector3(0,1.9,5.25),Vector3(1,.24,1),3.7]
			views["c2_kit"] = [Vector3(0,2.15,-.67),Vector3(1,.22,-.46),5.95]
			views["c2_cabin"] = [Vector3(0,1.85,1.15),Vector3(1,.09,-.76),3.55]
			for key in views.keys():
				if key not in ["c2_side", "c2_sensor", "c2_kit", "c2_cabin", "rts"]:
					views.erase(key)
		if args.has("--silhouette-review"):
			views = {
				"ortho_side": [Vector3(0,2.50,-1.25), Vector3(1,0,0), 12.35],
				"ortho_front": [Vector3(0,2.0,4.35), Vector3(0,0,1), 5.85],
				"ortho_top": [Vector3(0,2.0,-1.25), Vector3(0,1,0), 20.25],
				"form": [Vector3(0,2.10,1.56), Vector3(.86,.43,1), 8.00],
			}
		if args.has("--medical-review"):
			views = {
				"medical_front": [Vector3(0,2.13,2.75), Vector3(1,.31,1), 6.35],
				"medical_other": [Vector3(0,2.13,2.75), Vector3(-1,.31,1), 6.35],
				"medical_roof": [Vector3(0,2.61,2.91), Vector3(.26,1,.62), 5.32],
				"medical_side": [Vector3(0,2.26,-1.34), Vector3(1,.08,.08), 12.35],
				"medical_bay": [Vector3(0,1.81,.65), Vector3(1,.075,.29), 3.91],
			}
		if args.has("--nose-review"):
			views = {
				"nose_low": [Vector3(0,1.92,5.02), Vector3(.86,.06,1), 3.32],
				"nose_high": [Vector3(0,2.01,5.05), Vector3(.85,.58,1), 3.39],
				"nose_head": [Vector3(0,1.93,4.94), Vector3(0,.02,1), 3.48],
			}
		for key in views:
			if key in ["c2_cabin", "medical_bay"]:
				doors[0].seek(1.0)
			if key in ["closed", "half", "open", "both"]:
				doors[0].seek({"closed": 0.0, "half": 0.55, "open": 1.0, "both": 1.0}[key])
				doors[1].seek(1.0 if key == "both" else 0.0)
			var shot = views[key]
			cam.position = shot[0] + shot[1].normalized() * 40
			cam.look_at(shot[0], Vector3.BACK if key == "ortho_top" else Vector3.UP)
			cam.size = shot[2]
			await RenderingServer.frame_post_draw
			var path := args[0].path_join(id + "_" + key + ".png")
			if root.get_texture().get_image().save_png(path) != OK:
				quit(1)
				return
		if id == "us_uh60" and args.has("--motion"):
			doors[0].seek(0)
			doors[1].seek(0)
			for i in 60:
				doors[0].advance(i >= 5 and i < 35, 1.0 / 24)
				await RenderingServer.frame_post_draw
				var file := args[0].path_join("motion_%02d.png" % i)
				if root.get_texture().get_image().save_png(file) != OK:
					quit(1)
					return
		scene.remove_child(model)
		model.free()
	if args.has("--tail-motion"):
		await _tail_motion(args[0])
	quit()


# Render with the match animation at 1/12 speed for playback at 24 fps.
func _tail_motion(directory: String) -> void:
	var view := preload("res://godot/scripts/match/UnitView.gd").new()
	scene.add_child(view)
	view.set_process(false)
	view.setup({"id":"studio", "type":"us_uh60", "side":"US", "phase":"flying", "kind":"air"},
		{"id":"us_uh60", "glb":"assets/out/air/us_uh60.glb", "assetCategory":"air"}, null)
	view.icon.visible = false
	var focus := Vector3(0, 3.64, -9.48)
	cam.size = 4.64
	for i in 96:
		var azimuth := lerpf(-1.32, 1.32, smoothstep(0, 95, i))
		cam.position = focus + 40 * Vector3(sin(azimuth), .11, -cos(azimuth))
		cam.look_at(focus)
		view._process(1.0 / 288.0)
		await RenderingServer.frame_post_draw
		var file := directory.path_join("tail_%03d.png" % i)
		if root.get_texture().get_image().save_png(file) != OK:
			quit(1)
			return
	view.queue_free()
