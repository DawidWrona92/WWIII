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


func _loading_deck(ramp: MeshInstance3D) -> bool:
	for i in ramp.mesh.get_surface_count():
		var material := ramp.mesh.surface_get_material(i)
		if not material or material.resource_name != "alpen_mi8_med_deck":
			continue
		var arrays := ramp.mesh.surface_get_arrays(i)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var deck := PackedVector3Array()
		if arrays[Mesh.ARRAY_INDEX] == null:
			deck = vertices
		else:
			for vertex: int in arrays[Mesh.ARRAY_INDEX]:
				deck.append(vertices[vertex])
		if deck.is_empty():
			return false
		var front := deck[0]
		var rear := deck[0]
		for point in deck:
			if point.z > front.z:
				front = point
			if point.z < rear.z:
				rear = point
		var length := front.z - rear.z
		if length < 2.0:
			return false
		var width := 0.0
		for point in deck:
			var t := (point.z - rear.z) / length
			if absf(point.y - lerpf(rear.y,front.y,t)) > .035:
				return false
			if t >= .08 and t <= .35:
				width = maxf(width,2.0*absf(point.x))
		return width >= 1.8
	return false


func _medical_variant() -> bool:
	var paths := ["res://assets/out/air/su_mi8_med.glb",
		"res://assets/out/lod/su_mi8_med_lod1.glb", "res://assets/out/lod/su_mi8_med_lod2.glb"]
	var ok := true
	for path in paths:
		var model: Node3D = load(path).instantiate()
		var ramp := model.find_child("medical_ramp", true, false) as MeshInstance3D
		Finish.apply(model, "su_mi8_med")
		ok = ok and _transport_only(model) and ramp != null
		if ramp:
			ok = ok and _painted(ramp, true) and _loading_deck(ramp)
			ramp.rotation.x = Finish.RAMP_OPEN
			var ground := INF
			var rear := INF
			for i in ramp.mesh.get_surface_count():
				for vertex: Vector3 in ramp.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
					var point := ramp.transform * vertex
					ground = minf(ground, point.y)
					rear = minf(rear, point.z)
			ok = ok and ground > -.08 and ground < .16 and rear < -3.0
		var hull := model.find_child("hull", true, false) as MeshInstance3D
		ok = ok and hull != null and _painted(hull, true)
		model.free()
	return ok


func _painted(mesh: MeshInstance3D, medical: bool) -> bool:
	for i in mesh.mesh.get_surface_count():
		var material := mesh.get_surface_override_material(i) as ShaderMaterial
		if material and material.get_shader_parameter("medical") == medical:
			return true
	return false


func _initialize():
	var model := preload("res://assets/out/air/su_mi8.glb").instantiate()
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var windows := {}
	var lower_glass := false
	var upper_glass := false
	var triangles := 0
	var surfaces := 0
	var painted := 0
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
	var ok := _painted(hull, false) and painted == 1 and windows.size() == 12 and lower_glass and upper_glass
	ok = ok and absf(bounds.position.y) < .01 and surfaces <= 28 and triangles <= 12000
	ok = ok and _transport_only(model)
	for lod in [1, 2]:
		var variant: Node = load("res://assets/out/lod/su_mi8_lod%d.glb" % lod).instantiate()
		ok = ok and _transport_only(variant)
		variant.free()
	model.free()
	var medical_ok := _medical_variant()
	print("Mi-8T medical model, markings, ramp and LODs: ", medical_ok)
	quit(0 if ok and medical_ok else 1)
