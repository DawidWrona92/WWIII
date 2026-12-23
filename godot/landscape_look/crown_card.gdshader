shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;

// Karta korony z Kuźni: te same liście co z bliska (crown.gdshader), więc zmiana poziomu szczegółów nie rzuca się w oczy.
uniform sampler2D picture : source_color, filter_linear_mipmap;
uniform vec3 tone = vec3(1.0);
uniform float leaf_m = 0.25;

varying vec3 place;
varying vec3 outward;

#include "res://godot/landscape_look/leaf_noise.gdshaderinc"
#include "res://godot/air_life/sway.gdshaderinc"

void vertex() {
	place = VERTEX;
	VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, 14.0, 0.34);
	outward = normalize(MODELVIEW_NORMAL_MATRIX * normalize(vec3(place.x, 0.9, place.z)));
}

void fragment() {
	vec4 paint = texture(picture, UV);
	// Liść mniejszy od piksela tylko by migotał: z odległością szum najpierw rośnie, potem gaśnie
	float pixel = max(length(dFdx(place)), length(dFdy(place)));
	float leaf = leaf_m * clamp(pixel * 2.2 / leaf_m, 1.0, 2.6);
	float crisp = 1.0 - smoothstep(leaf * 0.45, leaf * 1.1, pixel);
	float grain = noise(place / leaf) * 0.6 + noise(place / (leaf * 0.42) + 7.3) * 0.4;
	if (paint.a < 0.5 || grain < 0.36 * crisp) {
		discard;
	}
	vec3 tilt = vec3(noise(place / leaf + 19.0), noise(place / leaf + 41.0), 0.5) - 0.5;
	NORMAL = normalize(mix(normalize(NORMAL), outward, 0.62) + tilt * 1.1 * crisp);
	paint.rgb = mix(vec3(dot(paint.rgb, vec3(0.3, 0.6, 0.1))), paint.rgb, 0.92) * 1.22;      // jaśniej i spokojniej, w tonie drzew obok
	ALBEDO = paint.rgb * COLOR.rgb * tone * mix(1.0, mix(0.45, 1.65, smoothstep(0.32, 0.78, grain)), crisp);
	BACKLIGHT = ALBEDO * 0.55;
	ROUGHNESS = 0.92;
	SPECULAR = 0.12;
}
