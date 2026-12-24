shader_type spatial;
render_mode cull_disabled, diffuse_burley;

// Uprawy na płatach z atlasu fields.png. UV: róg płatu, UV2.x: kolumna atlasu, UV2.y: numer płatu.
uniform sampler2D fields : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float tall_m = 1.0;
uniform float reach_m = 0.11;
uniform sampler2D pit_map : hint_default_black, filter_linear, repeat_disable;   // leje z war_wear/pits.gd, 1 px na metr

#include "res://godot/air_life/sway.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying flat vec2 plot;
varying flat float bright;
varying float dug;

float rows_hash(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

void vertex() {
	vec2 root = MODEL_MATRIX[3].xz;
	float card = rows_hash(root * 7.0 + UV2.y * 3.7);
	plot = vec2(UV2.x, step(0.5, card));
	bright = mix(0.84, 1.12, rows_hash(root * 3.0)) * mix(0.90, 1.08, fract(card * 9.0));
	bright *= cloud_light(root, TIME);
	vec2 place = (MODEL_MATRIX * vec4(VERTEX.x, 0.0, VERTEX.z, 1.0)).xz;
	dug = texture(pit_map, (place + 0.5) / vec2(textureSize(pit_map, 0))).r;
	VERTEX.y *= mix(0.86, 1.08, fract(card * 5.0));
	if (reach_m > 0.0) {
		VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, tall_m, reach_m);
	}
}

void fragment() {
	vec2 inside = clamp(vec2(UV.x, 1.0 - UV.y), vec2(0.004), vec2(0.996));
	vec4 seen = texture(fields, (plot + inside) / vec2(5.0, 2.0));
	// Próg maleje z odległością jak w grass.gdshader, inaczej cienkie łodygi znikają w mipmapach
	vec2 texels = UV * 512.0;
	float mip = max(0.0, 0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))));
	ALPHA = clamp(seen.a * (1.0 + mip * 0.30), 0.0, 1.0) * step(dug, 0.35);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALBEDO = seen.rgb * bright * mix(0.40, 0.80, smoothstep(0.0, 0.8, UV.y));
	NORMAL = VIEW_MATRIX[1].xyz;
	ROUGHNESS = 0.85;
	SPECULAR = 0.15;
	BACKLIGHT = seen.rgb * 0.18 * UV.y;
}
