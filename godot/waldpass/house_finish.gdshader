shader_type spatial;
render_mode cull_disabled;
#include "res://godot/war_wear/wear_look.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

// MergedBuilding vertices are in metres relative to the house foundation.
uniform sampler2D finish : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, filter_linear_mipmap;
uniform sampler2D rough_map : hint_default_white, filter_linear_mipmap;
uniform vec3 paint : source_color = vec3(1.0);
uniform vec2 wear;
uniform bool roof = false;
uniform vec2 roof_span = vec2(0.0, 1.0);
uniform float harm = 0.0;                         // war_wear.gd: 0..1, its own seed, hits and burnt windows in metres of the house
uniform float harm_seed = 0.0;
uniform vec4 hits[4];
uniform vec4 soot[4];
uniform vec4 blast = vec4(0.0);                 // the nearest crater and its radius
varying vec3 outward;
varying vec3 local_pos;
varying vec2 along;
varying flat float daylight;

void vertex() {
	daylight = cloud_light(MODEL_MATRIX[3].xz, TIME);
	local_pos = VERTEX;
	outward = NORMAL;
	vec3 level = abs(NORMAL.y) > 0.99 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	along = vec2(dot(VERTEX, level), -dot(VERTEX, cross(level, NORMAL)));
	if (!roof) {
		// Project in wall space so neighbouring panels share the same plaster.
		TANGENT = abs(NORMAL.y) > 0.99 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
		BINORMAL = cross(TANGENT, NORMAL);
		UV = vec2(dot(VERTEX, TANGENT), dot(VERTEX, BINORMAL)) * 0.53;
	}
}

void fragment() {
	vec3 base = texture(finish, UV).rgb;
	float age = wear.x;
	float moisture = wear.y;
	if (roof) {
		// Preserve the Forge tile/shingle pattern, muting the green moss in the atlas.
		float moss = smoothstep(0.0, 0.075, base.g - base.r);
		float light = dot(base, vec3(0.213, 0.715, 0.072));
		vec3 aged = mix(base, light * vec3(0.86, 0.84, 0.65), moss * 0.82);
		float runoff = 1.0 - smoothstep(roof_span.x, roof_span.y, local_pos.y);
		ALBEDO = aged * (1.0 - age * 0.18 - runoff * moisture * 0.48);
		if (harm > 0.0) {
			ALBEDO = wear_roof(ALBEDO, local_pos, along, harm, hits, soot, harm_seed, max(length(dFdx(along)), length(dFdy(along))));
		}
		ROUGHNESS = 0.85 + moss * 0.1;
	} else {
		// The photo's own blotches repeat every 1.9 m: divide them out and keep the grain, then lay broad patches that do not repeat on one wall.
		vec3 whole = textureLod(finish, UV, 10.0).rgb;
		base *= whole / max(textureLod(finish, UV, 6.6).rgb, vec3(0.02));
		base = mix(dot(base, vec3(0.333)) / dot(whole, vec3(0.333)) * whole, base, 0.35);
		float patches = textureLod(rough_map, UV * vec2(0.113, 0.149) + 0.37, 5.0).r - textureLod(rough_map, UV, 10.0).r;
		base *= 1.0 + clamp(patches * 0.9, -0.12, 0.10);
		// Stretch the existing plaster roughness along the direction of rain.
		float streak = texture(rough_map, UV * vec2(0.63, 0.095)).r;
		float damp = 1.0 - smoothstep(0.15, 1.25 + 1.35 * smoothstep(0.63, 0.96, streak), local_pos.y);
		float stain = moisture * damp * (0.90 + streak * 0.45);
		ALBEDO = paint * base * (vec3(1.0) - stain * vec3(0.71, 0.73, 0.82))
			* (1.0 - age * (1.0 - streak) * 0.36);
		if (harm > 0.0) {
			ALBEDO = wear_wall(ALBEDO, local_pos, outward, along, harm, blast, hits, soot, harm_seed, max(length(dFdx(along)), length(dFdy(along))));
		}
		ROUGHNESS = texture(rough_map, UV).r * 0.93;
		NORMAL_MAP = texture(relief, UV).rgb;
		NORMAL_MAP_DEPTH = 0.37;
	}
	ALBEDO *= daylight;
}
