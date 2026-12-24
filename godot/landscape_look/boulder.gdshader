shader_type spatial;

// Głaz z Kuźni w skale z rock_look: łamie gładkie krążki szumem i kładzie na nich fakturę ścian obok.
uniform sampler2D rock : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform float rough_m = 0.22;                 // o tyle szum wypycha albo wgniata powierzchnię

#include "res://godot/landscape_look/ground_look.gdshaderinc"
#include "res://godot/landscape_look/rock_look.gdshaderinc"
#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying vec3 place;
varying vec3 facing;
varying float dark;                          // UV2.x, w murku inna dla każdego kamienia; głazy jej nie mają

void vertex() {
	dark = UV2.x;
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = normalize(mat3(MODEL_MATRIX) * NORMAL);
	float lump = look_noise(place.xz / 0.9 + place.y * 0.7) * 0.65 + look_noise(place.zy / 0.37 + place.x) * 0.35;
	VERTEX += NORMAL * (lump - 0.55) * rough_m * 2.0;
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float span = max(length(dFdx(place)), length(dFdy(place)));
	// Ścianki łamią miękkie cieniowanie brył
	vec3 flat_way = normalize(cross(dFdx(place), dFdy(place)));
	flat_way *= sign(dot(flat_way, facing) + 0.0001);
	vec3 way = normalize(mix(normalize(facing), flat_way, 0.55));
	vec3 bumped;
	float shelf;
	// Ku górze rzut z boku rozciągałby fakturę w smugi, więc tam skała jest rzutowana z góry
	vec3 colour;
	if (way.y > 0.72) {
		colour = look_rock(rock, rock_normal, place.xzy * 2.6, normalize(way.xzy + vec3(0.0, 0.0, 0.5)), span * 2.6, bumped, shelf) * 1.45;
		bumped = bumped.xzy;
	} else {
		colour = look_rock(rock, rock_normal, place * 2.6, way, span * 2.6, bumped, shelf) * 1.45;
	}
	float moss = smoothstep(0.62, 0.95, way.y) * smoothstep(0.42, 0.68, look_noise(place.xz / 0.8));
	colour = mix(colour, vec3(0.085, 0.100, 0.040), moss * 0.7);
	ALBEDO = look_grade(colour) * (1.0 - dark) * cloud_light(place.xz, TIME);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(mix(way, bumped, 0.7)), 0.0)).xyz);
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
}
