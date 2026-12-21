extends SceneTree
## Check the runtime finish on the actual baked meshes, without rendering a match.
const Map := preload("res://godot/waldpass/waldpass.gd")
const Finishes := preload("res://godot/waldpass/facade_materials.gd")


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var map := Map.new()
	var finishes := Finishes.new()
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(map.bake_dir + "/world.json"))
	var checked := 0
	for building in manifest.buildings:
		if not building.has("finishWear"):
			continue
		var node := map._import_asset(manifest.assets[building.asset].filename)
		root.add_child(node)
		finishes.dress(node, building, true, true)
		var mesh := map._merge_building_meshes(node)
		var count := mesh.get_surface_count()
		var triangles := mesh.get_faces().size() / 3
		var textures := {}
		for i in count:
			var base := mesh.surface_get_material(i) as StandardMaterial3D
			if base:
				textures[i] = base.albedo_texture
		finishes.weather_merged(mesh, building.finishWear)
		var roles := {}
		for i in mesh.get_surface_count():
			var mat := mesh.surface_get_material(i) as ShaderMaterial
			if mat and mat.shader == Finishes.WEATHERED:
				roles[mat.get_shader_parameter("roof")] = true
				if mat.get_shader_parameter("finish") != textures.get(i):
					printerr("Changed texture on ", building.name)
					quit(1)
					return
		print(building.name, " surfaces=", count, " triangles=", triangles, " roles=", roles)
		if roles.size() != 2 or count != mesh.get_surface_count() or triangles != mesh.get_faces().size() / 3:
			printerr("Missing finish or changed geometry on ", building.name)
			quit(1)
			return
		node.queue_free()
		checked += 1
	map.free()
	if checked < 2:
		printerr("Expected two weathered houses. Refresh the bake with --facades-only.")
		quit(1)
		return
	quit(0)
