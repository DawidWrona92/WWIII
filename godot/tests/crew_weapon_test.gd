extends SceneTree
## Celowniczowie TOW, Fagota i moździerzy: dłonie na uchwytach przy rozstawionej broni, w marszu broń na plecach,
## po śmierci broń przejmuje następca.
## Uruchamiać: --headless --fixed-fps 30 -s res://godot/tests/crew_weapon_test.gd
const SQUADS := ["us_tow", "us_mortar", "vdv_fagot", "vdv_mortar"]
const REACH_M := 0.05

var wrong := 0


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	for id: String in SQUADS:
		await _check(id)
	print("CELOWNICZY: ", "OK" if wrong == 0 else "%d BŁĘDÓW" % wrong)
	quit(1 if wrong else 0)


func _check(id: String) -> void:
	var squad := (load("res://godot/scenes/squads/%s.tscn" % id) as PackedScene).instantiate() as SquadController
	root.add_child(squad)
	squad.play_state("idle")
	await _wait(60)
	var man := squad.member_nodes[0]
	var own := _own(man)
	if own == null:
		_expect(false, id, "celowniczy bez broni")
		return
	_expect(own.placed.visible and not own.pack.visible, id, "na postoju broń stoi na ziemi")
	var skeleton := own.pose.get_skeleton()
	var seen := {}
	skeleton.skeleton_updated.connect(func() -> void:
		for side: String in ["Left", "Right"]:
			seen[side] = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(side + "Hand")).origin
		seen.hips = (skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("Hips"))).origin.y)
	await _wait(3)
	for part: Array in [["Left", "l"], ["Right", "r"]]:
		var gap: float = absf((seen[part[0]] as Vector3).distance_to(own.placed.global_transform * (own.kit[part[1]] as Vector3)) - CrewPose.PALM_M)
		_expect(gap < REACH_M, id, "dłoń %s %.0f cm od uchwytu" % [part[1], gap * 100.0])
	_expect(seen.hips < 0.7, id, "celowniczy nie klęczy: biodra %.2f m" % seen.hips)
	squad.play_state("walk")
	for i in 40:
		man.position.z += 1.4 / 30.0
		await process_frame
	_expect(own.pack.visible and not own.placed.visible and own.pose.influence == 0.0, id, "w marszu broń na plecach")
	squad.play_state("idle")
	await _wait(60)
	squad.kill_member(0)
	man.set_meta("fallen", "death")
	_expect(squad.handover_specialist(0), id, "nikt nie przejął broni")
	await _wait(60)
	_expect(not own.placed.visible and own.pose.influence == 0.0, id, "poległy dalej trzyma broń")
	var heirs := 0
	for i in range(1, squad.member_nodes.size()):
		var next := _own(squad.member_nodes[i])
		if next != null and next.placed.visible and next.pose.influence == 1.0:
			heirs += 1
	_expect(heirs == 1, id, "następców przy broni: %d" % heirs)
	squad.queue_free()
	await process_frame


func _own(member: Node3D) -> CrewWeapon:
	for found: Node in member.find_children("CrewWeapon", "", true, false):
		return found as CrewWeapon
	return null


func _wait(frames: int) -> void:
	for i in frames:
		await process_frame


func _expect(good: bool, id: String, what: String) -> void:
	if not good:
		wrong += 1
		print("  BŁĄD %s: %s" % [id, what])
