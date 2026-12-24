extends RefCounted
## Apply local-space WARNO PBR 4BO armor finish, cast-steel bump, edge chipping, baked grime/camo, and VDV markings to BMD-1 / BMD-1K. BTR-D gets the finish without markings.
const SHADER := preload("res://godot/scripts/bmd_armor.gdshader")
const GRIME := preload("res://godot/materials/bmd_grime.png")
const DECAL_BMD1_PATH := "res://godot/materials/vdv_bmd1_decal.png"
const DECAL_BMD1K_PATH := "res://godot/materials/vdv_bmd1k_decal.png"
const REAR_BMD1_PATH := "res://godot/materials/vdv_bmd1_rear.png"
const REAR_BMD1K_PATH := "res://godot/materials/vdv_bmd1k_rear.png"


static func apply(model: Node3D, id: String) -> void:
	var numbered := id == "su_bmd1" or id == "su_bmd1k"
	if not numbered and not id.begins_with("su_btrd"):
		return
	var decal_path := DECAL_BMD1K_PATH if id == "su_bmd1k" else DECAL_BMD1_PATH
	var rear_path := REAR_BMD1K_PATH if id == "su_bmd1k" else REAR_BMD1_PATH
	var decal_tex: Texture2D = load(decal_path) as Texture2D if numbered and ResourceLoader.exists(decal_path) else null
	var rear_tex: Texture2D = load(rear_path) as Texture2D if numbered and ResourceLoader.exists(rear_path) else null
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
			var is_glass := rname in ["alpen_bmd_glass", "lamp_glass"]
			var is_armor := rname in ["alpen_bmd_4bo", "alpen_bmd_4bo_trim", "alpen_su_4bo_green", "car_paint:363e2a"]
			var is_metal_or_wheel := rname in ["alpen_bmd_gunmetal", "alpen_gunmetal_worn", "alpen_bmd_wheel_steel", "alpen_bmd_rubber", "steel_dark"]
			if not is_armor and not is_metal_or_wheel and not is_glass:
				continue
			var use_decal := is_hull and rname in ["alpen_bmd_4bo", "alpen_su_4bo_green"] and decal_tex != null
			var cache_key := "%s|%d|%d|%d|%d" % [rname, int(is_wheel), int(is_turret), int(use_decal), int(is_glass)]
			if not overrides.has(cache_key):
				var mat := ShaderMaterial.new()
				mat.shader = SHADER
				mat.set_shader_parameter("grime", GRIME)
				mat.set_shader_parameter("roughness", base.roughness)
				mat.set_shader_parameter("metallic", base.metallic)
				mat.set_shader_parameter("is_armor", 1.0 if (is_armor or rname == "alpen_bmd_wheel_steel") else 0.0)
				mat.set_shader_parameter("is_wheel", 1.0 if is_wheel else 0.0)
				mat.set_shader_parameter("is_turret", 1.0 if is_turret else 0.0)
				mat.set_shader_parameter("is_glass", 1.0 if is_glass else 0.0)
				mat.set_shader_parameter("has_decal", use_decal)
				if use_decal:
					mat.set_shader_parameter("decal_tex", decal_tex)
					if rear_tex != null:
						mat.set_shader_parameter("rear_decal_tex", rear_tex)
				overrides[cache_key] = mat
			part.set_surface_override_material(index, overrides[cache_key])
