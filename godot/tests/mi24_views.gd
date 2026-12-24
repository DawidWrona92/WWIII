extends "res://godot/tests/vehicle_studio.gd"

const SHOTS := {
	"side": [Vector3(0, 2.45, -1.7), Vector3(1,.06,0), 15.0],
	"scale": [Vector3(0, 3.2, 0), Vector3(1,0,0), 15.0],
	"engine": [Vector3(0,2.52,1.96), Vector3(1,.17,.13), 6.7],
	"nose": [Vector3(0,1.44,6.19), Vector3(1,-.03,.49), 3.64],
	"front": [Vector3(0, 2.45, -1.7), Vector3(-1,.38,1.14), 14.2],
	"cabin": [Vector3(0,2.1,4.55), Vector3(-1,.21,.56), 5.2],
	"quarter": [Vector3(0,2.27,5.25), Vector3(-.72,.058,1), 4.12],
	"roof": [Vector3(0,2.1,5.64), Vector3(-.25,1,.32), 4.65],
	"head": [Vector3(0,2.3,4), Vector3(0,.04,1), 5.65],
	"rear": [Vector3(0,2.2,-4.5), Vector3(.84,.39,-1), 11.9],
	"tail": [Vector3(0,3.54,-8.4), Vector3(1,.12,-.15), 6.67],
	"other": [Vector3(0,3.54,-8.4), Vector3(-1,.12,-.15), 6.67],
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
	var model := preload("res://assets/out/air/su_mi24.glb").instantiate()
	scene.add_child(model)
	preload("res://godot/scripts/ReplicaFinish.gd").apply(model, "su_mi24")
	for player in model.find_children("*", "AnimationPlayer", true, false):
		player.pause()
	var shots := SHOTS.duplicate()
	shots["uh60"] = shots["scale"]
	for key in shots:
		if key == "uh60":
			model.hide()
			var comparison := preload("res://assets/out/air/us_uh60.glb").instantiate()
			scene.add_child(comparison)
			preload("res://godot/scripts/ReplicaFinish.gd").apply(comparison, "us_uh60")
		var shot = shots[key]
		cam.position = shot[0] + 40 * shot[1].normalized()
		cam.look_at(shot[0])
		cam.size = shot[2]
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().save_png(args[0].path_join(key + ".png")) != OK:
			quit(1)
			return
	quit()
