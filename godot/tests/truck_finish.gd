extends SceneTree
## Wykończenie replik: farba i guma mają wspólny shader, MERDC tylko wozy USA, szyby i światła zostają bez zmian.
const Finish := preload("res://godot/scripts/ReplicaFinish.gd")
const MODELS := ["us_m35", "us_m35_service", "us_m35_c2", "us_m151", "us_art", "su_gaz", "su_gaz_c2", "su_gaz_service",
	"su_uaz", "su_uaz_c2", "su_uaz_recon", "su_uaz_med", "vdv_d30", "vdv_zu"]


func _initialize() -> void:
	var failed := 0
	for id: String in MODELS:
		var model := (load("res://assets/out/vehicles/" + id + ".glb") as PackedScene).instantiate() as Node3D
		Finish.apply(model, id)
		var seen := {}
		var wrong: Array[String] = []
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			for i in part.mesh.get_surface_count():
				var role := part.mesh.surface_get_material(i).resource_name
				var active := part.get_surface_override_material(i) as ShaderMaterial
				if (active != null) != Finish.ROLES.has(role):
					wrong.append("%s/%s" % [part.name, role])
				if active == null:
					continue
				seen[role] = true
				var camo: bool = active.get_shader_parameter("merdc") > 0.5
				if active.shader != Finish.SHADER or camo != (role == "paint" and id.begins_with("us_")):
					wrong.append("%s/%s wzór" % [part.name, role])
				if part.name.begins_with("wheel_") and part.get_instance_shader_parameter("wheel") != 1.0:
					wrong.append("%s koło" % part.name)
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var valid := wrong.is_empty() and seen.has_all(["paint", "tyre"]) and player != null and not player.get_animation_list().is_empty()
		print(id, " materiały=", seen.keys(), " ok=", valid, " ", wrong)
		failed += 0 if valid else 1
		model.free()
	quit(1 if failed else 0)
