extends SceneTree
## AH-1S i OH-58A z Kuźni Replik: wymiary, szyby, wspólne wykończenie, klipy i waga siatki.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")
const SPECS := {
	"us_ah1s": {"rotor": 13.41, "tris": 28000, "clips": ["fire_cannon", "fire_rocket", "fire_atgm", "landing"]},
	"us_oh58a": {"rotor": 10.77, "tris": 18000, "clips": ["fly_forward", "landing"]},
}


func _initialize() -> void:
	var ok := true
	for id: String in SPECS:
		ok = _check(id, SPECS[id]) and ok
	quit(0 if ok else 1)


func _check(id: String, spec: Dictionary) -> bool:
	var model := (load("res://assets/out/air/%s.glb" % id) as PackedScene).instantiate() as Node3D
	Finish.apply(model, id)
	var hull := model.find_child("hull", true, false) as MeshInstance3D
	var rotor := model.find_child("rotor_main", true, false) as MeshInstance3D
	var radius := 0.0
	for v: Vector3 in rotor.mesh.get_faces():
		radius = maxf(radius, Vector2(v.x, v.z).length())
	var triangles := 0
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		triangles += part.mesh.get_faces().size() / 3
	var glass := false
	var painted := false
	for i in hull.mesh.get_surface_count():
		var role := hull.mesh.surface_get_material(i).resource_name
		glass = glass or role == "glass"
		painted = painted or (role == "paint" and hull.get_surface_override_material(i) is ShaderMaterial)
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var clips := true
	for clip in spec.clips:
		clips = clips and player.has_animation(clip)
	var ground := hull.get_aabb().position.y
	var ok: bool = absf(radius * 2.0 - spec.rotor) < 0.08 and absf(ground) < 0.03 and glass and painted and clips and triangles < spec.tris
	print(id, " wirnik ", radius * 2.0, " spód ", ground, " szyby ", glass, " farba ", painted, " klipy ", clips, " trójkąty ", triangles, " ok=", ok)
	model.free()
	return ok
