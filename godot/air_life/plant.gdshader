shader_type spatial;
render_mode cull_disabled;

// Uprawy i zarośla: barwa z wierzchołków jak w materiale z Kuźni, do tego wiatr
uniform vec3 tone = vec3(1.0);
uniform float height_m = 1.0;
uniform float reach_m = 0.16;

#include "res://godot/air_life/sway.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying flat float daylight;
varying vec3 facing;      // źdźbła Kuźni mają normalne w górę; od tyłu silnik obróciłby je w dół i kępa by zgasła

void vertex() {
	facing = MODELVIEW_NORMAL_MATRIX * NORMAL;
	daylight = cloud_light(MODEL_MATRIX[3].xz, TIME);
	VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, height_m, reach_m);
}

void fragment() {
	ALBEDO = COLOR.rgb * tone * daylight;
	NORMAL = normalize(facing);
	ROUGHNESS = 0.8;
}
