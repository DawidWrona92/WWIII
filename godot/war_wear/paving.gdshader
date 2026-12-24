shader_type spatial;

// Chodnik i krawężnik: jak w modelu, tylko że w leju (pit_map z pits.gd) płyty są wyrwane.
uniform sampler2D paving : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0);
uniform float rough = 0.9;
uniform float relief_depth = 0.0;
uniform sampler2D pit_map : hint_default_black, filter_linear, repeat_disable;

#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 slab = (floor(place.xz / 0.38) + 0.5) * 0.38;
	vec2 size = vec2(textureSize(pit_map, 0));
	float ragged = cloud_noise(place.xz * 9.0) - 0.5;
	if (texture(pit_map, (slab + 0.5) / size).r + 0.10 * ragged > 0.52) {
		discard;
	}
	float spilt = smoothstep(0.04, 0.42, texture(pit_map, (place.xz + 0.5) / size).r + 0.5 * ragged - 0.05);
	vec3 seen = texture(paving, UV).rgb * tint.rgb * COLOR.rgb;
	ALBEDO = mix(seen, vec3(0.095, 0.068, 0.045), spilt * 0.85) * cloud_light(place.xz, TIME);
	ROUGHNESS = mix(rough, 1.0, spilt);
	NORMAL_MAP = texture(relief, UV).rgb;
	NORMAL_MAP_DEPTH = relief_depth * (1.0 - spilt);
}
