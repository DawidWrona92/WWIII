shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#include "res://godot/landscape_look/ground_look.gdshaderinc"

uniform sampler2D heightmap : filter_linear, repeat_disable;
uniform sampler2D land_use : filter_linear_mipmap, repeat_disable;
uniform sampler2D hydrology : filter_linear, repeat_disable;
uniform sampler2D crops : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform vec2 extent = vec2(2000.0, 1300.0);
uniform vec2 center_xz = vec2(1000.0, 650.0);
uniform float zoom_scale = 1.0;
uniform sampler2D war_map : hint_default_black, filter_linear, repeat_disable;   // bare soil, wall dust, burnt
uniform vec4 war_rect = vec4(0.0, 0.0, 1.0, 1.0);
uniform float cell_m;
uniform float radius_m;
uniform float fill_radius_m;
uniform float fill_scale = 1.0;
uniform float fade_start = 58.0;
uniform float fade_end = 102.0;
uniform float wind_strength = 0.16;

// The ground maps hold one texel per metre, the first and the last on the map's edges.
vec2 ground_uv(vec2 xz) {
	return (xz + 0.5) / (extent + 1.0);
}

varying float blade_h;
varying vec3 blade_tint;

float hash21(vec2 p) {
	vec3 d = fract(vec3(p.xyx) * 0.1031);
	d += dot(d, d.yzx + 33.33);
	return fract((d.x + d.y) * d.z);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

void vertex() {
	blade_h = clamp(UV.y, 0.0, 1.0);
	vec2 world_xz = MODEL_MATRIX[3].xz;

	// Strong deterministic per-cell jitter in world space to completely break any grid regularity.
	vec2 cell_offset = INSTANCE_CUSTOM.xy;
	vec2 cell = floor(world_xz / cell_m - cell_offset) + cell_offset * 131.0;
	float h1 = hash21(cell);
	float h2 = hash21(cell + vec2(19.7, 41.3));
	float h3 = hash21(cell + vec2(73.1, 11.9));
	float h4 = hash21(cell + vec2(137.3, 89.1));
	world_xz += vec2(h1 - 0.5, h2 - 0.5) * 1.78;

	vec2 uv_map = world_xz / extent;
	float in_bounds = step(0.005, uv_map.x) * step(uv_map.x, 0.995) * step(0.005, uv_map.y) * step(uv_map.y, 0.995);

	// Same diagonal and vertex samples as TerrainMesh.height_at (one texel per vertex).
	ivec2 cells = textureSize(heightmap, 0) - ivec2(1);
	vec2 grid = clamp(uv_map, vec2(0.0), vec2(1.0)) * vec2(cells);
	ivec2 origin = min(ivec2(grid), cells - ivec2(1));
	vec2 f = grid - vec2(origin);
	float b = texelFetch(heightmap, origin + ivec2(1, 0), 0).r;
	float c = texelFetch(heightmap, origin + ivec2(0, 1), 0).r;
	bool upper = f.x + f.y > 1.0;
	float corner = texelFetch(heightmap, origin + (upper ? ivec2(1) : ivec2(0)), 0).r;
	vec2 dh = upper ? vec2(corner - c, corner - b) : vec2(b - corner, c - corner);
	float ground_y = corner + dot(dh, upper ? f - vec2(1.0) : f);
	vec2 gradient = dh * vec2(cells) / extent;
	float slope = length(gradient);

	vec4 mask = texture(land_use, ground_uv(world_xz));
	vec3 water = texture(hydrology, ground_uv(world_xz)).rgb;  // moisture, depth, paving
	float wet = water.r;

	// Keep grass off asphalt (mask.r), gravel tracks (mask.g), paving, standing water/mud, and steep cliffs.
	vec4 field = texture(crops, ground_uv(world_xz));
	float surface_ok = (1.0 - smoothstep(0.08, 0.22, mask.r))
		* (1.0 - smoothstep(0.35, 0.6, water.b))
		* (1.0 - smoothstep(0.18, 0.42, mask.g))
		* (1.0 - smoothstep(0.10, 0.30, field.r))
		* (1.0 - smoothstep(0.42, 0.65, wet))
		* (1.0 - smoothstep(0.32, 0.52, slope));

	vec2 war_at = (world_xz - war_rect.xy) / war_rect.zw;
	if (all(greaterThan(war_at, vec2(0.0))) && all(lessThan(war_at, vec2(1.0)))) {
		vec3 war = texture(war_map, war_at).rgb;
		surface_ok *= 1.0 - smoothstep(0.18, 0.50, max(war.r, war.g));
	}

	// Two-octave organic clumping so meadows form natural dense patches and shorter clearings.
	float clump = vnoise(world_xz * 0.085) * 0.65 + vnoise(world_xz * 0.23) * 0.35;
	float clump_scale = mix(0.42, 1.38, smoothstep(0.22, 0.82, clump));

	// Break up the outer fade boundary with world-space noise so no circular ring edge is ever visible.
	float edge_noise = (vnoise(world_xz * 0.045) - 0.5) * 28.0 + (h4 - 0.5) * 12.0;
	float radial = length(world_xz - center_xz);
	float dist = radial + edge_noise * (1.0 - smoothstep(fade_start, radius_m, radial));
	float dist_fade = 1.0 - smoothstep(fade_start, fade_end, dist);

	float height_var = mix(0.68, 1.32, h3) * clump_scale * mix(1.0, 0.76, mask.a);
	float fill_fade = 1.0 - smoothstep(fill_radius_m * 0.55, fill_radius_m - cell_m * 2.0, radial);
	float tuft_scale = mix(1.0, fill_fade * fill_scale, INSTANCE_CUSTOM.z);
	float scale_y = in_bounds * surface_ok * dist_fade * height_var * zoom_scale * tuft_scale * mix(0.32, 1.0, field.a);   // short where it is mown
	float width_var = mix(0.95, 1.55, h4) * mix(0.85, 1.22, clump) * smoothstep(0.02, 0.16, scale_y);

	// Random Y rotation per tuft.
	float ang = h1 * 6.2831853;
	float ca = cos(ang);
	float sa = sin(ang);
	vec3 local = VERTEX;
	local.xz = vec2(local.x * ca - local.z * sa, local.x * sa + local.z * ca);
	local *= vec3(width_var, scale_y, width_var);

	// Gentle wind sway strongest at blade tips.
	float phase = TIME * 1.9 - world_xz.x * 0.26 - world_xz.y * 0.12;
	float gust = sin(phase) * 0.65 + sin(phase * 2.3 + h2 * 6.28) * 0.35;
	local.x += gust * wind_strength * blade_h * blade_h * scale_y;
	local.z += cos(phase * 0.85) * wind_strength * 0.5 * blade_h * blade_h * scale_y;

	vec3 world_pos = vec3(world_xz.x + local.x, ground_y + dot(gradient, local.xz) * (1.0 - blade_h) + local.y, world_xz.y + local.z);
	// Every instance has translation only.
	VERTEX = world_pos - MODEL_MATRIX[3].xyz;
	NORMAL = normalize(vec3(0.0, 1.0, 0.0));

	// Match meadow ground palette closely at distance so tufts blend seamlessly into terrain.
	vec3 lush = mix(vec3(0.105, 0.15, 0.046), vec3(0.17, 0.21, 0.065), clump);
	vec3 dry_tip = vec3(0.27, 0.24, 0.085);
	vec3 ground_blend = vec3(0.19, 0.24, 0.10);
	vec3 col = mix(lush, dry_tip, h3 * 0.38) * mix(1.0, 0.76, mask.a);
	// Skoszona trawa ma barwę ścierniska z terenu, dzika zostaje ciemniejsza.
	col = mix(col, mix(vec3(0.105, 0.165, 0.045), vec3(0.330, 0.345, 0.130), 1.0 - field.a) * mix(0.85, 1.1, h3), smoothstep(0.02, 0.2, 1.0 - field.a) * 0.85);
	blade_tint = look_grade(mix(ground_blend, col, smoothstep(0.0, 0.55, dist_fade)));
}

void fragment() {
	// Two-sided blades share the same upward lighting, even when seen from behind.
	NORMAL = VIEW_MATRIX[1].xyz;
	vec3 root_col = blade_tint * 0.68;
	vec3 tip_col = blade_tint * 1.10;
	ALBEDO = mix(root_col, tip_col, smoothstep(0.0, 0.9, blade_h));
	ROUGHNESS = mix(0.92, 0.74, blade_h);
	SPECULAR = 0.12;
	BACKLIGHT = blade_tint * 0.7 * blade_h;
}
