extends SceneTree
## Verify D03 wheel finishes on BMD-1 (01) and BMD-1K (02): dark matte rubber + olive-steel discs,
## identical surface/triangle counts, and all 12 animation clips intact.


func _initialize() -> void:
	var expected := {
		"su_bmd1": {"surfaces": 215, "triangles": 20072, "anims": 12},
		"su_bmd1k": {"surfaces": 217, "triangles": 20280, "anims": 12},
	}
	for id: String in expected:
		var model := (load("res://assets/out/vehicles/" + id + ".glb") as PackedScene).instantiate() as Node3D
		var surfaces := 0
		var triangles := 0
		var rubber_mats := 0
		var steel_mats := 0
		var bad_wheel_mat := false
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if part.mesh == null:
				continue
			triangles += part.mesh.get_faces().size() / 3
			var is_wheel := part.name.begins_with("road_") or part.name.begins_with("idler_") or part.name.begins_with("roller_")
			for i in part.mesh.get_surface_count():
				surfaces += 1
				var mat := part.mesh.surface_get_material(i) as StandardMaterial3D
				if is_wheel and mat != null:
					if mat.resource_name == "alpen_bmd_rubber":
						rubber_mats += 1
						if mat.roughness < 0.85 or mat.metallic > 0.05:
							bad_wheel_mat = true
					elif mat.resource_name == "alpen_bmd_wheel_steel":
						steel_mats += 1
						if mat.roughness < 0.50 or mat.metallic < 0.25:
							bad_wheel_mat = true
					else:
						bad_wheel_mat = true
		var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var anim_count := player.get_animation_list().size() if player != null else 0
		var Finish := preload("res://godot/scripts/BmdFinish.gd")
		Finish.apply(model, id)
		var shaders := {}
		var has_decal_bound := false
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if part.mesh == null:
				continue
			for i in part.mesh.get_surface_count():
				var active := part.get_active_material(i)
				if active is ShaderMaterial:
					var sm := active as ShaderMaterial
					shaders[sm] = true
					if sm.get_shader_parameter("has_decal") == true:
						var dt := sm.get_shader_parameter("decal_tex") as Texture2D
						if dt != null and dt.get_size() == Vector2(512, 128):
							has_decal_bound = true
		var exp: Dictionary = expected[id]
		var ok: bool = surfaces == exp.surfaces and triangles == exp.triangles \
			and anim_count == exp.anims and rubber_mats >= 20 and steel_mats >= 20 \
			and not bad_wheel_mat and shaders.size() >= 6 and has_decal_bound
		print("%s surfaces=%d triangles=%d anims=%d rubber=%d steel=%d shaders=%d decal=%s ok=%s" % [
			id, surfaces, triangles, anim_count, rubber_mats, steel_mats, shaders.size(), str(has_decal_bound), str(ok)
		])
		model.free()
		if not ok:
			quit(1)
			return
	quit(0)
