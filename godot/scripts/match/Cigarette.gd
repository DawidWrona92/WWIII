class_name Cigarette
extends Node3D
## Dym z papierosa: cienka smużka z żaru i kłąb przy wydechu, żar jaśnieje przy zaciągnięciu.

const TIP := Vector3(0, 0, 0.083)
const PUFF_S := 0.9

static var soft: Texture2D

var own: SoldierPose
var wisp: CPUParticles3D
var cloud: CPUParticles3D
var ember: StandardMaterial3D


func _ready() -> void:
	top_level = true
	wisp = _smoke(30, 2.4, 0.016, 0.11, Color(0.86, 0.88, 0.92, 0.13))
	wisp.direction = Vector3.UP
	wisp.spread = 7.0
	wisp.initial_velocity_min = 0.10
	wisp.initial_velocity_max = 0.17
	cloud = _smoke(20, 2.4, 0.04, 0.30, Color(0.90, 0.91, 0.94, 0.22))
	cloud.spread = 13.0
	cloud.initial_velocity_min = 0.45
	cloud.initial_velocity_max = 0.85
	cloud.damping_min = 0.5
	cloud.damping_max = 0.8
	if own.held != null:
		for part: MeshInstance3D in own.held.find_children("*", "MeshInstance3D", true, false):
			for index in part.mesh.get_surface_count():
				var paint := part.mesh.surface_get_material(index) as StandardMaterial3D
				if paint != null and paint.resource_name.contains("ember"):
					ember = paint.duplicate()
					ember.emission_enabled = true
					ember.emission = Color(1.0, 0.32, 0.08)
					part.set_surface_override_material(index, ember)


func _smoke(amount: int, life: float, small: float, large: float, tint: Color) -> CPUParticles3D:
	if soft == null:
		var fade := Gradient.new()
		fade.set_color(0, Color(1, 1, 1, 1))
		fade.set_color(1, Color(1, 1, 1, 0))
		var disc := GradientTexture2D.new()
		disc.gradient = fade
		disc.fill = GradientTexture2D.FILL_RADIAL
		disc.fill_from = Vector2(0.5, 0.5)
		disc.fill_to = Vector2(1.0, 0.5)
		disc.width = 32
		disc.height = 32
		soft = disc
	var made := CPUParticles3D.new()
	made.amount = amount
	made.lifetime = life
	made.local_coords = false
	made.emitting = false
	made.gravity = Vector3(0.05, 0.05, 0.02)                      # ciepłe powietrze i lekki wiatr
	made.scale_amount_min = 0.8
	made.scale_amount_max = 1.2
	var grow := Curve.new()
	grow.max_value = large
	grow.add_point(Vector2(0, small))
	grow.add_point(Vector2(1, large))
	made.scale_amount_curve = grow
	var fading := Gradient.new()
	fading.set_color(0, Color(tint, 0.0))
	fading.add_point(0.12, tint)
	fading.set_color(fading.get_point_count() - 1, Color(tint, 0.0))
	made.color_ramp = fading
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	var paint := StandardMaterial3D.new()
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	paint.billboard_keep_scale = true
	paint.vertex_color_use_as_albedo = true
	paint.albedo_texture = soft
	card.material = paint
	made.mesh = card
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	made.visibility_range_end = 70.0
	add_child(made)
	return made


func _process(_dt: float) -> void:
	if own == null or not is_instance_valid(own) or not own.act_name.begins_with("smoke") or own.held == null or not is_instance_valid(own.held):
		wisp.emitting = false
		cloud.emitting = false
		return
	var clip: Dictionary = SoldierPose.library()[own.act_name]
	var pulling := false
	for part: Array in clip.glow:
		pulling = pulling or own.time >= part[0] and own.time <= part[1]
	wisp.global_position = own.held.global_transform * TIP
	wisp.emitting = own.held.visible and own.time > clip.glow[0][1] and not pulling
	if ember != null:
		ember.emission_energy_multiplier = 3.5 if pulling else 0.9
	var out := false
	for at: float in clip.puff:
		out = out or own.time >= at and own.time <= at + PUFF_S
	var skeleton := own.get_skeleton()
	var skull := skeleton.global_transform * own.skull_at
	cloud.global_transform = Transform3D(Basis.IDENTITY, skull * SoldierPose.LIPS)
	cloud.direction = (skull.basis.z + Vector3(0, -0.10, 0)).normalized()
	cloud.emitting = out
