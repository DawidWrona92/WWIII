shader_type spatial;
render_mode cull_disabled;

// WARNO-grade local-space PBR finish for BMD-1 / BMD-1K:
// - Dedicated baked RGB mask (bmd_grime.png): R=mud/dust spray, G=soot/oil streaks, B=field 2-tone camo/fade
// - Procedural cast-armor micro-bump (fades smoothly at RTS distance, zero shimmering)
// - Metallic bare-steel edge chipping + dark recess/turret-ring AO
// - Weathered white stencil VDV flank markings + rear-left hull plate tactical number (900/901)
uniform sampler2D grime : filter_linear_mipmap, repeat_enable;
uniform sampler2D decal_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D rear_decal_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform bool has_decal = false;

uniform vec3 dust_color : source_color = vec3(0.44, 0.38, 0.28);
uniform vec3 soot_color : source_color = vec3(0.08, 0.085, 0.075);
uniform vec3 steel_chip_color : source_color = vec3(0.48, 0.50, 0.46);
uniform vec3 camo_tint : source_color = vec3(0.76, 0.78, 0.72);
uniform float camo_strength = 0.24;
uniform float roughness = 0.56;
uniform float metallic = 0.16;
uniform float is_armor = 1.0;
uniform float is_wheel = 0.0;
uniform float is_turret = 0.0;
uniform float is_glass = 0.0;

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

	// Headlight / IR searchlight lens glass with cool sky reflection (same technique as us_m35)
	if (is_glass > 0.5) {
		float sky_grad = smoothstep(-0.3, 0.6, n.y);
		ALBEDO = base * (0.62 + 0.58 * sky_grad);
		ROUGHNESS = 0.14;
		METALLIC = 0.08;
		SPECULAR = 0.72;
	} else {

	float fw_pos = length(fwidth(local_pos));
	float detail_fade = 1.0 - smoothstep(0.016, 0.090, fw_pos);

	// Sample dedicated baked RGB mask (bmd_grime.png: R=mud/dust, G=soot/oil, B=2-tone field camo)
	vec2 g_uv;
	if (is_wheel > 0.5) {
		g_uv = vec2(local_pos.z * 1.1 + local_pos.x * 0.7, local_pos.y * 1.1 + 0.25);
	} else if (is_turret > 0.5) {
		g_uv = vec2((local_pos.z + 0.25 + local_pos.x * 0.20) / 6.2 + 0.5, clamp((local_pos.y + 1.38) / 1.80, 0.0, 1.0));
	} else {
		float fold_y = local_pos.y + 0.12 * (1.0 - min(abs(local_pos.x), 1.15));
		g_uv = vec2((local_pos.z + local_pos.x * 0.18) / 6.2 + 0.5, clamp(fold_y / 1.80, 0.0, 1.0));
	}
	vec3 mask_rgb = texture(grime, g_uv).rgb;

	// Procedural rolled/cast steel micro-grain & subtle cast-armor normal perturbation (D08)
	float n_macro = vnoise(local_pos * 3.1);
	float n_fine = vnoise(local_pos * 26.0);
	float n_cast = vnoise(local_pos * 64.0);
	if (is_armor > 0.5 && detail_fade > 0.02) {
		// Subtle rolled/cast steel micro-relief via screen-space derivatives
		float h_val = n_fine * 0.6 + n_cast * 0.4;
		vec3 dpdx = dFdx(VERTEX);
		vec3 dpdy = dFdy(VERTEX);
		float dhdx = dFdx(h_val);
		float dhdy = dFdy(h_val);
		vec3 bump = normalize(NORMAL - (dpdx * dhdx + dpdy * dhdy) * (is_turret > 0.5 ? 2.4 : 1.6) * detail_fade);
		NORMAL = normalize(mix(NORMAL, bump, 0.35 * detail_fade));
	}

	float top_fade = smoothstep(0.52, 0.94, n.y) * is_armor;
	float side_mask = 1.0 - smoothstep(0.38, 0.82, abs(n.y));
	float streak = vnoise(vec3(local_pos.x * 17.0, local_pos.y * 2.2, local_pos.z * 17.0));

	vec3 col = base;
	// Subtle 2-tone Soviet alpine field camouflage / paint mottling from mask B channel
	col = mix(col, col * camo_tint, mask_rgb.b * camo_strength * is_armor);
	// Macro weathering + sun-bleached upper armor plates
	col *= 0.93 + 0.14 * n_macro;
	col = mix(col, col * vec3(1.12, 1.11, 1.04), top_fade * 0.42);
	col *= 1.0 + detail_fade * is_armor * (n_fine - 0.5) * 0.09;
	// Vertical rain / oil streaks on sloped flanks
	col *= 1.0 - detail_fade * side_mask * is_armor * smoothstep(0.58, 0.92, streak) * 0.13;

	float rgh = roughness + 0.06 + is_armor * ((n_macro - 0.5) * 0.16 + detail_fade * (n_fine - 0.5) * 0.10 - top_fade * 0.04);
	float met = metallic;
	float spec = 0.42;

	// D10: Contact/recess AO + exhaust soot (mask G) + subtle bare-steel edge chipping (WARNO look)
	float under_ao = (1.0 - is_wheel) * (1.0 - is_turret) * (1.0 - smoothstep(0.40, 0.94, local_pos.y)) * 0.32;
	float turret_base_ao = is_turret * (1.0 - smoothstep(0.01, 0.10, local_pos.y)) * 0.34;
	col *= (1.0 - under_ao - turret_base_ao);
	// Darken raw steel sprockets/tracks so rear drive sprocket matches dark gunmetal tracks
	if (is_wheel > 0.5 && is_armor < 0.5) {
		col *= 0.62;
	}
	// Exhaust soot & oil grime around rear engine grilles & front air intake
	float soot = mask_rgb.g * (1.0 - is_wheel) * 0.55;
	col = mix(col, soot_color, soot);
	rgh = mix(rgh, 0.90, soot);

	// Bare-steel edge chipping restricted to sharp creases (never flat sloped plates)
	float fw_n = length(fwidth(n));
	float chip_noise = smoothstep(0.36, 0.78, n_fine * 0.65 + n_macro * 0.35);
	float edge_chip = smoothstep(0.32, 0.72, fw_n) * chip_noise * detail_fade * is_armor;
	col = mix(col, steel_chip_color, edge_chip * 0.45);
	rgh = mix(rgh, 0.38, edge_chip * 0.55);
	met = mix(met, 0.68, edge_chip * 0.65);
	spec = mix(spec, 0.60, edge_chip * 0.50);

	// D09: Weathered white stencil VDV flank markings + rear-left hull plate number (900/901)
	if (has_decal && is_armor > 0.5 && is_turret < 0.5 && is_wheel < 0.5) {
		float flank = smoothstep(0.62, 0.85, abs(n.x)) * smoothstep(0.92, 1.04, abs(local_pos.x));
		if (flank > 0.01) {
			float u = (local_pos.x > 0.0)
				? (1.05 - local_pos.z) / 1.70
				: (local_pos.z + 0.65) / 1.70;
			float v = (1.36 - local_pos.y) / 0.40;
			if (u >= 0.0 && u <= 1.0 && v >= 0.0 && v <= 1.0) {
				vec4 dec = texture(decal_tex, vec2(u, v));
				float chip = smoothstep(0.16, 0.44, n_fine * 0.65 + n_macro * 0.35);
				float a = dec.a * flank * (0.72 + 0.28 * chip);
				col = mix(col, dec.rgb, a);
				rgh = mix(rgh, 0.78, a);
				met = mix(met, 0.02, a);
			}
		}
		// Rear-left armor plate tactical number positioned cleanly below the taillight
		float rear_face = smoothstep(0.60, 0.86, -n.z) * smoothstep(-2.38, -2.54, local_pos.z);
		if (rear_face > 0.01 && local_pos.x > 0.46 && local_pos.x < 1.12 && local_pos.y > 0.68 && local_pos.y < 1.04) {
			float ru = (1.12 - local_pos.x) / 0.66;
			float rv = (1.04 - local_pos.y) / 0.36;
			vec4 rdec = texture(rear_decal_tex, vec2(ru, rv));
			float chip = smoothstep(0.18, 0.48, n_fine * 0.60 + n_macro * 0.40);
			float ra = rdec.a * rear_face * (0.68 + 0.32 * chip);
			col = mix(col, rdec.rgb, ra);
			rgh = mix(rgh, 0.82, ra);
			met = mix(met, 0.02, ra);
		}
	}

	// D11: Alpine road dust & mud spray from baked mask R channel
	float dirt = 0.0;
	if (is_wheel > 0.5) {
		dirt = clamp(0.24 + 0.46 * mask_rgb.r + 0.12 * n_macro, 0.0, 0.70);
	} else if (is_turret > 0.5) {
		float low_t = 1.0 - smoothstep(0.02, 0.24, local_pos.y);
		dirt = clamp((0.05 + 0.14 * low_t) * (0.45 + 0.55 * mask_rgb.r), 0.0, 0.22);
	} else {
		float fender_boost = smoothstep(0.95, 1.18, abs(local_pos.x)) * (1.0 - smoothstep(0.84, 1.10, local_pos.y)) * 0.28;
		float rear_mud = smoothstep(-2.10, -2.62, local_pos.z) * (1.0 - smoothstep(0.45, 1.05, local_pos.y)) * 0.36;
		dirt = clamp(mask_rgb.r * 0.78 + fender_boost + rear_mud, 0.0, 0.76);
	}

	vec3 shaded_dust = dust_color * (1.0 - under_ao * 0.75);
	ALBEDO = mix(col, shaded_dust, dirt * 0.56);
	ROUGHNESS = clamp(mix(rgh, 0.94, dirt), 0.42, 0.98);
	METALLIC = clamp(met * (1.0 - dirt * 0.88), 0.0, 0.75);
	SPECULAR = mix(spec, 0.20, dirt);
	}
}
