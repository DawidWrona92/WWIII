shader_type spatial;
render_mode cull_disabled;

// Local-space PBR finish for BMD-1 / BMD-1K:
// D08 4BO paint micro-grain & sun fade, D10 edge/recess wear, D11 lower-hull & wheel dust/mud,
// D09 optional weathered VDV flank tactical markings (number + parachute emblem).
uniform sampler2D grime : filter_linear_mipmap, repeat_enable;
uniform sampler2D decal_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform bool has_decal = false;

uniform vec3 dust_color : source_color = vec3(0.43, 0.37, 0.27);
uniform vec3 wear_color : source_color = vec3(0.14, 0.15, 0.13);
uniform float roughness = 0.68;
uniform float metallic = 0.10;
uniform float is_armor = 1.0;
uniform float is_wheel = 0.0;
uniform float is_turret = 0.0;

varying vec3 local_pos;
varying vec3 local_n;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
	float nx00 = mix(n000, n100, f.x);
	float nx10 = mix(n010, n110, f.x);
	float nx01 = mix(n001, n101, f.x);
	float nx11 = mix(n011, n111, f.x);
	return mix(mix(nx00, nx10, f.y), mix(nx01, nx11, f.y), f.z);
}

void vertex() {
	local_pos = VERTEX;
	local_n = normalize(NORMAL);
}

void fragment() {
	vec3 base = COLOR.rgb;
	vec3 n = normalize(local_n);
	float fw_pos = length(fwidth(local_pos));
	float detail_fade = 1.0 - smoothstep(0.018, 0.095, fw_pos);

	// D08: 4BO paint micro-grain + sun fade on top plates + subtle rain streaks on flanks
	float n_macro = vnoise(local_pos * 2.8);
	float n_fine = vnoise(local_pos * 19.0);
	float streak = vnoise(vec3(local_pos.x * 16.0, local_pos.y * 2.4, local_pos.z * 16.0));
	float top_fade = smoothstep(0.50, 0.94, n.y) * is_armor;
	float side_mask = 1.0 - smoothstep(0.35, 0.80, abs(n.y));

	vec3 col = base;
	// Macro mottling & sun-bleached top deck
	col *= 0.94 + 0.12 * n_macro;
	col = mix(col, col * vec3(1.10, 1.09, 1.03), top_fade * 0.45);
	// Fine paint grain (fades cleanly at RTS distance)
	col *= 1.0 + detail_fade * is_armor * (n_fine - 0.5) * 0.08;
	// Subtle vertical rain/oil streaks on sloped/vertical armor
	col *= 1.0 - detail_fade * side_mask * is_armor * smoothstep(0.62, 0.92, streak) * 0.11;

	float rgh = roughness + is_armor * ((n_macro - 0.5) * 0.16 + detail_fade * (n_fine - 0.5) * 0.10);
	float met = metallic;

	// D10: Contact/recess AO + dark metallic edge wear on sharp armor corners
	float fw_n = length(fwidth(n));
	float edge_wear = smoothstep(0.16, 0.55, fw_n) * detail_fade * is_armor;
	// Dark recess under fenders / lower tub and around turret ring base
	float under_ao = (1.0 - is_wheel) * (1.0 - is_turret) * (1.0 - smoothstep(0.42, 0.94, local_pos.y)) * 0.28;
	float turret_base_ao = is_turret * (1.0 - smoothstep(0.01, 0.09, local_pos.y)) * 0.30;
	col *= (1.0 - under_ao - turret_base_ao);
	col = mix(col, wear_color, edge_wear * 0.52);
	rgh = mix(rgh, 0.38, edge_wear * 0.55);
	met = mix(met, 0.58, edge_wear * 0.65);

	// D09: Weathered VDV flank tactical markings (projected onto left & right upper hull flanks)
	if (has_decal && is_armor > 0.5 && is_turret < 0.5 && is_wheel < 0.5) {
		float flank = smoothstep(0.62, 0.85, abs(n.x)) * smoothstep(0.92, 1.04, abs(local_pos.x));
		if (flank > 0.01) {
			// Map z in [-0.65, 1.05] -> u in [0, 1] (mirrored per side so text reads front-to-back)
			float u = (local_pos.x > 0.0)
				? (1.05 - local_pos.z) / 1.70
				: (local_pos.z + 0.65) / 1.70;
			// Map y in [0.96, 1.36] -> v in [1, 0]
			float v = (1.36 - local_pos.y) / 0.40;
			if (u >= 0.0 && u <= 1.0 && v >= 0.0 && v <= 1.0) {
				vec4 dec = texture(decal_tex, vec2(u, v));
				// Paint chipping on stencil so markings blend naturally into worn 4BO
				float chip = smoothstep(0.18, 0.42, n_fine * 0.65 + n_macro * 0.35);
				float a = dec.a * flank * (0.76 + 0.24 * chip);
				col = mix(col, dec.rgb, a);
				rgh = mix(rgh, 0.78, a);
				met = mix(met, 0.02, a);
			}
		}
	}

	// D11: Alpine road dust & lower-hull / fender / wheel mud splashes
	float dirt = 0.0;
	if (is_wheel > 0.5) {
		vec2 w_uv = vec2(local_pos.z * 1.4 + local_pos.x * 0.8, local_pos.y * 1.4 + 0.5);
		float g = texture(grime, w_uv).r;
		dirt = clamp(0.26 + 0.42 * g + 0.14 * n_macro, 0.0, 0.72);
	} else if (is_turret > 0.5) {
		vec2 t_uv = vec2(local_pos.z * 0.35 + 0.5, local_pos.y * 0.8 + 0.2);
		float g = texture(grime, t_uv).r;
		float low_t = 1.0 - smoothstep(0.02, 0.24, local_pos.y);
		dirt = clamp((0.06 + 0.16 * low_t) * (0.5 + 0.5 * g), 0.0, 0.26);
	} else {
		float h_mask = 1.0 - smoothstep(0.46, 1.20, local_pos.y);
		float rear_boost = smoothstep(-0.90, -2.55, local_pos.z) * 0.26;
		float fender_boost = smoothstep(0.95, 1.18, abs(local_pos.x)) * (1.0 - smoothstep(0.84, 1.08, local_pos.y)) * 0.32;
		vec2 g_uv = vec2((local_pos.z + local_pos.x * 0.25) / 6.2 + 0.5, clamp(local_pos.y / 1.8, 0.0, 1.0));
		float g = texture(grime, g_uv).r;
		dirt = clamp((h_mask * 0.72 + rear_boost + fender_boost) * (0.45 + 0.75 * g), 0.0, 0.74);
	}

	vec3 shaded_dust = dust_color * (1.0 - under_ao * 0.75);
	ALBEDO = mix(col, shaded_dust, dirt * 0.54);
	ROUGHNESS = clamp(mix(rgh, 0.94, dirt), 0.25, 0.98);
	METALLIC = clamp(met * (1.0 - dirt * 0.85), 0.0, 0.85);
}
