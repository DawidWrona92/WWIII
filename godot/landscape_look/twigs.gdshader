shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;

// Gałązki na płatach z atlasu twigs.png. UV: róg płatu, UV2.x: pole atlasu, COLOR.a: ile światła dociera w to miejsce korony.
uniform sampler2D twigs : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tone = vec3(1.0);
uniform float tall_m = 14.0;
uniform float reach_m = 0.34;

#include "res://godot/air_life/sway.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

const float MEAN = 0.22;            // średnia pola atlasu, ta sama co w make_twigs.py

varying flat vec2 plot;
varying vec3 outward;
varying flat float daylight;

void vertex() {
	plot = vec2(mod(UV2.x, 4.0), floor(UV2.x / 4.0));
	outward = normalize(MODELVIEW_NORMAL_MATRIX * NORMAL);       // światło układa się na całej koronie, nie na płatach
	daylight = cloud_light(MODEL_MATRIX[3].xz, TIME);
	VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, tall_m, reach_m);
}

void fragment() {
	vec2 inside = clamp(vec2(UV.x, 1.0 - UV.y), vec2(0.004), vec2(0.996));
	vec4 seen = texture(twigs, (plot + inside) / vec2(4.0, 2.0));
	// Próg maleje z odległością, inaczej liście znikają w mipmapach
	vec2 texels = UV * 512.0;
	float mip = max(0.0, 0.5 * log2(max(dot(dFdx(texels), dFdx(texels)), dot(dFdy(texels), dFdy(texels)))));
	ALPHA = clamp(seen.a * (1.0 + mip * 0.30), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	if (plot.x + plot.y * 4.0 < 1.5 && abs(dot(normalize(cross(dFdx(VERTEX), dFdy(VERTEX))), VIEW)) < 0.16) {
		discard;                    // gałązka liściasta widziana z boku byłaby kreską
	}
	ALBEDO = seen.rgb / MEAN * COLOR.rgb * tone * COLOR.a * daylight;
	NORMAL = normalize(outward);
	BACKLIGHT = ALBEDO * 0.45;
	ROUGHNESS = 0.90;
	SPECULAR = 0.12;
}
