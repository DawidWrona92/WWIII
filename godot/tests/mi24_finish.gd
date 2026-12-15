extends SceneTree

const Finish := preload("res://godot/scripts/Mi24Finish.gd")


func _initialize():
	var model := preload("res://assets/out/air/su_mi24.glb").instantiate()
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var rotor := model.find_child("rotor_main", true, false) as MeshInstance3D
	var radius := 0.0
	for i in rotor.mesh.get_surface_count():
		for v in rotor.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			radius = maxf(radius, Vector2(v.x,v.z).length())
	Finish.apply(model,"su_mi24")
	var painted := 0
	var roof := false
	var surfaces := 0
	var triangles := 0
	for part: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
		surfaces += part.mesh.get_surface_count()
		for i in part.mesh.get_surface_count():
			var data := part.mesh.surface_get_arrays(i)
			triangles += (data[Mesh.ARRAY_INDEX].size() if data[Mesh.ARRAY_INDEX] != null else data[Mesh.ARRAY_VERTEX].size()) / 3
			if part.get_surface_override_material(i):
				painted += 1
			if part == hull and part.mesh.surface_get_material(i).resource_name == "alpen_mi24_glass":
				for v in data[Mesh.ARRAY_VERTEX]:
					if v.z > 6 and v.y > 2.67 and absf(v.x) < .24:
						roof = true
	var bounds := hull.get_aabb()
	print("Mi-24D hull ",bounds.size.z,", diameter ",radius*2,", roof glass ",roof,
			", painted ",painted,", surfaces ",surfaces,", triangles ",triangles)
	var ok := absf(bounds.size.z-17.51)<.01 and absf(radius*2-17.3)<.03 and absf(bounds.position.y)<.01
	model.free()
	quit(0 if ok and painted == 1 and roof and surfaces <= 33 and triangles <= 13000 else 1)
