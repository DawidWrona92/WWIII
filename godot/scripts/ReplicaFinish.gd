extends RefCounted
## Wspólne wykończenie pojazdów i dział z Kuźni Replik: kurz, zacieki, spłowienie i MERDC na wozach USA.
const SHADER := preload("res://godot/scripts/replica_finish.gdshader")
## Nazwa materiału z przepisu -> [malowany, ilość kurzu]
const ROLES := {
	"paint": [1.0, 1.0], "olive": [1.0, 1.0], "under": [0.0, 1.0], "black": [0.0, 0.7], "tyre": [0.0, 1.2],
	"steel": [0.0, 0.6], "canvas": [0.0, 0.8], "wood": [0.0, 0.7], "cloth": [0.0, 0.3], "blade": [1.0, 0.2], "liner": [0.0, 0.2], "net": [0.0, 0.4],
}
const MERDC := ["us_m35", "us_m35_c2", "us_m35_service", "us_m151", "us_art"]
## Śmigłowce ZSRR: id -> wysokość granicy błękitnego spodu
const SKY := {"su_mi24": 0.98, "su_mi8": 0.0, "su_mi8_med": 0.0}
static var shared := {}


static func apply(model: Node3D, id: String) -> void:
	preload("res://godot/scripts/UazMark.gd").apply(model, id)
	var parts := model.find_children("*", "MeshInstance3D", true, false)
	if not parts.any(_is_replica):
		return
	var camo := id in MERDC
	for part: MeshInstance3D in parts:
		if part.mesh == null:
			continue
		var used := false
		for index in part.mesh.get_surface_count():
			var base := part.mesh.surface_get_material(index) as StandardMaterial3D
			if base == null or not ROLES.has(base.resource_name) or part.get_surface_override_material(index) != null:
				continue
			part.set_surface_override_material(index, _material(base, _pattern(id, camo, base.resource_name), SKY.get(id, 0.0)))
			used = true
		if used:
			part.set_instance_shader_parameter("pivot", _offset(part, model))
			part.set_instance_shader_parameter("wheel", 1.0 if part.name.begins_with("wheel_") else 0.0)


## Materiał "paint" mają tylko modele z Kuźni Replik.
static func _is_replica(part: MeshInstance3D) -> bool:
	for index in part.mesh.get_surface_count() if part.mesh else 0:
		var base := part.mesh.surface_get_material(index)
		if base != null and base.resource_name == "paint":
			return true
	return false


static func _offset(part: Node3D, model: Node3D) -> Vector3:
	var at := Vector3.ZERO
	var node := part
	while node != null and node != model:
		at += node.position
		node = node.get_parent() as Node3D
	return at


static func _pattern(id: String, camo: bool, role: String) -> float:
	if role not in ["paint", "olive"]:
		return 0.0
	return 2.0 if SKY.has(id) else (1.0 if camo else 0.0)


static func _material(base: StandardMaterial3D, pattern: float, belly: float) -> ShaderMaterial:
	var key := "%s|%.2f|%.2f|%.0f|%.2f" % [base.resource_name, base.roughness, base.metallic, pattern, belly]
	if not shared.has(key):
		var role: Array = ROLES[base.resource_name]
		var mat := ShaderMaterial.new()
		mat.shader = SHADER
		mat.set_shader_parameter("roughness", base.roughness)
		mat.set_shader_parameter("metallic", base.metallic)
		mat.set_shader_parameter("paint", role[0])
		mat.set_shader_parameter("dirt", role[1])
		mat.set_shader_parameter("merdc", pattern)
		mat.set_shader_parameter("belly", belly)
		shared[key] = mat
	return shared[key]
