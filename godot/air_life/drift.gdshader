shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, shadows_disabled;

// Kurz z dróg, mgła nad wodą i smuga nad pogorzeliskiem. Ruch wynika z czasu i ziarna, bez systemu cząstek.
// INSTANCE_CUSTOM: ziarno 0..1, czas życia w sekundach, rozmiar w metrach, rodzaj (0 kurz, 1 dym, 2 mgła)
uniform sampler2D billow : filter_linear_mipmap, repeat_enable;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 wind = vec3(1.5, 0.0, 0.7);              // metry na sekundę
uniform float rise_m = 24.0;                          // jak wysoko sięga dym
uniform vec3 sun_colour : source_color = vec3(1.0, 0.90, 0.75);
uniform vec3 sky_colour : source_color = vec3(0.55, 0.65, 0.80);

#include "res://godot/air_life/sway.gdshaderinc"

varying flat vec4 shape;      // ziarno cyklu, krycie, rozmiar, rodzaj
varying vec2 corner;
varying float view_z;

float chance(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 23758.5453);
}

void vertex() {
	float seed = INSTANCE_CUSTOM.x;
	float life = INSTANCE_CUSTOM.y;
	float size = INSTANCE_CUSTOM.z;
	float kind = INSTANCE_CUSTOM.w;
	vec3 at = MODEL_MATRIX[3].xyz;
	float clock = TIME / life + seed;
	float turn = floor(clock);
	float age = clock - turn;
	float own = chance(vec2(turn, seed * 97.0));
	float cover = smoothstep(0.0, 0.22, age) * (1.0 - smoothstep(0.45, 1.0, age));
	vec2 stretch = vec2(1.0);
	if (kind < 0.5) {
		// Kurz wstaje tylko tam, gdzie właśnie przechodzi podmuch
		float gust = sway_gust(at.xz, (turn - seed) * life);
		cover *= smoothstep(0.50, 0.90, gust) * step(own, 0.72);
		at.xz += (vec2(chance(vec2(seed, turn)), chance(vec2(turn, seed + 3.0))) - 0.5) * 5.0;
		at += wind * age * life * 1.7;
		at.y += size * (0.18 + 0.55 * age);
		size *= mix(0.45, 1.7, sqrt(age));
		stretch = vec2(1.35, 0.72);
	} else if (kind < 1.5) {
		cover = smoothstep(0.0, 0.08, age) * pow(1.0 - age, 1.4);
		at += wind * life * age * (0.35 + 0.65 * age);
		at.xz += (vec2(own, chance(vec2(own, turn))) - 0.5) * (0.4 + age * 3.0);
		at.y += rise_m * (1.0 - pow(1.0 - age, 1.5));
		size *= mix(0.55, 5.0, age);
	} else {
		cover = 0.65 + 0.35 * sin(TIME * 0.11 + seed * 40.0);
		at += wind * 2.4 * sin(TIME * 0.045 + seed * 6.28);
		at.y += size * 0.045;
		stretch = vec2(1.0, 0.17);
	}
	if (cover < 0.004) {
		size = 0.0;
	}
	shape = vec4(fract(seed * 7.13 + own * (kind > 1.5 ? 0.0 : 1.0)), cover, size, kind);
	corner = VERTEX.xy * 2.0;
	vec4 centre = VIEW_MATRIX * vec4(at, 1.0);
	POSITION = PROJECTION_MATRIX * (centre + vec4(corner * 0.5 * size * stretch, 0.0, 0.0));
	view_z = centre.z;
}

void fragment() {
	float r = length(corner);
	if (r > 1.0) {
		discard;
	}
	float mist = step(1.5, shape.w);
	vec2 uv = corner * mix(vec2(0.20), vec2(0.34, 0.07), mist) + vec2(shape.x, shape.x * 5.7) + vec2(TIME * 0.004, 0.0) * mist;
	float here = texture(billow, uv).r;
	float lit = texture(billow, uv + vec2(0.02, 0.04)).r;
	float body = smoothstep(0.0, mix(0.65, 1.15, mist), (1.0 - r) * 1.35 + (here - 0.5) * mix(1.5, 1.1, mist) - mix(mix(0.22, 0.02, step(0.5, shape.w)), 0.22, mist));
	float behind = texture(scene_depth, SCREEN_UV).r;
	vec4 hit = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, behind, 1.0);
	float gap = view_z - hit.z / hit.w;
	float soft = clamp(gap / max(shape.z * mix(0.30, 0.12, mist), 0.2), 0.0, 1.0);
	float close = smoothstep(2.0, 10.0 + shape.z * 0.6, -view_z);
	ALBEDO = COLOR.rgb * (sky_colour * 0.58 + sun_colour * (0.50 + 0.12 * corner.y + (here - lit) * 1.6));
	ALPHA = clamp(body * shape.y * COLOR.a * soft * close, 0.0, 1.0);
}
