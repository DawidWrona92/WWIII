shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;

// Korona z brył Kuźni widziana z bliska: szum wielkości liścia strzępi brzeg, łamie światło i barwę.
uniform vec3 tone = vec3(1.0);
uniform float leaf_m = 0.25;

varying vec3 place;
varying vec3 outward;

#include "res://godot/landscape_look/leaf_noise.gdshaderinc"
#include "res://godot/air_life/sway.gdshaderinc"

void vertex() {
	place = VERTEX;
	VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, 14.0, 0.34);
	outward = normalize((MODELVIEW_NORMAL_MATRIX * normalize(vec3(place.x, 0.9, place.z))));
}

void fragment() {
	// Kora jest brązowa: więcej czerwieni niż zieleni, a niebieskiego więcej niż w jesiennym liściu.
	float leaf = max(step(COLOR.r, COLOR.g), step(COLOR.b, COLOR.r * 0.30));
	float coarse = noise(place / leaf_m);
	float fine = noise(place / (leaf_m * 0.42) + 7.3);
	float grain = coarse * 0.6 + fine * 0.4;
	if (leaf > 0.5) {
		float edge = 1.0 - abs(dot(normalize(NORMAL), VIEW));
		if (grain < mix(0.30, 0.60, edge * edge)) {
			discard;
		}
		vec3 tilt = vec3(noise(place / leaf_m + 19.0), noise(place / leaf_m + 41.0), 0.5) - 0.5;
		NORMAL = normalize(mix(normalize(NORMAL), outward, 0.62) + tilt * 1.1);
		ALBEDO = COLOR.rgb * tone * mix(0.45, 1.65, smoothstep(0.32, 0.78, grain));
		BACKLIGHT = ALBEDO * 0.55;
	} else {
		ALBEDO = COLOR.rgb * mix(0.7, 1.2, fine);
	}
	ROUGHNESS = 0.92;
	SPECULAR = 0.12;
}
