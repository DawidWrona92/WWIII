extends SceneTree
## Mi-24D z Kuźni Replik: wymiary, szyby obu kabin, uzbrojenie i radziecki kamuflaż.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")


func _initialize() -> void:
	var model := (load("res://assets/out/air/su_mi24.glb") as PackedScene).instantiate() as Node3D
	Finish.apply(model, "su_mi24")
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var rotor := model.find_child("rotor_main", true, false) as MeshInstance3D
	var radius := 0.0
	for v: Vector3 in rotor.mesh.get_faces():
		radius = maxf(radius, Vector2(v.x, v.z).length())
	var triangles := 0
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		triangles += part.mesh.get_faces().size() / 3
	var front := false
	var back := false
	var camo := false
	for i in hull.mesh.get_surface_count():
		var id := hull.mesh.surface_get_material(i).resource_name
		if id == "paint":
			var active := hull.get_surface_override_material(i) as ShaderMaterial
			camo = active != null and float(active.get_shader_parameter("merdc")) == 2.0
		if id != "glass":
			continue
		for v: Vector3 in hull.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			front = front or (v.z > 6.0 and v.y < 1.9)
			back = back or (v.z > 4.3 and v.y > 2.1)
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var clips := true
	for clip in ["fire_cannon", "fire_rocket", "fire_atgm", "turret_track", "landing"]:
		clips = clips and player.has_animation(clip)
	var box := hull.get_aabb()
	var ok := absf(radius * 2.0 - 17.3) < 0.1 and absf(box.position.y) < 0.02 and absf(box.size.x - 6.66) < 0.2 and box.size.z > 17.0
	ok = ok and front and back and camo and clips and triangles < 50000
	print("Mi-24D wirnik ", radius * 2.0, " bryła ", box.size, " szyby ", front, "/", back, " kamuflaż ", camo, " klipy ", clips, " trójkąty ", triangles, " ok=", ok)
	model.free()
	quit(0 if ok else 1)
