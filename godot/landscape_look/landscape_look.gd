extends RefCounted
## Wygląd krajobrazu niezależny od mapy: niebo, światło, głębia powietrza i barwy roślin.
## Mapa podaje swoje środowisko, słońce i materiały; układ, siatki i dane gry zostają bez zmian.

const SKY := preload("res://godot/landscape_look/sky.gdshader")
const CROWN := preload("res://godot/landscape_look/crown.gdshader")

## Mnożnik barwy roślin i kamieni z Kuźni, żeby z bliska miały ton gruntu malowanego z daleka
const PLANT_TONES := {
	"crop_grain": Color(0.48, 0.45, 0.42), "crop_maize": Color(0.32, 0.31, 0.38),
	"crop_hay": Color(0.42, 0.38, 0.40), "crop_stubble": Color(0.44, 0.42, 0.40),
	"crop_potatoes": Color(0.52, 0.42, 0.42), "crop_plough": Color(0.62, 0.62, 0.62),
	"bramble": Color(0.95, 0.45, 0.80), "sapling": Color(1.05, 0.50, 0.80),
	"fern_colony": Color(1.40, 0.55, 0.80), "understory": Color(0.95, 0.50, 0.80),
	"tuft": Color(1.25, 0.80, 0.90), "grass_tall": Color(0.78, 0.66, 0.62), "reed_tall": Color(0.95, 0.76, 0.66),
	"outcrop": Color(0.32, 0.32, 0.34), "scree": Color(0.34, 0.34, 0.36), "stonewall": Color(0.42, 0.42, 0.44),
}
const CONIFER_TONE := Color(1.75, 1.20, 0.90)
const BROADLEAF_TONE := Color(1.15, 0.92, 0.85)
const CONIFER_CARD_TONE := Color(0.92, 0.76, 0.52)
const BROADLEAF_CARD_TONE := Color(0.95, 0.82, 0.66)


static func light(env: Environment, sun: DirectionalLight3D) -> void:
	var dome := ShaderMaterial.new()
	dome.shader = SKY
	env.sky.sky_material = dome
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.ambient_light_sky_contribution = 0.45
	env.ambient_light_color = Color("#b4c8e4")
	env.ambient_light_energy = 0.82
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.12
	env.tonemap_white = 6.0
	env.adjustment_contrast = 1.06
	env.adjustment_saturation = 1.0
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("#8fa9c6")
	env.fog_light_energy = 0.85
	env.fog_sun_scatter = 0.08
	env.fog_aerial_perspective = 0.35
	env.fog_sky_affect = 0.0
	sun.light_color = Color("#ffe6c0")
	sun.light_energy = 1.62
	follow(env, 300.0)


## Mgła zaczyna się za punktem skupienia kamery, więc pole walki jest czyste przy każdym oddaleniu
static func follow(env: Environment, distance: float) -> void:
	env.fog_depth_begin = 250.0 + distance * 1.15
	env.fog_depth_end = env.fog_depth_begin + 5200.0
	env.fog_depth_curve = 0.62
	env.fog_density = 0.86


## Liście z bliska: zamiast gładkich brył korony z postrzępionym brzegiem i miękkim światłem
static func crown(broadleaf: bool) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = CROWN
	material.set_shader_parameter("tone", BROADLEAF_TONE if broadleaf else CONIFER_TONE)
	material.set_shader_parameter("leaf_m", 0.30 if broadleaf else 0.20)
	return material


static func card_tone(broadleaf: bool) -> Color:
	return BROADLEAF_CARD_TONE if broadleaf else CONIFER_CARD_TONE


## Odcień drzewa z jego miejsca: jasność i ciepło w kępach po kilkadziesiąt metrów, do tego różnice między sąsiadami
static func tree_tint(x: float, z: float) -> Color:
	var own := fposmod(sin(x * 12.9898 + z * 78.233) * 43758.5453, 1.0)
	var other := fposmod(sin(x * 39.346 + z * 11.135) * 24634.6345, 1.0)
	var stand := 0.5 + 0.25 * (sin(x / 37.0 + 1.7 * sin(z / 53.0)) + sin(z / 29.0 - 1.3 * sin(x / 61.0)))
	var luma := lerpf(0.72, 1.18, own * 0.6 + stand * 0.4)
	var warmth := lerpf(-0.06, 0.16, other * 0.55 + stand * 0.45)
	return Color(luma * (1.0 + warmth), luma, luma * (1.0 - warmth), 1.0)


static func tone_plants(key: String, parts: Array) -> void:
	for prefix: String in PLANT_TONES:
		if not key.begins_with(prefix):
			continue
		for part: Dictionary in parts:
			if part.has("impostor"):
				continue
			for surface in part.mesh.get_surface_count():
				var material: Material = part.mesh.surface_get_material(surface)
				if material is StandardMaterial3D and material.albedo_texture == null:
					material.albedo_color = PLANT_TONES[prefix].linear_to_srgb()     # mnożniki są liniowe
		return
