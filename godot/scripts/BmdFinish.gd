extends RefCounted
## Apply local-space PBR 4BO armor finish, edge wear, alpine dust/mud, and VDV markings to BMD-1 / BMD-1K.
const SHADER := preload("res://godot/scripts/bmd_armor.gdshader")
const GRIME := preload("res://godot/materials/truck_grime.png")
const DECAL_BMD1_PATH := "res://godot/materials/vdv_bmd1_decal.png"
const DECAL_BMD1K_PATH := "res://godot/materials/vdv_bmd1k_decal.png"


static func apply(model: Node3D, id: String) -> void:
	if id != "su_bmd1" and id != "su_bmd1k":
		return
	var decal_path := DECAL_BMD1K_PATH if id == "su_bmd1k" else DECAL_BMD1_PATH
	var decal_tex: Texture2D = load(decal_path) as Texture2D if ResourceLoader.exists(decal_path) else null
	var overrides := {}
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null:
			continue
		var is_wheel := part.name.begins_with("road_") or part.name.begins_with("idler_") \
			or part.name.begins_with("roller_") or part.name.begins_with("sprocket_") \
			or part.name.begins_with("link_")
		var is_turret := part.name in ["turret", "gun_cradle", "barrel", "atgm_rail", "atgm_missile"]
		var is_hull := part.name == "hull"
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index) as StandardMaterial3D
			if not base:
				continue
			var rname := base.resource_name
			var is_armor := rname in ["alpen_su_4bo_green", "car_paint:363e2a"]
			var is_metal_or_wheel := rname in ["alpen_gunmetal_worn", "alpen_bmd_wheel_steel", "alpen_bmd_rubber", "steel_dark"]
			if not is_armor and not is_metal_or_wheel:
				continue
			var use_decal := is_hull and rname == "alpen_su_4bo_green" and decal_tex != null
			var cache_key := "%s|%d|%d|%d" % [rname, int(is_wheel), int(is_turret), int(use_decal)]
			if not overrides.has(cache_key):
				var mat := ShaderMaterial.new()
				mat.shader = SHADER
				mat.set_shader_parameter("grime", GRIME)
				mat.set_shader_parameter("roughness", base.roughness)
				mat.set_shader_parameter("metallic", base.metallic)
				mat.set_shader_parameter("is_armor", 1.0 if (is_armor or rname == "alpen_bmd_wheel_steel") else 0.0)
				mat.set_shader_parameter("is_wheel", 1.0 if is_wheel else 0.0)
				mat.set_shader_parameter("is_turret", 1.0 if is_turret else 0.0)
				mat.set_shader_parameter("has_decal", use_decal)
				if use_decal:
					mat.set_shader_parameter("decal_tex", decal_tex)
				overrides[cache_key] = mat
			part.set_surface_override_material(index, overrides[cache_key])
