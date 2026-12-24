extends "res://godot/tests/vehicle_studio.gd"

const Finish := preload("res://godot/scripts/ReplicaFinish.gd")

const SHOTS := {
	"side": [Vector3(0, 2.45, -1.7), Vector3(1,.06,0), 17.2],
	"scale": [Vector3(0, 3.2, 0), Vector3(1,0,0), 17.2],
	"engine": [Vector3(0,2.52,1.96), Vector3(1,.17,.13), 6.7],
	"engine_other": [Vector3(0,2.52,1.96), Vector3(-1,.17,.13), 6.7],
	"nose": [Vector3(0,1.44,6.19), Vector3(1,-.03,.49), 3.64],
	"front": [Vector3(0, 2.45, -1.7), Vector3(-1,.38,1.14), 16.8],
	"cabin": [Vector3(0,2.18,5.55), Vector3(-1,.21,.56), 5.2],
	"quarter": [Vector3(0,2.16,6.45), Vector3(-.72,.058,1), 5.13],
	"roof": [Vector3(0,2.1,5.64), Vector3(-.25,1,.32), 4.65],
	"head": [Vector3(0,2.3,4), Vector3(0,.04,1), 5.65],
	"rear": [Vector3(0,2.2,-4.5), Vector3(.84,.39,-1), 11.9],
	"tail_root": [Vector3(0,2.44,-1.47), Vector3(.87,.15,-1), 5.35],
	"tail_root_other": [Vector3(0,2.44,-1.47), Vector3(-.87,.15,-1), 5.35],
	"rear_doors": [Vector3(0,2.15,-1.32), Vector3(.21,.02,-1), 4.65],
	"tail": [Vector3(0,3.54,-9.6), Vector3(1,.12,-.15), 7.8],
	"other": [Vector3(0,3.54,-9.6), Vector3(-1,.12,-.15), 7.8],
	"rts": [Vector3(0,2,0), Vector3(-.88,1.35,1), 37.0],
}


func _initialize():
	run.call_deferred()


func run():
	setup_studio()
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		quit(2)
		return
	var medical := args.has("--medical")
	var id := "su_mi8_med" if medical else "su_mi8"
	var model: Node3D = load("res://assets/out/air/" + id + ".glb").instantiate()
	scene.add_child(model)
	Finish.apply(model, id)
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.pause()
	var shots := SHOTS.duplicate()
	if medical:
		shots["ramp"] = [Vector3(0,1.77,-1.10), Vector3(.71,.16,-1), 4.22]
		shots["bay"] = [Vector3(0,1.76,-.60), Vector3(-.25,.04,-1), 3.65]
	if args.has("--tail-review"):
		for key in shots.keys():
			if key not in ["scale", "rear", "tail_root", "tail_root_other", "rear_doors", "ramp", "bay"]:
				shots.erase(key)
	var ramp := model.find_child("medical_ramp", true, false) as Node3D
	for key in shots:
		if ramp and key in ["ramp", "bay"]:
			ramp.rotation.x = preload("res://godot/scripts/LoadingRamp.gd").SPECS.su_mi8_med.open
		var shot: Array = shots[key]
		cam.position = shot[0] + 40 * shot[1].normalized()
		cam.look_at(shot[0])
		cam.size = shot[2]
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
