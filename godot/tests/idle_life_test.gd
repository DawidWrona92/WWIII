extends "res://godot/tests/soldier_life_test.gd"
## Postój: ludzie mają różne zajęcia, nic w nich nie skacze, rozmawiają twarzą w twarz, a pod ostrzałem rzucają wszystko.
## godot --headless --path . --fixed-fps 30 --script godot/tests/idle_life_test.gd

const JUMP_MPS := 6.0                # szybciej dłoń ani głowa stojącego człowieka się nie rusza


func _run() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position = Vector3(0, 4, 12)
	var view := _squad("vdv_rifle")
	var life: SquadLife = view.life
	life.rng.seed = 5
	for i in life.nerve.size():
		life.nerve[i] = life.rng.randf()
	await _wait(view, 2.0)
	life.quiet = SquadLife.QUIET_S + 1.0
	var bones: Array[Skeleton3D] = []
	for member: Node3D in view.squad.member_nodes:
		for found: Skeleton3D in member.find_children("*", "Skeleton3D", true, false):
			if found.find_bone("Hips") >= 0:
				bones.append(found)
	# Po klatce szkielet wraca do pozy z klipu, więc pozę widoczną na ekranie trzeba spisać w chwili, gdy jest gotowa.
	var shown: Array[Dictionary] = []
	for skeleton in bones:
		var row := {}
		shown.append(row)
		skeleton.skeleton_updated.connect(func():
			for bone: String in ["Head", "LeftHand", "RightHand", "Hips"]:
				row[bone] = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin)
	var seen := {}
	var last := {}
	var worst := 0.0
	var where := ""
	var pairs := 0
	var lowest := INF
	for step in 60 * 30:
		await _wait(view, 1.0 / 30.0 + 0.0001)
		for i in bones.size():
			var act := life.act_of(i)
			seen[act] = true
			if act.begins_with("talk") and life.chat.has(i) and not view.member_moving.has(i) and not view.member_moving.has(life.chat[i].with) and life.poses[i].time > 4.0:
				var to: Vector3 = bones[life.chat[i].with].global_position - bones[i].global_position
				if to.length() < 1.7 and bones[i].global_basis.z.dot(to.normalized()) > 0.8:
					pairs += 1
			for bone: String in ["Head", "LeftHand", "RightHand"]:
				var at: Vector3 = shown[i][bone]
				var key := "%d%s" % [i, bone]
				if last.has(key) and not view.member_moving.has(i) and not view.member_turning.has(i) and at.distance_to(last[key]) * 30.0 > worst:
					worst = at.distance_to(last[key]) * 30.0
					where = "%s, %s, %.1f s" % [act, bone, life.poses[i].time if life.poses.has(i) else 0.0]
				last[key] = at
				lowest = minf(lowest, at.y)
	seen.erase("")
	_check("różne zajęcia: %s" % [seen.keys()], seen.size() >= 9)
	_check("nic nie skacze: najszybciej %.1f m/s (%s)" % [worst, where], worst < JUMP_MPS)
	_check("rozmówcy stoją blisko, twarzą do siebie", pairs > 30)
	_check("dłonie i głowy nad ziemią (%.2f m)" % lowest, lowest > 0.02)
	var smoker: SoldierPose = life.pose_of(1)
	life._drop(1)
	life.chat.clear()
	life.pending.clear()
	await _wait(view, 4.0)                          # kto szedł do rozmowy, wraca na miejsce
	life.chat.clear()
	life._drop(1)
	smoker.act("smoke", 1.0, 9.0)
	life._take(1, smoker, "smoke")
	await _wait(view, 1.0)
	_check("papieros w dłoni", smoker.held != null and smoker.held.visible and life.act_of(1) == "smoke")
	view.unit.suppression = 70
	await _wait(view, 1.5)
	_check("pod ostrzałem: papieros wyrzucony, broń w rękach", life.things.get(1, []).is_empty() and not range(bones.size()).any(func(i): return life.act_of(i) in SquadLife.CHORES))
	var ok := failed == 0 and checked == 6
	print("idle_life_test: ", "OK" if ok else "%d błędów, %d z 6 sprawdzeń" % [failed, checked])
	quit(0 if ok else 1)
