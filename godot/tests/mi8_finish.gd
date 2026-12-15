extends SceneTree

const Finish := preload("res://godot/scripts/Mi8Finish.gd")


func _transport_only(model: Node) -> bool:
	for part in ["chin_turret", "chin_gun", "gun_barrels", "rocket_l", "rocket_r", "muzzle_flash"]:
		if model.find_child(part, true, false):
			return false
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if not player or not player.has_animation("takeoff") or not player.has_animation("landing"):
		return false
	for clip in player.get_animation_list():
		if clip.begins_with("fire_") or clip == "turret_track":
			return false
	return true


func _initialize():
	var model := preload("res://assets/out/air/su_mi8.glb").instantiate()
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var windows := {}
	var lower_glass := false
	var upper_glass := false
	var triangles := 0
	var surfaces := 0
	var painted := 0
	Finish.apply(model,"su_mi8_med")
	var isolated := Finish.paint == null
	Finish.apply(model,"su_mi8")
	for part: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
		surfaces += part.mesh.get_surface_count()
		for i in part.mesh.get_surface_count():
			var data := part.mesh.surface_get_arrays(i)
			var indices = data[Mesh.ARRAY_INDEX]
			var vertices = data[Mesh.ARRAY_VERTEX]
			triangles += (indices.size() if indices != null else vertices.size()) / 3
			if part.get_surface_override_material(i):
				painted += 1
			if part != hull or part.mesh.surface_get_material(i).resource_name != "alpen_mi8_glass":
				continue
			for v in vertices:
				if v.z > 7.0:
					lower_glass = lower_glass or v.y < 1.7
					upper_glass = upper_glass or v.y > 2.45
				elif v.z < 5.3 and absf(v.x) > 1.25:
					windows[Vector2i(signi(int(v.x)),roundi(v.z))] = true
	var bounds := hull.get_aabb()
	print("Mi-8T windows ",windows.size(),", glazing ",lower_glass,"/",upper_glass,
			", surfaces ",surfaces,", triangles ",triangles)
	var ok := isolated and painted == 1 and windows.size() == 12 and lower_glass and upper_glass
	ok = ok and absf(bounds.position.y) < .01 and surfaces <= 28 and triangles <= 12000
	ok = ok and _transport_only(model)
	for lod in [1, 2]:
		var variant: Node = load("res://assets/out/lod/su_mi8_lod%d.glb" % lod).instantiate()
		ok = ok and _transport_only(variant)
		variant.free()
	model.free()
	quit(0 if ok else 1)
